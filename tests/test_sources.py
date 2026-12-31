"""Tests for reading the energy dashboard and the recorder."""

from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components.energy.data import BATTERY_SOURCE_SCHEMA
from homeassistant.core import HomeAssistant
from homeassistant.loader import IntegrationNotFound
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.electricity_lens.sources import (
    Battery,
    EnergyInterfaceError,
    EnergySetup,
    FixedCost,
    GridSource,
    _hourly_steps,
    async_best_day,
    async_change,
    async_end_of_data,
    async_first_hour,
    async_get_energy_setup,
    async_hourly_changes,
    async_hourly_ranges,
    async_hourly_values,
    async_listen_energy_updates,
    async_solar_forecast,
    cost_stat,
    parse_preferences,
    price_per_kwh_factor,
)

from .conftest import (
    PREFS,
    USES_V2_ENERGY_STORAGE,
    import_hourly,
    import_hourly_mean,
    to_v2_source,
)


def test_parse_unified_grid() -> None:
    """The current grid format gives import, export, and prices."""
    setup = parse_preferences(PREFS)
    grid = setup.grid()
    assert grid is not None
    assert grid.import_stat == "sensor.grid_import"
    assert grid.export_stat == "sensor.grid_export"
    assert grid.price == 0.30
    assert grid.export_price == 0.08
    assert setup.solar == ("sensor.solar",)
    assert setup.device("sensor.wallbox") is not None
    assert setup.device("sensor.unknown") is None
    assert setup.is_usable

    # Shared solar forecast config entries are deduplicated across arrays.
    shared_forecast = parse_preferences(
        {
            "energy_sources": [
                {
                    "type": "solar",
                    "stat_energy_from": "sensor.solar_east",
                    "config_entry_solar_forecast": ["fc_shared", "fc_east"],
                },
                {
                    "type": "solar",
                    "stat_energy_from": "sensor.solar_west",
                    "config_entry_solar_forecast": ["fc_shared", "fc_west"],
                },
            ],
            "device_consumption": [],
        }
    )
    assert shared_forecast.forecasts == ("fc_shared", "fc_east", "fc_west")


def test_parse_legacy_grid_and_battery() -> None:
    """The grid format before 2025.12 and batteries are understood."""
    setup = parse_preferences(
        {
            "energy_sources": [
                {
                    "type": "grid",
                    "flow_from": [
                        {
                            "stat_energy_from": "sensor.import",
                            "stat_cost": "sensor.import_cost",
                            "entity_energy_price": None,
                            "number_energy_price": None,
                        }
                    ],
                    "flow_to": [
                        {
                            "stat_energy_to": "sensor.export",
                            "stat_compensation": None,
                            "entity_energy_price": "sensor.feed_in",
                            "number_energy_price": None,
                        }
                    ],
                    "cost_adjustment_day": 0,
                },
                {
                    "type": "battery",
                    "stat_energy_from": "sensor.discharge",
                    "stat_energy_to": "sensor.charge",
                },
                {"type": "gas", "stat_energy_from": "sensor.gas"},
            ],
            "device_consumption": [
                {"stat_consumption": "sensor.heating", "included_in_stat": "sensor.hp"}
            ],
        }
    )
    assert setup.grids[0].import_stat == "sensor.import"
    assert setup.grids[0].cost_stat == "sensor.import_cost"
    assert setup.grids[1].export_stat == "sensor.export"
    assert setup.grids[1].export_price_entity == "sensor.feed_in"
    assert setup.batteries[0].charge_stat == "sensor.charge"
    assert setup.devices[0].included_in == "sensor.hp"


def test_parse_battery_per_direction() -> None:
    """Since 2026.12 a battery can be measured per direction."""
    battery = {
        "type": "battery",
        "stat_energy_from_grid": "sensor.grid_to_battery",
        "stat_energy_from_solar": "sensor.solar_to_battery",
        "stat_energy_to_home": "sensor.battery_to_home",
        "power_config": {"stat_rate_to_home": "sensor.home_power"},
        "stat_rate": "sensor.energy_battery_net_power",
    }
    # The energy dashboard itself accepts it.
    BATTERY_SOURCE_SCHEMA(to_v2_source(battery) if USES_V2_ENERGY_STORAGE else battery)
    setup = parse_preferences(
        {**PREFS, "energy_sources": [*PREFS["energy_sources"], battery]}
    )
    assert setup.batteries == (
        Battery(
            from_grid="sensor.grid_to_battery",
            from_solar="sensor.solar_to_battery",
            to_home="sensor.battery_to_home",
        ),
    )
    assert setup.batteries[0].stats == (
        "sensor.grid_to_battery",
        "sensor.solar_to_battery",
        "sensor.battery_to_home",
    )
    assert setup.battery_power == ("sensor.energy_battery_net_power",)


def test_parse_battery_without_meters() -> None:
    """A battery without any meter is a format this integration does not know."""
    with pytest.raises(EnergyInterfaceError):
        parse_preferences(
            {**PREFS, "energy_sources": [{"type": "battery", "stat_soc": "sensor.soc"}]}
        )


def test_parse_power_sensors() -> None:
    """The power sensors of sources and devices are read as Home Assistant keeps them."""
    # Arrange: the current grid format, a battery, and a device with power sensors.
    grid, solar = PREFS["energy_sources"]
    prefs = {
        **PREFS,
        "energy_sources": [
            {**grid, "stat_rate": "sensor.grid_power"},
            {**solar, "stat_rate": "sensor.solar_power"},
            {
                "type": "battery",
                "stat_energy_from": "sensor.discharge",
                "stat_energy_to": "sensor.charge",
                "stat_rate": "sensor.battery_power",
            },
        ],
        "device_consumption": [
            {"stat_consumption": "sensor.heat_pump", "stat_rate": "sensor.hp_power"},
            {"stat_consumption": "sensor.washer"},
        ],
    }

    # Act
    setup = parse_preferences(prefs)

    # Assert
    assert setup.grid_power == ("sensor.grid_power",)
    assert setup.solar_power == ("sensor.solar_power",)
    assert setup.battery_power == ("sensor.battery_power",)
    assert [device.power for device in setup.devices] == ["sensor.hp_power", None]


def test_parse_legacy_grid_power() -> None:
    """Before 2025.12 the grid's power sensors were a list of their own."""
    setup = parse_preferences(
        {
            "energy_sources": [
                {
                    "type": "grid",
                    "flow_from": [],
                    "flow_to": [],
                    "power": [{"stat_rate": "sensor.grid_power"}, {}],
                    "cost_adjustment_day": 0,
                }
            ],
            "device_consumption": [],
        }
    )
    assert setup.grid_power == ("sensor.grid_power",)


def test_parse_storage_v2() -> None:
    """Since Home Assistant 2027.1 preferences use resource-tagged sources and devices."""
    # Arrange: storage v2.1 preferences with electricity and non-electricity resources.
    prefs = {
        "sources": [
            {
                "resource": "electricity",
                "type": "meter",
                "stat_energy_from": "sensor.grid_import",
                "stat_energy_to": "sensor.grid_export",
                "stat_cost": None,
                "stat_compensation": None,
                "entity_energy_price": None,
                "number_energy_price": 0.30,
                "entity_energy_price_export": None,
                "number_energy_price_export": 0.08,
                "stat_rate": "sensor.grid_power",
                "name": "Main grid",
            },
            {
                "resource": "electricity",
                "type": "production",
                "stat_energy_from": "sensor.solar",
                "stat_rate": "sensor.solar_power",
                "config_entry_solar_forecast": ["fc_roof"],
            },
            {
                "resource": "electricity",
                "type": "storage",
                "stat_energy_from": "sensor.battery_out",
                "stat_energy_to": "sensor.battery_in",
                "stat_rate": "sensor.battery_power",
            },
            {
                "resource": "electricity",
                "type": "home",
                "stat_energy_to": "sensor.home_total",
                "stat_rate": "sensor.home_power",
            },
            {
                "resource": "gas",
                "type": "meter",
                "stat_energy_from": "sensor.gas",
                "stat_rate": "sensor.gas_flow",
            },
            {
                "resource": "heat",
                "type": "meter",
                "stat_energy_from": "sensor.district_heat",
                "stat_rate": "sensor.heat_power",
            },
        ],
        "devices": [
            {
                "resource": "electricity",
                "stat_consumption": "sensor.heat_pump",
                "name": "Heat pump",
                "stat_rate": "sensor.hp_power",
            },
            {
                "resource": "electricity",
                "stat_consumption": "sensor.hp_compressor",
                "included_in_stat": "sensor.heat_pump",
            },
            {"resource": "gas", "stat_consumption": "sensor.gas_boiler"},
            {"resource": "heat", "stat_consumption": "sensor.radiators"},
            {"resource": "water", "stat_consumption": "sensor.garden_tap"},
        ],
        "fixed_costs": [
            {
                "id": "base_fee",
                "resource": "electricity",
                "name": "Standing charge",
                "number_amount": 0.5,
                "entity_amount": None,
                "period": "day",
            },
            {
                "id": "meter_fee",
                "resource": "electricity",
                "name": "Meter fee",
                "number_amount": None,
                "entity_amount": "sensor.meter_fee",
                "period": "year",
            },
            {
                "id": "gas_fee",
                "resource": "gas",
                "name": "Gas standing charge",
                "number_amount": 12.0,
                "entity_amount": None,
                "period": "month",
            },
        ],
    }

    # Act
    setup = parse_preferences(prefs)

    # Assert: only electricity sources, devices, and fixed costs are included.
    grid = setup.grid()
    assert grid is not None
    assert grid.import_stat == "sensor.grid_import"
    assert grid.export_stat == "sensor.grid_export"
    assert grid.price == 0.30
    assert grid.export_price == 0.08
    assert grid.name == "Main grid"
    assert setup.solar == ("sensor.solar",)
    assert setup.forecasts == ("fc_roof",)
    assert setup.batteries == (
        Battery(discharge_stat="sensor.battery_out", charge_stat="sensor.battery_in"),
    )
    assert setup.grid_power == ("sensor.grid_power",)
    assert setup.solar_power == ("sensor.solar_power",)
    assert setup.battery_power == ("sensor.battery_power",)
    assert [device.stat for device in setup.devices] == [
        "sensor.heat_pump",
        "sensor.hp_compressor",
    ]
    assert setup.devices[0].power == "sensor.hp_power"
    assert setup.devices[1].included_in == "sensor.heat_pump"
    assert setup.fixed_costs == (
        FixedCost(period="day", amount=0.5),
        FixedCost(period="year", entity="sensor.meter_fee"),
    )


def test_parse_legacy_fixed_costs() -> None:
    """Pre-v2 fixed costs tagged by type are mapped to electricity only."""
    setup = parse_preferences(
        {
            "energy_sources": [],
            "device_consumption": [],
            "fixed_costs": [
                {
                    "id": "grid_fee",
                    "type": "grid",
                    "name": "Standing charge",
                    "number_amount": 15.0,
                    "entity_amount": None,
                    "period": "month",
                },
                {
                    "id": "water_fee",
                    "type": "water",
                    "name": "Water fee",
                    "number_amount": 8.0,
                    "entity_amount": None,
                    "period": "month",
                },
            ],
        }
    )
    assert setup.fixed_costs == (FixedCost(period="month", amount=15.0),)


def test_parse_errors() -> None:
    """An unexpected format raises instead of guessing."""
    assert parse_preferences(None) == EnergySetup()
    with pytest.raises(EnergyInterfaceError):
        parse_preferences({"energy_sources": [{"type": "solar"}]})
    with pytest.raises(EnergyInterfaceError):
        parse_preferences({"sources": []})
    with pytest.raises(EnergyInterfaceError):
        parse_preferences({"sources": [{"type": "meter"}], "devices": []})
    with pytest.raises(EnergyInterfaceError):
        parse_preferences(
            {"sources": [], "devices": [{"stat_consumption": "sensor.hp"}]}
        )
    with pytest.raises(EnergyInterfaceError):
        parse_preferences(
            {
                "sources": [],
                "devices": [],
                "fixed_costs": [
                    {
                        "id": "bad",
                        "resource": "electricity",
                        "name": "Bad period",
                        "number_amount": 5.0,
                        "entity_amount": None,
                        "period": "week",
                    }
                ],
            }
        )


def test_grid_selection() -> None:
    """The chosen grid is used, or the first one with a price."""
    unpriced = GridSource("sensor.a", None, None, None, None, None, None, None)
    priced = GridSource("sensor.b", None, None, None, None, 0.3, None, None)
    setup = EnergySetup(grids=(unpriced, priced))
    assert setup.grid() is priced
    assert setup.grid("sensor.b") is priced
    assert setup.grid("sensor.a") is priced
    assert EnergySetup().grid() is None


async def test_energy_manager_moved(hass: HomeAssistant) -> None:
    """A moved energy module surfaces as EnergyInterfaceError."""
    with (
        patch.dict("sys.modules", {"homeassistant.components.energy.data": None}),
        pytest.raises(EnergyInterfaceError),
    ):
        await async_get_energy_setup(hass)


async def test_energy_manager_changed(hass: HomeAssistant) -> None:
    """A manager without the expected attributes surfaces as EnergyInterfaceError."""
    with (
        patch(
            "homeassistant.components.energy.data.async_get_manager",
            return_value=object(),
        ),
        pytest.raises(EnergyInterfaceError),
    ):
        await async_get_energy_setup(hass)
    with (
        patch(
            "homeassistant.components.energy.data.async_get_manager",
            return_value=object(),
        ),
        pytest.raises(EnergyInterfaceError),
    ):
        await async_listen_energy_updates(hass, lambda: None)  # type: ignore[arg-type,return-value]


async def test_cost_stat(hass: HomeAssistant) -> None:
    """The energy dashboard's own cost sensor is found, or its default name."""
    assert cost_stat(hass, "sensor.grid", compensation=False) == "sensor.grid_cost"
    assert cost_stat(hass, "external:grid", compensation=True) is None
    assert await async_setup_component(hass, "energy", {})
    hass.data["energy"]["cost_sensors"]["sensor.grid"] = "sensor.renamed_cost"
    assert cost_stat(hass, "sensor.grid", compensation=False) == "sensor.renamed_cost"


async def test_statistics(hass: HomeAssistant, data_start: datetime) -> None:
    """Changes, means, history values, first hour, and end of data."""
    import_hourly(hass, "sensor.meter", data_start + timedelta(hours=2), [0, 1, 2])
    import_hourly_mean(hass, "sensor.price", data_start, [0.3, 0.4])
    await async_wait_recording_done(hass)
    hass.states.async_set("input_number.price", "0.11")
    hass.states.async_set("input_number.broken", "unknown")
    await async_wait_recording_done(hass)

    start = data_start.timestamp()
    end = start + 10 * 3600
    assert await async_hourly_changes(hass, [], start, end) == {}
    changes = await async_hourly_changes(hass, ["sensor.meter"], start, end)
    assert list(changes["sensor.meter"].values())[1:] == [1.0, 2.0]

    assert await async_hourly_values(hass, [], start, end) == {}
    values = await async_hourly_values(
        hass, ["sensor.price", "input_number.price", "input_number.broken"], start, end
    )
    assert values["sensor.price"] == {start: 0.3, start + 3600: 0.4}
    assert values["input_number.broken"] == {}
    # The helper's state only exists from now on, so none of these hours has it.
    assert values["input_number.price"] == {}

    assert await async_first_hour(hass, []) is None
    assert await async_first_hour(hass, ["sensor.none"]) is None
    assert await async_first_hour(hass, ["sensor.meter"]) == start + 2 * 3600
    assert await async_end_of_data(hass, []) is None
    assert await async_end_of_data(hass, "sensor.none") is None
    assert await async_end_of_data(hass, "sensor.meter") == start + 5 * 3600
    assert (
        await async_end_of_data(hass, ["sensor.none", "sensor.meter"])
        == start + 5 * 3600
    )
    import_hourly(hass, "sensor.meter_later", data_start + timedelta(hours=6), [0, 1])
    await async_wait_recording_done(hass)
    assert (
        await async_end_of_data(hass, ["sensor.meter", "sensor.meter_later"])
        == start + 8 * 3600
    )

    # How much a statistic grew in a period: its hours 3 and 4 added 1 and 2.
    assert await async_change(hass, "sensor.meter", start + 3 * 3600, end) == 3.0
    assert await async_change(hass, "sensor.meter", start + 4 * 3600, end) == 2.0
    assert await async_change(hass, "sensor.none", start, end) is None


async def test_best_day_adds_up_the_statistics_per_day(hass: HomeAssistant) -> None:
    """The best day is the most the statistics measured together on a local day."""
    midnight = dt_util.start_of_local_day() - timedelta(days=3)
    import_hourly(hass, "sensor.roof", midnight, [0] + [1.0] * 23 + [2.0] * 24)
    import_hourly(hass, "sensor.balcony", midnight, [0] + [0.5] * 47)
    await async_wait_recording_done(hass)

    start = midnight.timestamp()
    assert await async_best_day(hass, [], start) is None
    assert await async_best_day(hass, ["sensor.roof", "sensor.balcony"], start) == 60.0
    assert await async_best_day(hass, ["sensor.roof"], start + 4 * 86400) is None


async def test_history_values_step(hass: HomeAssistant) -> None:
    """A helper's value is the state in effect at the start of each hour."""
    hass.states.async_set("input_number.price", "0.11")
    hass.states.async_set("input_number.broken", "0.2")
    await async_wait_recording_done(hass)
    hass.states.async_set("input_number.broken", "unknown")
    await async_wait_recording_done(hass)
    start = dt_util.utcnow().timestamp() + 1
    values = await async_hourly_values(
        hass, ["input_number.price", "input_number.broken"], start, start + 2 * 3600
    )
    assert values["input_number.price"] == {start: 0.11, start + 3600: 0.11}
    assert values["input_number.broken"] == {}


async def test_solar_forecast_adds_up_all_forecasts(hass: HomeAssistant) -> None:
    """Each forecast's energy platform answers; the days add up over all of them.

    Of today only the rest counts: none of the past hour, a quarter of the
    current one at a quarter to one.
    """
    noon = dt_util.now().replace(hour=12, minute=0, second=0, microsecond=0)
    hours = {
        "a": {
            (noon - timedelta(hours=1)).isoformat(): 4000,
            noon.isoformat(): 2000,
            (noon + timedelta(hours=1)).isoformat(): 1000,
            (noon + timedelta(days=1)).isoformat(): 1000,
        },
        "b": {noon.isoformat(): 500, (noon + timedelta(days=2)).isoformat(): 9000},
    }

    async def forecast(_hass: HomeAssistant, entry_id: str) -> dict[str, Any]:
        return {"wh_hours": hours[entry_id]} if entry_id in hours else {}

    platform = SimpleNamespace(async_get_solar_forecast=forecast)
    integration = SimpleNamespace(async_get_platform=AsyncMock(return_value=platform))
    for entry_id in ("a", "b", "silent"):
        MockConfigEntry(domain="forecast_solar", entry_id=entry_id).add_to_hass(hass)
    with (
        patch(
            "custom_components.electricity_lens.sources.async_get_integration",
            AsyncMock(return_value=integration),
        ),
        patch(
            "custom_components.electricity_lens.sources.dt_util.now",
            return_value=noon + timedelta(minutes=45),
        ),
    ):
        assert await async_solar_forecast(hass, ["a", "b", "silent", "gone"]) == (
            pytest.approx(0.25 * 2.5 + 1.0),
            pytest.approx(1.0),
        )
        assert await async_solar_forecast(hass, ["silent"]) is None
    with patch(
        "custom_components.electricity_lens.sources.async_get_integration",
        AsyncMock(side_effect=IntegrationNotFound("forecast_solar")),
    ):
        assert await async_solar_forecast(hass, ["a"]) is None


async def test_price_units_are_normalized_to_kwh(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Energy price sensors in EUR/MWh or EUR/Wh convert to EUR/kWh; EUR/l stays."""
    # Arrange
    assert price_per_kwh_factor("EUR/MWh") == pytest.approx(0.001)
    assert price_per_kwh_factor("EUR/Wh") == pytest.approx(1000.0)
    assert price_per_kwh_factor("EUR/kWh") == 1.0
    assert price_per_kwh_factor("EUR/l") == 1.0
    assert price_per_kwh_factor(None) == 1.0

    import_hourly_mean(
        hass,
        "sensor.spot_mwh",
        data_start,
        [300.0, 250.0],
        low=200.0,
        high=400.0,
        unit="EUR/MWh",
    )
    import_hourly_mean(hass, "sensor.oil_price", data_start, [1.20, 1.25], unit="EUR/l")
    await async_wait_recording_done(hass)

    hass.states.async_set(
        "input_number.mwh_price", "300", {"unit_of_measurement": "EUR/MWh"}
    )
    await async_wait_recording_done(hass)

    # Act
    start = data_start.timestamp()
    end = start + 2 * 3600
    values = await async_hourly_values(
        hass, ["sensor.spot_mwh", "sensor.oil_price"], start, end
    )
    ranges = await async_hourly_ranges(hass, ["sensor.spot_mwh"], start, end)
    now_start = dt_util.utcnow().timestamp() + 1
    helper_values = await async_hourly_values(
        hass, ["input_number.mwh_price"], now_start, now_start + 3600
    )

    # Assert
    assert values["sensor.spot_mwh"] == {
        start: pytest.approx(0.30),
        start + 3600: pytest.approx(0.25),
    }
    assert values["sensor.oil_price"] == {
        start: pytest.approx(1.20),
        start + 3600: pytest.approx(1.25),
    }
    assert ranges["sensor.spot_mwh"][start] == pytest.approx((0.20, 0.40))
    assert helper_values["input_number.mwh_price"] == {now_start: pytest.approx(0.30)}


def test_hourly_steps_handles_non_finite_and_equal_timestamps() -> None:
    """Equal timestamps with None and non-finite states do not fail or poison."""
    moment = datetime(2026, 1, 1, 10, 0, tzinfo=dt_util.UTC)
    later = moment + timedelta(hours=1)
    states = [
        SimpleNamespace(state="unknown", last_changed=moment),
        SimpleNamespace(state="0.25", last_changed=moment),
        SimpleNamespace(state="nan", last_changed=later),
        SimpleNamespace(state="inf", last_changed=later + timedelta(hours=1)),
    ]
    start = moment.timestamp()
    assert _hourly_steps(states, start, start + 3 * 3600) == {start: 0.25}
