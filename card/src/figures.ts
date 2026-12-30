// The figures of the key figure card: which statistics of an area each
// needs, and how its value and the line below follow from their sums. The
// integration computes every cost and share per hour; the card only adds up
// the hours of the period, takes one sum from another, and divides.

import type { FigureArea, StatisticMetadata } from "./types";

export type Figure =
  | "energy"
  | "cost"
  | "bill"
  | "grid_price"
  | "device_grid_price"
  | "price"
  | "solar_share"
  | "cheap_share"
  | "expensive_share"
  | "cheap_saving"
  | "self_consumption"
  | "export"
  | "saving"
  | "battery_saving"
  | "heat"
  | "alternative_cost"
  | "scop"
  | "heat_price"
  | "distance"
  | "cost_per_100km"
  | "forecast_today"
  | "forecast_tomorrow"
  | "payback"
  | "annual_return";

export type Unit =
  | "energy"
  | "money"
  | "price"
  | "percent"
  | "number"
  | "distance"
  | "per_100km";

/** The statistics of an area a figure needs, by their key. */
const NEEDS: Record<Figure, string[]> = {
  energy: ["energy"],
  cost: ["cost"],
  // What the supplier charges: the feed-in compensation is not set off.
  bill: ["import_cost", "standing_charge"],
  grid_price: ["import_cost", "energy"],
  // What a device's grid power cost, without its solar power.
  device_grid_price: ["cost", "energy"],
  // A price per kWh consumed.
  price: ["cost", "energy"],
  solar_share: ["solar", "energy"],
  cheap_share: ["cheap", "energy"],
  expensive_share: ["expensive", "energy"],
  cheap_saving: ["cheap_saving"],
  self_consumption: ["self_used", "energy"],
  export: ["export"],
  saving: ["saving"],
  battery_saving: ["battery_saving"],
  heat: ["heat"],
  alternative_cost: ["alternative_cost"],
  scop: ["heat", "energy"],
  heat_price: ["cost", "heat"],
  distance: ["distance"],
  cost_per_100km: ["cost", "distance"],
  forecast_today: [],
  forecast_tomorrow: [],
  payback: [],
  annual_return: [],
};

/** Further statistics the line below uses, where the area has them. */
const LINE_NEEDS: Partial<Record<Figure, string[]>> = {
  energy: ["solar", "export"],
  cost: ["energy", "solar", "feed_in", "standing_charge"],
  device_grid_price: ["solar", "solar_cost"],
  saving: ["solar_saving"],
  heat: ["energy"],
  distance: ["energy"],
  // The household compares its share with the share of hours of the level.
  cheap_share: ["solar", "hours", "cheap_hours"],
  expensive_share: ["solar", "hours", "expensive_hours"],
};

export const FIGURES = Object.keys(NEEDS) as Figure[];

export const isForecast = (figure: Figure): boolean =>
  figure === "forecast_today" || figure === "forecast_tomorrow";

/** A figure about an investment, read from the sensor that holds it. */
export const isInvestment = (figure: Figure): boolean =>
  figure === "payback" || figure === "annual_return";

/** The figures an area has the statistics for. */
export function figuresOf(area: FigureArea): Figure[] {
  return FIGURES.filter((figure) =>
    isForecast(figure)
      ? area.forecast === true
      : isInvestment(figure)
        ? area.investment === true
        : (figure !== "price" || area.kind !== "grid") &&
          (figure !== "device_grid_price" || (area.kind !== "grid" && area.kind !== "household")) &&
          NEEDS[figure].every((key) => area.statistics[key]?.length)
  );
}

/** The statistics to load for a figure of an area and its line below. */
export function statisticsOf(area: FigureArea, figure: Figure): string[] {
  return [...NEEDS[figure], ...(LINE_NEEDS[figure] ?? [])].flatMap(
    (key) => area.statistics[key] ?? []
  );
}

export interface Line {
  key: string;
  values: Record<string, { value: number; unit: Unit }>;
}

export interface FigureValue {
  value: number | null;
  unit: Unit;
  /** The line below the value, for example "509 of 2,028 kWh". */
  line?: Line;
}

const share = (part: number, whole: number): number | null =>
  whole > 0 ? (part / whole) * 100 : null;

/** The value of a figure from the sums of the area's statistics. */
export function valueOf(
  figure: Figure,
  area: FigureArea,
  sum: (key: string) => number | null,
  forecast: number | null
): FigureValue {
  const energy = sum("energy");
  const solar = sum("solar");
  const kwh = (value: number) => ({ value, unit: "energy" as const });
  const money = (value: number) => ({ value, unit: "money" as const });
  switch (figure) {
    case "energy": {
      if (energy !== null && solar !== null && energy > 0) {
        // The household's consumption in its parts, as the bill in costs.
        if (area.kind === "household") {
          return {
            value: energy,
            unit: "energy",
            line: {
              key: "line_energy_parts",
              values: { grid: kwh(Math.max(energy - solar, 0)), solar: kwh(solar) },
            },
          };
        }
        const percent = share(solar, energy) ?? 0;
        return {
          value: energy,
          unit: "energy",
          line: {
            key: "line_solar_part",
            values: { percent: { value: percent, unit: "percent" } },
          },
        };
      }
      const exported = sum("export");
      if (area.kind === "grid" && exported !== null) {
        return {
          value: energy,
          unit: "energy",
          line: { key: "line_exported", values: { energy: kwh(exported) } },
        };
      }
      return { value: energy, unit: "energy" };
    }
    case "cost": {
      const cost = sum("cost");
      if (cost !== null && energy && area.kind !== "grid") {
        return {
          value: cost,
          unit: "money",
          line: {
            key: "line_average_price",
            values: { price: { value: cost / energy, unit: "price" } },
          },
        };
      }
      const feedIn = sum("feed_in");
      const charge = sum("standing_charge");
      if (cost !== null && feedIn !== null && charge !== null) {
        return {
          value: cost,
          unit: "money",
          line: {
            key: Math.abs(charge) < 0.005 ? "line_bill_no_charge" : "line_bill",
            values: { feed_in: money(feedIn), charge: money(charge) },
          },
        };
      }
      if (cost !== null && energy !== null && area.kind === "grid") {
        return {
          value: cost,
          unit: "money",
          line: { key: "line_for_import", values: { energy: kwh(energy) } },
        };
      }
      return { value: cost, unit: "money" };
    }
    case "bill": {
      const imported = sum("import_cost");
      const charge = sum("standing_charge");
      if (imported === null || charge === null) return { value: null, unit: "money" };
      return {
        value: imported + charge,
        unit: "money",
        line:
          Math.abs(charge) < 0.005
            ? undefined
            : { key: "line_bill", values: { charge: money(charge) } },
      };
    }
    case "grid_price": {
      const cost = sum("import_cost");
      if (cost === null || !energy) return { value: null, unit: "price" };
      return {
        value: cost / energy,
        unit: "price",
        line: {
          key: "line_cost_for",
          values: { cost: money(cost), energy: kwh(energy) },
        },
      };
    }
    case "device_grid_price": {
      const cost = sum("cost");
      const solarCost = sum("solar_cost") ?? 0;
      const solarEnergy = solar ?? 0;
      if (cost === null || energy === null) {
        return { value: null, unit: "price" };
      }
      const grid = energy - solarEnergy;
      if (grid <= 0) return { value: null, unit: "price" };
      const gridCost = cost - solarCost;
      return {
        value: gridCost / grid,
        unit: "price",
        line: { key: "line_cost_for", values: { cost: money(gridCost), energy: kwh(grid) } },
      };
    }
    case "cheap_saving":
      return {
        value: sum("cheap_saving"),
        unit: "money",
        line: { key: "line_against_normal", values: {} },
      };
    case "price": {
      const cost = sum("cost");
      if (cost === null || !energy) return { value: null, unit: "price" };
      return {
        value: cost / energy,
        unit: "price",
        line: {
          key: "line_cost_for",
          values: {
            cost: { value: cost, unit: "money" },
            energy: kwh(energy),
          },
        },
      };
    }
    case "solar_share": {
      if (energy === null || solar === null)
        return { value: null, unit: "percent" };
      const percent = share(solar, energy);
      return {
        value: percent,
        unit: "percent",
        line: {
          key: "line_part_of",
          values: { part: kwh(solar), whole: kwh(energy) },
        },
      };
    }
    case "cheap_share":
    case "expensive_share": {
      const level = sum(figure === "cheap_share" ? "cheap" : "expensive");
      if (energy === null || level === null)
        return { value: null, unit: "percent" };
      const grid = Math.max(energy - (solar ?? 0), 0);
      const percent = share(level, grid);
      const key = figure === "cheap_share" ? "cheap" : "expensive";
      const hours = sum("hours");
      if (hours && area.statistics[`${key}_hours`]?.length) {
        // Drawn evenly, the share would be that of the hours.
        return {
          value: percent,
          unit: "percent",
          line: {
            key: `line_${key}_hours`,
            values: {
              percent: { value: share(sum(`${key}_hours`) ?? 0, hours) ?? 0, unit: "percent" },
            },
          },
        };
      }
      return {
        value: percent,
        unit: "percent",
        line: {
          key: "line_part_of",
          values: { part: kwh(level), whole: kwh(grid) },
        },
      };
    }
    case "self_consumption": {
      const used = sum("self_used");
      if (energy === null || used === null)
        return { value: null, unit: "percent" };
      const percent = share(used, energy);
      return {
        value: percent,
        unit: "percent",
        line: {
          key: "line_part_of",
          values: { part: kwh(used), whole: kwh(energy) },
        },
      };
    }
    case "export":
      return { value: sum("export"), unit: "energy" };
    case "saving": {
      const saving = sum("saving");
      const solarSaving = sum("solar_saving");
      if (saving === null || solarSaving === null) return { value: saving, unit: "money" };
      // A device shows what it saved with its solar power, at the lost feed-in
      // compensation as in its costs. Without that part, the benefit of solar
      // power belongs to the PV plant, so that nothing counts twice.
      return {
        value: saving + solarSaving,
        unit: "money",
        // Without a part by solar power the line would only repeat the value.
        line:
          Math.abs(solarSaving) < 0.005
            ? undefined
            : { key: "line_saving_split", values: { solar: money(solarSaving) } },
      };
    }
    case "heat": {
      const heat = sum("heat");
      if (heat === null || energy === null) return { value: heat, unit: "energy" };
      return {
        value: heat,
        unit: "energy",
        line: { key: "line_from_electricity", values: { energy: kwh(energy) } },
      };
    }
    case "alternative_cost":
      return { value: sum("alternative_cost"), unit: "money" };
    case "battery_saving":
      return { value: sum("battery_saving"), unit: "money" };
    case "scop": {
      const heat = sum("heat");
      if (heat === null || !energy) return { value: null, unit: "number" };
      return {
        value: heat / energy,
        unit: "number",
        line: {
          key: "line_heat_from",
          values: { heat: kwh(heat), energy: kwh(energy) },
        },
      };
    }
    case "heat_price": {
      const heat = sum("heat");
      const cost = sum("cost");
      if (heat === null || cost === null || !heat) return { value: null, unit: "price" };
      return {
        value: cost / heat,
        unit: "price",
        line: {
          key: "line_cost_for",
          values: { cost: { value: cost, unit: "money" }, energy: kwh(heat) },
        },
      };
    }
    case "distance": {
      const distance = sum("distance");
      if (distance === null || energy === null) return { value: distance, unit: "distance" };
      return {
        value: distance,
        unit: "distance",
        line: { key: "line_charged", values: { energy: kwh(energy) } },
      };
    }
    case "cost_per_100km": {
      const distance = sum("distance");
      const cost = sum("cost");
      if (distance === null || cost === null || !distance) {
        return { value: null, unit: "per_100km" };
      }
      return {
        value: (cost / distance) * 100,
        unit: "per_100km",
        line: {
          key: "line_cost_for",
          values: {
            cost: { value: cost, unit: "money" },
            energy: { value: distance, unit: "distance" },
          },
        },
      };
    }
    case "forecast_today":
    case "forecast_tomorrow":
      return { value: forecast, unit: "energy" };
    case "payback":
    case "annual_return":
      // Read from their sensors, not from statistics.
      return { value: null, unit: "percent" };
  }
}

export type StatisticValue = "change" | "mean" | "min" | "max";
export const STATISTIC_VALUES: StatisticValue[] = ["change", "mean", "min", "max"];

/** The values a statistic has: a total for meters, a mean, minimum, and
 * maximum for measurements. Without its metadata, all of them. */
export function statisticValues(metadata: StatisticMetadata | undefined): StatisticValue[] {
  if (!metadata) return STATISTIC_VALUES;
  const hasMean = metadata.mean_type !== undefined ? metadata.mean_type > 0 : !!metadata.has_mean;
  return STATISTIC_VALUES.filter((value) => (value === "change" ? !!metadata.has_sum : hasMean));
}

/** The unit a statistic's sums come in: energy in kWh, as the cards ask for it. */
export const statisticUnit = (metadata: StatisticMetadata | undefined): string =>
  metadata?.unit_class === "energy" ? "kWh" : (metadata?.statistics_unit_of_measurement ?? "");

/** Why statistics cannot be shares of one whole: a measurement has no total,
 * and amounts in different units do not add up. Undefined when they can. */
export function sharesProblem(
  ids: string[],
  metadata: Record<string, StatisticMetadata>
): { problem: "no_sum"; ids: string[] } | { problem: "units"; units: string[] } | undefined {
  const known = ids.filter((id) => metadata[id]);
  const withoutSum = known.filter((id) => !metadata[id].has_sum);
  if (withoutSum.length) return { problem: "no_sum", ids: withoutSum };
  const units = [...new Set(known.map((id) => statisticUnit(metadata[id])))];
  return units.length > 1 ? { problem: "units", units } : undefined;
}

/** What a key figure card shows: a figure of the integration, a statistic, or
 * an entity. */
export interface FigureConfig {
  area?: string;
  figure?: Figure;
  statistic?: string;
  value?: StatisticValue;
  /** The line below the value: the range of a mean, or none. */
  secondary?: "range" | "none";
  entity?: string;
  name?: string;
}

export type Source = "energy" | "statistic" | "entity";

export const sourceOf = (config: FigureConfig): Source =>
  config.statistic !== undefined
    ? "statistic"
    : config.entity !== undefined
      ? "entity"
      : "energy";
