<img src="https://raw.githubusercontent.com/ignazhabibi/ha-electricity-lens/main/custom_components/electricity_lens/brand/icon.png" alt="" width="96" align="right">

# Electricity Lens

<!-- ha-marketplace:exclude-start -->
[![Release](https://img.shields.io/github/v/release/ignazhabibi/ha-electricity-lens)](https://github.com/ignazhabibi/ha-electricity-lens/releases)
[![Marketplace](https://img.shields.io/badge/Marketplace-available-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace)
<!-- ha-marketplace:exclude-end -->

**What your electricity really costs, where it comes from, and whether your
solar panels, heat pump, and electric car pay off.**

Home Assistant's energy dashboard shows what you consumed, produced, and paid.
Electricity Lens answers the questions that come next:

- What did each device cost me, including the solar power it used?
- How much of my grid power did I buy in cheap hours, and what did that save?
- What has each investment saved so far, and has it paid for itself yet?
- Is the whole electrification in the plus already?

It works for **any household** — even without solar panels, a heat pump, or an
electric car, you get device costs, price levels, and a line-by-line bill
breakdown. It takes everything it can from your energy dashboard and computes
your entire history, hour by hour, right after setup. **No YAML, no helpers, no
template sensors — and 100 % local.**

![The Now view: power flow, economics table, solar forecast gauges, costs and consumption today, and the payback of solar and heat pump](https://raw.githubusercontent.com/ignazhabibi/ha-electricity-lens/main/images/now.png)

## What you get

One package installed and updated together:

- **The integration:** values every hour of your energy history and keeps the
  results as long-term statistics, plus saving and payback sensors for
  automations.
- **A ready-made dashboard:** adapts automatically to what your household has,
  with no configuration.
- **Seven cards:** power flow, economics, savings, heat meters, history, key
  figures, and breakdown, for your own dashboards via the visual card editor.

| Area | Included | What you see |
|---|---|---|
| Household | Always | Consumption, costs, and electricity mix of the household, each device, and "Other"; electricity bill; price levels and tariff saving |
| Solar | With solar production | Production, self-consumption, saving, payback, a home battery's part, solar forecast |
| Heat pump | With meters under *Individual devices* | Electricity and costs, heat, COP, heat price, saving against the former heating, payback |
| Electric car | With wallbox meters under *Individual devices* | Charged energy and costs, costs per 100 km, saving against a combustion car, payback |

## The dashboard

The built-in dashboard asks the integration what your household has and shows
only the views and cards that fit. *Now* always shows today and the current
economics; the other views follow Home Assistant's energy date selection.

| View | Question | Highlights |
|---|---|---|
| **Now** | How is today going? | Live power flow, economics table, solar forecast gauges, today's costs and consumption, payback / return |
| **Consumption** | Where does power come from and go? | Consumption by source and by device, solar production and forecast, self-sufficiency, self-consumption |
| **Costs** | What does electricity cost, and what did I save? | Electricity bill with supplier-style line items, costs by source and device, cheap/expensive hours and tariff saving, period savings |
| **Heating** | How efficiently does the heat pump heat? | Heat and COP, electricity and costs by source, COP per meter, saving against the former heating |
| **Charging** | What does charging cost? | Charged energy and costs by source, average prices, charging mix, saving against a combustion car |

**Costs:** electricity bill, costs by source and device, key figures, and savings.

![The Costs view of the Electricity Lens dashboard: the electricity bill and the costs by source per month, key figures, the cost distribution by device, and the savings of the year](https://raw.githubusercontent.com/ignazhabibi/ha-electricity-lens/main/images/costs.png)

**Heating:** heat and COP, electricity by source, COP per meter, and saving against the former heating.

![The Heating view: heat per month with the COP, electricity by source, COP and heat price, electricity mix, COP by device, and the saving against gas heating](https://raw.githubusercontent.com/ignazhabibi/ha-electricity-lens/main/images/heating.png)

**Charging:** charged energy and costs by source, charging mix, and saving against a combustion car.

![The Charging view: charged energy and charging costs per month by source, average prices, electricity mix, and the saving against a combustion car](https://raw.githubusercontent.com/ignazhabibi/ha-electricity-lens/main/images/charging.png)

All cards share Home Assistant's energy and graph colors in light and dark
themes on phones and desktops. Use **⋮ › Take control** to customize the
dashboard (taken-over dashboards keep their layout and do not receive automatic
view updates).

## Requirements

- Home Assistant **2026.10 or newer**.
- An [energy dashboard](https://my.home-assistant.io/redirect/config_energy/)
  with a grid import and an electricity price (fixed price, price entity such as
  Tibber, Octopus, or Nord Pool, or a cost statistic).
- **Optional — Solar:** at least one solar production source (multiple arrays,
  balcony plants, and home batteries count as one system; a feed-in meter is
  recommended).
- **Optional — Heat pump / Electric car:** their electricity meters under
  *Individual devices* in the energy dashboard (total meter or sub-meters; heat
  meters are optional).

<!-- ha-marketplace:exclude-start -->
## Installation

### Marketplace (recommended)

[![Open your Home Assistant instance and open Electricity Lens in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ignazhabibi&repository=ha-electricity-lens&category=integration)

1. Select the button above, or go to **Settings › Marketplace**, search for
   **Electricity Lens**, and choose **Install**.
2. Restart Home Assistant when prompted.

The Marketplace is built into Home Assistant 2026.11 and newer (available to
administrators, no GitHub account required; on 2026.10, use HACS).

### Manual installation

1. Download `electricity_lens.zip` from the
   [latest release](https://github.com/ignazhabibi/ha-electricity-lens/releases).
2. Extract its contents into `custom_components/electricity_lens/` in your Home
   Assistant configuration directory.
3. Restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Setup

[![Open your Home Assistant instance and start setting up Electricity Lens.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=electricity_lens)

1. Select the button above, or go to **Settings › Devices & services › Add
   integration › Electricity Lens**.
2. Follow the guided setup. It asks only for what Home Assistant cannot know
   and shows only the steps your household needs (optional standing charge,
   solar/battery purchase cost, heat pump former heating & prices, electric car
   consumption & fuel price).
3. Add the dashboard under **Settings › Dashboards › Add dashboard**, under
   *Community dashboards*: **Electricity Lens**. The cards are in the card
   picker as well — there is no dashboard resource to add.

> [!NOTE]
> Right after setup, Electricity Lens computes your whole history hour by hour.
> Depending on how many years of data Home Assistant has, this takes a few
> minutes (longer on weaker hardware such as a Raspberry Pi). The cards show
> progress, and a restart resumes where it stopped.

<details>
<summary>What each setup step asks for</summary>

1. **Overview:** shows what the energy dashboard provides and lets you enable
   optional savings categories (Solar, Heat pump, Electric car).
2. **Household (optional):** monthly **standing charge**, billed daily
   (`12 months / 365 days`) and added to grid costs. Skipped when Home
   Assistant's energy dashboard already configures electricity fixed costs,
   which Electricity Lens reads automatically and spreads evenly by day.
3. **Solar:** start date, optional purchase costs of the solar system (without
   battery) and battery (for its own payback). With Germany set as country,
   also the optional EEG 2009 **self-consumption bonus**
   (*Eigenverbrauchsvergütung*) and its end date.
4. **Heat pump:** electricity meters from *Individual devices*, optional heat
   meters, former heating (gas, heating oil, LPG, pellets, district heating,
   electric heating, or none), extra purchase cost (optional), average former
   heating price, fallback COP (if heat meters are missing or started later),
   optional own electricity tariff, and optional live fuel-price sensor.
5. **Electric car:** wallbox meters from *Individual devices*, comparison
   (combustion car or none), extra purchase cost (optional), EV consumption
   (at the wallbox, with charging losses), combustion car consumption, fuel
   price, optional own tariff, optional employer **reimbursement per kWh**, and
   optional live fuel-price sensor.

</details>

## The cards

All seven cards are available in the card picker with a visual editor, follow
light and dark themes, and accept `collection_key` in YAML for custom energy
date selections. Info icons on card headers explain the underlying rule.

| Card | Shows | Main options |
|---|---|---|
| **Power flow** | Live power in vs. out from the energy dashboard's power sensors | Title |
| **Economics** | Savings (12 months & total), investments, balance, and payback time | Title |
| **Savings** | Period savings breakdown (total, heat pump, or electric car) | Area |
| **Heat meters** | Heat, electricity, and COP per heat pump meter | None |
| **History** | Bars over time (energy, costs, savings, feed-in) with comparison & lines | Period, area, figure, split, lines |
| **Key figures** | Single stat card from Electricity Lens, any HA statistic, or any entity | Period, source, area, figure |
| **Breakdown** | Shares as a ring or bars (by source, by device, or custom statistics) | Period, area, split, display |

<details>
<summary>YAML examples for custom dashboards</summary>

```yaml
type: custom:electricity-lens-history-card
area: household
figure: energy
stack: source
line: price
lines:
  - statistic: sensor.outside_temperature
```

```yaml
type: custom:electricity-lens-figures-card
period: energy_date
area: household
figure: cost
```

```yaml
type: custom:electricity-lens-breakdown-card
area: household
by: consumer
figure: cost
display: bars
color_by_source: true
```

</details>

## How it calculates

Electricity Lens checks for newly compiled hourly recorder statistics every
15 minutes (and immediately when the energy dashboard changes).

- **Two questions, two numbers (no double counting):** A device's **costs**
  count its solar power at the lost feed-in compensation (as evcc does), so
  solar power does not look free. In the **economics**, the benefit of solar
  power belongs to the PV plant alone and heat pump / EV pay the hour's grid
  price — so all three savings add up cleanly to the total balance. The
  *Heating* and *Charging* views also show each device's saving including its
  solar power and name that solar share.
- **Price levels & tariff saving:** With dynamic or time-of-use tariffs, the
  7-day median hourly price is the normal price; hours ≥ 10 % cheaper are
  *cheap*, hours ≥ 10 % pricier are *expensive*. Flat tariffs simply show
  *Grid*. The *tariff saving* is what cheap/expensive hours saved compared to
  the normal price.
- **Three phases:** Nothing is counted before Home Assistant has data. Between
  the first data and setup, the entered averages apply. From setup on, changed
  values or price sensors apply from the next full hour without rewriting past
  hours.
- **Measurements are facts:** Electricity Lens never filters readings. Fix bad
  readings in **Developer tools › Statistics**, then run *Recompute*. Negative
  savings are shown honestly, and yearly averages appear once 12 months of data
  exist.

<details>
<summary>Calculation details (household mix, battery, former heating, EV)</summary>

- **Household & "Other":** Consumption is `grid import − feed-in + solar
  production + battery discharge − battery charge`. Top-level *Individual
  devices* are subtracted to form *Other*. Solar power used in the house is
  split proportionally among the consumers of that hour.
- **Home battery:** Tracks solar vs. grid origin and round-trip losses. Its
  saving is what it adds to the same solar plant without a battery; the rest
  is attributed to the solar panels so both sum to the solar saving.
- **Electricity bill vs. grid costs:** The *electricity bill* is grid imports
  plus standing charge; *grid costs* also subtract feed-in compensation.
- **Solar saving:** Self-consumed solar valued at the hour's electricity price,
  plus feed-in compensation, plus any EEG 2009 self-consumption bonus.
- **Former heating comparison:** Heat comes from heat meters where measured,
  otherwise `electricity × COP`. Assumed energy content & efficiency:

  | Former heating | Unit | Energy per unit | Efficiency |
  |---|---|---|---|
  | Gas | kWh | 1 kWh | 92 % |
  | Heating oil | litre | 10 kWh | 92 % |
  | LPG | litre | 6.57 kWh | 92 % |
  | Pellets | kg | 4.8 kWh | 88 % |
  | District heating | kWh heat | 1 kWh | 100 % |
  | Electric heating | kWh | 1 kWh | 100 % |

- **Electric car saving:** Distance is estimated from charged energy and EV
  consumption, valued at combustion fuel cost minus charging electricity cost,
  plus any per-kWh employer reimbursement.

</details>

## Sensors and statistics

Each active category with savings is a device with sensors you can use in
automations; an additional device holds the overall **Balance**.

| Sensor | Description |
|---|---|
| **Saving** | Total saving since counting began (with long-term statistic history and rich attributes) |
| **Paid back** | Percentage of the investment covered so far (requires purchase/extra cost) |
| **Saving per year** | Saving over the last 12 months (available after 12 months of data) |
| **Return per year** | Internal rate of return in %/year once the investment is paid back |
| **Solar left today / tomorrow** | Remaining today & tomorrow solar forecast in kWh (with forecast configured) |
| **Balance** | All savings minus all investments, with overall payback and progress attributes |

Example automation — notify when the heat pump has paid for itself:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.heat_pump_paid_back
    above: 100
actions:
  - action: notify.notify
    data:
      message: "The heat pump has paid for itself."
```

<details>
<summary>Long-term statistics reference (<code>electricity_lens:*</code>)</summary>

Electricity Lens stores long-term statistics under `electricity_lens:` for
every computed figure (energy in kWh, money in your currency). They appear in
Home Assistant's statistics pickers under readable names.

| Statistic | Content |
|---|---|
| `electricity_lens:household_energy`, `…_solar`, `…_cheap`, `…_expensive`, `…_cost` | Household consumption, solar/cheap/expensive shares, and costs |
| `electricity_lens:household_solar_cost`, `…_cheap_cost`, `…_expensive_cost` | Household costs split by source |
| `electricity_lens:other_…` | Same for "Other" |
| `electricity_lens:device_<meter>_solar`, `…_cheap`, `…_expensive`, `…_cost`, `…_solar_cost`, `…_cheap_cost`, `…_expensive_cost` | Same per individual device (`<meter>` is the slugged statistic ID) |
| `electricity_lens:grid_cost`, `…_import_cost`, `…_feed_in`, `…_standing_charge` | Grid costs, import costs, feed-in earnings, and standing charge |
| `electricity_lens:grid_cheap_saving` | Tariff saving from cheap vs. expensive hours |
| `electricity_lens:grid_hours`, `…_cheap_hours`, `…_expensive_hours` | Counted hours and hours by price level |
| `electricity_lens:pv_saving`, `…_battery_saving`, `…_bonus_saving` | Solar saving, battery share, and self-consumption bonus |
| `electricity_lens:heat_pump_saving`, `…_heat`, `…_alternative_cost`, `…_solar_saving` | Heat pump saving, heat, former heating cost, and solar share |
| `electricity_lens:wallbox_saving`, `…_distance`, `…_alternative_cost`, `…_solar_saving`, `…_reimbursement` | EV saving, estimated distance, fuel comparison cost, solar share, and reimbursement |

</details>

## Changing things later

- **Household** (**Configure** on the integration page): update the standing
  charge (applies from the next full hour; hidden when Home Assistant's energy
  dashboard configures electricity fixed costs) or trigger a full **Recompute**.
- **Categories (subentries):** use **Reconfigure**, **Delete**, or add missing
  categories directly on the integration page. *Values from now on* apply from
  the next full hour; corrections to *Averages before the setup*, meters, or
  *Recompute* recalculate the history.
- Changes in Home Assistant's energy dashboard are picked up automatically.

## FAQ

**Why do my costs differ from the energy dashboard?**
The energy dashboard shows grid import costs. Electricity Lens shows that as
*grid import cost* and in the *electricity bill*, while device *costs* also
count used solar power at the lost feed-in compensation so solar power does not
look free.

**Why does the electricity bill differ from my supplier's bill?**
It sums your energy dashboard's hourly meters and prices plus the standing
charge. Discounts, credits, extra taxes outside the kWh price, or non-calendar
billing periods are not known to Home Assistant.

**Why can a saving be negative, or yearly savings be unknown?**
When electricity is expensive and gas or fuel cheap, a heat pump or EV can cost
more than what it replaced for a period — Electricity Lens shows that honestly.
Yearly averages require 12 months of data so seasons do not distort them.

**Does it work with dynamic tariffs, flat tariffs, a balcony plant, or a battery?**
Yes. Dynamic tariffs (Tibber, Octopus, Nord Pool, …) are valued hour by hour
with automatic price levels; flat tariffs simply omit price levels. A balcony
plant without a feed-in meter counts all solar as self-consumed; a home battery
counts as part of the solar system with its own saving share and payback.

**Does it modify my existing data or call any online service?**
No. It only reads your energy dashboard and recorder statistics, writes its own
`electricity_lens:` statistics, and runs 100 % locally.

**I fixed a wrong meter reading. How do I update the figures?**
Fix the reading in **Developer tools › Statistics**, then run **Configure ›
Recompute** on the integration page (or **Reconfigure › Recompute** on a single
category if only its own meter such as a heat meter was affected).

**Which languages are supported?**
English, German, and Italian, following Home Assistant's language.

## Troubleshooting

- **Setup ends right away:** the energy dashboard has no grid import with an
  electricity price.
- **Heat pump or electric car not offered:** add their electricity meters under
  *Individual devices* in the energy dashboard first.
- **Implausible jump in a figure:** fix the bad meter reading under **Developer
  tools › Statistics**, then run **Recompute**.
- **Repair issue about a missing meter or price sensor:** the entity was
  removed; restore it or pick a new one under **Reconfigure**.
- **No payback percentage:** enter the purchase or extra cost in setup or
  **Reconfigure**.
- **Stuck calculating:** if the progress stops rising, download diagnostics
  from the integration page and open an
  [issue](https://github.com/ignazhabibi/ha-electricity-lens/issues).

## Known limitations

- Not supported: alternatives other than the former heatings listed above and a
  combustion car, gas prices per m³, former heating standing charges, solar
  thermal, investment helpers, or fetching external prices directly (existing
  price sensors work).
- Only data recorded in Home Assistant counts; pre-HA history cannot be
  imported, and several EVs sharing one wallbox share one average consumption.
- The energy dashboard and recorder statistics have no public Python interface;
  Electricity Lens isolates that access and raises a repair issue if a Home
  Assistant update breaks it instead of producing wrong numbers.

## Testing a pre-release

Pre-releases (such as `v0.36.0-beta.1`) are for testing. In the Marketplace,
open Electricity Lens, open its menu (**⋮**), and choose **Include
pre-releases** (**Install another version** picks a specific one; **Exclude
pre-releases** returns to stable releases). Restart Home Assistant afterwards.
To downgrade to an earlier version, restoring a backup is the safest option.

## Removal

1. Remove the Electricity Lens dashboard and cards from your dashboards.
2. Under **Settings › Devices & services › Electricity Lens**, open **⋮ ›
   Delete** (removes all `electricity_lens:` statistics).
3. Uninstall Electricity Lens in the Marketplace and restart Home Assistant.

<!-- ha-marketplace:exclude-start -->
## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Automated coding agents also follow
[AGENTS.md](AGENTS.md). Card and integration wording follows
[CONTEXT.md](CONTEXT.md).

## License

MIT License — see [LICENSE](LICENSE). Provided as is, without warranty: figures
depend on the data in your Home Assistant and are not financial, tax, or
investment advice — check decisions that matter against your bills.
<!-- ha-marketplace:exclude-end -->
