// What the history card can show for an area: figures as bars, how they
// stack, and shares or prices as a line. Each bar series adds up some of the
// area's statistics and subtracts others, for example grid power at normal
// prices: consumption minus solar, cheap, and expensive power.

import { consumerColors, type Palette } from "./colors";
import { figuresOf, type Figure } from "./figures";
import type { FigureArea, FiguresInfo } from "./types";

export type BarFigure =
  | "energy"
  | "cost"
  | "saving"
  | "export"
  | "heat"
  | "distance"
  | "alternative_cost";
export type LineFigure =
  | "price"
  | "grid_price"
  | "solar_share"
  | "cheap_share"
  | "expensive_share"
  | "self_consumption"
  | "scop"
  | "heat_price"
  | "cost_per_100km";
export type Stack = "source" | "consumer" | "bill" | "none";

const BARS: BarFigure[] = [
  "energy",
  "cost",
  "saving",
  "export",
  "heat",
  "distance",
  "alternative_cost",
];
const LINES: LineFigure[] = [
  "price",
  "grid_price",
  "solar_share",
  "cheap_share",
  "expensive_share",
  "self_consumption",
  "scop",
  "heat_price",
  "cost_per_100km",
];

export const barFiguresOf = (area: FigureArea): BarFigure[] =>
  BARS.filter((figure) => figuresOf(area).includes(figure));

/** The household's bill is the grid's, so its charts can show the grid price. */
export const lineFiguresOf = (area: FigureArea): LineFigure[] =>
  LINES.filter(
    (figure) =>
      figuresOf(area).includes(figure as Figure) ||
      (figure === "grid_price" && area.kind === "household")
  );

/** The ways a figure of an area can stack. */
export function stacksOf(area: FigureArea, figure: BarFigure): Stack[] {
  const stacks: Stack[] = [];
  const hasEnergySources = Boolean(
    area.statistics.solar?.length || area.statistics.cheap?.length || area.statistics.expensive?.length
  );
  const hasCostSources = Boolean(
    area.statistics.solar_cost?.length || area.statistics.cheap_cost?.length || area.statistics.expensive_cost?.length
  );
  if (figure === "energy" && hasEnergySources) stacks.push("source");
  if (area.kind === "household" && (figure === "energy" || figure === "cost")) {
    stacks.push("consumer");
  }
  if (area.kind === "household" && figure === "cost") stacks.push("source", "bill");
  const energyCount = area.statistics.energy?.length ?? 0;
  const pairedHeat = energyCount > 1 && area.statistics.heat_meters?.length === energyCount;
  if (
    area.kind === "category" &&
    energyCount > 1 &&
    (figure === "energy" ||
      figure === "cost" ||
      ((figure === "heat" || figure === "saving") && pairedHeat))
  ) {
    stacks.push("consumer");
  }
  stacks.push("none");
  // After "none", which stays the default of a device's costs.
  if (area.kind === "category" && figure === "cost" && hasCostSources) {
    stacks.push("source");
  }
  return stacks;
}

export interface BarSeries {
  id: string;
  /** A text key, or the name of a device. */
  name: { key?: string; text?: string };
  color: string;
  plus: string[];
  minus: string[];
  /** Whether the series cannot be below zero, as a difference of meters. */
  floor?: boolean;
  /** Whether the series counts downwards, as the feed-in. */
  negative?: boolean;
}

/** What a figure of an area adds up. A device's saving includes its solar
 * power, at the lost feed-in compensation as in its costs, as the key figures
 * show it. */
function sums(area: FigureArea, figure: BarFigure): { plus: string[]; minus: string[] } {
  const plus = area.statistics[figure] ?? [];
  return { plus: figure === "saving" ? [...plus, ...(area.statistics.solar_saving ?? [])] : plus, minus: [] };
}

/** The heat pump's devices with a heat meter of their own, if it has several. */
export function heatDevices(info: FiguresInfo): FigureArea[] {
  const meters = new Set(info.areas.find((area) => area.id === "heat_pump")?.statistics.energy ?? []);
  const devices = info.areas.filter(
    (area) =>
      area.kind === "device" &&
      area.statistics.heat?.length &&
      area.statistics.energy?.some((stat) => meters.has(stat))
  );
  return devices.length > 1 ? devices : [];
}

/** The device areas whose meters are contained in another shown consumer.
 *
 * When a category (such as a wallbox) measures a sub-meter of another shown
 * consumer (such as a garage), the parent consumer subtracts that sub-meter so
 * it is not counted twice.
 */
export function subtractedDevices(
  info: FiguresInfo,
  consumers: FigureArea[]
): Map<string, FigureArea[]> {
  const deviceByStat = new Map<string, FigureArea>();
  const parentOf = new Map<string, string>();
  for (const area of info.areas) {
    if (area.kind !== "device") continue;
    const stat = area.statistics.energy?.[0];
    if (!stat) continue;
    deviceByStat.set(stat, area);
    if (area.included_in) parentOf.set(stat, area.included_in);
  }
  const ownerOf = new Map<string, string>();
  for (const consumer of consumers) {
    for (const stat of consumer.statistics.energy ?? []) {
      ownerOf.set(stat, consumer.id);
    }
  }
  const subtracted = new Map<string, FigureArea[]>();
  for (const [stat, owner] of ownerOf) {
    const device = deviceByStat.get(stat);
    if (!device) continue;
    const seen = new Set<string>([stat]);
    let parent = parentOf.get(stat);
    while (parent && !seen.has(parent)) {
      const parentOwner = ownerOf.get(parent);
      if (parentOwner && parentOwner !== owner) {
        const list = subtracted.get(parentOwner) ?? [];
        list.push(device);
        subtracted.set(parentOwner, list);
        break;
      }
      seen.add(parent);
      parent = parentOf.get(parent);
    }
  }
  return subtracted;
}

/** The statistics of a price level on the bill: the grid's imports by level
 * (including battery grid-charging), falling back to the household's. */
function billLevel(
  grid: FigureArea["statistics"],
  household: FigureArea["statistics"],
  key: "cheap" | "cheap_cost" | "expensive" | "expensive_cost"
): string[] {
  return grid[key] ?? household[key] ?? [];
}

/** The electricity bill in its parts: the standing charge and the grid power by
 * price level, what the supplier charges. The feed-in compensation is not set
 * off against it. */
function billSeries(info: FiguresInfo, household: FigureArea, colors: Palette): BarSeries[] {
  const grid = info.areas.find((item) => item.kind === "grid")?.statistics ?? {};
  const imported = grid.import_cost ?? [];
  const cheap = billLevel(grid, household.statistics, "cheap_cost");
  const expensive = billLevel(grid, household.statistics, "expensive_cost");
  const series: BarSeries[] = [
    {
      id: "standing_charge",
      name: { key: "source.standing_charge" },
      color: colors.standing,
      plus: grid.standing_charge ?? [],
      minus: [],
    },
  ];
  if (cheap.length) {
    series.push({ id: "cheap", name: { key: "source.cheap" }, color: colors.cheap, plus: cheap, minus: [] });
  }
  series.push({
    id: "grid",
    name: { key: cheap.length || expensive.length ? "source.normal" : "source.grid" },
    color: colors.grid,
    plus: imported,
    minus: [...cheap, ...expensive],
  });
  if (expensive.length) {
    series.push({ id: "expensive", name: { key: "source.expensive" }, color: colors.expensive, plus: expensive, minus: [] });
  }
  return series;
}

/** A line of the bill under its chart: grid power, or one of its price
 * levels where any occurs, or the standing charge. */
export interface BillLine {
  id: "grid" | "cheap" | "normal" | "expensive" | "standing_charge";
  /** kWh; the standing charge has none. */
  energy: number | null;
  cost: number;
}

/** The statistics the bill's lines add up, beside those of its bars. */
export function billStatistics(info: FiguresInfo, household: FigureArea): string[] {
  const grid = info.areas.find((item) => item.kind === "grid")?.statistics ?? {};
  return [
    ...(grid.energy ?? []),
    ...(grid.import_cost ?? []),
    ...(grid.standing_charge ?? []),
    ...(["cheap", "cheap_cost", "expensive", "expensive_cost"] as const).flatMap((key) =>
      billLevel(grid, household.statistics, key)
    ),
  ];
}

/** The bill of a period as lines, from the sums of its statistics: grid
 * power, or in its place its price levels where any occurs, then the standing
 * charge, and the total of all. The lines are the bars, so the total is the
 * only sum. Normal grid power is what remains of the grid power beside the
 * cheap and the expensive, as in the bars. */
export function billLines(
  info: FiguresInfo,
  household: FigureArea,
  sum: (ids: string[]) => number
): { lines: BillLine[]; total: { energy: number; cost: number } } {
  const grid = info.areas.find((item) => item.kind === "grid")?.statistics ?? {};
  const of = (ids: string[] | undefined) => sum(ids ?? []);
  const level = (key: "cheap" | "cheap_cost" | "expensive" | "expensive_cost") =>
    of(billLevel(grid, household.statistics, key));
  const energy = of(grid.energy);
  const cost = of(grid.import_cost);
  const charge = of(grid.standing_charge);
  const lines: BillLine[] = [];
  const levels = {
    cheap: { energy: level("cheap"), cost: level("cheap_cost") },
    expensive: { energy: level("expensive"), cost: level("expensive_cost") },
  };
  // Below a cent and a tenth of a kWh, a level reads as nothing.
  const occurs = (level: { energy: number; cost: number }) =>
    Math.abs(level.energy) >= 0.05 || Math.abs(level.cost) >= 0.005;
  if (occurs(levels.cheap) || occurs(levels.expensive)) {
    const normal = {
      energy: Math.max(energy - levels.cheap.energy - levels.expensive.energy, 0),
      cost: cost - levels.cheap.cost - levels.expensive.cost,
    };
    for (const [id, level] of [
      ["cheap", levels.cheap],
      ["normal", normal],
      ["expensive", levels.expensive],
    ] as const) {
      if (occurs(level)) lines.push({ id, ...level });
    }
  } else {
    lines.push({ id: "grid", energy, cost });
  }
  if (Math.abs(charge) >= 0.005) lines.push({ id: "standing_charge", energy: null, cost: charge });
  return { lines, total: { energy, cost: cost + charge } };
}

/** What an area's consumption costs, as consumption by source in money: solar
 * power at the feed-in compensation it did not earn, and grid power by price
 * level. The household's feed-in shows below the line but is no part of the
 * total: it pays for power that was not consumed. */
function costSeries(info: FiguresInfo, area: FigureArea, colors: Palette): BarSeries[] {
  const of = (key: string) => area.statistics[key] ?? [];
  const solar = of("solar_cost");
  const cheap = of("cheap_cost");
  const expensive = of("expensive_cost");
  const series: BarSeries[] = solar.length
    ? [{ id: "solar", name: { key: "source.solar" }, color: colors.solar, plus: solar, minus: [] }]
    : [];
  if (cheap.length) {
    series.push({ id: "cheap", name: { key: "source.cheap" }, color: colors.cheap, plus: cheap, minus: [] });
  }
  series.push({
    id: "grid",
    name: { key: cheap.length || expensive.length ? "source.normal" : "source.grid" },
    color: colors.grid,
    plus: of("cost"),
    minus: [...solar, ...cheap, ...expensive],
  });
  if (expensive.length) {
    series.push({ id: "expensive", name: { key: "source.expensive" }, color: colors.expensive, plus: expensive, minus: [] });
  }
  const feedIn = info.areas.find((item) => item.kind === "grid")?.statistics.feed_in ?? [];
  if (area.kind === "household" && feedIn.length) {
    series.push({ id: "export", name: { key: "source.export" }, color: colors.export, plus: feedIn, minus: [], negative: true });
  }
  return series;
}

/** The bar series of a figure of an area, stacked as asked. */
export function barSeries(
  info: FiguresInfo,
  area: FigureArea,
  figure: BarFigure,
  stack: Stack,
  colors: Palette
): BarSeries[] {
  const of = (key: string) => area.statistics[key] ?? [];
  const consumers = consumerColors(info, colors);
  if (stack === "bill" && figure === "cost") return billSeries(info, area, colors);
  if (stack === "source" && figure === "cost") return costSeries(info, area, colors);
  if (stack === "source" && figure === "energy") {
    const solar = of("solar");
    const series: BarSeries[] = solar.length
      ? [{ id: "solar", name: { key: "source.solar" }, color: colors.solar, plus: solar, minus: [] }]
      : [];
    const levels = ["cheap", "expensive"].filter((level) => of(level).length);
    if (of("cheap").length) {
      series.push({ id: "cheap", name: { key: "source.cheap" }, color: colors.cheap, plus: of("cheap"), minus: [] });
    }
    series.push({
      id: "grid",
      name: { key: levels.length ? "source.normal" : "source.grid" },
      color: colors.grid,
      plus: of("energy"),
      minus: [...solar, ...levels.flatMap(of)],
      floor: true,
    });
    if (of("expensive").length) {
      series.push({ id: "expensive", name: { key: "source.expensive" }, color: colors.expensive, plus: of("expensive"), minus: [] });
    }
    // The household's feed-in shows below the line, as in HA's usage graph.
    const exported = info.areas.find((item) => item.kind === "grid")?.statistics.export ?? [];
    if (area.kind === "household" && exported.length) {
      series.push({ id: "export", name: { key: "source.export" }, color: colors.export, plus: exported, minus: [], negative: true });
    }
    return series;
  }
  if (stack === "consumer") {
    if (area.kind === "category") {
      const meters = new Set(area.statistics.energy ?? []);
      return info.areas
        .filter((item) => item.kind === "device" && item.statistics.energy?.some((stat) => meters.has(stat)))
        .map((item) => ({
          id: item.id,
          name: { text: item.name },
          color: consumers.get(item.id) ?? colors.other,
          ...sums(item, figure),
        }));
    }
    const covered = new Set(
      info.areas.filter((item) => item.kind === "category").flatMap((item) => item.statistics.energy ?? [])
    );
    const shown = info.areas.filter(
      (item) =>
        (item.kind === "category" && (item.statistics.energy?.length ?? 0) > 0) ||
        (item.kind === "device" &&
          item.top_level !== false &&
          !item.statistics.energy?.some((stat) => covered.has(stat))) ||
        item.kind === "other"
    );
    const minusByArea = subtractedDevices(info, shown);
    return shown.map((item) => {
      const minus = (minusByArea.get(item.id) ?? []).flatMap((child) => child.statistics[figure] ?? []);
      return {
        id: item.id,
        name: { text: item.name },
        color: consumers.get(item.id) ?? colors.other,
        plus: item.statistics[figure] ?? [],
        minus,
        ...(minus.length && figure !== "cost" ? { floor: true } : {}),
      };
    });
  }
  const color =
    figure === "export"
      ? colors.export
      : area.kind === "solar"
        ? colors.solar
        : (consumers.get(area.id) ??
          (figure === "heat" ? colors.heat : figure === "distance" ? colors.car : colors.grid));
  return [{ id: figure, name: { text: area.name }, color, ...sums(area, figure) }];
}
