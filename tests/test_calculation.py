"""Tests for the calculation rules."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.electricity_lens.calculation import (
    DAY,
    HOUR,
    YEAR,
    BatteryFlows,
    BatteryHour,
    Timeline,
    average_price,
    battery_flows,
    battery_hour,
    battery_saving,
    bonus_saving,
    combine_grid_prices,
    effective_meters,
    electricity_prices,
    estimated_heat,
    fuel_price,
    heat_pump_saving,
    heating_cost,
    household_hour,
    internal_rate_of_return,
    lost_feed_in,
    normal_price,
    paid_prices,
    price_level,
    pv_saving,
    solar_saving,
    standing_charge_share,
    summarize,
    wallbox_saving,
)
from custom_components.electricity_lens.models import CategoryResult, PaybackData
from custom_components.electricity_lens.sensor import _surplus


def test_timeline() -> None:
    """The first value also covers the past; later values apply from their start."""
    timeline = Timeline()
    assert timeline.value_at(100) is None
    assert timeline.set(0.11, valid_from=5000)
    assert timeline.value_at(-1) == 0.11
    assert not timeline.set(0.11, valid_from=6000)
    assert timeline.set(0.13, valid_from=7200)
    assert timeline.value_at(7199) == 0.11
    assert timeline.value_at(7200) == 0.13
    # A second change before the first took effect replaces it.
    assert timeline.set(0.14, valid_from=7200)
    assert timeline.points == [(0.0, 0.11), (7200, 0.14)]
    assert Timeline.from_list(timeline.as_list()) == timeline
    # Sensors are recorded the same way; None means none is chosen.
    assert timeline.set(None, valid_from=9000)
    assert timeline.value_at(9000) is None


def test_electricity_prices_order() -> None:
    """Entity price, then costs per kWh, then fixed price, then the last price."""
    hours = [0.0, HOUR, 2 * HOUR, 3 * HOUR]
    prices = electricity_prices(
        hours,
        entity_prices={0.0: 0.40},
        costs={0.0: 9.0, HOUR: 0.6, 2 * HOUR: 0.0},
        energy={0.0: 1.0, HOUR: 2.0, 2 * HOUR: 0.0},
        fixed=None,
        last_known=0.2,
    )
    assert prices == [0.40, 0.3, 0.3, 0.3]

    assert electricity_prices(
        hours[:2], entity_prices={}, costs={}, energy={}, fixed=0.32, last_known=None
    ) == [0.32, 0.32]
    # Hours before the first known price take the first known price.
    assert electricity_prices(
        hours[:2],
        entity_prices={HOUR: 0.25},
        costs={},
        energy={},
        fixed=None,
        last_known=None,
    ) == [0.25, 0.25]
    assert electricity_prices(
        hours[:1], entity_prices={}, costs={}, energy={}, fixed=None, last_known=None
    ) == [None]


def test_paid_prices() -> None:
    """Costs per kWh count where they fit the prices of the hour."""
    hours = [0.0, HOUR, 2 * HOUR, 3 * HOUR, 4 * HOUR]
    paid = paid_prices(
        hours,
        prices=[0.24, 0.24, 0.32, 0.32, 0.32],
        # A car charging in the cheap minutes; a meter catching up on a gap; no
        # energy to derive a price from; no costs at all.
        costs={0.0: 1.9, HOUR: 0.6, 2 * HOUR: 0.0},
        energy={0.0: 10.0, HOUR: 65.0, 2 * HOUR: 0.0, 3 * HOUR: 1.0},
        ranges={0.0: (0.18, 0.32), HOUR: (0.18, 0.32), 2 * HOUR: (0.32, 0.32)},
    )
    assert paid == pytest.approx([0.19, 0.24, 0.32, 0.32, 0.32])
    # Without a sensor's prices the costs are all that is known.
    assert paid_prices(
        hours[:1], prices=[0.30], costs={0.0: 2.0}, energy={0.0: 10.0}, ranges={}
    ) == pytest.approx([0.20])


def test_pv_saving() -> None:
    """Self-used solar power at the grid price plus feed-in revenue."""
    assert pv_saving(
        solar=5, export=2, battery_out=1, battery_in=1.5, price=0.3, export_revenue=0.16
    ) == pytest.approx(2.5 * 0.3 + 0.16)


def test_self_consumption_bonus() -> None:
    """The bonus pays for production minus feed-in; it lowers what solar costs."""
    assert bonus_saving(solar=5.0, export=2.0, bonus=0.16) == pytest.approx(0.48)
    assert bonus_saving(solar=0.0, export=1.0, bonus=0.16) == 0.0
    assert pv_saving(
        solar=5,
        export=2,
        battery_out=0,
        battery_in=0,
        price=0.3,
        export_revenue=0.5,
        bonus=0.16,
    ) == pytest.approx(3 * 0.3 + 0.5 + 3 * 0.16)
    # 28.75 ct feed-in less a 16 ct bonus: a kWh used on site gives up 12.75 ct.
    assert lost_feed_in(0.2875, 0.16) == pytest.approx(0.1275)
    assert lost_feed_in(0.08, 0.16) == 0.0


def test_battery_saving() -> None:
    """The battery against the same PV plant without it, hour by hour."""
    price, feed_in = 0.30, 0.08

    def saving(**flows: float) -> float:
        return battery_saving(
            battery_flows(
                solar=flows["solar"],
                export=flows["export"],
                charge=flows["battery_in"],
                discharge=flows["battery_out"],
            ),
            price=price,
            feed_in_price=feed_in,
        )

    # Noon: it stores solar power that would have been fed in.
    noon = {"solar": 5.0, "export": 1.0, "battery_out": 0.0, "battery_in": 3.0}
    assert saving(**noon) == pytest.approx(-3 * feed_in)
    # Evening: what it gives would have come from the grid.
    evening = {"solar": 0.0, "export": 0.0, "battery_out": 3.0, "battery_in": 0.0}
    assert saving(**evening) == pytest.approx(3 * price)
    # Charged from the grid, or fed in from the battery.
    from_grid = {"solar": 0.0, "export": 0.0, "battery_out": 0.0, "battery_in": 2.0}
    assert saving(**from_grid) == pytest.approx(-2 * price)
    to_grid = {"solar": 0.0, "export": 2.0, "battery_out": 2.0, "battery_in": 0.0}
    assert saving(**to_grid) == pytest.approx(2 * feed_in)
    # With the battery's part taken out, the PV plant saves as without one: the
    # stored solar power fed in, what the battery gave bought.
    total = pv_saving(price=price, export_revenue=1.0 * feed_in, **noon)
    without = pv_saving(
        solar=5.0,
        export=4.0,
        battery_out=0.0,
        battery_in=0.0,
        price=price,
        export_revenue=4.0 * feed_in,
    )
    assert total - saving(**noon) == pytest.approx(without)


def test_heating_cost() -> None:
    """Each fuel at its unit, energy content, and efficiency."""
    assert heating_cost(9.2, "gas", 0.1) == pytest.approx(1.0)
    assert heating_cost(92, "oil", 1.0) == pytest.approx(10.0)
    # LPG: 6.57 kWh per litre at 92 %; pellets: 4.8 kWh per kg at 88 %.
    assert heating_cost(92 * 6.57, "lpg", 0.8) == pytest.approx(100 * 0.8)
    assert heating_cost(88 * 4.8, "pellets", 0.35) == pytest.approx(100 * 0.35)
    # District heating and an electric heating pay for each kWh of heat.
    assert heating_cost(100, "district_heating", 0.12) == pytest.approx(12.0)
    assert heating_cost(100, "electric", 0.25) == pytest.approx(25.0)


def test_heat_pump_saving() -> None:
    """The former heating's cost for the same heat minus the heat pump's electricity."""
    assert heat_pump_saving(
        electricity=1, heat=4, heating="gas", fuel_price=0.09, electricity_price=0.3
    ) == pytest.approx(4 / 0.92 * 0.09 - 0.3)


def test_average_price() -> None:
    """Several tariffs count with their imported energy, or equally without any."""
    assert average_price([0.3, 0.2], [1.0, 3.0]) == pytest.approx(0.225)
    assert average_price([0.3, 0.2], [0.0, 0.0]) == pytest.approx(0.25)
    assert average_price([None, 0.2], [1.0, 1.0]) == pytest.approx(0.2)
    assert average_price([None], [1.0]) is None


def test_wallbox_saving() -> None:
    """Fuel for the same distance minus the charging electricity."""
    assert wallbox_saving(
        electricity=20,
        ev_consumption=20,
        combustion_consumption=7,
        fuel_price=1.8,
        electricity_price=0.3,
    ) == pytest.approx(7 * 1.8 - 6)


def test_effective_meters() -> None:
    """A meter contained in another selected meter is not counted twice."""
    parents = {"heating": "total", "water": "total", "total": None, "rod": "heating"}
    assert effective_meters(["heating", "water"], parents) == ["heating", "water"]
    assert effective_meters(["total", "heating", "rod"], parents) == ["total"]
    assert effective_meters(["heating", "rod", "heating"], parents) == ["heating"]
    cycle = {"a": "b", "b": "a"}
    assert effective_meters(["a"], cycle) == ["a"]
    assert effective_meters(["a", "b"], cycle) == ["a"]
    assert effective_meters(["d", "a", "b"], {**cycle, "d": "a"}) == ["a"]
    three_cycle = {"a": "b", "b": "c", "c": "a"}
    assert effective_meters(["b", "c", "a"], three_cycle) == ["b"]
    assert effective_meters(["d", "a"], {**three_cycle, "d": "c"}) == ["a"]


def test_summarize() -> None:
    """The saving per year is the last twelve months', none before them."""
    early = summarize(
        saving=100, counting_since=0, until=100 * DAY, investment=1000, last_year=100
    )
    assert early.per_year is None
    assert early.payback == pytest.approx(10)
    assert early.yearly_from == YEAR

    later = summarize(
        saving=3000, counting_since=0, until=2 * YEAR, investment=None, last_year=1800
    )
    assert later.per_year == pytest.approx(1800)
    assert later.payback is None

    # Without the last twelve months, there is no saving per year.
    unread = summarize(
        saving=3000, counting_since=0, until=2 * YEAR, investment=None, last_year=None
    )
    assert unread.per_year is None


def test_payback_figures() -> None:
    """Years left at the last twelve months' saving, the return once paid back."""
    paying = summarize(
        saving=2000, counting_since=0, until=2 * YEAR, investment=5000, last_year=1000
    )
    assert paying.years_left == pytest.approx(3)
    assert paying.annual_return is None

    # A plant that grew: the last twelve months count, not the years before.
    grown = summarize(
        saving=2000, counting_since=0, until=3 * YEAR, investment=8000, last_year=1500
    )
    assert grown.per_year == pytest.approx(1500)
    assert grown.years_left == pytest.approx(4)

    paid = summarize(
        saving=24349,
        counting_since=0,
        until=10 * YEAR,
        investment=12174.5,
        last_year=2435,
    )
    assert paid.years_left is None
    assert paid.annual_return == pytest.approx(17.28, abs=0.01)

    # Before twelve months there is no saving per year to go on.
    early = summarize(
        saving=100, counting_since=0, until=100 * DAY, investment=1000, last_year=100
    )
    assert early.years_left is None


def test_internal_rate_of_return() -> None:
    """The rate so far: zero at break-even, none before it."""
    rate = internal_rate_of_return
    assert rate(investment=12174.5, saving=12174.5, years=5.19) == pytest.approx(
        0, abs=1e-6
    )
    assert rate(investment=12174.5, saving=12572.4, years=5.191) == pytest.approx(
        1.25, abs=0.01
    )
    assert rate(investment=12174.5, saving=24349, years=10) == pytest.approx(
        17.28, abs=0.01
    )
    assert rate(investment=1000, saving=999, years=5) is None
    assert rate(investment=0, saving=999, years=5) is None
    assert rate(investment=1000, saving=2000, years=0.05) is None


def test_normal_price() -> None:
    """The price of most hours: the high rate beside a cheap night window."""
    assert normal_price([0.182] * 5 + [0.318] * 19) == pytest.approx(0.318)
    # A few price peaks or cheap windows do not move it.
    assert normal_price([0.25, 0.26, 0.27, 0.28, 1.20]) == pytest.approx(0.27)
    assert normal_price([]) is None


def test_price_level() -> None:
    """Ten percent below or above the normal price; a flat tariff has none."""
    assert price_level(0.182, 0.318) == "cheap"
    assert price_level(0.318, 0.318) is None
    assert price_level(0.378, 0.318) == "expensive"
    # Within ten percent, a dynamic tariff's hour is normal.
    assert price_level(0.29, 0.30) is None
    assert price_level(0.27, 0.27) is None
    assert price_level(0.20, None) is None


def _hour(**changes: object) -> dict[str, float]:
    arguments: dict[str, object] = {
        "grid_import": 1.0,
        "export": 0.0,
        "solar": 3.0,
        "battery_out": 0.0,
        "battery_in": 0.0,
        "devices": {"car": 2.0, "charger": 1.5, "pump": 1.0},
        "top_level": ["car", "pump"],
        "price": 0.30,
        "feed_in": 0.08,
        "export_revenue": 0.0,
        "standing_charge": 0.02,
        "tariffs": {"pump": 0.20},
        "level": "cheap",
        "hour_level": "cheap",
        "normal": 0.40,
        "debts": {},
    }
    return household_hour(**{**arguments, **changes})  # type: ignore[arg-type]


def test_household_hour() -> None:
    """Solar power is shared in proportion; own tariffs price their device."""
    hour = _hour()
    # 4 kWh used, 3 of them solar power: 75 %.
    assert hour["household_energy"] == 4.0
    assert hour["household_solar"] == 3.0
    # The pump's own tariff has one price: its grid power has no level.
    assert hour["household_cheap"] == pytest.approx(1.0 - 0.25)
    assert "pump_cheap" not in hour
    assert hour["car_solar"] == pytest.approx(1.5)
    assert hour["car_cost"] == pytest.approx(0.5 * 0.30 + 1.5 * 0.08)
    assert hour["pump_cost"] == pytest.approx(0.25 * 0.20 + 0.75 * 0.08)
    # The charger is part of the car, so "other" leaves it out.
    assert hour["charger_solar"] == pytest.approx(1.125)
    assert hour["other_energy"] == pytest.approx(1.0)
    # A device's energy is in its own statistic already.
    assert "car_energy" not in hour
    assert hour["household_cost"] == pytest.approx(
        hour["car_cost"] + hour["pump_cost"] + hour["other_cost"]
    )
    assert hour["grid_cost"] == pytest.approx(1.0 * 0.30 + 0.02)
    assert hour["grid_import_cost"] == pytest.approx(0.30)
    assert hour["grid_feed_in"] == 0.0
    assert hour["grid_cheap_saving"] == pytest.approx(0.75 * (0.40 - 0.30))
    assert "household_expensive" not in hour
    assert hour["grid_hours"] == 1.0
    assert hour["grid_cheap_hours"] == 1.0


def test_household_hour_levels() -> None:
    """Expensive grid power costs more than at the normal price; hours count."""
    hour = _hour(level="expensive", hour_level="expensive", normal=0.25)
    assert hour["household_expensive"] == pytest.approx(0.75)
    assert hour["grid_cheap_saving"] == pytest.approx(0.75 * (0.25 - 0.30))
    assert hour["grid_expensive_hours"] == 1.0
    # A charge in the cheap minutes of a dearer hour: the kWh is cheap, the hour not.
    hour = _hour(hour_level=None)
    assert hour["household_cheap"] == pytest.approx(0.75)
    assert "grid_cheap_hours" not in hour
    assert hour["grid_hours"] == 1.0


def test_household_hour_costs_by_source() -> None:
    """What the solar power and each level cost add up to a consumer's costs."""
    hour = _hour()
    for area in ("car", "other"):
        assert hour[f"{area}_solar_cost"] == pytest.approx(hour[f"{area}_solar"] * 0.08)
        assert hour[f"{area}_cost"] == pytest.approx(
            hour[f"{area}_solar_cost"] + hour[f"{area}_cheap_cost"]
        )
    # The pump's grid power at its own tariff has no level.
    assert hour["pump_cost"] == pytest.approx(hour["pump_solar_cost"] + 0.25 * 0.20)
    assert hour["household_cost"] == pytest.approx(
        hour["household_solar_cost"] + hour["household_cheap_cost"] + 0.25 * 0.20
    )
    # The household's cheap power costs what its consumers' cheap power costs.
    assert hour["household_cheap_cost"] == pytest.approx(
        hour["car_cheap_cost"] + hour["other_cheap_cost"]
    )
    normal = _hour(level=None, hour_level=None)
    assert "household_cheap_cost" not in normal
    assert "grid_cheap_saving" not in normal
    assert "grid_cheap_hours" not in normal


def test_consumers_add_up_when_a_meter_books_a_day_at_once() -> None:
    """A meter's surplus is paid back by "other", in every figure."""
    debts: dict[str, float] = {}
    totals: dict[str, float] = {}
    # Five hours of 2 kWh with the pump's meter silent, then the pump books them.
    for pump in (0.0, 0.0, 0.0, 0.0, 10.0, 0.0, 0.0, 0.0, 0.0, 0.0):
        hour = _hour(
            grid_import=1.0,
            solar=1.0,
            devices={"pump": pump},
            top_level=["pump"],
            tariffs={},
            debts=debts,
        )
        for key, value in hour.items():
            totals[key] = totals.get(key, 0.0) + value
    assert totals["household_energy"] == pytest.approx(20.0)
    assert totals["other_energy"] == pytest.approx(10.0)
    assert totals["household_cost"] == pytest.approx(10 * (0.30 + 0.08))
    for figure in ("solar", "cost", "solar_cost", "cheap", "cheap_cost"):
        assert totals[f"pump_{figure}"] + totals[f"other_{figure}"] == pytest.approx(
            totals[f"household_{figure}"]
        )
    assert debts["energy"] == pytest.approx(0.0)


def test_consumers_with_debt_stay_at_zero() -> None:
    """Until the surplus is paid back, "other" shows nothing, not less."""
    debts = {"energy": 5.0, "cost": 2.0}
    hour = _hour(grid_import=1.0, solar=1.0, devices={}, top_level=[], debts=debts)
    assert hour["other_energy"] == 0.0
    assert hour["other_cost"] == 0.0
    assert debts["energy"] == pytest.approx(3.0)
    assert debts["cost"] == pytest.approx(2.0 - (0.30 + 0.08))
    assert hour["household_energy"] == 2.0


def test_battery_flows_measured_per_direction() -> None:
    """What a battery measures counts; only the rest is estimated."""
    # A sunny hour in which the battery charged from the grid: measured, it
    # is grid power, estimated it would be solar power.
    measured = battery_flows(solar=4.0, export=1.0, from_grid=2.0, to_grid=1.0)
    assert measured == BatteryFlows(grid_in=2.0, to_grid=1.0)
    estimated = battery_flows(solar=4.0, export=1.0, charge=2.0, discharge=1.0)
    assert estimated == BatteryFlows(solar_in=2.0, to_house=1.0)
    # A battery measured in total next to one measured per direction gets the
    # solar power the other one left.
    both = battery_flows(solar=3.0, export=0.0, charge=2.0, from_solar=2.0)
    assert both == BatteryFlows(solar_in=3.0, grid_in=1.0)


def test_battery_hour_keeps_where_its_energy_came_from() -> None:
    """Grid power charged at night is grid power when it is used."""
    store: dict[str, float] = {}
    # Night: 4 kWh from the grid at 0.20, noon: 4 kWh solar power, which would
    # have earned 0.08.
    night = battery_hour(store, BatteryFlows(grid_in=4.0), price=0.20, feed_in=0.08)
    assert night == BatteryHour(grid_in=4.0)
    battery_hour(store, BatteryFlows(solar_in=4.0), price=0.30, feed_in=0.08)
    # Evening: of 7.2 kWh given at 90 %, half is grid power, half solar power;
    # 8 kWh charged, so the losses are in what it cost.
    evening = battery_hour(
        store, BatteryFlows(to_house=6.0, to_grid=1.2), price=0.40, feed_in=0.08
    )
    house = 6.0 / 7.2
    assert evening.grid == pytest.approx(3.6 * house)
    assert evening.solar == pytest.approx(3.6 * house)
    assert evening.grid_cost == pytest.approx(4.0 * 0.20 * house)
    assert evening.solar_cost == pytest.approx(4.0 * 0.08 * house)
    assert store["grid"] == pytest.approx(0.0)
    assert store["solar"] == pytest.approx(0.0)


def test_battery_hour_energy_from_before_the_statistics() -> None:
    """What was in the battery before is solar power, as before."""
    store: dict[str, float] = {}
    hour = battery_hour(store, BatteryFlows(to_house=2.0), price=0.30, feed_in=0.08)
    assert hour.solar == pytest.approx(2.0)
    assert hour.grid == 0.0
    assert hour.solar_cost == pytest.approx(2.0 * 0.08)


def test_battery_hour_partial_discharge_keeps_origin() -> None:
    """A partial discharge never turns remaining grid power into solar power."""
    # Arrange: 10 kWh charged exclusively from the grid (no PV plant).
    store: dict[str, float] = {}
    battery_hour(store, BatteryFlows(grid_in=10.0), price=0.20, feed_in=0.08)

    # Act: discharge 7 kWh, then another 2 kWh.
    first = battery_hour(store, BatteryFlows(to_house=7.0), price=0.30, feed_in=0.08)
    second = battery_hour(store, BatteryFlows(to_house=2.0), price=0.30, feed_in=0.08)

    # Assert: all 9 kWh remain grid power; no solar power or solar cost appears.
    assert first.grid + second.grid == pytest.approx(9.0)
    assert first.solar + second.solar == pytest.approx(0.0)
    assert first.grid_cost + second.grid_cost == pytest.approx(2.0)
    assert first.solar_cost + second.solar_cost == pytest.approx(0.0)

    # Split mixed discharge keeps its 50/50 origin across hours.
    mixed: dict[str, float] = {}
    battery_hour(mixed, BatteryFlows(grid_in=4.0), price=0.20, feed_in=0.08)
    battery_hour(mixed, BatteryFlows(solar_in=4.0), price=0.30, feed_in=0.08)
    part_a = battery_hour(mixed, BatteryFlows(to_house=3.6), price=0.40, feed_in=0.08)
    part_b = battery_hour(mixed, BatteryFlows(to_house=3.6), price=0.40, feed_in=0.08)
    assert part_a.grid + part_b.grid == pytest.approx(3.6)
    assert part_a.solar + part_b.solar == pytest.approx(3.6)
    assert part_a.grid_cost + part_b.grid_cost == pytest.approx(0.80)
    assert part_a.solar_cost + part_b.solar_cost == pytest.approx(0.32)


def test_battery_hour_reclaimed_keeps_origin_across_source_changes() -> None:
    """Reclaimed shortfall keeps the origin of the earlier partial discharge."""
    # Arrange & Act 1: Grid 10 -> Dis 7 -> Solar 10 -> Dis 10.
    store: dict[str, float] = {}
    battery_hour(store, BatteryFlows(grid_in=10.0), price=0.30, feed_in=0.08)
    first = battery_hour(store, BatteryFlows(to_house=7.0), price=0.30, feed_in=0.08)
    battery_hour(store, BatteryFlows(solar_in=10.0), price=0.30, feed_in=0.08)
    second = battery_hour(store, BatteryFlows(to_house=10.0), price=0.30, feed_in=0.08)

    # Assert 1: 8.5 kWh from the solar charge plus 1.5 kWh reclaimed grid power.
    assert first.grid == pytest.approx(7.0)
    assert first.solar == pytest.approx(0.0)
    assert second.solar == pytest.approx(8.5)
    assert second.grid == pytest.approx(1.5)
    assert first.grid_cost + second.grid_cost == pytest.approx(3.0)
    assert first.solar_cost + second.solar_cost == pytest.approx(0.80)

    # Act & Assert 2: a further 2 kWh discharge reclaims 50/50 from equal losses.
    third = battery_hour(store, BatteryFlows(to_house=2.0), price=0.30, feed_in=0.08)
    assert third.solar == pytest.approx(1.0)
    assert third.grid == pytest.approx(1.0)

    # Arrange & Act 3: reverse order (Solar 10 -> Dis 7 -> Grid 10 -> Dis 10).
    rev: dict[str, float] = {}
    battery_hour(rev, BatteryFlows(solar_in=10.0), price=0.30, feed_in=0.08)
    battery_hour(rev, BatteryFlows(to_house=7.0), price=0.30, feed_in=0.08)
    battery_hour(rev, BatteryFlows(grid_in=10.0), price=0.30, feed_in=0.08)
    rev_second = battery_hour(
        rev, BatteryFlows(to_house=10.0), price=0.30, feed_in=0.08
    )

    # Assert 3: 8.5 kWh from the grid charge plus 1.5 kWh reclaimed solar power.
    assert rev_second.grid == pytest.approx(8.5)
    assert rev_second.solar == pytest.approx(1.5)

    # Arrange & Act 4: discharging beyond total charged splits reclaimed vs before.
    overflow: dict[str, float] = {}
    battery_hour(overflow, BatteryFlows(grid_in=10.0), price=0.30, feed_in=0.08)
    battery_hour(overflow, BatteryFlows(to_house=7.0), price=0.30, feed_in=0.08)
    beyond = battery_hour(
        overflow, BatteryFlows(to_house=5.0), price=0.30, feed_in=0.08
    )

    # Assert 4: 3 kWh reclaimed grid power, 2 kWh pre-existing solar power.
    assert beyond.grid == pytest.approx(3.0)
    assert beyond.solar == pytest.approx(2.0)
    assert beyond.solar_cost == pytest.approx(2.0 * 0.08)


def test_household_hour_negative_price_keeps_other_credit() -> None:
    """Negative electricity prices credit "other" directly without creating debts."""
    debts: dict[str, float] = {}
    # Hour 1: negative price (-0.10 EUR/kWh), no solar, car uses 6 of 10 kWh.
    negative = _hour(
        grid_import=10.0,
        solar=0.0,
        devices={"car": 6.0},
        top_level=["car"],
        price=-0.10,
        tariffs={},
        level="cheap",
        hour_level="cheap",
        normal=0.30,
        debts=debts,
    )
    assert negative["other_energy"] == pytest.approx(4.0)
    assert negative["other_cost"] == pytest.approx(-0.40)
    assert negative["other_cheap_cost"] == pytest.approx(-0.40)
    assert debts.get("cost", 0.0) == 0.0
    assert debts.get("cheap_cost", 0.0) == 0.0

    # Hour 2: positive price (+0.30 EUR/kWh) is unaffected by the previous credit.
    positive = _hour(
        grid_import=1.0,
        solar=0.0,
        devices={},
        top_level=[],
        price=0.30,
        tariffs={},
        level=None,
        hour_level=None,
        normal=0.30,
        debts=debts,
    )
    assert positive["other_cost"] == pytest.approx(0.30)


def test_household_hour_nested_own_tariff_adjusts_parent_and_household() -> None:
    """A sub-device's own tariff updates its parent device and household costs."""
    # Arrange: garage (8 kWh) contains wallbox (5 kWh) with own tariff 0.20;
    # grid price is 0.30 (cheap against normal 0.40), other uses 2 kWh.
    hour = _hour(
        grid_import=10.0,
        solar=0.0,
        devices={"garage": 8.0, "wallbox": 5.0},
        top_level=["garage"],
        parents={"garage": None, "wallbox": "garage"},
        price=0.30,
        tariffs={"wallbox": 0.20},
        level="cheap",
        hour_level="cheap",
        normal=0.40,
        debts={},
    )

    # Assert: wallbox pays 1.00, garage 1.90 (3*0.30 + 5*0.20), other 0.60, total 2.50.
    assert hour["wallbox_cost"] == pytest.approx(1.00)
    assert hour["garage_cost"] == pytest.approx(1.90)
    assert hour["other_cost"] == pytest.approx(0.60)
    assert hour["household_cost"] == pytest.approx(2.50)
    assert hour["garage_cheap"] == pytest.approx(3.0)
    assert hour["garage_cheap_cost"] == pytest.approx(0.90)
    assert hour["household_cheap"] == pytest.approx(5.0)
    assert hour["other_cheap"] == pytest.approx(2.0)
    assert hour["grid_cheap"] == pytest.approx(5.0)
    assert hour["grid_cheap_cost"] == pytest.approx(1.50)
    assert hour["grid_cheap_saving"] == pytest.approx(0.50)

    # Nested categories with distinct own tariffs (garage 0.25, wallbox 0.20)
    # apply only the differential gap and do not double-subtract from own_grid.
    nested = _hour(
        grid_import=10.0,
        solar=0.0,
        devices={"garage": 8.0, "wallbox": 5.0},
        top_level=["garage"],
        parents={"garage": None, "wallbox": "garage"},
        price=0.30,
        tariffs={"garage": 0.25, "wallbox": 0.20},
        level="cheap",
        hour_level="cheap",
        normal=0.40,
        debts={},
    )
    assert nested["wallbox_cost"] == pytest.approx(1.00)
    assert nested["garage_cost"] == pytest.approx(1.75)
    assert nested["other_cost"] == pytest.approx(0.60)
    assert nested["household_cost"] == pytest.approx(2.35)
    assert nested["grid_cheap"] == pytest.approx(2.0)


def test_household_hour_grid_level_includes_battery_grid_charging() -> None:
    """Grid import price levels include energy drawn to charge a home battery."""
    hour = _hour(
        grid_import=6.0,
        solar=0.0,
        battery_in=5.0,
        battery=BatteryHour(grid_in=5.0),
        devices={},
        top_level=[],
        price=0.15,
        tariffs={},
        level="cheap",
        hour_level="cheap",
        normal=0.30,
        debts={},
    )
    assert hour["household_energy"] == pytest.approx(1.0)
    assert hour["household_cheap"] == pytest.approx(1.0)
    assert hour["grid_cheap"] == pytest.approx(6.0)
    assert hour["grid_cheap_cost"] == pytest.approx(0.90)


def test_household_hour_with_grid_power_from_the_battery() -> None:
    """The battery's grid power is grid power, at what it cost."""
    # 4 kWh used: 1 from the grid, 2 from the battery's grid power at 0.15
    # each, 1 from the PV plant.
    battery = BatteryHour(grid=2.0, grid_cost=0.30, solar=0.0)
    hour = _hour(
        solar=1.0,
        battery_out=2.0,
        devices={},
        top_level=[],
        tariffs={},
        battery=battery,
    )
    assert hour["household_energy"] == 4.0
    assert hour["household_solar"] == pytest.approx(1.0)
    assert hour["household_cost"] == pytest.approx(1.0 * 0.30 + 0.30 + 1.0 * 0.08)
    # Only what the house drew in the hour has the hour's level.
    assert hour["household_cheap"] == pytest.approx(1.0)
    # Stored solar power costs what it did when it was stored.
    stored_solar = BatteryHour(solar=2.0, solar_cost=0.10)
    hour = _hour(
        solar=1.0,
        battery_out=2.0,
        devices={},
        top_level=[],
        tariffs={},
        battery=stored_solar,
    )
    assert hour["household_solar"] == pytest.approx(3.0)
    assert hour["household_solar_cost"] == pytest.approx(0.10 + 1.0 * 0.08)
    # Charging from the grid takes nothing from the house's grid power.
    night = _hour(
        solar=0.0,
        grid_import=3.0,
        battery_in=2.0,
        devices={},
        top_level=[],
        tariffs={},
        battery=BatteryHour(grid_in=2.0),
    )
    assert night["household_energy"] == 1.0
    assert night["household_solar"] == 0.0
    assert night["household_cost"] == pytest.approx(0.30)


def test_household_hour_battery_from_grid() -> None:
    """A battery charged from the grid gives no solar power to the house."""
    hour = _hour(solar=0.0, battery_in=0.5, devices={}, top_level=[], tariffs={})
    assert hour["household_energy"] == 0.5
    assert hour["household_solar"] == 0.0
    assert hour["other_energy"] == 0.5
    # Bad readings leave the household at zero, not below.
    hour = _hour(grid_import=0.0, solar=0.0, devices={}, top_level=[], tariffs={})
    assert hour["household_energy"] == 0.0


def test_balance_figures() -> None:
    """The sums behind the balance, and the yearly savings only when all have one."""
    paid = CategoryResult(
        category="pv",
        calculating=False,
        saving=12000,
        investment=10000,
        payback=120,
        per_year=2000,
        annual_return=5,
    )
    paying = CategoryResult(
        category="heat_pump",
        calculating=False,
        saving=1000,
        investment=9000,
        payback=11,
        per_year=500,
    )
    data = PaybackData({"a": paid, "b": paying})
    assert data.balance == pytest.approx(-6000)
    assert data.saved == pytest.approx(13000)
    assert data.invested == pytest.approx(19000)
    assert data.per_year == pytest.approx(2500)
    # All together: 13000 of 19000 paid back, 6000 to go at 2500 a year.
    assert data.payback == pytest.approx(13000 / 19000 * 100)
    assert data.years_left == pytest.approx(2.4)
    assert PaybackData({"a": paid}).years_left is None

    young = CategoryResult(category="wallbox", calculating=False, saving=10)
    assert PaybackData({"a": paid, "c": young}).per_year is None
    assert PaybackData({"b": paying, "c": young}).years_left is None
    assert PaybackData({"c": young}).payback is None

    assert paying.balance == pytest.approx(-8000)
    assert young.balance == pytest.approx(10)
    assert CategoryResult(category="pv", calculating=True, saving=10).balance is None

    assert _surplus(paid) == {
        "surplus": pytest.approx(2000),
        "surplus_percent": pytest.approx(20),
    }
    assert _surplus(paying) == {"surplus": None, "surplus_percent": None}


def test_combine_grid_prices() -> None:
    """Each grid connection counts with its imports; the bounds hold all prices."""
    hours = [0.0, HOUR]
    prices = combine_grid_prices(
        hours,
        means=[[0.30, 0.30], [0.10, None]],
        paids=[[0.28, 0.30], [0.10, None]],
        energies=[{0.0: 3.0}, {0.0: 1.0}],
        ranges=[{0.0: (0.20, 0.40)}, {}],
    )
    assert prices.mean == pytest.approx([0.25, 0.30])
    assert prices.paid == pytest.approx([0.235, 0.30])
    assert prices.low == pytest.approx([0.20, 0.30])
    assert prices.high == pytest.approx([0.40, 0.30])


def test_standing_charge_share() -> None:
    """A standing charge per month is billed by the day, whatever the month."""
    berlin = ZoneInfo("Europe/Berlin")
    daily = 365 / 12 * 24
    february = datetime(2025, 2, 10, 12, tzinfo=berlin).timestamp()
    july = datetime(2025, 7, 10, 12, tzinfo=berlin).timestamp()
    assert standing_charge_share(daily, february, berlin) == pytest.approx(1.0)
    assert standing_charge_share(daily, july, berlin) == pytest.approx(1.0)
    # The day summer time begins has an hour less.
    spring = datetime(2025, 3, 30, 12, tzinfo=berlin).timestamp()
    assert standing_charge_share(daily, spring, berlin) == pytest.approx(24 / 23)
    # A bill from 12 Aug to 11 Sep 2026: 31 days at 40.0537 ct net a day.
    start = datetime(2026, 8, 12, tzinfo=berlin).timestamp()
    bill = sum(
        standing_charge_share(14.50, start + index * HOUR, berlin)
        for index in range(31 * 24)
    )
    assert bill == pytest.approx(0.400537 * 1.19 * 31, abs=0.005)
    # Daily and yearly periods spread evenly across the local day's hours too.
    assert standing_charge_share(24.0, february, berlin, period="day") == pytest.approx(
        1.0
    )
    assert standing_charge_share(24.0, spring, berlin, period="day") == pytest.approx(
        24 / 23
    )
    assert standing_charge_share(
        365 * 24.0, july, berlin, period="year"
    ) == pytest.approx(1.0)
    assert standing_charge_share(
        12 * 14.50, february, berlin, period="year"
    ) == pytest.approx(standing_charge_share(14.50, february, berlin, period="month"))


def test_estimated_heat() -> None:
    """The entered COP counts before measuring, the measured COP in later gaps."""
    assert estimated_heat(
        2.0,
        entered_scop=4.0,
        measured_heat=0.0,
        measured_electricity=0.0,
        measuring=False,
    ) == pytest.approx(8.0)
    assert estimated_heat(
        2.0,
        entered_scop=4.0,
        measured_heat=30.0,
        measured_electricity=10.0,
        measuring=True,
    ) == pytest.approx(6.0)
    # Measuring, but without electricity yet: the entered COP, else nothing.
    assert estimated_heat(
        2.0, entered_scop=4.0, measured_heat=0, measured_electricity=0, measuring=True
    ) == pytest.approx(8.0)
    assert estimated_heat(
        2.0, entered_scop=None, measured_heat=0, measured_electricity=0, measuring=True
    ) == pytest.approx(0.0)


def test_fuel_price() -> None:
    """A sensor's price first, then its last price, then the entered one."""
    assert fuel_price(sensor=1.9, last_sensor=1.7, entered=1.5) == 1.9
    assert fuel_price(sensor=None, last_sensor=1.7, entered=1.5) == 1.7
    assert fuel_price(sensor=None, last_sensor=None, entered=1.5) == 1.5
    assert fuel_price(sensor=None, last_sensor=None, entered=None) == 0.0


def test_solar_saving() -> None:
    """What the solar power added: the hour's price against the lost compensation."""
    # 2 kWh, half solar power; grid power at 0.30, feed-in at 0.08.
    saving = heat_pump_saving(
        electricity=2.0,
        heat=8.0,
        heating="gas",
        fuel_price=0.10,
        electricity_price=0.30,
    )
    alternative = heating_cost(8.0, "gas", 0.10)
    cost = 1.0 * 0.30 + 1.0 * 0.08
    assert solar_saving(
        alternative_cost=alternative, cost=cost, saving=saving
    ) == pytest.approx(1.0 * (0.30 - 0.08))
