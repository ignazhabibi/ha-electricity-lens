"""Tests for the config flow and the category subentry flows."""

# Flow results declare their keys as optional; the tests know the step.
# pyright: reportTypedDictNotRequiredAccess=false

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.electricity_lens.config_flow import (
    async_scop_needed,
    format_date,
    values_form_input,
)
from custom_components.electricity_lens.const import DOMAIN
from custom_components.electricity_lens.sources import EnergyInterfaceError

from .conftest import (
    HEAT_PUMP_DATA,
    PREFS,
    PV_DATA,
    USES_V2_ENERGY_STORAGE,
    WALLBOX_DATA,
    import_hourly,
    make_entry,
    set_energy_prefs,
    setup_entry,
)

HEAT_PUMP_METERS: dict[str, Any] = {
    "meters": ["sensor.heat_pump"],
    "heating": "gas",
    "investment": 9000,
}
HEAT_PUMP_VALUES: dict[str, Any] = {
    "gas_price": 0.11,
    "scop": 3.8,
    "gas_price_entity": "input_number.gas_price",
}
WALLBOX_METERS: dict[str, Any] = {"meters": ["sensor.wallbox"]}
WALLBOX_VALUES: dict[str, Any] = {
    "ev_consumption": 20,
    "combustion_consumption": 7,
    "fuel_price": 1.75,
}


@pytest.fixture(autouse=True)
async def energy_prefs(hass: HomeAssistant) -> AsyncIterator[None]:
    """Set up an energy dashboard without statistics."""
    hass.config.currency = "EUR"
    assert await async_setup_component(hass, "energy", {})
    await set_energy_prefs(hass, PREFS)
    yield
    if USES_V2_ENERGY_STORAGE:
        await set_energy_prefs(hass, {"fixed_costs": []})


def _options(result: Any, field: str) -> list[Any]:
    selector = next(
        value for key, value in result["data_schema"].schema.items() if key == field
    )
    return list(selector.config["options"])


def _unit(result: Any, field: str) -> str:
    selector = next(
        value for key, value in result["data_schema"].schema.items() if key == field
    )
    return selector.config["unit_of_measurement"]


def _fields(result: Any) -> list[str]:
    return [str(key) for key in result["data_schema"].schema]


def _suggested(result: Any) -> dict[str, Any]:
    return {
        str(key): key.description.get("suggested_value")
        for key in result["data_schema"].schema
        if key.description
    }


async def _start(hass: HomeAssistant, categories: list[str]) -> Any:
    """Choose categories in the overview and skip the household."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"categories": categories}
    )
    assert result["step_id"] == "household"
    return await hass.config_entries.flow.async_configure(result["flow_id"], {})


async def test_full_setup(hass: HomeAssistant) -> None:
    """The overview leads through the steps of each chosen category."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["description_placeholders"] == {
        "grid": "✓",
        "export": "✓",
        "compensation": "✓",
        "has_solar": "✓",
        "solar": "1",
        "battery": "–",
        "has_devices": "✓",
        "devices": "3",
    }
    # Nothing is preselected.
    assert _suggested(result) == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"categories": ["pv", "heat_pump", "wallbox"]}
    )
    assert result["step_id"] == "household"
    assert _fields(result) == ["standing_charge"]
    assert _suggested(result) == {}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"standing_charge": 12.5}
    )
    assert result["step_id"] == "pv"
    assert "since" in result["description_placeholders"]  # pyright: ignore[reportOperatorIssue]
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"investment": 14500}
    )
    assert result["step_id"] == "heat_pump"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], HEAT_PUMP_METERS
    )
    # Without heat meters the seasonal COP is needed.
    assert result["step_id"] == "heat_pump_values_gas_scop"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], HEAT_PUMP_VALUES
    )
    assert result["step_id"] == "wallbox"
    # A meter chosen for the heat pump is not offered again.
    assert [option["value"] for option in _options(result, "meters")] == [
        "sensor.wallbox",
        "sensor.washer",
    ]
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], WALLBOX_METERS
    )
    assert result["step_id"] == "wallbox_values"
    with patch(
        "custom_components.electricity_lens.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], WALLBOX_VALUES
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    entry = result["result"]
    assert entry.minor_version == 3
    assert entry.options == {"standing_charge": 12.5}
    subentries = {s.subentry_type: s for s in entry.subentries.values()}
    assert subentries["pv"].data["investment"] == 14500
    assert subentries["pv"].title == "Solar"
    heat_pump = dict(subentries["heat_pump"].data)
    assert heat_pump.pop("setup_at") > 0
    assert heat_pump == {
        "meters": ["sensor.heat_pump"],
        "heat_meters": [],
        "heating": "gas",
        "investment": 9000,
        "before": {"price": 0.11, "scop": 3.8},
        "current": {
            "price": 0.11,
            "scop": 3.8,
            "price_entity": "input_number.gas_price",
        },
    }
    assert subentries["wallbox"].data["before"] == {
        "ev_consumption": 20,
        "combustion_consumption": 7,
        "price": 1.75,
    }
    assert subentries["wallbox"].title == "Electric car"


async def test_setup_validation(hass: HomeAssistant) -> None:
    """Missing choices and values of 0 are rejected."""
    result = await _start(hass, ["heat_pump"])
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {
        "meters": "meters_required",
        "heating": "heating_required",
    }
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**HEAT_PUMP_METERS, "heating": "oil"}
    )
    assert result["step_id"] == "heat_pump_values_oil_scop"
    assert "oil_price" in _fields(result)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"oil_price": 0, "scop": 0.5, "tariff": 0}
    )
    assert result["errors"] == {
        "oil_price": "value_required",
        "scop": "scop_range",
        "tariff": "value_required",
    }
    with patch(
        "custom_components.electricity_lens.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"oil_price": 1.1, "scop": 3.5}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    heat_pump = next(iter(result["result"].subentries.values())).data
    assert heat_pump["before"] == {"price": 1.1, "scop": 3.5}


async def test_scop_only_where_heat_data_is_missing(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """With heat data from the start no COP is asked; with later data, until when."""
    import_hourly(hass, "sensor.heat_pump", data_start, [0.0, 1.0, 1.0, 1.0])
    import_hourly(hass, "sensor.heat", data_start, [0.0, 4.0, 4.0, 4.0])
    import_hourly(hass, "sensor.heat_late", data_start + timedelta(hours=2), [0.0, 4.0])
    await async_wait_recording_done(hass)

    result = await _start(hass, ["heat_pump"])
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**HEAT_PUMP_METERS, "heat_meters": ["sensor.heat"]}
    )
    assert result["step_id"] == "heat_pump_values_gas"
    assert "scop" not in _fields(result)

    result = await _start(hass, ["heat_pump"])
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**HEAT_PUMP_METERS, "heat_meters": ["sensor.heat_late"]}
    )
    assert result["step_id"] == "heat_pump_values_gas_scop_until"
    assert result["description_placeholders"]["heat_until"]  # pyright: ignore[reportOptionalSubscript]


async def test_household_only(hass: HomeAssistant) -> None:
    """Without categories only the household is set up."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["step_id"] == "household"
    assert result["last_step"] is True
    with patch(
        "custom_components.electricity_lens.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"standing_charge": 9}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].options == {"standing_charge": 9}
    assert not result["result"].subentries


async def test_household_only_without_solar_and_devices(hass: HomeAssistant) -> None:
    """Without solar and devices the overview offers no category."""
    await set_energy_prefs(
        hass,
        {"energy_sources": PREFS["energy_sources"][:1], "device_consumption": []},
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["step_id"] == "user_household_only"
    assert result["description_placeholders"] is not None
    assert result["description_placeholders"]["has_solar"] == "–"
    assert result["description_placeholders"]["has_devices"] == "–"
    assert _fields(result) == []
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["step_id"] == "household"


async def test_setup_aborts(hass: HomeAssistant) -> None:
    """Setup ends with an explanation without a grid import with a price."""
    await set_energy_prefs(hass, {"energy_sources": [], "device_consumption": []})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_energy_dashboard"


@pytest.mark.parametrize(
    ("prefs", "step_id", "options"),
    [
        ({"device_consumption": []}, "user_no_devices", ["pv"]),
        (
            {"energy_sources": PREFS["energy_sources"][:1]},
            "user_no_solar",
            ["heat_pump", "wallbox"],
        ),
    ],
)
async def test_only_possible_categories_offered(
    hass: HomeAssistant, prefs: dict[str, Any], step_id: str, options: list[str]
) -> None:
    """Only possible categories are offered, and the overview says what is missing."""
    await set_energy_prefs(hass, prefs)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["step_id"] == step_id
    assert _options(result, "categories") == options


async def test_pv_without_feed_in(hass: HomeAssistant) -> None:
    """The PV step warns when the energy dashboard has no feed-in."""
    grid = {**PREFS["energy_sources"][0], "stat_energy_to": None}
    await set_energy_prefs(hass, {"energy_sources": [grid, PREFS["energy_sources"][1]]})
    result = await _start(hass, ["pv"])
    assert result["step_id"] == "pv_no_export"
    with patch(
        "custom_components.electricity_lens.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_setup_aborts_on_interface_error(hass: HomeAssistant) -> None:
    """A changed energy interface ends setup."""
    with patch(
        "custom_components.electricity_lens.config_flow.async_get_energy_setup",
        side_effect=EnergyInterfaceError("moved"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "energy_interface"


async def test_single_instance(hass: HomeAssistant) -> None:
    """The household can be set up only once."""
    MockConfigEntry(domain=DOMAIN, data={}).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_add_category(hass: HomeAssistant) -> None:
    """A category can be added later, with the same steps as in the setup."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "wallbox"), context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert [option["value"] for option in _options(result, "meters")] == [
        "sensor.wallbox",
        "sensor.washer",
    ]
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["errors"] == {"meters": "meters_required"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], WALLBOX_METERS
    )
    assert result["step_id"] == "wallbox_values"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**WALLBOX_VALUES, "fuel_price": 0}
    )
    assert result["errors"] == {"fuel_price": "value_required"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], WALLBOX_VALUES
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)
    assert {s.subentry_type for s in entry.subentries.values()} == {
        "heat_pump",
        "wallbox",
    }
    assert hass.states.get("sensor.electric_car_saving") is not None


async def test_pv_with_battery_asks_for_its_cost(hass: HomeAssistant) -> None:
    """With a battery in the energy dashboard, its cost is asked on its own."""
    battery = {
        "type": "battery",
        "stat_energy_from": "sensor.discharge",
        "stat_energy_to": "sensor.charge",
    }
    await set_energy_prefs(
        hass, {**PREFS, "energy_sources": [*PREFS["energy_sources"], battery]}
    )
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": SOURCE_USER}
    )
    assert _fields(result) == ["investment", "battery_investment"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"investment": 12000, "battery_investment": 6000}
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _data(entry, "pv")["battery_investment"] == 6000

    result = await _reconfigure(hass, entry, "pv", "investment")
    assert _suggested(result)["battery_investment"] == 6000
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"investment": 12000}
    )
    assert result["reason"] == "investment_saved"
    assert "battery_investment" not in _data(entry, "pv")


async def test_pv_in_germany_asks_for_the_bonus(hass: HomeAssistant) -> None:
    """A German PV plant can enter its self-consumption bonus and its end."""
    hass.config.country = "DE"
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": SOURCE_USER}
    )
    assert _fields(result) == [
        "investment",
        "self_consumption_bonus",
        "self_consumption_bonus_until",
    ]
    await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"self_consumption_bonus": 0.16, "self_consumption_bonus_until": "2030-12-31"},
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _data(entry, "pv")["self_consumption_bonus"] == 0.16

    # Changing it computes everything again; left empty, it is gone.
    result = await _reconfigure(hass, entry, "pv", "bonus")
    assert _suggested(result)["self_consumption_bonus_until"] == "2030-12-31"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["reason"] == "recomputing_all"
    assert "self_consumption_bonus" not in _data(entry, "pv")
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_pv_elsewhere_has_no_bonus(hass: HomeAssistant) -> None:
    """Outside Germany neither the setup nor the menu asks for the bonus."""
    hass.config.country = "AT"
    entry = make_entry(("pv", PV_DATA))
    await setup_entry(hass, entry)
    subentry = next(iter(entry.subentries.values()))
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": subentry.subentry_id},
    )
    assert result["menu_options"] == ["investment", "recompute"]


async def test_add_heat_pump_without_former_heating(hass: HomeAssistant) -> None:
    """A new build's heat pump asks for no prices and has no saving sensors."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "heat_pump"), context={"source": SOURCE_USER}
    )
    assert "none" in _options(result, "heating")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**HEAT_PUMP_METERS, "heating": "none"}
    )
    assert result["errors"] == {"investment": "investment_without_comparison"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"meters": ["sensor.heat_pump"], "heating": "none"}
    )
    assert result["step_id"] == "heat_pump_values_none_scop"
    assert _fields(result) == ["scop", "tariff"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"scop": 4.2}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)
    data = _data(entry, "heat_pump")
    assert data["before"] == data["current"] == {"scop": 4.2}
    assert "investment" not in data
    assert hass.states.get("sensor.heat_pump_saving") is None


async def test_heat_pump_replacing_pellets(hass: HomeAssistant) -> None:
    """A pellet heating asks for its price per kilogram, now and before."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "heat_pump"), context={"source": SOURCE_USER}
    )
    assert _options(result, "heating") == [
        "gas",
        "oil",
        "lpg",
        "pellets",
        "district_heating",
        "electric",
        "none",
    ]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**HEAT_PUMP_METERS, "heating": "pellets"}
    )
    assert result["step_id"] == "heat_pump_values_pellets_scop"
    assert _unit(result, "pellets_price") == "EUR/kg"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"pellets_price": 0.35, "scop": 4.0}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _data(entry, "heat_pump")["before"] == {"price": 0.35, "scop": 4.0}

    result = await _reconfigure(hass, entry, "heat_pump", "now")
    assert result["step_id"] == "now_pellets"
    assert _suggested(result)["pellets_price"] == 0.35
    result = await _reconfigure(hass, entry, "heat_pump", "before")
    assert result["step_id"] == "before_pellets"


async def test_reconfigure_without_former_heating(hass: HomeAssistant) -> None:
    """Values from now on and before the setup ask for no price."""
    values = {"scop": 4.0}
    entry = make_entry(
        (
            "heat_pump",
            {
                **HEAT_PUMP_DATA,
                "heating": "none",
                "investment": None,
                "before": values,
                "current": values,
            },
        )
    )
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "now")
    assert result["step_id"] == "now_none"
    assert _fields(result) == ["scop", "tariff"]
    assert _suggested(result)["scop"] == 4.0
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"scop": 3.5, "tariff": 0.24}
    )
    assert _data(entry, "heat_pump")["current"] == {"scop": 3.5, "tariff": 0.24}

    result = await _reconfigure(hass, entry, "heat_pump", "before")
    assert result["step_id"] == "before_none"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"scop": 3.9}
    )
    assert result["reason"] == "recomputing"
    assert _data(entry, "heat_pump")["before"] == {"scop": 3.9}


async def test_add_car_without_comparison(hass: HomeAssistant) -> None:
    """A car compared with nothing asks only for its own tariff."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "wallbox"), context={"source": SOURCE_USER}
    )
    assert _options(result, "comparison") == ["combustion", "none"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {**WALLBOX_METERS, "comparison": "none", "investment": 5000},
    )
    assert result["errors"] == {"investment": "investment_without_comparison"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**WALLBOX_METERS, "comparison": "none"}
    )
    assert result["step_id"] == "wallbox_values_none"
    assert _fields(result) == ["tariff", "reimbursement"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"tariff": 0.25}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)
    data = _data(entry, "wallbox")
    assert data["comparison"] == "none"
    assert data["before"] == data["current"] == {"tariff": 0.25}
    assert hass.states.get("sensor.electric_car_saving") is None


async def test_reimbursement_must_be_above_zero(hass: HomeAssistant) -> None:
    """A reimbursement entered is above 0."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "wallbox", "now")
    assert "reimbursement" in _fields(result)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "ev_consumption": 20,
            "combustion_consumption": 7,
            "fuel_price": 1.8,
            "reimbursement": 0,
        },
    )
    assert result["errors"] == {"reimbursement": "value_required"}


async def test_reconfigure_car_without_comparison(hass: HomeAssistant) -> None:
    """Compared with nothing, the car's values are only its tariff."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "wallbox", "meters")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**WALLBOX_METERS, "comparison": "none"}
    )
    assert result["step_id"] == "wallbox_values_none"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["reason"] == "recomputing"
    assert _data(entry, "wallbox")["current"] == {}

    result = await _reconfigure(hass, entry, "wallbox", "now")
    assert result["step_id"] == "now_none"
    assert _fields(result) == ["tariff", "reimbursement"]
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"tariff": 0.22}
    )
    assert _data(entry, "wallbox")["current"] == {"tariff": 0.22}

    result = await _reconfigure(hass, entry, "wallbox", "before")
    assert result["step_id"] == "before_none"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"tariff": 0.21}
    )
    assert _data(entry, "wallbox")["before"] == {"tariff": 0.21}


async def test_add_pv(hass: HomeAssistant) -> None:
    """The PV plant is added in one step."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": SOURCE_USER}
    )
    assert result["step_id"] == "pv"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"investment": 12000}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    pv = next(s for s in entry.subentries.values() if s.subentry_type == "pv")
    assert pv.data["investment"] == 12000


async def test_add_category_twice(hass: HomeAssistant) -> None:
    """Each category exists once."""
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_add_unavailable_category(hass: HomeAssistant) -> None:
    """A category the energy dashboard has no data for cannot be added."""
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    await set_energy_prefs(hass, {"device_consumption": []})
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "heat_pump"), context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_available"


async def test_add_category_interface_error(hass: HomeAssistant) -> None:
    """A changed energy interface ends adding a category."""
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    with patch(
        "custom_components.electricity_lens.config_flow.async_get_energy_setup",
        side_effect=EnergyInterfaceError("moved"),
    ):
        result = await hass.config_entries.subentries.async_init(
            (entry.entry_id, "heat_pump"), context={"source": SOURCE_USER}
        )
    assert result["reason"] == "energy_interface"


async def _reconfigure(
    hass: HomeAssistant, entry: MockConfigEntry, category: str, option: str
) -> Any:
    subentry = next(s for s in entry.subentries.values() if s.subentry_type == category)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, category),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": subentry.subentry_id},
    )
    assert result["type"] is FlowResultType.MENU
    return await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": option}
    )


def _data(entry: MockConfigEntry, category: str) -> dict[str, Any]:
    return dict(
        next(s for s in entry.subentries.values() if s.subentry_type == category).data
    )


async def test_reconfigure_values_from_now_on(hass: HomeAssistant) -> None:
    """Values from now on are pre-filled and replace the current values."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "now")
    assert result["step_id"] == "now_gas"
    assert _suggested(result)["gas_price"] == 0.10
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"gas_price": 0, "scop": 4.0}
    )
    assert result["errors"] == {"gas_price": "value_required"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"gas_price": 0.13, "scop": 4.0, "gas_price_entity": "sensor.gas"},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "values_from"
    assert result["description_placeholders"]["time"]  # pyright: ignore[reportOptionalSubscript]
    data = _data(entry, "heat_pump")
    assert data["current"] == {"price": 0.13, "scop": 4.0, "price_entity": "sensor.gas"}
    assert data["before"] == HEAT_PUMP_DATA["before"]


async def test_reconfigure_now_keeps_cop_with_heat_meters(hass: HomeAssistant) -> None:
    """With heat meters the COP is not asked from now on, and kept."""
    entry = make_entry(
        ("heat_pump", {**HEAT_PUMP_DATA, "heat_meters": ["sensor.heat"]})
    )
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "now")
    assert "scop" not in _fields(result)
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"gas_price": 0.12}
    )
    assert _data(entry, "heat_pump")["current"] == {"price": 0.12, "scop": 4.0}


async def test_reconfigure_averages_before(hass: HomeAssistant) -> None:
    """The averages before the setup can be corrected on their own."""
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "wallbox", "before")
    assert result["step_id"] == "before"
    assert "fuel_price_entity" not in _fields(result)
    assert set(result["description_placeholders"]) == {"since", "until"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**WALLBOX_VALUES, "fuel_price": 1.69}
    )
    assert result["reason"] == "recomputing"
    data = _data(entry, "wallbox")
    assert data["before"]["price"] == 1.69
    assert data["current"] == WALLBOX_DATA["current"]


async def test_reconfigure_meters(hass: HomeAssistant) -> None:
    """Other meters are saved; a new former heating asks for the values again."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "meters")
    assert result["step_id"] == "meters"
    assert _suggested(result)["meters"] == ["sensor.heat_pump"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"meters": ["sensor.heat_pump", "sensor.washer"], "heating": "gas"},
    )
    assert result["reason"] == "recomputing"
    data = _data(entry, "heat_pump")
    assert data["meters"] == ["sensor.heat_pump", "sensor.washer"]
    assert "investment" not in data

    result = await _reconfigure(hass, entry, "heat_pump", "meters")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"meters": ["sensor.heat_pump"], "heating": "oil"}
    )
    assert result["step_id"] == "heat_pump_values_oil_scop"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"oil_price": 1.05, "scop": 3.6}
    )
    assert result["reason"] == "recomputing"
    data = _data(entry, "heat_pump")
    assert data["heating"] == "oil"
    assert data["before"] == {"price": 1.05, "scop": 3.6}


async def test_reconfigure_meters_needing_cop(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Meters that now need a COP the category does not have ask for it."""
    import_hourly(hass, "sensor.heat_pump", data_start, [0.0, 1.0, 1.0, 1.0])
    import_hourly(hass, "sensor.heat", data_start, [0.0, 4.0, 4.0, 4.0])
    await async_wait_recording_done(hass)
    values = {"price": 0.1}
    entry = make_entry(
        (
            "heat_pump",
            {
                **HEAT_PUMP_DATA,
                "heat_meters": ["sensor.heat"],
                "before": values,
                "current": values,
            },
        )
    )
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "heat_pump", "meters")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"meters": ["sensor.heat_pump"], "heating": "gas"}
    )
    assert result["step_id"] == "heat_pump_values_gas_scop"


async def test_reconfigure_pv_and_recompute(hass: HomeAssistant) -> None:
    """The PV plant changes its purchase cost; every category can be recomputed."""
    entry = make_entry(("pv", {"investment": 10000, "setup_at": 0}))
    await setup_entry(hass, entry)
    result = await _reconfigure(hass, entry, "pv", "investment")
    assert _suggested(result)["investment"] == 10000
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["reason"] == "investment_saved"
    assert "investment" not in _data(entry, "pv")

    result = await _reconfigure(hass, entry, "pv", "recompute")
    assert result["step_id"] == "recompute"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["reason"] == "recomputing"
    assert _data(entry, "pv")["recompute"] > 0


async def test_reconfigure_interface_error(hass: HomeAssistant) -> None:
    """A changed energy interface ends reconfiguring."""
    entry = make_entry(("pv", {}))
    await setup_entry(hass, entry)
    subentry = next(iter(entry.subentries.values()))
    with patch(
        "custom_components.electricity_lens.config_flow.async_get_energy_setup",
        side_effect=EnergyInterfaceError("moved"),
    ):
        result = await hass.config_entries.subentries.async_init(
            (entry.entry_id, "pv"),
            context={"source": SOURCE_RECONFIGURE, "subentry_id": subentry.subentry_id},
        )
    assert result["reason"] == "energy_interface"


async def test_options_household(hass: HomeAssistant) -> None:
    """A new standing charge applies from the next hour."""
    entry = make_entry()
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={"standing_charge": 12})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["household", "recompute"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "household"}
    )
    assert _fields(result) == ["standing_charge"]
    assert _suggested(result)["standing_charge"] == 12
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"standing_charge": 14}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "household_saved"
    assert result["description_placeholders"]["time"]  # pyright: ignore[reportOptionalSubscript]
    assert entry.options == {"standing_charge": 14}


async def test_options_recompute(hass: HomeAssistant) -> None:
    """Recomputing keeps the household's values."""
    entry = make_entry()
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={"standing_charge": 14})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "recompute"}
    )
    assert result["step_id"] == "recompute"
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["reason"] == "recomputing"
    assert entry.options["standing_charge"] == 14
    assert entry.options["recompute"] > 0


async def test_setup_skips_household_with_ha_fixed_costs(hass: HomeAssistant) -> None:
    """The standing charge step is skipped when HA already has electricity fixed costs."""
    # Arrange
    await set_energy_prefs(
        hass,
        {
            **PREFS,
            "fixed_costs": [
                {
                    "id": "base_fee",
                    "resource": "electricity",
                    "name": "Standing charge",
                    "number_amount": 15.0,
                    "entity_amount": None,
                    "period": "month",
                }
            ],
        },
    )

    # Act: complete setup without categories -> creates entry immediately after overview.
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["step_id"] == "user"
    with patch(
        "custom_components.electricity_lens.async_setup_entry", return_value=True
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"categories": []}
        )

    # Assert
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].options == {}


async def test_options_skips_household_with_ha_fixed_costs(
    hass: HomeAssistant,
) -> None:
    """Options go straight to recompute when HA already provides electricity fixed costs."""
    # Arrange
    await set_energy_prefs(
        hass,
        {
            **PREFS,
            "fixed_costs": [
                {
                    "id": "base_fee",
                    "resource": "electricity",
                    "name": "Standing charge",
                    "number_amount": 15.0,
                    "entity_amount": None,
                    "period": "month",
                }
            ],
        },
    )
    entry = make_entry()
    entry.add_to_hass(hass)

    # Act
    result = await hass.config_entries.options.async_init(entry.entry_id)

    # Assert
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "recompute"


async def test_options_falls_back_to_menu_on_interface_error(
    hass: HomeAssistant,
) -> None:
    """An unreadable energy dashboard still lets the user open the options menu."""
    entry = make_entry()
    entry.add_to_hass(hass)
    with patch(
        "custom_components.electricity_lens.config_flow.async_get_energy_setup",
        side_effect=EnergyInterfaceError("broken"),
    ):
        result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["household", "recompute"]


def test_values_form_input_uses_the_categorys_price_fields() -> None:
    """Stored prices are pre-filled under the names of the category's form."""
    form = values_form_input(
        "heat_pump", "gas", {"price": 0.1, "price_entity": "sensor.gas", "scop": 4.0}
    )
    assert form == {"gas_price": 0.1, "gas_price_entity": "sensor.gas", "scop": 4.0}
    assert values_form_input("heat_pump", "none", {"scop": 4.0}) == {"scop": 4.0}


async def test_scop_needed_without_heat_data(hass: HomeAssistant) -> None:
    """Heat meters without data leave the heat to be estimated."""
    with patch(
        "custom_components.electricity_lens.config_flow.async_first_hour",
        return_value=None,
    ):
        needed = await async_scop_needed(hass, ["sensor.heat_pump"], ["sensor.heat"])
    assert needed == (True, None)


async def test_scop_needed_with_multiple_heat_meters(
    hass: HomeAssistant, data_start: datetime
) -> None:
    """Multiple heat meters require COP until the latest heat meter has data."""
    late = data_start + timedelta(hours=3)
    import_hourly(hass, "sensor.heat_pump", data_start, [0.0, 1.0, 1.0, 1.0, 1.0])
    import_hourly(hass, "sensor.heat_a", data_start, [0.0, 4.0, 4.0, 4.0, 4.0])
    import_hourly(hass, "sensor.heat_b", data_start, [0.0, 2.0, 2.0, 2.0, 2.0])
    import_hourly(hass, "sensor.heat_late", late, [0.0, 2.0])
    await async_wait_recording_done(hass)

    assert await async_scop_needed(
        hass, ["sensor.heat_pump"], ["sensor.heat_a", "sensor.heat_b"]
    ) == (False, data_start.timestamp())
    assert await async_scop_needed(
        hass, ["sensor.heat_pump"], ["sensor.heat_a", "sensor.heat_late"]
    ) == (True, late.timestamp())
    assert await async_scop_needed(
        hass, ["sensor.heat_pump"], ["sensor.heat_a", "sensor.heat_empty"]
    ) == (True, None)


async def test_reconfigure_meters_extra_cost_only_does_not_recompute(
    hass: HomeAssistant,
) -> None:
    """Changing only the extra cost does not report a recomputation."""
    entry = make_entry(("heat_pump", HEAT_PUMP_DATA))
    await setup_entry(hass, entry)

    result = await _reconfigure(hass, entry, "heat_pump", "meters")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"meters": ["sensor.heat_pump"], "heating": "gas", "investment": 7500},
    )

    assert result["reason"] == "extra_cost_saved"
    assert _data(entry, "heat_pump")["investment"] == 7500


async def test_reconfigure_comparison_clears_investment_and_updates_setup_at(
    hass: HomeAssistant,
) -> None:
    """Switching comparison drops removed investment and advances setup_at."""
    entry = make_entry(("wallbox", {**WALLBOX_DATA, "investment": 5000}))
    await setup_entry(hass, entry)

    result = await _reconfigure(hass, entry, "wallbox", "meters")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**WALLBOX_METERS, "comparison": "none"}
    )
    assert result["step_id"] == "wallbox_values_none"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"reimbursement": 0.35}
    )

    assert result["reason"] == "recomputing"
    data = _data(entry, "wallbox")
    assert "investment" not in data
    assert data["setup_at"] > 0
    assert data["before"] == data["current"] == {"reimbursement": 0.35}


async def test_add_pv_without_feed_in(hass: HomeAssistant) -> None:
    """The PV plant is added in its own step while the feed-in is not measured."""
    grid = {**PREFS["energy_sources"][0], "stat_energy_to": None}
    await set_energy_prefs(hass, {"energy_sources": [grid, PREFS["energy_sources"][1]]})
    entry = make_entry(("wallbox", WALLBOX_DATA))
    await setup_entry(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": SOURCE_USER}
    )
    assert result["step_id"] == "pv_no_export"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"investment": 12000}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize(
    ("language", "expected"),
    [
        ("de", "05.03.2026"),
        ("de-CH", "05.03.2026"),
        ("en", "2026-03-05"),
        ("it", "05/03/2026"),
    ],
)
async def test_dates_follow_the_system_language(
    hass: HomeAssistant, language: str, expected: str
) -> None:
    """A date in a form's text is written as the language writes it."""
    hass.config.language = language
    timestamp = datetime(2026, 3, 5, 12, tzinfo=UTC).timestamp()
    assert format_date(hass, timestamp) == expected
