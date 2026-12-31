"""Tests for the household: consumption, mix, and costs as statistics."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from homeassistant.components.energy.data import BATTERY_SOURCE_SCHEMA
from homeassistant.components.recorder import get_instance  # pyright: ignore[reportPrivateImportUsage]
from homeassistant.components.recorder.statistics import (
    get_metadata,
)
from homeassistant.core import HomeAssistant
from pytest_homeassistant.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.electricity_lens.calculation import standing_charge_share
from custom_components.electricity_lens.coordinator import (
    STANDING_CHARGE_ENERGY,
    _standing_charge,
)
from custom_components.electricity_lens.models import HouseholdState

from .conftest import (
    FEED_IN_PRICE,
    GRID_PRICE,
    HEAT_PUMP_DATA,
    HOURS,
    PREFS,
    PV_DATA,
    PV_PER_HOUR,
    USES_V2_ENERGY_STORAGE,
    WALLBOX_DATA,
    import_hourly,
    import_hourly_mean,
    make_entry,
    set_energy_prefs,
    setup_entry,
    statistic_sums,
    to_v2_source,
)

COUNTED = HOURS - 1
# Per hour with the test flows: 1 kWh import, 0.5 export, 2 solar, so the
# household uses 2.5 kWh, 1.5 of them solar power: a solar share of 60 %.
CONSUMPTION = 2.5
SOLAR_SHARE = 0.6
KWH_PRICE = (1 - SOLAR_SHARE) * GRID_PRICE + SOLAR_SHARE * FEED_IN_PRICE
DEVICES = {"heat_pump": 0.5, "wallbox": 1.0, "washer": 0.2}
OTHER = CONSUMPTION - sum(DEVICES.values())


async def _total(hass: HomeAssistant, key: str, start: datetime) -> float | None:
    sums = await statistic_sums(hass, f"electricity_lens:{key}", start)
    return sums[-1] if sums else None


@pytest.mark.usefixtures("energy")
async def test_household_statistics(hass: HomeAssistant, data_start: datetime) -> None:
    """Consumption, solar power, and costs of the household and each device."""
    await setup_entry(hass, make_entry())

    assert await _total(hass, "household_energy", data_start) == pytest.approx(
        COUNTED * CONSUMPTION
    )
    assert await _total(hass, "household_solar", data_start) == pytest.approx(
        COUNTED * CONSUMPTION * SOLAR_SHARE
    )
    assert await _total(hass, "household_cost", data_start) == pytest.approx(
        COUNTED * CONSUMPTION * KWH_PRICE
    )
    for device, kwh in DEVICES.items():
        area = f"device_sensor_{device}"
        assert await _total(hass, f"{area}_solar", data_start) == pytest.approx(
            COUNTED * kwh * SOLAR_SHARE
        )
        # The device's own statistic holds its energy.
        assert await _total(hass, f"{area}_energy", data_start) is None
        assert await _total(hass, f"{area}_cost", data_start) == pytest.approx(
            COUNTED * kwh * KWH_PRICE
        )
    assert await _total(hass, "other_energy", data_start) == pytest.approx(
        COUNTED * OTHER
    )
    assert await _total(hass, "grid_cost", data_start) == pytest.approx(
        COUNTED * (1.0 * GRID_PRICE - 0.5 * FEED_IN_PRICE)
    )
    # Without price levels there is no cheap or expensive grid power.
    assert await _total(hass, "household_cheap", data_start) is None

    metadata = await get_instance(hass).async_add_executor_job(
        lambda: get_metadata(
            hass,
            statistic_ids={
                "electricity_lens:household_energy",
                "electricity_lens:device_sensor_washer_cost",
                "electricity_lens:grid_cost",
            },
        )
    )
    names = {key: meta["name"] for key, (_, meta) in metadata.items()}
    assert names == {
        "electricity_lens:household_energy": "Household consumption",
        "electricity_lens:device_sensor_washer_cost": "Washer costs",
        "electricity_lens:grid_cost": "Grid costs",
    }
    assert metadata["electricity_lens:household_energy"][1]["unit_class"] == "energy"
    assert metadata["electricity_lens:grid_cost"][1]["unit_of_measurement"] == "EUR"


def _stage_price(index: int) -> float:
    """A tariff of three stages: mostly 0.40, every fourth hour 0.20 or 0.50."""
    return {2: 0.20, 0: 0.50}.get(index % 4, 0.40) if index else 0.40


async def _stage_prices(hass: HomeAssistant, start: datetime) -> None:
    """Make the grid price a sensor with the stages of _stage_price."""
    grid = {
        **PREFS["energy_sources"][0],
        "entity_energy_price": "sensor.price",
        "number_energy_price": None,
    }
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [grid, *PREFS["energy_sources"][1:]]}
    )
    import_hourly_mean(
        hass, "sensor.price", start, [_stage_price(index) for index in range(HOURS)]
    )
    await async_wait_recording_done(hass)


# 0.40 is the normal price from the first hour on.
CHEAP_HOURS = len([index for index in range(1, HOURS) if index % 4 == 2])
EXPENSIVE_HOURS = len([index for index in range(1, HOURS) if index % 4 == 0])


@pytest.mark.usefixtures("energy")
async def test_price_levels(hass: HomeAssistant, data_start: datetime) -> None:
    """Grid power ten percent off the normal price is cheap or expensive."""
    await _stage_prices(hass, data_start)
    await setup_entry(hass, make_entry())
    grid = CONSUMPTION * (1 - SOLAR_SHARE)
    assert await _total(hass, "household_cheap", data_start) == pytest.approx(
        CHEAP_HOURS * grid
    )
    assert await _total(hass, "household_expensive", data_start) == pytest.approx(
        EXPENSIVE_HOURS * grid
    )
    assert await _total(hass, "device_sensor_washer_cheap", data_start) == (
        pytest.approx(CHEAP_HOURS * 0.2 * (1 - SOLAR_SHARE))
    )
    assert await _total(hass, "household_cheap_cost", data_start) == pytest.approx(
        CHEAP_HOURS * grid * 0.20
    )
    # Against the normal price: cheap hours save, expensive ones cost more.
    assert await _total(hass, "grid_cheap_saving", data_start) == pytest.approx(
        CHEAP_HOURS * 1.0 * (0.40 - 0.20) + EXPENSIVE_HOURS * 1.0 * (0.40 - 0.50)
    )
    # Every hour with a price counts, the first one without readings too.
    assert await _total(hass, "grid_hours", data_start) == HOURS
    assert await _total(hass, "grid_cheap_hours", data_start) == CHEAP_HOURS
    assert await _total(hass, "grid_expensive_hours", data_start) == EXPENSIVE_HOURS


@pytest.mark.usefixtures("energy")
async def test_flat_tariff_has_no_levels(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """A single price is the normal price: nothing is cheap or expensive."""
    await setup_entry(hass, make_entry())
    assert await _total(hass, "household_cheap", data_start) is None
    assert await _total(hass, "household_expensive", data_start) is None
    assert await _total(hass, "grid_cheap_saving", data_start) is None
    assert await _total(hass, "grid_cheap_hours", data_start) is None
    assert await _total(hass, "grid_hours", data_start) == HOURS


@pytest.mark.usefixtures("energy")
async def test_prices_paid(hass: HomeAssistant, data_start: datetime) -> None:
    """Grid power counts at what it cost, what did not come from it at the mean."""
    mean = 0.30
    grid = {
        **PREFS["energy_sources"][0],
        "stat_cost": "sensor.grid_cost",
        "entity_energy_price": "sensor.price",
        "number_energy_price": None,
    }
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [grid, *PREFS["energy_sources"][1:]]}
    )
    import_hourly_mean(
        hass, "sensor.price", data_start, [mean] * HOURS, low=0.20, high=0.40
    )
    # The load follows the cheap minutes; the last hour's costs have a gap.
    import_hourly(
        hass,
        "sensor.grid_cost",
        data_start,
        [0.0] + [0.25] * (COUNTED - 1) + [0.05],
        unit="EUR",
    )
    await async_wait_recording_done(hass)
    await setup_entry(hass, make_entry(("pv", PV_DATA), ("wallbox", WALLBOX_DATA)))

    paid = (COUNTED - 1) * 0.25 + mean
    assert await _total(hass, "grid_import_cost", data_start) == pytest.approx(paid)
    assert await _total(hass, "grid_feed_in", data_start) == pytest.approx(
        COUNTED * 0.5 * FEED_IN_PRICE
    )
    assert await _total(hass, "grid_cost", data_start) == pytest.approx(
        paid - COUNTED * 0.5 * FEED_IN_PRICE
    )
    assert await _total(hass, "pv_saving", data_start) == pytest.approx(
        COUNTED * (1.5 * mean + 0.5 * FEED_IN_PRICE)
    )
    assert await _total(hass, "wallbox_saving", data_start) == pytest.approx(
        COUNTED * 1.0 / 20 * 7 * 1.80 - paid
    )
    saving = await _total(hass, "wallbox_saving", data_start)
    by_solar = await _total(hass, "wallbox_solar_saving", data_start)
    alternative = await _total(hass, "wallbox_alternative_cost", data_start)
    cost = await _total(hass, "device_sensor_wallbox_cost", data_start)
    assert saving is not None
    assert by_solar is not None
    assert alternative is not None
    assert cost is not None
    assert saving + by_solar == pytest.approx(alternative - cost)


@pytest.mark.usefixtures("energy")
async def test_each_heat_meter_has_comparison_costs(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """A device with its own heat meter knows what the old heating would cost."""
    for statistic_id, per_hour in {"sensor.heat_a": 2.0, "sensor.heat_b": 1.0}.items():
        import_hourly(hass, statistic_id, data_start, [0.0] + [per_hour] * (HOURS - 1))
    await async_wait_recording_done(hass)
    data = {
        **HEAT_PUMP_DATA,
        "meters": ["sensor.heat_pump", "sensor.washer"],
        "heat_meters": ["sensor.heat_a", "sensor.heat_b"],
    }
    await setup_entry(hass, make_entry(("heat_pump", data)))
    for device, heat in {"heat_pump": 2.0, "washer": 1.0}.items():
        key = f"heat_pump_device_sensor_{device}_alternative_cost"
        assert await _total(hass, key, data_start) == pytest.approx(
            COUNTED * heat / 0.92 * HEAT_PUMP_DATA["current"]["price"]
        )
        # What the alternative cost less what the device cost is its saving,
        # with the part by solar power.
        area = f"heat_pump_device_sensor_{device}"
        saving = await _total(hass, f"{area}_saving", data_start)
        by_solar = await _total(hass, f"{area}_solar_saving", data_start)
        alternative = await _total(hass, f"{area}_alternative_cost", data_start)
        cost = await _total(hass, f"device_sensor_{device}_cost", data_start)
        assert saving is not None
        assert by_solar is not None
        assert alternative is not None
        assert cost is not None
        assert saving + by_solar == pytest.approx(alternative - cost)


@pytest.mark.usefixtures("energy")
async def test_swapping_heat_meters_recomputes_and_removing_clears_orphans(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Swapping paired heat meters recomputes, and removing them clears old stats."""
    # Arrange: two paired electricity and heat meters with different heat outputs.
    for statistic_id, per_hour in {"sensor.heat_a": 2.0, "sensor.heat_b": 1.0}.items():
        import_hourly(hass, statistic_id, data_start, [0.0] + [per_hour] * (HOURS - 1))
    await async_wait_recording_done(hass)
    data = {
        **HEAT_PUMP_DATA,
        "meters": ["sensor.heat_pump", "sensor.washer"],
        "heat_meters": ["sensor.heat_a", "sensor.heat_b"],
    }
    entry = make_entry(("heat_pump", data))
    await setup_entry(hass, entry)
    subentry = next(iter(entry.subentries.values()))
    price = HEAT_PUMP_DATA["current"]["price"]
    assert await _total(
        hass, "heat_pump_device_sensor_heat_pump_alternative_cost", data_start
    ) == pytest.approx(COUNTED * 2.0 / 0.92 * price)

    # Act 1: swap the heat meters so heat_pump pairs with heat_b (1.0 kWh/h).
    hass.config_entries.async_update_subentry(
        entry,
        subentry,
        data={**subentry.data, "heat_meters": ["sensor.heat_b", "sensor.heat_a"]},
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)

    # Assert 1: fingerprint changed and comparison costs reflect the new pairing.
    assert await _total(
        hass, "heat_pump_device_sensor_heat_pump_alternative_cost", data_start
    ) == pytest.approx(COUNTED * 1.0 / 0.92 * price)
    assert await _total(
        hass, "heat_pump_device_sensor_washer_alternative_cost", data_start
    ) == pytest.approx(COUNTED * 2.0 / 0.92 * price)

    # Act 2: drop down to a single meter without heat meters.
    hass.config_entries.async_update_subentry(
        entry,
        subentry,
        data={**subentry.data, "meters": ["sensor.heat_pump"], "heat_meters": []},
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)

    # Assert 2: orphaned per-device heat pump statistics were cleared.
    for device in ("heat_pump", "washer"):
        for suffix in ("saving", "alternative_cost", "solar_saving"):
            assert (
                await _total(
                    hass, f"heat_pump_device_sensor_{device}_{suffix}", data_start
                )
                is None
            )


@pytest.mark.usefixtures("energy")
async def test_meter_running_back_is_no_energy(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """A reset meter neither gives money back nor lowers the consumption."""
    increments = [0.0] + [1.0] * (HOURS - 1)
    increments[10] = -700.0
    import_hourly(hass, "sensor.grid_import", data_start, increments)
    await async_wait_recording_done(hass)
    await setup_entry(hass, make_entry())
    assert await _total(hass, "grid_cost", data_start) == pytest.approx(
        (COUNTED - 1) * GRID_PRICE - COUNTED * 0.5 * FEED_IN_PRICE
    )
    assert await _total(hass, "household_energy", data_start) == pytest.approx(
        (COUNTED - 1) * CONSUMPTION + 1.5
    )


@pytest.mark.usefixtures("energy")
async def test_standing_charge(hass: HomeAssistant, data_start: datetime) -> None:
    """The standing charge is billed by the day."""
    await setup_entry(hass, make_entry(options={"standing_charge": 30}))
    state = HouseholdState()
    state.standing_charge.set(30, 0)
    # It counts from the first hour with data, even one without consumption.
    charge = sum(
        _standing_charge(state, (data_start + timedelta(hours=index)).timestamp())
        for index in range(HOURS)
    )
    assert charge == pytest.approx(30 * 12 / 365 / 24 * HOURS, rel=0.05)
    assert await _total(hass, "grid_standing_charge", data_start) == pytest.approx(
        charge
    )
    assert await _total(hass, "grid_cost", data_start) == pytest.approx(
        COUNTED * (1.0 * GRID_PRICE - 0.5 * FEED_IN_PRICE) + charge
    )
    # Consumers' costs leave the standing charge out.
    assert await _total(hass, "household_cost", data_start) == pytest.approx(
        COUNTED * CONSUMPTION * KWH_PRICE
    )


@pytest.mark.usefixtures("energy")
async def test_energy_dashboard_fixed_costs(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Electricity fixed costs from the energy dashboard are summed and spread by day."""
    # Arrange: multiple electricity fixed costs (fixed day/year, entity month,
    # entity with wrong unit, entity unavailable) plus a gas fixed cost to ignore.
    hass.states.async_set(
        "sensor.standing_fee", "15.0", {"unit_of_measurement": "EUR/month"}
    )
    hass.states.async_set(
        "sensor.wrong_unit_fee", "99.0", {"unit_of_measurement": "EUR/day"}
    )
    hass.states.async_set(
        "sensor.broken_fee", "unknown", {"unit_of_measurement": "EUR/month"}
    )
    import_hourly_mean(
        hass,
        "sensor.standing_fee",
        data_start,
        [12.0] * (HOURS // 2) + [18.0] * (HOURS - HOURS // 2),
        unit="EUR/month",
    )
    await async_wait_recording_done(hass)
    hass.states.async_set(
        "input_number.meter_fee", "20.0", {"unit_of_measurement": "EUR"}
    )
    await set_energy_prefs(
        hass,
        {
            **PREFS,
            "fixed_costs": [
                {
                    "id": "daily_fee",
                    "resource": "electricity",
                    "name": "Daily fee",
                    "number_amount": 0.50,
                    "entity_amount": None,
                    "period": "day",
                },
                {
                    "id": "monthly_entity",
                    "resource": "electricity",
                    "name": "Monthly fee",
                    "number_amount": None,
                    "entity_amount": "sensor.standing_fee",
                    "period": "month",
                },
                {
                    "id": "yearly_helper",
                    "resource": "electricity",
                    "name": "Meter fee",
                    "number_amount": None,
                    "entity_amount": "input_number.meter_fee",
                    "period": "year",
                },
                {
                    "id": "wrong_unit",
                    "resource": "electricity",
                    "name": "Wrong unit",
                    "number_amount": None,
                    "entity_amount": "sensor.wrong_unit_fee",
                    "period": "month",
                },
                {
                    "id": "unavailable_fee",
                    "resource": "electricity",
                    "name": "Broken",
                    "number_amount": None,
                    "entity_amount": "sensor.broken_fee",
                    "period": "month",
                },
                {
                    "id": "missing_fee",
                    "resource": "electricity",
                    "name": "Missing",
                    "number_amount": None,
                    "entity_amount": "sensor.does_not_exist",
                    "period": "month",
                },
                {
                    "id": "gas_fee",
                    "resource": "gas",
                    "name": "Gas fee",
                    "number_amount": 50.0,
                    "entity_amount": None,
                    "period": "month",
                },
            ],
        },
    )

    # Act: setup with no standing_charge option; HA fixed costs apply from the start.
    entry = make_entry()
    await setup_entry(hass, entry)

    # Assert: daily, historical entity monthly, and fallback yearly helper sum cleanly.
    tz = data_start.tzinfo
    assert tz is not None
    expected = 0.0
    for index in range(HOURS):
        hour = (data_start + timedelta(hours=index)).timestamp()
        monthly = 12.0 if index < HOURS // 2 else 18.0
        expected += (
            standing_charge_share(0.50, hour, tz, period="day")
            + standing_charge_share(monthly, hour, tz, period="month")
            + standing_charge_share(20.0, hour, tz, period="year")
        )
    assert entry.runtime_data.household_state.standing_charge.points == [
        (0.0, STANDING_CHARGE_ENERGY)
    ]
    assert await _total(hass, "grid_standing_charge", data_start) == pytest.approx(
        expected
    )


@pytest.mark.usefixtures("energy")
async def test_fixed_costs_transition_is_seamless(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Switching to and from energy dashboard fixed costs preserves history without double counting."""
    # Arrange: existing household using Electricity Lens's standing charge option.
    entry = make_entry(options={"standing_charge": 30})
    await setup_entry(hass, entry)
    coordinator = entry.runtime_data
    before_total = await _total(hass, "grid_standing_charge", data_start)
    assert coordinator.household_state.standing_charge.points == [(0.0, 30.0)]

    # Act: user adds static electricity fixed costs in Home Assistant's energy dashboard.
    await set_energy_prefs(
        hass,
        {
            **PREFS,
            "fixed_costs": [
                {
                    "id": "base_fee",
                    "resource": "electricity",
                    "name": "Base fee",
                    "number_amount": 1.0,
                    "entity_amount": None,
                    "period": "day",
                },
                {
                    "id": "monthly_fee",
                    "resource": "electricity",
                    "name": "Monthly fee",
                    "number_amount": 12.0,
                    "entity_amount": None,
                    "period": "month",
                },
                {
                    "id": "yearly_fee",
                    "resource": "electricity",
                    "name": "Yearly fee",
                    "number_amount": 24.0,
                    "entity_amount": None,
                    "period": "year",
                },
            ],
        },
    )

    # Assert: past stays untouched, timeline stores the static HA fixed costs'
    # monthly equivalent from next_full_hour so even a recompute preserves them.
    points = coordinator.household_state.standing_charge.points
    assert len(points) == 2
    assert points[0] == (0.0, 30.0)
    assert points[1][1] == pytest.approx(365 / 12 + 12.0 + 24.0 / 12)
    assert await _total(hass, "grid_standing_charge", data_start) == pytest.approx(
        before_total
    )

    # Act: adding an entity-based fixed cost switches the timeline to "energy".
    hass.states.async_set(
        "sensor.extra_fee", "10.0", {"unit_of_measurement": "EUR/month"}
    )
    await set_energy_prefs(
        hass,
        {
            **PREFS,
            "fixed_costs": [
                {
                    "id": "entity_fee",
                    "resource": "electricity",
                    "name": "Entity fee",
                    "number_amount": None,
                    "entity_amount": "sensor.extra_fee",
                    "period": "month",
                }
            ],
        },
    )
    await coordinator.async_refresh()
    assert coordinator.household_state.standing_charge.points[-1][1] == (
        STANDING_CHARGE_ENERGY
    )

    # Act: user removes the HA fixed cost again; falls back to the stored option.
    await set_energy_prefs(hass, {**PREFS, "fixed_costs": []})
    await coordinator.async_refresh()

    # Assert: timeline records the fallback back to 30.0 without double counting.
    assert coordinator.household_state.standing_charge.points[-1][1] == 30.0


@pytest.mark.usefixtures("energy")
async def test_own_tariff_prices_the_device(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """A category's own tariff prices its devices' grid power."""
    values = {**WALLBOX_DATA["current"], "tariff": 0.20}
    entry = make_entry(
        ("wallbox", {**WALLBOX_DATA, "before": values, "current": values})
    )
    await setup_entry(hass, entry)
    wallbox = 1.0 * ((1 - SOLAR_SHARE) * 0.20 + SOLAR_SHARE * FEED_IN_PRICE)
    assert await _total(hass, "device_sensor_wallbox_cost", data_start) == (
        pytest.approx(COUNTED * wallbox)
    )
    assert await _total(hass, "household_cost", data_start) == pytest.approx(
        COUNTED * ((CONSUMPTION - 1.0) * KWH_PRICE + wallbox)
    )


@pytest.mark.usefixtures("energy")
async def test_new_hours_continue(hass: HomeAssistant, data_start: datetime) -> None:
    """Each update adds the hours it computed."""
    entry = make_entry()
    await setup_entry(hass, entry)
    more = data_start + timedelta(hours=HOURS)
    for statistic_id, per_hour in {
        "sensor.grid_import": 1.0,
        "sensor.grid_export": 0.5,
        "sensor.solar": 2.0,
    }.items():
        import_hourly(
            hass, statistic_id, more, [0.0, per_hour], start_sum=HOURS * per_hour
        )
    await async_wait_recording_done(hass)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)
    assert await _total(hass, "household_energy", data_start) == pytest.approx(
        (COUNTED + 2) * CONSUMPTION
    )


@pytest.mark.usefixtures("energy")
async def test_removed_device_loses_its_statistics(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """A device removed from the energy dashboard loses its statistics."""
    entry = make_entry()
    await setup_entry(hass, entry)
    assert await _total(hass, "device_sensor_washer_cost", data_start)

    await set_energy_prefs(
        hass, {**PREFS, "device_consumption": PREFS["device_consumption"][:2]}
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)
    assert await _total(hass, "device_sensor_washer_cost", data_start) is None
    assert await _total(hass, "other_energy", data_start) == pytest.approx(
        COUNTED * (OTHER + DEVICES["washer"])
    )

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)
    assert await _total(hass, "household_energy", data_start) is None


@pytest.mark.usefixtures("energy")
async def test_energy_dashboard_change_computes_the_categories_again(
    hass: HomeAssistant,
) -> None:
    """The categories build on the household, so they are computed again with it."""
    # Arrange: savings that only computing them again corrects.
    entry = make_entry(("pv", PV_DATA), ("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    coordinator = entry.runtime_data
    expected = {key: state.saving for key, state in coordinator.states.items()}
    for state in coordinator.states.values():
        state.saving += 100

    # Act: the energy dashboard loses a device.
    await set_energy_prefs(
        hass, {**PREFS, "device_consumption": PREFS["device_consumption"][:2]}
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)

    # Assert
    for key, state in coordinator.states.items():
        assert state.saving == pytest.approx(expected[key])


@pytest.mark.usefixtures("energy")
async def test_recompute_computes_everything(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Recomputing the household also computes the categories again."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    coordinator = entry.runtime_data
    fingerprint = coordinator.household_state.fingerprint
    category_fingerprint = next(iter(coordinator.states.values())).fingerprint

    hass.config_entries.async_update_entry(entry, options={"recompute": 12345.0})
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)
    coordinator = entry.runtime_data
    assert coordinator.household_state.fingerprint != fingerprint
    assert next(iter(coordinator.states.values())).fingerprint != category_fingerprint
    assert await _total(hass, "household_energy", data_start) == pytest.approx(
        COUNTED * CONSUMPTION
    )


@pytest.mark.usefixtures("energy")
async def test_battery_charged_from_the_grid_gives_grid_power(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Grid power a battery stored is grid power, at its price, when it is used."""
    # Arrange: a battery measured per direction charges 1 kWh from the grid in
    # odd hours and gives 0.9 kWh to the house in even hours.
    battery = {
        "type": "battery",
        "stat_energy_from_grid": "sensor.grid_to_battery",
        "stat_energy_to_home": "sensor.battery_to_home",
    }
    BATTERY_SOURCE_SCHEMA(to_v2_source(battery) if USES_V2_ENERGY_STORAGE else battery)
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [*PREFS["energy_sources"], battery]}
    )
    odd = [0.0] + [float(index % 2) for index in range(1, HOURS)]
    even = [0.0] + [float(index % 2 == 0) for index in range(1, HOURS)]
    import_hourly(hass, "sensor.grid_to_battery", data_start, odd)
    import_hourly(hass, "sensor.battery_to_home", data_start, [0.9 * x for x in even])
    import_hourly(
        hass, "sensor.grid_import", data_start, [0.0] + [1.0 + x for x in odd[1:]]
    )
    await async_wait_recording_done(hass)

    # Act
    await setup_entry(hass, make_entry())

    # Assert: the solar power used is the same as without the battery.
    assert await _total(hass, "household_solar", data_start) == pytest.approx(
        COUNTED * 1.5
    )
    discharges = sum(even)
    assert await _total(hass, "household_energy", data_start) == pytest.approx(
        COUNTED * CONSUMPTION + discharges * 0.9
    )
    assert await _total(hass, "household_cost", data_start) == pytest.approx(
        COUNTED * (GRID_PRICE + 1.5 * FEED_IN_PRICE) + discharges * GRID_PRICE
    )


@pytest.mark.usefixtures("energy")
async def test_self_consumption_bonus(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """The bonus lowers what solar power costs and adds to the solar saving."""
    bonus = 0.05
    await setup_entry(
        hass, make_entry(("pv", {**PV_DATA, "self_consumption_bonus": bonus}))
    )

    # Solar power used on site gives up the feed-in compensation less the bonus.
    solar = COUNTED * CONSUMPTION * SOLAR_SHARE
    assert await _total(hass, "household_solar_cost", data_start) == pytest.approx(
        solar * (FEED_IN_PRICE - bonus)
    )
    # The bonus pays for production minus feed-in, 1.5 kWh an hour.
    earned = COUNTED * 1.5 * bonus
    assert await _total(hass, "pv_bonus_saving", data_start) == pytest.approx(earned)
    assert await _total(hass, "pv_saving", data_start) == pytest.approx(
        COUNTED * PV_PER_HOUR + earned
    )
    state = hass.states.get("sensor.solar_saving")
    assert state is not None
    assert state.attributes["bonus"] == {
        "saving": pytest.approx(earned),
        "per_year": None,
    }


@pytest.mark.usefixtures("energy")
async def test_self_consumption_bonus_ends(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """After its last day the bonus earns nothing."""
    data = {**PV_DATA, "self_consumption_bonus": 0.05}
    await setup_entry(
        hass, make_entry(("pv", {**data, "self_consumption_bonus_until": "2020-12-31"}))
    )
    assert await _total(hass, "pv_bonus_saving", data_start) is None
    assert await _total(hass, "pv_saving", data_start) == pytest.approx(
        COUNTED * PV_PER_HOUR
    )


@pytest.mark.usefixtures("energy")
async def test_price_entity_in_eur_per_mwh(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """A grid price sensor in EUR/MWh is normalized to EUR/kWh for costs and ranges."""
    # Arrange: 300 EUR/MWh (= 0.30 EUR/kWh), range 200..400 EUR/MWh, paid 0.25 EUR/kWh.
    grid = {
        **PREFS["energy_sources"][0],
        "stat_cost": "sensor.grid_cost",
        "entity_energy_price": "sensor.price_mwh",
        "number_energy_price": None,
    }
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [grid, *PREFS["energy_sources"][1:]]}
    )
    import_hourly_mean(
        hass,
        "sensor.price_mwh",
        data_start,
        [300.0] * HOURS,
        low=200.0,
        high=400.0,
        unit="EUR/MWh",
    )
    import_hourly(
        hass, "sensor.grid_cost", data_start, [0.0] + [0.25] * COUNTED, unit="EUR"
    )
    await async_wait_recording_done(hass)

    # Act
    await setup_entry(hass, make_entry(("pv", PV_DATA)))

    # Assert: paid price fits normalized range (0.20..0.40) and never multiplies by 1000.
    assert await _total(hass, "grid_import_cost", data_start) == pytest.approx(
        COUNTED * 0.25
    )
    assert await _total(hass, "pv_saving", data_start) == pytest.approx(
        COUNTED * (1.5 * 0.30 + 0.5 * FEED_IN_PRICE)
    )


@pytest.mark.usefixtures("energy")
async def test_export_price_persists_across_incremental_updates(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Incremental updates without export keep the last export price and match recompute."""
    # Arrange: feed-in compensation comes from stat_compensation (no fixed export_price).
    grid = {
        **PREFS["energy_sources"][0],
        "stat_compensation": "sensor.grid_comp",
        "number_energy_price_export": None,
    }
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [grid, *PREFS["energy_sources"][1:]]}
    )
    import_hourly(
        hass,
        "sensor.grid_comp",
        data_start,
        [0.0] + [0.5 * FEED_IN_PRICE] * COUNTED,
        unit="EUR",
    )
    await async_wait_recording_done(hass)
    entry = make_entry(("pv", PV_DATA))
    await setup_entry(hass, entry)

    # Act 1: append an hour with solar self-consumption and zero export, then update live.
    more = data_start + timedelta(hours=HOURS)
    import_hourly(hass, "sensor.grid_import", more, [1.0], start_sum=COUNTED * 1.0)
    import_hourly(hass, "sensor.grid_export", more, [0.0], start_sum=COUNTED * 0.5)
    import_hourly(hass, "sensor.solar", more, [2.0], start_sum=COUNTED * 2.0)
    import_hourly(
        hass,
        "sensor.grid_comp",
        more,
        [0.0],
        unit="EUR",
        start_sum=COUNTED * 0.5 * FEED_IN_PRICE,
    )
    await async_wait_recording_done(hass)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)
    live_solar_cost = await _total(hass, "household_solar_cost", data_start)

    # Act 2: run a full recompute over the same history.
    hass.config_entries.async_update_entry(entry, options={"recompute": 1.0})
    await hass.async_block_till_done(wait_background_tasks=True)
    await async_wait_recording_done(hass)
    recomputed_solar_cost = await _total(hass, "household_solar_cost", data_start)

    # Assert: live update valued the 2 kWh self-consumed solar at FEED_IN_PRICE and matches.
    expected = (COUNTED * 1.5 + 2.0) * FEED_IN_PRICE
    assert live_solar_cost == pytest.approx(expected)
    assert recomputed_solar_cost == pytest.approx(expected)


@pytest.mark.usefixtures("energy")
async def test_car_solar_saving_at_zero_saving(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Break-even charging hours still record the car's saving by solar power."""
    # Arrange: fuel cost per kWh equals GRID_PRICE (7/20 * fuel_price == 0.30).
    break_even_fuel = GRID_PRICE * 20 / 7
    values = {**WALLBOX_DATA["current"], "price": break_even_fuel}
    entry = make_entry(
        ("wallbox", {**WALLBOX_DATA, "before": values, "current": values})
    )

    # Act
    await setup_entry(hass, entry)

    # Assert: saving is 0, but solar power saved (GRID_PRICE - FEED_IN_PRICE) per solar kWh.
    expected_solar_saving = COUNTED * 1.0 * SOLAR_SHARE * (GRID_PRICE - FEED_IN_PRICE)
    assert await _total(hass, "wallbox_saving", data_start) is None
    assert await _total(hass, "wallbox_solar_saving", data_start) == pytest.approx(
        expected_solar_saving
    )
    alternative = await _total(hass, "wallbox_alternative_cost", data_start)
    cost = await _total(hass, "device_sensor_wallbox_cost", data_start)
    assert alternative is not None
    assert cost is not None
    assert expected_solar_saving == pytest.approx(alternative - cost)
