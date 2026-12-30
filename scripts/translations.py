"""Write custom_components/electricity_lens/translations/*.json.

Custom integrations ship finished translation files; Home Assistant's
strings.json references are not resolved for them. Many forms share fields and
appear in the first setup as well as when adding or changing a category, so
the texts are written once here and put together per step.

Run: python scripts/translations.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

OUT = Path(__file__).parent.parent / "custom_components/electricity_lens/translations"

TEXTS: dict[str, dict[str, Any]] = {
    "en": {
        "categories": {
            "pv": "Solar",
            "heat_pump": "Heat pump",
            "wallbox": "Electric car",
        },
        "add": {
            "pv": "Add solar",
            "heat_pump": "Add heat pump",
            "wallbox": "Add electric car",
        },
        "overview": {
            "title": "Electricity Lens",
            "description": "Computes the consumption, electricity mix, and costs of your household and of each device. If you like, also what your solar panels, heat pump, and electric car have saved, and when they pay for themselves.\n\nFrom your energy dashboard:\n{grid} Grid import with electricity price\n{export} Feed-in\n{compensation} Feed-in compensation\n{has_solar} Solar production: {solar} sources\n{battery} Battery\n{has_devices} Individual devices: {devices}",
            "no_devices": "Heat pump and electric car need individual devices in the [energy dashboard](/config/energy).",
            "no_solar": "Solar needs solar production in the [energy dashboard](/config/energy).",
            "household_only": "Without solar production and individual devices in the [energy dashboard](/config/energy), only the household is computed.",
            "categories": "Which savings should be evaluated? (optional)",
        },
        "household": {
            "title": "Household",
            "description": "Optional. The standing charge is added to the grid costs. Cheap and expensive hours follow from your grid price on their own.",
        },
        "options": {
            "title": "What do you want to change?",
            "household": "Standing charge",
            "household_description": "A new standing charge applies from the next full hour.",
            "recompute": "Computes everything again with the current data: the household and all savings. For example after you corrected a wrong reading in the statistics. Your values stay as they are.",
        },
        "statistics": {
            "household": "Household",
            "other": "Other",
            "area_grid": "Grid",
            "area_solar": "Solar",
            "energy": "consumption",
            "solar": "solar power",
            "cost": "costs",
            "solar_cost": "solar power costs",
            "cheap": "cheap grid power",
            "cheap_cost": "cheap grid power costs",
            "expensive": "expensive grid power",
            "expensive_cost": "expensive grid power costs",
            "grid_cost": "Grid costs",
            "grid_import_cost": "Grid import costs",
            "grid_feed_in": "Feed-in compensation",
            "grid_standing_charge": "Standing charge",
            "grid_cheap": "Cheap grid import",
            "grid_cheap_cost": "Cheap grid import costs",
            "grid_expensive": "Expensive grid import",
            "grid_expensive_cost": "Expensive grid import costs",
            "grid_cheap_saving": "Tariff saving",
            "grid_hours": "Counted hours",
            "grid_cheap_hours": "Cheap hours",
            "grid_expensive_hours": "Expensive hours",
            "heat": "heat",
            "distance": "distance",
            "alternative_cost": "comparison costs",
            "solar_saving": "saving by solar power",
            "reimbursement": "reimbursement",
            "battery_saving": "battery saving",
            "bonus_saving": "self-consumption bonus",
            "saving": "saving",
        },
        "pv": {
            "description": "Counted from {since}, when Home Assistant's solar data begins. Production, feed-in, battery, and electricity prices come from the energy dashboard.",
            "no_export": "**The energy dashboard has no feed-in.** All solar power then counts as used in the house.",
        },
        "heat_pump": "Compares the heat pump with your former heating, if there was one.",
        "wallbox": "Compares the electric car with a combustion car, if you like. What is charged at the wallbox is measured.",
        "values": {
            "title": "Average since {since}",
            "gas": "For the time since {since}, Home Assistant does not know your gas prices. Enter averages. They also apply from now on, until you change them.",
            "oil": "For the time since {since}, Home Assistant does not know your heating oil prices. Enter averages. They also apply from now on, until you change them.",
            "lpg": "For the time since {since}, Home Assistant does not know your LPG prices. Enter averages. They also apply from now on, until you change them.",
            "pellets": "For the time since {since}, Home Assistant does not know your pellet prices. Enter averages. They also apply from now on, until you change them.",
            "district_heating": "For the time since {since}, Home Assistant does not know your district heating prices. Enter averages. They also apply from now on, until you change them.",
            "electric": "For the time since {since}, Home Assistant does not know your heating electricity prices. Enter averages. They also apply from now on, until you change them.",
            "none": "Without a former heating there is nothing to compare with, so there is no saving. Electricity Lens shows the heat pump's heat, COP, and heat price. The values apply since {since} and from now on, until you change them.",
            "wallbox": "For the time since {since}, Home Assistant knows neither fuel prices nor consumptions. Enter averages. They also apply from now on, until you change them.",
            "wallbox_none": "Without a comparison there is no saving, unless your employer reimburses the charging. Electricity Lens shows the charging costs, their mix, and the average price. A tariff of your own and a reimbursement apply since {since} and from now on, until you change them.",
        },
        "now": {
            "title": "Values from now on",
            "description": "New values apply from the next full hour. What was computed stays.",
        },
        "before": {
            "title": "Before the setup",
            "description": "Averages for {since} to {until}. If you change them, this period is computed again.",
        },
        "meters": {
            "title": "Meters and extra cost",
            "description": "Other meters or another former heating compute everything again. The extra cost applies at once.",
        },
        "investment": {"title": "Purchase cost"},
        "bonus": {
            "title": "Self-consumption bonus",
            "description": "Only for solar plants in Germany commissioned from 2009 to March 2012 (EEG 2009). Saving it computes everything again.",
        },
        "recompute": {
            "title": "Recompute",
            "pv": "Computes the solar saving again with the current data, for example after you corrected a wrong reading in the statistics. Your values stay as they are.",
            "heat_pump": "Computes the heat pump again with the current data, for example after you corrected a wrong reading in the statistics. Your values stay as they are.",
            "wallbox": "Computes the electric car again with the current data, for example after you corrected a wrong reading in the statistics. Your values stay as they are.",
        },
        "menu": {
            "title": "What do you want to change?",
            "now": "Values from now on",
            "before": "Averages before the setup",
            "meters": "Meters and extra cost",
            "investment": "Purchase cost",
            "bonus": "Self-consumption bonus",
            "recompute": "Recompute",
        },
        "fields": {
            "investment": (
                "Purchase cost (optional)",
                "For the payback. Of all solar panels in the energy dashboard, a balcony plant too",
            ),
            "battery_investment": (
                "Battery purchase cost (optional)",
                "For the battery's own payback. Solar's counts both, so leave the battery out above",
            ),
            "self_consumption_bonus": (
                "Self-consumption bonus per kWh (optional)",
                "Only for German plants under EEG 2009: what the grid operator pays per kWh used on site",
            ),
            "self_consumption_bonus_until": (
                "Paid until (optional)",
                "Its last day, usually 31 December of the 20th year after commissioning",
            ),
            "standing_charge": (
                "Standing charge per month (optional)",
                "As on the electricity bill; billed by the day, as suppliers do",
            ),
            "meters": (
                "Electricity consumption",
                "Total meter, or heating and hot water separately",
            ),
            "heat_meters": (
                "Produced heat (optional)",
                "Heat meters for the same parts as the electricity consumption, in the same order",
            ),
            "heating": (
                "Former heating",
                "None, as in a new build: no saving, but heat, COP, and heat price",
            ),
            "gas_price": ("Gas price", "Unit price on the gas bill"),
            "oil_price": ("Heating oil price", "Average price per litre"),
            "lpg_price": ("LPG price", "Average price per litre"),
            "pellets_price": ("Pellet price", "Average price per kilogram"),
            "district_heating_price": (
                "District heating price",
                "Unit price per kWh on the heating bill",
            ),
            "electric_price": (
                "Heating electricity price",
                "Unit price per kWh of the former heating tariff",
            ),
            "fuel_price": ("Fuel price", None),
            "scop": (
                "COP",
                "Estimates the heat from the electricity consumption",
            ),
            "tariff": (
                "Own electricity tariff (optional)",
                "Only with a separate heat pump tariff; otherwise the energy dashboard's price counts",
            ),
            "gas_price_entity": (
                "Gas price sensor (optional)",
                "Replaces the average from now on",
            ),
            "oil_price_entity": (
                "Heating oil price sensor (optional)",
                "Replaces the average from now on",
            ),
            "lpg_price_entity": (
                "LPG price sensor (optional)",
                "Replaces the average from now on",
            ),
            "pellets_price_entity": (
                "Pellet price sensor (optional)",
                "Replaces the average from now on",
            ),
            "district_heating_price_entity": (
                "District heating price sensor (optional)",
                "Replaces the average from now on",
            ),
            "electric_price_entity": (
                "Heating electricity price sensor (optional)",
                "Replaces the average from now on",
            ),
            "fuel_price_entity": (
                "Fuel price sensor (optional)",
                "Replaces the average from now on",
            ),
            "ev_consumption": (
                "Electric car consumption",
                "At the wallbox with charging losses, usually 10–15 % above the car's display. With several cars, their average.",
            ),
            "combustion_consumption": (
                "Combustion car consumption",
                "What a comparable combustion car would have used",
            ),
        },
        "overrides": {
            "heat_pump_investment": (
                "Extra cost (optional)",
                "Extra purchase cost over the former heating. For the payback.",
            ),
            "wallbox_investment": (
                "Extra cost (optional)",
                "Extra purchase cost over a combustion car. For the payback.",
            ),
            "wallbox_meters": ("Charging meters", "Wallbox or charging points"),
            "comparison": (
                "Compared with",
                "Nothing, as for a second car: no saving, but charging costs and mix",
            ),
            "wallbox_tariff": (
                "Own electricity tariff (optional)",
                "Only with a separate tariff for the car; otherwise the energy dashboard's price counts",
            ),
            "reimbursement": (
                "Reimbursement per kWh (optional)",
                "For a company car: what your employer pays per kWh charged at home",
            ),
            "scop_until": (
                "COP",
                "Estimates the heat until {heat_until}; there are no readings before",
            ),
            "scop_before": (
                "COP",
                "Estimates the heat where none was measured",
            ),
            "now_gas_price_entity": (
                "Gas price sensor (optional)",
                "Replaces the gas price",
            ),
            "now_oil_price_entity": (
                "Heating oil price sensor (optional)",
                "Replaces the heating oil price",
            ),
            "now_lpg_price_entity": (
                "LPG price sensor (optional)",
                "Replaces the LPG price",
            ),
            "now_pellets_price_entity": (
                "Pellet price sensor (optional)",
                "Replaces the pellet price",
            ),
            "now_district_heating_price_entity": (
                "District heating price sensor (optional)",
                "Replaces the district heating price",
            ),
            "now_electric_price_entity": (
                "Heating electricity price sensor (optional)",
                "Replaces the heating electricity price",
            ),
            "now_fuel_price_entity": (
                "Fuel price sensor (optional)",
                "Replaces the fuel price",
            ),
        },
        "heating": {
            "gas": "Gas",
            "oil": "Oil",
            "lpg": "LPG",
            "pellets": "Pellets",
            "district_heating": "District heating",
            "electric": "Electric heating",
            "none": "None (new build)",
        },
        "comparison": {"combustion": "Combustion car", "none": "Nothing"},
        "errors": {
            "meters_required": "Choose at least one meter.",
            "heating_required": "Choose the former heating.",
            "value_required": "Enter a value above 0.",
            "scop_range": "Enter a COP between 1 and 10.",
            "investment_without_comparison": "Without a comparison there is no saving to pay back an extra cost. Leave it empty.",
        },
        "aborts": {
            "no_energy_dashboard": "First set up the grid import with an electricity price in the [energy dashboard](/config/energy). Then you can add Electricity Lens.",
            "energy_interface": "The energy dashboard cannot be read. This version of Home Assistant is not supported yet; please look for an update of Electricity Lens.",
            "single_instance_allowed": "Electricity Lens is already set up. Add more on its integration page.",
            "already_configured": "This is already set up. You can change it with Reconfigure.",
            "not_available": "The energy dashboard does not provide the data for this. Solar needs solar production, heat pump and electric car need individual devices.",
            "values_from": "The new values apply from {time}.",
            "recomputing": "It is being computed again. This usually takes less than a minute.",
            "investment_saved": "Saved. The purchase cost applies at once.",
            "extra_cost_saved": "Saved. The extra cost applies at once.",
            "household_saved": "Saved. The standing charge applies from {time}.",
            "recomputing_all": "Everything is being computed again. With several years of data this can take a few minutes.",
        },
        "create_entry": 'The past is now being computed; with several years of data this can take a few minutes. Add the dashboard "Electricity Lens" under [Settings › Dashboards](/config/lovelace/dashboards) › "Add dashboard". Its cards are also under "Add card".',
        "devices": {"total": "Electricity Lens"},
        "entities": {
            "saving": "Saving",
            "payback": "Paid back",
            "saving_per_year": "Saving per year",
            "annual_return": "Return per year",
            "balance": "Balance",
            "forecast_rest_today": "Solar left today",
            "forecast_tomorrow": "Solar tomorrow",
        },
        "attributes": {
            "category": "Area",
            "calculating": "Calculating",
            "counting_since": "Counted since",
            "investment": "Investment",
            "balance": "Balance",
            "yearly_from": "Yearly figures from",
            "price": "Price",
            "heating": "Former heating",
            "heat_estimated": "Heat partly estimated",
        },
        "figure_attributes": {
            "payback": {"investment": "Investment", "years_left": "Years left"},
            "annual_return": {
                "surplus": "Beyond the investment",
                "surplus_percent": "Beyond the investment (percent)",
            },
            "balance": {
                "saved": "Saved",
                "invested": "Invested",
                "per_year": "Saving per year",
            },
        },
        "exceptions": {
            "energy_interface": "Cannot read the energy dashboard: {error}",
        },
        "issues": {
            "energy_interface": (
                "Electricity Lens cannot read the energy dashboard",
                "This version of Home Assistant stores the energy dashboard or its statistics in a way Electricity Lens does not understand. The savings are unavailable until Electricity Lens is updated.",
            ),
            "no_grid_price": (
                "Electricity Lens is missing the electricity price",
                "The energy dashboard has no grid import with an electricity price anymore. The savings keep their last values until it is set up again in the [energy dashboard](/config/energy).",
            ),
            "missing_meter": (
                "{category}: meter missing in the energy dashboard",
                "The energy dashboard no longer has: {meters}. {category} keeps its last figures until this is fixed. Add the meter back in the [energy dashboard](/config/energy), or choose other meters with Reconfigure on the integration page of Electricity Lens.",
            ),
            "missing_price_entity": (
                "{category}: price sensor missing",
                "The price sensor {entity} no longer exists. Until it is replaced, its last value counts. Choose another one, or none, under Reconfigure › Values from now on on the integration page of Electricity Lens.",
            ),
        },
    },
    "de": {
        "categories": {
            "pv": "PV-Anlage",
            "heat_pump": "Wärmepumpe",
            "wallbox": "E-Auto",
        },
        "add": {
            "pv": "PV-Anlage hinzufügen",
            "heat_pump": "Wärmepumpe hinzufügen",
            "wallbox": "E-Auto hinzufügen",
        },
        "overview": {
            "title": "Electricity Lens",
            "description": "Berechnet Verbrauch, Strommix und Kosten deines Haushalts und jedes Geräts. Wenn du möchtest, auch was PV-Anlage, Wärmepumpe und E-Auto gespart haben und wann sie sich bezahlt machen.\n\nAus deinem Energie-Dashboard:\n{grid} Netzbezug mit Strompreis\n{export} Einspeisung\n{compensation} Einspeisevergütung\n{has_solar} PV-Erzeugung: {solar} Quellen\n{battery} Batterie\n{has_devices} Einzelne Geräte: {devices}",
            "no_devices": "Für Wärmepumpe und E-Auto fehlen einzelne Geräte im [Energie-Dashboard](/config/energy).",
            "no_solar": "Für die PV-Anlage fehlt die PV-Erzeugung im [Energie-Dashboard](/config/energy).",
            "household_only": "Ohne PV-Erzeugung und einzelne Geräte im [Energie-Dashboard](/config/energy) wird nur der Haushalt berechnet.",
            "categories": "Welche Ersparnisse sollen ausgewertet werden? (optional)",
        },
        "household": {
            "title": "Haushalt",
            "description": "Optional. Der Grundpreis kommt zu den Netzkosten dazu. Günstige und teure Stunden ergeben sich von selbst aus deinem Netzpreis.",
        },
        "options": {
            "title": "Was möchtest du ändern?",
            "household": "Grundpreis",
            "household_description": "Ein neuer Grundpreis gilt ab der nächsten vollen Stunde.",
            "recompute": "Rechnet alles mit den aktuellen Messdaten neu: den Haushalt und alle Ersparnisse. Zum Beispiel nachdem du einen falschen Messwert in den Statistiken korrigiert hast. Deine Werte bleiben, wie sie sind.",
        },
        "statistics": {
            "household": "Haushalt",
            "other": "Sonstiges",
            "area_grid": "Netz",
            "area_solar": "PV",
            "energy": "Verbrauch",
            "solar": "PV-Strom",
            "cost": "Kosten",
            "solar_cost": "Kosten PV-Strom",
            "cheap": "günstiger Netzstrom",
            "cheap_cost": "Kosten günstiger Netzstrom",
            "expensive": "teurer Netzstrom",
            "expensive_cost": "Kosten teurer Netzstrom",
            "grid_cost": "Netzkosten",
            "grid_import_cost": "Kosten Netzbezug",
            "grid_feed_in": "Einspeisevergütung",
            "grid_standing_charge": "Grundpreis",
            "grid_cheap": "Günstiger Netzbezug",
            "grid_cheap_cost": "Kosten günstiger Netzbezug",
            "grid_expensive": "Teurer Netzbezug",
            "grid_expensive_cost": "Kosten teurer Netzbezug",
            "grid_cheap_saving": "Tarifersparnis",
            "grid_hours": "Gezählte Stunden",
            "grid_cheap_hours": "Günstige Stunden",
            "grid_expensive_hours": "Teure Stunden",
            "heat": "Wärme",
            "distance": "Strecke",
            "alternative_cost": "Vergleichskosten",
            "solar_saving": "Ersparnis durch PV-Strom",
            "reimbursement": "Erstattung",
            "battery_saving": "Batterie-Ersparnis",
            "bonus_saving": "Eigenverbrauchsvergütung",
            "saving": "Ersparnis",
        },
        "pv": {
            "description": "Gerechnet wird ab dem {since}, seitdem hat Home Assistant PV-Daten. Erzeugung, Einspeisung, Batterie und Strompreise kommen aus dem Energie-Dashboard.",
            "no_export": "**Im Energie-Dashboard ist keine Einspeisung erfasst.** Dann zählt der ganze PV-Strom als selbst verbraucht.",
        },
        "heat_pump": "Vergleicht die Wärmepumpe mit deiner früheren Heizung, falls es eine gab.",
        "wallbox": "Vergleicht das E-Auto mit einem Verbrenner, wenn du möchtest. Gemessen wird, was an der Wallbox geladen wird.",
        "values": {
            "title": "Durchschnitt seit {since}",
            "gas": "Für die Zeit seit dem {since} kennt Home Assistant deine Gaspreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst.",
            "oil": "Für die Zeit seit dem {since} kennt Home Assistant deine Heizölpreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst.",
            "lpg": "Für die Zeit seit dem {since} kennt Home Assistant deine Flüssiggaspreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst.",
            "pellets": "Für die Zeit seit dem {since} kennt Home Assistant deine Pelletpreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst.",
            "district_heating": "Für die Zeit seit dem {since} kennt Home Assistant deine Fernwärmepreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst.",
            "electric": "Für die Zeit seit dem {since} kennt Home Assistant deine Heizstrompreise nicht. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst.",
            "none": "Ohne frühere Heizung gibt es keinen Vergleich und damit keine Ersparnis. Electricity Lens zeigt Wärme, COP und Wärmepreis der Wärmepumpe. Die Werte gelten seit dem {since} und ab jetzt, bis du sie änderst.",
            "wallbox": "Für die Zeit seit dem {since} kennt Home Assistant weder Spritpreise noch Verbräuche. Trage Durchschnittswerte ein. Sie gelten auch ab jetzt, bis du sie änderst.",
            "wallbox_none": "Ohne Vergleich gibt es keine Ersparnis, außer der Arbeitgeber erstattet das Laden. Electricity Lens zeigt Ladekosten, Strommix und Durchschnittspreis. Ein eigener Tarif und eine Erstattung gelten seit dem {since} und ab jetzt, bis du sie änderst.",
        },
        "now": {
            "title": "Werte ab jetzt",
            "description": "Neue Werte gelten ab der nächsten vollen Stunde. Bisher Berechnetes bleibt.",
        },
        "before": {
            "title": "Vor der Einrichtung",
            "description": "Durchschnittswerte für den {since} bis {until}. Änderst du sie, wird dieser Zeitraum neu berechnet.",
        },
        "meters": {
            "title": "Zähler und Mehrkosten",
            "description": "Andere Zähler oder eine andere frühere Heizung berechnen alles neu. Mehrkosten gelten sofort.",
        },
        "investment": {"title": "Anschaffungskosten"},
        "bonus": {
            "title": "Eigenverbrauchsvergütung",
            "description": "Nur für PV-Anlagen in Deutschland mit Inbetriebnahme von 2009 bis März 2012 (EEG 2009). Beim Speichern wird alles neu berechnet.",
        },
        "recompute": {
            "title": "Neu berechnen",
            "pv": "Rechnet die PV-Anlage mit den aktuellen Messdaten neu, zum Beispiel nachdem du einen falschen Messwert in den Statistiken korrigiert hast. Deine Werte bleiben, wie sie sind.",
            "heat_pump": "Rechnet die Wärmepumpe mit den aktuellen Messdaten neu, zum Beispiel nachdem du einen falschen Messwert in den Statistiken korrigiert hast. Deine Werte bleiben, wie sie sind.",
            "wallbox": "Rechnet das E-Auto mit den aktuellen Messdaten neu, zum Beispiel nachdem du einen falschen Messwert in den Statistiken korrigiert hast. Deine Werte bleiben, wie sie sind.",
        },
        "menu": {
            "title": "Was möchtest du ändern?",
            "now": "Werte ab jetzt",
            "before": "Durchschnittswerte vor der Einrichtung",
            "meters": "Zähler und Mehrkosten",
            "investment": "Anschaffungskosten",
            "bonus": "Eigenverbrauchsvergütung",
            "recompute": "Neu berechnen",
        },
        "fields": {
            "investment": (
                "Anschaffungskosten (optional)",
                "Für die Amortisation. Aller PV-Anlagen im Energie-Dashboard, auch eines Balkonkraftwerks",
            ),
            "battery_investment": (
                "Anschaffungskosten der Batterie (optional)",
                "Für die eigene Amortisation der Batterie. Die der PV-Anlage zählt beides, also oben ohne Batterie",
            ),
            "self_consumption_bonus": (
                "Eigenverbrauchsvergütung pro kWh (optional)",
                "Nur für Anlagen nach EEG 2009: was der Netzbetreiber je selbst verbrauchter kWh zahlt",
            ),
            "self_consumption_bonus_until": (
                "Gezahlt bis (optional)",
                "Der letzte Tag, meist der 31.12. im 20. Jahr nach der Inbetriebnahme",
            ),
            "standing_charge": (
                "Grundpreis pro Monat (optional)",
                "Laut Stromrechnung; wird tagesgenau berechnet, wie beim Versorger",
            ),
            "meters": (
                "Stromverbrauch",
                "Gesamtzähler, oder Heizung und Warmwasser einzeln",
            ),
            "heat_meters": (
                "Erzeugte Wärme (optional)",
                "Wärmemengenzähler für dieselben Teile wie der Stromverbrauch, in derselben Reihenfolge",
            ),
            "heating": (
                "Frühere Heizung",
                "Keine, etwa im Neubau: keine Ersparnis, aber Wärme, COP und Wärmepreis",
            ),
            "gas_price": ("Gaspreis", "Arbeitspreis laut Gasrechnung"),
            "oil_price": ("Heizölpreis", "Durchschnittlicher Literpreis"),
            "lpg_price": ("Flüssiggaspreis", "Durchschnittlicher Literpreis"),
            "pellets_price": ("Pelletpreis", "Durchschnittlicher Preis pro Kilogramm"),
            "district_heating_price": (
                "Fernwärmepreis",
                "Arbeitspreis pro kWh laut Wärmeabrechnung",
            ),
            "electric_price": (
                "Heizstrompreis",
                "Arbeitspreis pro kWh des früheren Heizstromtarifs",
            ),
            "fuel_price": ("Spritpreis", None),
            "scop": (
                "COP",
                "Schätzt die Wärme aus dem Stromverbrauch",
            ),
            "tariff": (
                "Eigener Stromtarif (optional)",
                "Nur bei eigenem Wärmepumpentarif, sonst gilt der Preis aus dem Energie-Dashboard",
            ),
            "gas_price_entity": (
                "Gaspreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "oil_price_entity": (
                "Heizölpreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "lpg_price_entity": (
                "Flüssiggaspreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "pellets_price_entity": (
                "Pelletpreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "district_heating_price_entity": (
                "Fernwärmepreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "electric_price_entity": (
                "Heizstrompreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "fuel_price_entity": (
                "Spritpreis-Sensor (optional)",
                "Ersetzt den Durchschnitt ab jetzt",
            ),
            "ev_consumption": (
                "Verbrauch E-Auto",
                "Ab Wallbox mit Ladeverlusten, meist 10–15 % über der Anzeige im Auto. Bei mehreren Autos der Durchschnitt.",
            ),
            "combustion_consumption": (
                "Verbrauch Verbrenner",
                "Was ein vergleichbarer Verbrenner gebraucht hätte",
            ),
        },
        "overrides": {
            "heat_pump_investment": (
                "Mehrkosten (optional)",
                "Mehrkosten der Anschaffung gegenüber der früheren Heizung. Für die Amortisation.",
            ),
            "wallbox_investment": (
                "Mehrkosten (optional)",
                "Mehrkosten der Anschaffung gegenüber einem Verbrenner. Für die Amortisation.",
            ),
            "wallbox_meters": ("Ladezähler", "Wallbox oder Ladepunkte"),
            "comparison": (
                "Verglichen mit",
                "Nichts, etwa bei einem Zweitwagen: keine Ersparnis, aber Ladekosten und Strommix",
            ),
            "wallbox_tariff": (
                "Eigener Stromtarif (optional)",
                "Nur bei eigenem Autostromtarif, sonst gilt der Preis aus dem Energie-Dashboard",
            ),
            "reimbursement": (
                "Erstattung pro kWh (optional)",
                "Beim Dienstwagen: was der Arbeitgeber je zu Hause geladener kWh zahlt",
            ),
            "scop_until": (
                "COP",
                "Schätzt die Wärme bis {heat_until}, dafür fehlen Messwerte",
            ),
            "scop_before": (
                "COP",
                "Schätzt die Wärme, wo keine gemessen wurde",
            ),
            "now_gas_price_entity": (
                "Gaspreis-Sensor (optional)",
                "Ersetzt den Gaspreis",
            ),
            "now_oil_price_entity": (
                "Heizölpreis-Sensor (optional)",
                "Ersetzt den Heizölpreis",
            ),
            "now_lpg_price_entity": (
                "Flüssiggaspreis-Sensor (optional)",
                "Ersetzt den Flüssiggaspreis",
            ),
            "now_pellets_price_entity": (
                "Pelletpreis-Sensor (optional)",
                "Ersetzt den Pelletpreis",
            ),
            "now_district_heating_price_entity": (
                "Fernwärmepreis-Sensor (optional)",
                "Ersetzt den Fernwärmepreis",
            ),
            "now_electric_price_entity": (
                "Heizstrompreis-Sensor (optional)",
                "Ersetzt den Heizstrompreis",
            ),
            "now_fuel_price_entity": (
                "Spritpreis-Sensor (optional)",
                "Ersetzt den Spritpreis",
            ),
        },
        "heating": {
            "gas": "Gas",
            "oil": "Öl",
            "lpg": "Flüssiggas",
            "pellets": "Pellets",
            "district_heating": "Fernwärme",
            "electric": "Stromheizung",
            "none": "Keine (Neubau)",
        },
        "comparison": {"combustion": "Verbrenner", "none": "Nichts"},
        "errors": {
            "meters_required": "Wähle mindestens einen Zähler.",
            "heating_required": "Wähle die frühere Heizung.",
            "value_required": "Gib einen Wert über 0 an.",
            "scop_range": "Gib einen COP zwischen 1 und 10 an.",
            "investment_without_comparison": "Ohne Vergleich gibt es keine Ersparnis, die Mehrkosten zurückzahlt. Lass das Feld leer.",
        },
        "aborts": {
            "no_energy_dashboard": "Richte zuerst im [Energie-Dashboard](/config/energy) den Netzbezug mit Strompreis ein. Danach kannst du Electricity Lens hinzufügen.",
            "energy_interface": "Das Energie-Dashboard lässt sich nicht lesen. Diese Version von Home Assistant wird noch nicht unterstützt; bitte sieh nach, ob es ein Update von Electricity Lens gibt.",
            "single_instance_allowed": "Electricity Lens ist schon eingerichtet. Weitere Auswertungen fügst du auf der Integrationsseite hinzu.",
            "already_configured": "Das ist schon eingerichtet. Ändern kannst du es über »Neu konfigurieren«.",
            "not_available": "Das Energie-Dashboard liefert die Daten dafür nicht. Die PV-Anlage braucht die PV-Erzeugung, Wärmepumpe und E-Auto brauchen einzelne Geräte.",
            "values_from": "Die neuen Werte gelten ab {time} Uhr.",
            "recomputing": "Wird neu berechnet. Das dauert meist unter einer Minute.",
            "investment_saved": "Gespeichert. Die Anschaffungskosten gelten sofort.",
            "extra_cost_saved": "Gespeichert. Die Mehrkosten gelten sofort.",
            "household_saved": "Gespeichert. Der Grundpreis gilt ab {time} Uhr.",
            "recomputing_all": "Alles wird neu berechnet. Bei mehreren Jahren an Daten kann das ein paar Minuten dauern.",
        },
        "create_entry": "Die Vergangenheit wird jetzt nachgerechnet, bei mehreren Jahren an Daten kann das ein paar Minuten dauern. Das Dashboard »Electricity Lens« fügst du unter [Einstellungen › Dashboards](/config/lovelace/dashboards) › »Dashboard hinzufügen« hinzu. Seine Karten findest du auch unter »Karte hinzufügen«.",
        "devices": {"total": "Electricity Lens"},
        "entities": {
            "saving": "Ersparnis",
            "payback": "Amortisiert",
            "saving_per_year": "Ersparnis pro Jahr",
            "annual_return": "Rendite pro Jahr",
            "balance": "Bilanz",
            "forecast_rest_today": "PV heute noch",
            "forecast_tomorrow": "PV morgen",
        },
        "attributes": {
            "category": "Bereich",
            "calculating": "Wird berechnet",
            "counting_since": "Gezählt seit",
            "investment": "Investition",
            "balance": "Bilanz",
            "yearly_from": "Jahreswerte ab",
            "price": "Preis",
            "heating": "Frühere Heizung",
            "heat_estimated": "Wärme teilweise geschätzt",
        },
        "figure_attributes": {
            "payback": {"investment": "Investition", "years_left": "Restliche Jahre"},
            "annual_return": {
                "surplus": "Über die Investition hinaus",
                "surplus_percent": "Über die Investition hinaus (Prozent)",
            },
            "balance": {
                "saved": "Gespart",
                "invested": "Investiert",
                "per_year": "Ersparnis pro Jahr",
            },
        },
        "exceptions": {
            "energy_interface": "Das Energie-Dashboard kann nicht gelesen werden: {error}",
        },
        "issues": {
            "energy_interface": (
                "Electricity Lens kann das Energie-Dashboard nicht lesen",
                "Diese Home-Assistant-Version speichert das Energie-Dashboard oder seine Statistiken so, wie Electricity Lens es nicht versteht. Die Ersparnisse sind nicht verfügbar, bis Electricity Lens aktualisiert ist.",
            ),
            "no_grid_price": (
                "Electricity Lens fehlt der Strompreis",
                "Im Energie-Dashboard gibt es keinen Netzbezug mit Strompreis mehr. Die Ersparnisse behalten ihre letzten Werte, bis er im [Energie-Dashboard](/config/energy) wieder eingerichtet ist.",
            ),
            "missing_meter": (
                "{category}: Zähler fehlt im Energie-Dashboard",
                "Im Energie-Dashboard fehlt: {meters}. {category} behält die letzten Werte, bis das behoben ist. Trag den Zähler im [Energie-Dashboard](/config/energy) wieder ein, oder wähle mit »Neu konfigurieren« auf der Integrationsseite von Electricity Lens andere Zähler.",
            ),
            "missing_price_entity": (
                "{category}: Preis-Sensor fehlt",
                "Den Preis-Sensor {entity} gibt es nicht mehr. Bis er ersetzt ist, gilt sein letzter Wert. Wähle auf der Integrationsseite von Electricity Lens unter »Neu konfigurieren › Werte ab jetzt« einen anderen oder keinen.",
            ),
        },
    },
    "it": {
        "categories": {
            "pv": "Solare",
            "heat_pump": "Pompa di calore",
            "wallbox": "Auto elettrica",
        },
        "add": {
            "pv": "Aggiungi solare",
            "heat_pump": "Aggiungi pompa di calore",
            "wallbox": "Aggiungi auto elettrica",
        },
        "overview": {
            "title": "Electricity Lens",
            "description": "Calcola consumo, mix elettrico e costi della casa e di ogni dispositivo. Se vuoi, anche quanto hanno fatto risparmiare pannelli solari, pompa di calore e auto elettrica, e quando si ripagano.\n\nDalla tua plancia energetica:\n{grid} Prelievo dalla rete con prezzo dell'elettricità\n{export} Immissione\n{compensation} Compenso di immissione\n{has_solar} Produzione solare: {solar} fonti\n{battery} Batteria\n{has_devices} Singoli dispositivi: {devices}",
            "no_devices": "Pompa di calore e auto elettrica richiedono singoli dispositivi nella [plancia energetica](/config/energy).",
            "no_solar": "Il solare richiede la produzione solare nella [plancia energetica](/config/energy).",
            "household_only": "Senza produzione solare e singoli dispositivi nella [plancia energetica](/config/energy) si calcola solo la casa.",
            "categories": "Quali risparmi vuoi valutare? (facoltativo)",
        },
        "household": {
            "title": "Casa",
            "description": "Facoltativo. La quota fissa si aggiunge ai costi della rete. Le ore economiche e care si ricavano da sole dal tuo prezzo della rete.",
        },
        "options": {
            "title": "Cosa vuoi cambiare?",
            "household": "Quota fissa",
            "household_description": "Una nuova quota fissa vale dalla prossima ora piena.",
            "recompute": "Ricalcola tutto con i dati attuali: la casa e tutti i risparmi. Per esempio dopo aver corretto una lettura sbagliata nelle statistiche. I tuoi valori restano come sono.",
        },
        "statistics": {
            "household": "Casa",
            "other": "Altro",
            "area_grid": "Rete",
            "area_solar": "Solare",
            "energy": "consumo",
            "solar": "energia solare",
            "cost": "costi",
            "solar_cost": "costi dell'energia solare",
            "cheap": "rete scontata",
            "cheap_cost": "costi della rete scontata",
            "expensive": "rete cara",
            "expensive_cost": "costi della rete cara",
            "grid_cost": "Costi della rete",
            "grid_import_cost": "Costi del prelievo",
            "grid_feed_in": "Compenso di immissione",
            "grid_standing_charge": "Quota fissa",
            "grid_cheap": "Prelievo scontato",
            "grid_cheap_cost": "Costi del prelievo scontato",
            "grid_expensive": "Prelievo caro",
            "grid_expensive_cost": "Costi del prelievo caro",
            "grid_cheap_saving": "Risparmio sulla tariffa",
            "grid_hours": "Ore contate",
            "grid_cheap_hours": "Ore economiche",
            "grid_expensive_hours": "Ore care",
            "heat": "calore",
            "distance": "distanza",
            "alternative_cost": "costi di confronto",
            "solar_saving": "risparmio dal solare",
            "reimbursement": "rimborso",
            "battery_saving": "risparmio della batteria",
            "bonus_saving": "bonus di autoconsumo",
            "saving": "risparmio",
        },
        "pv": {
            "description": "Contato dal {since}, quando iniziano i dati solari di Home Assistant. Produzione, immissione, batteria e prezzi dell'elettricità vengono dalla plancia energetica.",
            "no_export": "**La plancia energetica non ha immissione.** Tutta l'energia solare conta allora come usata in casa.",
        },
        "heat_pump": "Confronta la pompa di calore con il riscaldamento precedente, se c'era.",
        "wallbox": "Confronta l'auto elettrica con un'auto a combustione, se vuoi. Si misura quello che si carica alla wallbox.",
        "values": {
            "title": "Media dal {since}",
            "gas": "Per il periodo dal {since} Home Assistant non conosce i tuoi prezzi del gas. Inserisci delle medie. Valgono anche da ora in poi, finché non le cambi.",
            "oil": "Per il periodo dal {since} Home Assistant non conosce i tuoi prezzi del gasolio da riscaldamento. Inserisci delle medie. Valgono anche da ora in poi, finché non le cambi.",
            "lpg": "Per il periodo dal {since} Home Assistant non conosce i tuoi prezzi del GPL. Inserisci delle medie. Valgono anche da ora in poi, finché non le cambi.",
            "pellets": "Per il periodo dal {since} Home Assistant non conosce i tuoi prezzi del pellet. Inserisci delle medie. Valgono anche da ora in poi, finché non le cambi.",
            "district_heating": "Per il periodo dal {since} Home Assistant non conosce i tuoi prezzi del teleriscaldamento. Inserisci delle medie. Valgono anche da ora in poi, finché non le cambi.",
            "electric": "Per il periodo dal {since} Home Assistant non conosce i tuoi prezzi dell'elettricità per il riscaldamento. Inserisci delle medie. Valgono anche da ora in poi, finché non le cambi.",
            "none": "Senza un riscaldamento precedente non c'è niente da confrontare, quindi nessun risparmio. Electricity Lens mostra calore, COP e prezzo del calore della pompa di calore. I valori valgono dal {since} e da ora in poi, finché non li cambi.",
            "wallbox": "Per il periodo dal {since} Home Assistant non conosce né i prezzi del carburante né i consumi. Inserisci delle medie. Valgono anche da ora in poi, finché non le cambi.",
            "wallbox_none": "Senza un confronto non c'è risparmio, a meno che il datore di lavoro non rimborsi la ricarica. Electricity Lens mostra i costi di ricarica, il loro mix e il prezzo medio. Una tariffa tua e un rimborso valgono dal {since} e da ora in poi, finché non li cambi.",
        },
        "now": {
            "title": "Valori da ora in poi",
            "description": "I nuovi valori valgono dalla prossima ora piena. Quello che è già calcolato resta.",
        },
        "before": {
            "title": "Prima della configurazione",
            "description": "Medie dal {since} al {until}. Se le cambi, questo periodo si ricalcola.",
        },
        "meters": {
            "title": "Contatori e costo in più",
            "description": "Altri contatori o un altro riscaldamento precedente ricalcolano tutto. Il costo in più vale subito.",
        },
        "investment": {"title": "Costo d'acquisto"},
        "bonus": {
            "title": "Bonus di autoconsumo",
            "description": "Solo per impianti solari in Germania messi in funzione dal 2009 a marzo 2012 (EEG 2009). Salvarlo ricalcola tutto.",
        },
        "recompute": {
            "title": "Ricalcola",
            "pv": "Ricalcola il risparmio del solare con i dati attuali, per esempio dopo aver corretto una lettura sbagliata nelle statistiche. I tuoi valori restano come sono.",
            "heat_pump": "Ricalcola la pompa di calore con i dati attuali, per esempio dopo aver corretto una lettura sbagliata nelle statistiche. I tuoi valori restano come sono.",
            "wallbox": "Ricalcola l'auto elettrica con i dati attuali, per esempio dopo aver corretto una lettura sbagliata nelle statistiche. I tuoi valori restano come sono.",
        },
        "menu": {
            "title": "Cosa vuoi cambiare?",
            "now": "Valori da ora in poi",
            "before": "Medie prima della configurazione",
            "meters": "Contatori e costo in più",
            "investment": "Costo d'acquisto",
            "bonus": "Bonus di autoconsumo",
            "recompute": "Ricalcola",
        },
        "fields": {
            "investment": (
                "Costo d'acquisto (facoltativo)",
                "Per il rientro. Di tutti i pannelli solari nella plancia energetica, anche di un impianto da balcone",
            ),
            "battery_investment": (
                "Costo d'acquisto della batteria (facoltativo)",
                "Per il rientro della sola batteria. Quello del solare li conta entrambi, quindi lascia fuori la batteria qui sopra",
            ),
            "self_consumption_bonus": (
                "Bonus di autoconsumo per kWh (facoltativo)",
                "Solo per impianti tedeschi con EEG 2009: quanto paga il gestore di rete per ogni kWh usato in casa",
            ),
            "self_consumption_bonus_until": (
                "Pagato fino al (facoltativo)",
                "L'ultimo giorno, di solito il 31 dicembre del 20° anno dalla messa in funzione",
            ),
            "standing_charge": (
                "Quota fissa al mese (facoltativo)",
                "Come in bolletta; addebitata a giorni, come fanno i fornitori",
            ),
            "meters": (
                "Consumo elettrico",
                "Contatore totale, oppure riscaldamento e acqua calda separati",
            ),
            "heat_meters": (
                "Calore prodotto (facoltativo)",
                "Contatori di calore per le stesse parti del consumo elettrico, nello stesso ordine",
            ),
            "heating": (
                "Riscaldamento precedente",
                "Nessuno, come in una casa nuova: nessun risparmio, ma calore, COP e prezzo del calore",
            ),
            "gas_price": ("Prezzo del gas", "Prezzo unitario nella bolletta del gas"),
            "oil_price": ("Prezzo del gasolio", "Prezzo medio al litro"),
            "lpg_price": ("Prezzo del GPL", "Prezzo medio al litro"),
            "pellets_price": ("Prezzo del pellet", "Prezzo medio al chilogrammo"),
            "district_heating_price": (
                "Prezzo del teleriscaldamento",
                "Prezzo unitario per kWh nella bolletta del riscaldamento",
            ),
            "electric_price": (
                "Prezzo dell'elettricità per il riscaldamento",
                "Prezzo unitario per kWh della tariffa del riscaldamento precedente",
            ),
            "fuel_price": ("Prezzo del carburante", None),
            "scop": (
                "COP",
                "Stima il calore dal consumo elettrico",
            ),
            "tariff": (
                "Tariffa elettrica propria (facoltativo)",
                "Solo con una tariffa separata per la pompa di calore; altrimenti vale il prezzo della plancia energetica",
            ),
            "gas_price_entity": (
                "Sensore del prezzo del gas (facoltativo)",
                "Sostituisce la media da ora in poi",
            ),
            "oil_price_entity": (
                "Sensore del prezzo del gasolio (facoltativo)",
                "Sostituisce la media da ora in poi",
            ),
            "lpg_price_entity": (
                "Sensore del prezzo del GPL (facoltativo)",
                "Sostituisce la media da ora in poi",
            ),
            "pellets_price_entity": (
                "Sensore del prezzo del pellet (facoltativo)",
                "Sostituisce la media da ora in poi",
            ),
            "district_heating_price_entity": (
                "Sensore del prezzo del teleriscaldamento (facoltativo)",
                "Sostituisce la media da ora in poi",
            ),
            "electric_price_entity": (
                "Sensore del prezzo dell'elettricità per il riscaldamento (facoltativo)",
                "Sostituisce la media da ora in poi",
            ),
            "fuel_price_entity": (
                "Sensore del prezzo del carburante (facoltativo)",
                "Sostituisce la media da ora in poi",
            ),
            "ev_consumption": (
                "Consumo dell'auto elettrica",
                "Alla wallbox con le perdite di ricarica, di solito il 10–15 % in più di quanto mostra l'auto. Con più auto, la loro media.",
            ),
            "combustion_consumption": (
                "Consumo dell'auto a combustione",
                "Quanto avrebbe consumato un'auto a combustione paragonabile",
            ),
        },
        "overrides": {
            "heat_pump_investment": (
                "Costo in più (facoltativo)",
                "Costo d'acquisto in più rispetto al riscaldamento precedente. Per il rientro.",
            ),
            "wallbox_investment": (
                "Costo in più (facoltativo)",
                "Costo d'acquisto in più rispetto a un'auto a combustione. Per il rientro.",
            ),
            "wallbox_meters": ("Contatori di ricarica", "Wallbox o punti di ricarica"),
            "comparison": (
                "Confrontata con",
                "Niente, come per una seconda auto: nessun risparmio, ma costi di ricarica e mix",
            ),
            "wallbox_tariff": (
                "Tariffa elettrica propria (facoltativo)",
                "Solo con una tariffa separata per l'auto; altrimenti vale il prezzo della plancia energetica",
            ),
            "reimbursement": (
                "Rimborso per kWh (facoltativo)",
                "Per un'auto aziendale: quanto paga il datore di lavoro per ogni kWh caricato a casa",
            ),
            "scop_until": (
                "COP",
                "Stima il calore fino al {heat_until}; prima non ci sono letture",
            ),
            "scop_before": (
                "COP",
                "Stima il calore dove non è stato misurato",
            ),
            "now_gas_price_entity": (
                "Sensore del prezzo del gas (facoltativo)",
                "Sostituisce il prezzo del gas",
            ),
            "now_oil_price_entity": (
                "Sensore del prezzo del gasolio (facoltativo)",
                "Sostituisce il prezzo del gasolio",
            ),
            "now_lpg_price_entity": (
                "Sensore del prezzo del GPL (facoltativo)",
                "Sostituisce il prezzo del GPL",
            ),
            "now_pellets_price_entity": (
                "Sensore del prezzo del pellet (facoltativo)",
                "Sostituisce il prezzo del pellet",
            ),
            "now_district_heating_price_entity": (
                "Sensore del prezzo del teleriscaldamento (facoltativo)",
                "Sostituisce il prezzo del teleriscaldamento",
            ),
            "now_electric_price_entity": (
                "Sensore del prezzo dell'elettricità per il riscaldamento (facoltativo)",
                "Sostituisce il prezzo dell'elettricità per il riscaldamento",
            ),
            "now_fuel_price_entity": (
                "Sensore del prezzo del carburante (facoltativo)",
                "Sostituisce il prezzo del carburante",
            ),
        },
        "heating": {
            "gas": "Gas",
            "oil": "Gasolio",
            "lpg": "GPL",
            "pellets": "Pellet",
            "district_heating": "Teleriscaldamento",
            "electric": "Riscaldamento elettrico",
            "none": "Nessuno (casa nuova)",
        },
        "comparison": {"combustion": "Auto a combustione", "none": "Niente"},
        "errors": {
            "meters_required": "Scegli almeno un contatore.",
            "heating_required": "Scegli il riscaldamento precedente.",
            "value_required": "Inserisci un valore maggiore di 0.",
            "scop_range": "Inserisci un COP fra 1 e 10.",
            "investment_without_comparison": "Senza un confronto non c'è un risparmio che ripaghi un costo in più. Lascia il campo vuoto.",
        },
        "aborts": {
            "no_energy_dashboard": "Prima configura il prelievo dalla rete con un prezzo dell'elettricità nella [plancia energetica](/config/energy). Poi puoi aggiungere Electricity Lens.",
            "energy_interface": "Non si riesce a leggere la plancia energetica. Questa versione di Home Assistant non è ancora supportata; cerca un aggiornamento di Electricity Lens.",
            "single_instance_allowed": "Electricity Lens è già configurata. Aggiungi il resto dalla sua pagina dell'integrazione.",
            "already_configured": "È già configurato. Puoi cambiarlo con Riconfigura.",
            "not_available": "La plancia energetica non fornisce i dati per questo. Il solare richiede la produzione solare, pompa di calore e auto elettrica richiedono singoli dispositivi.",
            "values_from": "I nuovi valori valgono dalle {time}.",
            "recomputing": "Il ricalcolo è in corso. Di solito richiede meno di un minuto.",
            "investment_saved": "Salvato. Il costo d'acquisto vale subito.",
            "extra_cost_saved": "Salvato. Il costo in più vale subito.",
            "household_saved": "Salvato. La quota fissa vale dalle {time}.",
            "recomputing_all": "Si ricalcola tutto. Con diversi anni di dati può richiedere qualche minuto.",
        },
        "create_entry": 'Ora si calcola il passato; con diversi anni di dati può richiedere qualche minuto. Aggiungi la plancia "Electricity Lens" da [Impostazioni › Plance](/config/lovelace/dashboards) › "Aggiungi plancia". Le sue schede sono anche in "Aggiungi scheda".',
        "devices": {"total": "Electricity Lens"},
        "entities": {
            "saving": "Risparmio",
            "payback": "Rientrato",
            "saving_per_year": "Risparmio annuo",
            "annual_return": "Rendimento annuo",
            "balance": "Saldo",
            "forecast_rest_today": "Solare rimanente oggi",
            "forecast_tomorrow": "Solare domani",
        },
        "attributes": {
            "category": "Area",
            "calculating": "In calcolo",
            "counting_since": "Contato dal",
            "investment": "Investimento",
            "balance": "Saldo",
            "yearly_from": "Cifre annue dal",
            "price": "Prezzo",
            "heating": "Riscaldamento precedente",
            "heat_estimated": "Calore in parte stimato",
        },
        "figure_attributes": {
            "payback": {"investment": "Investimento", "years_left": "Anni rimanenti"},
            "annual_return": {
                "surplus": "Oltre l'investimento",
                "surplus_percent": "Oltre l'investimento (percentuale)",
            },
            "balance": {
                "saved": "Risparmiato",
                "invested": "Investito",
                "per_year": "Risparmio annuo",
            },
        },
        "exceptions": {
            "energy_interface": "Impossibile leggere la plancia energetica: {error}",
        },
        "issues": {
            "energy_interface": (
                "Electricity Lens non riesce a leggere la plancia energetica",
                "Questa versione di Home Assistant salva la plancia energetica o le sue statistiche in un modo che Electricity Lens non capisce. I risparmi non sono disponibili finché Electricity Lens non viene aggiornata.",
            ),
            "no_grid_price": (
                "A Electricity Lens manca il prezzo dell'elettricità",
                "La plancia energetica non ha più un prelievo dalla rete con prezzo dell'elettricità. I risparmi tengono gli ultimi valori finché non lo configuri di nuovo nella [plancia energetica](/config/energy).",
            ),
            "missing_meter": (
                "{category}: contatore mancante nella plancia energetica",
                "Nella plancia energetica non c'è più: {meters}. {category} tiene le ultime cifre finché non si risolve. Aggiungi di nuovo il contatore nella [plancia energetica](/config/energy), oppure scegli altri contatori con Riconfigura nella pagina dell'integrazione di Electricity Lens.",
            ),
            "missing_price_entity": (
                "{category}: sensore del prezzo mancante",
                "Il sensore del prezzo {entity} non esiste più. Finché non lo sostituisci, vale il suo ultimo valore. Scegline un altro, o nessuno, da Riconfigura › Valori da ora in poi nella pagina dell'integrazione di Electricity Lens.",
            ),
        },
    },
}


def fields(
    t: dict[str, Any], keys: list[str], overrides: dict[str, str] | None = None
) -> dict[str, Any]:
    """Return the labels and hints of these fields.

    overrides maps a field to another entry of "overrides" whose texts it uses.
    """
    overrides = overrides or {}
    data: dict[str, str] = {}
    hints: dict[str, str] = {}
    for key in keys:
        name, hint = (
            t["overrides"][overrides[key]] if key in overrides else t["fields"][key]
        )
        data[key] = name
        if hint:
            hints[key] = hint
    result: dict[str, Any] = {"data": data}
    if hints:
        result["data_description"] = hints
    return result


def form(title: str, description: str | None, block: dict[str, Any]) -> dict[str, Any]:
    """Return one step."""
    step: dict[str, Any] = {"title": title}
    if description:
        step["description"] = description
    return {**step, **block}


def overview_steps(t: dict[str, Any]) -> dict[str, Any]:
    """Return the overview and its variants that name what is missing."""
    o = t["overview"]
    block = {"data": {"categories": o["categories"]}}
    return {
        "user": form(o["title"], o["description"], block),
        "user_no_devices": form(
            o["title"], f"{o['description']}\n\n{o['no_devices']}", block
        ),
        "user_no_solar": form(
            o["title"], f"{o['description']}\n\n{o['no_solar']}", block
        ),
        "user_household_only": form(
            o["title"], f"{o['description']}\n\n{o['household_only']}", {}
        ),
    }


def household_step(t: dict[str, Any], title: str, description: str) -> dict[str, Any]:
    """Return the household's form."""
    return form(
        title,
        description,
        fields(t, ["standing_charge"]),
    )


def pv_steps(t: dict[str, Any]) -> dict[str, Any]:
    """Return the PV step and its variant without feed-in."""
    title = t["categories"]["pv"]
    block = fields(
        t,
        [
            "investment",
            "battery_investment",
            "self_consumption_bonus",
            "self_consumption_bonus_until",
        ],
    )
    return {
        "pv": form(title, t["pv"]["description"], block),
        "pv_no_export": form(
            title, f"{t['pv']['no_export']}\n\n{t['pv']['description']}", block
        ),
    }


def meters_block(t: dict[str, Any], category: str) -> dict[str, Any]:
    """Return the fields of the first step of heat pump or electric car."""
    if category == "heat_pump":
        return fields(
            t,
            ["meters", "heat_meters", "heating", "investment"],
            {"investment": "heat_pump_investment"},
        )
    return fields(
        t,
        ["meters", "comparison", "investment"],
        {
            "meters": "wallbox_meters",
            "comparison": "comparison",
            "investment": "wallbox_investment",
        },
    )


def heat_pump_values_steps(t: dict[str, Any], prefix: str) -> dict[str, Any]:
    """Return the values forms of the heat pump for each former heating.

    prefix is heat_pump_values (setup), now, or before. The setup has variants
    with and without the seasonal COP, and with the date until which it
    estimates the heat. Without a former heating there is no price to ask for.
    """
    steps: dict[str, Any] = {}
    for heating in t["heating"]:
        compared = heating != "none"
        price, entity = f"{heating}_price", f"{heating}_price_entity"
        priced = [price] if compared else []
        sensor = [entity] if compared else []
        if prefix == "heat_pump_values":
            variants = {
                "": [*priced, "tariff", *sensor],
                "_scop": [*priced, "scop", "tariff", *sensor],
                "_scop_until": [*priced, "scop", "tariff", *sensor],
            }
            title, description = t["values"]["title"], t["values"][heating]
        else:
            keys = [*priced, "scop", "tariff"]
            variants = {"": [*keys, *sensor] if prefix == "now" else keys}
            title, description = t[prefix]["title"], t[prefix]["description"]
        for suffix, keys in variants.items():
            overrides: dict[str, str] = {}
            if suffix == "_scop_until":
                overrides["scop"] = "scop_until"
            if prefix == "before":
                overrides["scop"] = "scop_before"
            if prefix == "now":
                overrides[entity] = f"now_{entity}"
            steps[f"{prefix}_{heating}{suffix}"] = form(
                title, description, fields(t, keys, overrides)
            )
    return steps


def wallbox_values_block(
    t: dict[str, Any], *, entity: bool, now: bool
) -> dict[str, Any]:
    """Return the fields of the car's values forms."""
    keys = [
        "ev_consumption",
        "combustion_consumption",
        "fuel_price",
        "tariff",
        "reimbursement",
    ]
    if entity:
        keys.append("fuel_price_entity")
    overrides = {"tariff": "wallbox_tariff", "reimbursement": "reimbursement"}
    if now:
        overrides["fuel_price_entity"] = "now_fuel_price_entity"
    return fields(t, keys, overrides)


def wallbox_values_steps(t: dict[str, Any]) -> dict[str, Any]:
    """Return the car's values forms of the setup, with and without a comparison."""
    return {
        "wallbox_values": form(
            t["values"]["title"],
            t["values"]["wallbox"],
            wallbox_values_block(t, entity=True, now=False),
        ),
        "wallbox_values_none": form(
            t["values"]["title"],
            t["values"]["wallbox_none"],
            fields(
                t,
                ["tariff", "reimbursement"],
                {"tariff": "wallbox_tariff", "reimbursement": "reimbursement"},
            ),
        ),
    }


def config_steps(t: dict[str, Any]) -> dict[str, Any]:
    """Return the steps of the first setup."""
    return {
        **overview_steps(t),
        "household": household_step(
            t, t["household"]["title"], t["household"]["description"]
        ),
        **pv_steps(t),
        "heat_pump": form(
            t["categories"]["heat_pump"], t["heat_pump"], meters_block(t, "heat_pump")
        ),
        **heat_pump_values_steps(t, "heat_pump_values"),
        "wallbox": form(
            t["categories"]["wallbox"], t["wallbox"], meters_block(t, "wallbox")
        ),
        **wallbox_values_steps(t),
    }


def menu(t: dict[str, Any], options: list[str]) -> dict[str, Any]:
    """Return the reconfigure menu."""
    return {
        "title": t["menu"]["title"],
        "menu_options": {option: t["menu"][option] for option in options},
    }


def subentry_steps(t: dict[str, Any], category: str) -> dict[str, Any]:
    """Return the steps of adding and changing a category."""
    recompute = form(t["recompute"]["title"], t["recompute"][category], {})
    if category == "pv":
        return {
            **pv_steps(t),
            "reconfigure": menu(t, ["investment", "bonus", "recompute"]),
            "investment": form(
                t["investment"]["title"],
                None,
                fields(t, ["investment", "battery_investment"]),
            ),
            "bonus": form(
                t["bonus"]["title"],
                t["bonus"]["description"],
                fields(t, ["self_consumption_bonus", "self_consumption_bonus_until"]),
            ),
            "recompute": recompute,
        }
    steps = {
        "user": form(t["categories"][category], t[category], meters_block(t, category)),
        "reconfigure": menu(t, ["now", "before", "meters", "recompute"]),
        "meters": form(
            t["meters"]["title"],
            t["meters"]["description"],
            meters_block(t, category),
        ),
        "recompute": recompute,
    }
    if category == "heat_pump":
        for prefix in ("heat_pump_values", "now", "before"):
            steps |= heat_pump_values_steps(t, prefix)
    else:
        steps |= wallbox_values_steps(t)
        tariff = fields(
            t,
            ["tariff", "reimbursement"],
            {"tariff": "wallbox_tariff", "reimbursement": "reimbursement"},
        )
        steps["now_none"] = form(t["now"]["title"], t["now"]["description"], tariff)
        steps["before_none"] = form(
            t["before"]["title"], t["before"]["description"], tariff
        )
        steps["now"] = form(
            t["now"]["title"],
            t["now"]["description"],
            wallbox_values_block(t, entity=True, now=True),
        )
        steps["before"] = form(
            t["before"]["title"],
            t["before"]["description"],
            wallbox_values_block(t, entity=False, now=False),
        )
    return steps


def build(t: dict[str, Any]) -> dict[str, Any]:
    """Return a complete translation file."""
    categories = ["pv", "heat_pump", "wallbox"]
    errors = t["errors"]
    aborts = t["aborts"]
    attributes = {key: {"name": name} for key, name in t["attributes"].items()}
    attributes["heating"]["state"] = t["heating"]
    return {
        "config": {
            "step": config_steps(t),
            "error": errors,
            "abort": {
                key: aborts[key]
                for key in (
                    "no_energy_dashboard",
                    "energy_interface",
                    "single_instance_allowed",
                )
            },
            "create_entry": {"default": t["create_entry"]},
        },
        "options": {
            "step": {
                "init": {
                    "title": t["options"]["title"],
                    "menu_options": {
                        "household": t["options"]["household"],
                        "recompute": t["recompute"]["title"],
                    },
                },
                "household": household_step(
                    t, t["options"]["household"], t["options"]["household_description"]
                ),
                "recompute": form(
                    t["recompute"]["title"], t["options"]["recompute"], {}
                ),
            },
            "abort": {
                "household_saved": aborts["household_saved"],
                "recomputing": aborts["recomputing_all"],
            },
        },
        "config_subentries": {
            category: {
                "entry_type": t["categories"][category],
                "initiate_flow": {"user": t["add"][category]},
                "step": subentry_steps(t, category),
                "error": errors,
                "abort": {
                    key: aborts[key]
                    for key in (
                        "energy_interface",
                        "already_configured",
                        "not_available",
                        "values_from",
                        "recomputing",
                        "recomputing_all",
                        "investment_saved",
                        "extra_cost_saved",
                    )
                },
            }
            for category in categories
        },
        "device": {
            "total": {"name": t["devices"]["total"]},
            **{
                category: {"name": t["categories"][category]} for category in categories
            },
        },
        "entity": {
            "sensor": {
                "saving": {
                    "name": t["entities"]["saving"],
                    "state_attributes": attributes,
                },
                **{
                    key: {"name": t["entities"][key]}
                    for key in (
                        "saving_per_year",
                        "forecast_rest_today",
                        "forecast_tomorrow",
                    )
                },
                **{
                    key: {
                        "name": t["entities"][key],
                        "state_attributes": {
                            attribute: {"name": name}
                            for attribute, name in names.items()
                        },
                    }
                    for key, names in t["figure_attributes"].items()
                },
            }
        },
        "exceptions": {
            key: {"message": message} for key, message in t["exceptions"].items()
        },
        "issues": {
            key: {"title": title, "description": description}
            for key, (title, description) in t["issues"].items()
        },
        "selector": {
            "categories": {"options": t["categories"]},
            "heating": {"options": t["heating"]},
            "comparison": {"options": t["comparison"]},
            "statistics": {"options": t["statistics"]},
        },
    }


def main() -> None:
    """Write all translation files."""
    OUT.mkdir(parents=True, exist_ok=True)
    for language, texts in TEXTS.items():
        path = OUT / f"{language}.json"
        path.write_text(
            json.dumps(build(texts), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
