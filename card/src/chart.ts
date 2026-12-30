// The history chart on Home Assistant's own chart element `ha-chart-base`
// (ECharts), set up like HA's energy graphs: stacked bars with rounded caps,
// optional lines on a second axis, HA's legend, and the axis tooltip. `ha-chart-base` is internal to the
// frontend and loaded lazily; outside Home Assistant there is none.

const WAIT_MS = 10_000;

type CardHelpers = { createCardElement(config: Record<string, unknown>): unknown };

let ready: Promise<boolean> | undefined;

/** Resolves true once `ha-chart-base` is defined. HA loads it with its chart
 * cards, so creating a statistics graph card pulls it in. */
export function chartReady(): Promise<boolean> {
  if (customElements.get("ha-chart-base")) return Promise.resolve(true);
  const loadCardHelpers = (
    window as unknown as { loadCardHelpers?: () => Promise<CardHelpers> }
  ).loadCardHelpers;
  // Outside a dashboard the element will not come.
  if (!loadCardHelpers) return Promise.resolve(false);
  ready ??= (async () => {
    try {
      const helpers = await loadCardHelpers();
      helpers.createCardElement({ type: "statistics-graph", entities: [] });
    } catch {
      // Another card may still load it.
    }
    const timeout = new Promise<boolean>((resolve) =>
      setTimeout(() => resolve(false), WAIT_MS)
    );
    return Promise.race([
      customElements.whenDefined("ha-chart-base").then(() => true),
      timeout,
    ]);
  })();
  return ready;
}

/** Tells whether `ha-chart-base` is there, and again if it comes after the wait. */
export function watchChart(callback: (available: boolean) => void): void {
  void chartReady().then(callback);
  void customElements.whenDefined("ha-chart-base").then(() => callback(true));
}

export interface ChartSeries {
  id: string;
  name: string;
  /** A real color: ECharts cannot read CSS variables. */
  color: string;
  values: Array<number | null>;
  /** Whether the series counts towards the total; the feed-in does not. */
  inTotal?: boolean;
}

export interface ChartLine extends ChartSeries {
  /** A value as shown in the tooltip, with its unit. */
  format: (value: number) => string;
  /** Dashed for figures of the card, dotted for other statistics. */
  dash?: "dashed" | "dotted";
  /** A value that holds for its whole slot, such as an hour's price. */
  step?: boolean;
}

/** The time axis, as Home Assistant's energy graphs set it: from the first
 * slot to the last, so `ha-chart-base` labels it as theirs. Months and years
 * name themselves, as on Home Assistant's monthly energy graphs. */
export interface TimeAxis {
  min: number;
  max: number;
  /** Bars per month or per year; else `ha-chart-base` labels by the range. */
  period?: "month" | "year";
  language: string;
}

export interface ChartInput {
  /** The start of each slot, where its bar stands. */
  slots: number[];
  axis: TimeAxis;
  /** The tooltip heading of each slot. */
  labels: string[];
  series: ChartSeries[];
  /** The same bars for the period compared with, slot by slot, as HA's energy
   * graphs show them: paler, next to the bars of the selection. */
  compare?: { series: ChartSeries[]; labels: string[] };
  /** The bars' unit, as the axis name. */
  unit: string;
  total: string;
  /** A bar's value as shown in the tooltip, with its unit. */
  format: (value: number) => string;
  /** Axis ticks in the user's number format. */
  tick: (value: number) => string;
  /** The second axis's ticks; without it as the first's. */
  lineTick?: (value: number) => string;
  /** Lines on a second axis, for example a price or a temperature. */
  lines?: ChartLine[];
  lineUnit?: string;
}

const COMPARE = "compare-";

const hex2 = (alpha: number) =>
  Math.round(alpha * 255)
    .toString(16)
    .padStart(2, "0");

/** A color with alpha, for ECharts. */
export function withAlpha(color: string, alpha: number): string {
  const value = color.trim();
  if (/^#[0-9a-f]{6}$/i.test(value)) return value + hex2(alpha);
  if (/^#[0-9a-f]{3}$/i.test(value))
    return `#${[...value.slice(1)].map((c) => c + c).join("")}${hex2(alpha)}`;
  const rgb = value.match(/^rgba?\(([^)]+)\)/i);
  if (rgb) {
    const [r, g, b] = rgb[1].split(/[ ,/]+/).filter(Boolean);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }
  return value;
}

const escape = (text: string) =>
  text.replace(
    /[&<>"']/g,
    (c) => `&#${c.charCodeAt(0)};`
  );

const safeColor = (color: string) =>
  /^[#a-z0-9(),.%/\s-]+$/i.test(color.trim()) ? color.trim() : "";

const marker = (color: string) =>
  `<span style="display:inline-block;margin-inline-end:4px;border-radius:10px;width:10px;height:10px;background-color:${escape(safeColor(color))}"></span>`;

interface TooltipParam {
  dataIndex: number;
  seriesId?: string;
  seriesName?: string;
  color?: string;
  /** The slot's time and its value. */
  value?: [number, number | null] | null;
}

const valueOf = (p: TooltipParam): number | null => p.value?.[1] ?? null;

/** The next round step at or above a value: 1, 2, 2.5, or 5 times a power of ten. */
function roundStep(value: number): number {
  if (value <= 0) return 1;
  const power = 10 ** Math.floor(Math.log10(value));
  const fraction = value / power;
  const factor = [1, 2, 2.5, 5, 10].find((item) => fraction <= item * (1 + 1e-9)) ?? 10;
  return factor * power;
}

const clean = (value: number) => Number(value.toFixed(10));

export interface AxisRange {
  min: number;
  max: number;
  interval: number;
}

/** Ranges of the bar and the line axis that put both zeros on one height, with
 * ticks on the same grid lines. Only needed where a side goes below zero. */
export function alignedAxes(
  bars: { min: number; max: number },
  lines: { min: number; max: number }
): { bar: AxisRange; line: AxisRange } | undefined {
  if (bars.min >= 0 && lines.min >= 0) return undefined;
  const step = roundStep((bars.max - bars.min) / 6);
  const up = Math.max(Math.ceil(clean(bars.max / step)), lines.max > 0 ? 1 : 0);
  const down = Math.max(Math.ceil(clean(-bars.min / step)), lines.min < 0 ? 1 : 0);
  const lineStep = roundStep(
    Math.max(up ? lines.max / up : 0, down ? -lines.min / down : 0)
  );
  return {
    bar: { min: clean(-down * step), max: clean(up * step), interval: step },
    line: { min: clean(-down * lineStep), max: clean(up * lineStep), interval: lineStep },
  };
}

/** Below this, an amount reads as zero, in kWh or money. */
const NOTHING = 0.0005;

/** Whether a value does not read as zero. */
const visible = (value: number | null | undefined): value is number =>
  value !== null && value !== undefined && Math.abs(value) >= NOTHING;

/** Whether a series has a value in its period that does not read as zero. */
export const occurs = (values: Array<number | null>): boolean => values.some(visible);

/** Bars of one stack. The outermost bar of each side gets the rounded cap. */
function stackedBars(series: ChartSeries[], slots: number[], stack: string, compare: boolean) {
  return series.map((item, k) => ({
    id: compare ? COMPARE + item.id : item.id,
    type: "bar",
    name: item.name,
    stack,
    cursor: "default",
    barMaxWidth: 50,
    // As HA's energy graphs: the compared period paler, with a paler edge.
    color: withAlpha(item.color, compare ? 0x32 / 255 : 0x7f / 255),
    itemStyle: { borderColor: compare ? withAlpha(item.color, 0x7f / 255) : item.color },
    data: slots.map((slot, i) => {
      const value = item.values[i] ?? null;
      const shown = visible(value);
      const outer =
        shown &&
        series
          .slice(k + 1)
          .every((other) => {
            const next = other.values[i];
            return !visible(next) || Math.sign(next) !== Math.sign(value);
          });
      return {
        value: [slot, shown ? value : value === null ? null : 0],
        itemStyle: !shown
          ? { borderWidth: 0 }
          : outer
            ? { borderRadius: value > 0 ? [4, 4, 0, 0] : [0, 0, 4, 4] }
            : undefined,
      };
    }),
  }));
}

/** The extent of stacked bars: per slot the sum of each side. */
function stackedExtent(series: ChartSeries[], slots: number): { min: number; max: number } {
  let min = 0;
  let max = 0;
  for (let i = 0; i < slots; i += 1) {
    const values = series.map((item) => item.values[i] ?? 0);
    max = Math.max(max, values.filter((value) => value > 0).reduce((sum, value) => sum + value, 0));
    min = Math.min(min, values.filter((value) => value < 0).reduce((sum, value) => sum + value, 0));
  }
  return { min, max };
}

/** Days around the first and last month, as Home Assistant's monthly graphs. */
const MONTH_PADDING_MS = 5 * 24 * 3_600_000;

/** The x axis. `ha-chart-base` labels a time axis as Home Assistant's graphs:
 * hours with the date bold at midnight, days with the first of a month bold.
 * Months and years get the labels of Home Assistant's monthly graphs. */
export function timeAxis(axis: TimeAxis): Record<string, unknown> {
  const format = (options: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(axis.language, options);
  if (axis.period === "month") {
    const month = format({ month: "long" });
    const monthYear = format({ month: "long", year: "numeric" });
    const first = new Date(axis.min);
    const last = new Date(axis.max);
    const months = (last.getFullYear() - first.getFullYear()) * 12 + last.getMonth() - first.getMonth();
    return {
      type: "time",
      min: new Date(axis.min - MONTH_PADDING_MS),
      max: new Date(axis.max + MONTH_PADDING_MS),
      axisLabel: {
        formatter: (value: number) => {
          const date = new Date(value);
          return date.getMonth() === 0 ? `{bold|${monthYear.format(date)}}` : month.format(date);
        },
      },
      splitNumber: Math.min(months, 5),
    };
  }
  if (axis.period === "year") {
    const year = format({ year: "numeric" });
    const years = new Date(axis.max).getFullYear() - new Date(axis.min).getFullYear();
    return {
      type: "time",
      min: new Date(axis.min - 6 * MONTH_PADDING_MS),
      max: new Date(axis.max + 6 * MONTH_PADDING_MS),
      axisLabel: { formatter: (value: number) => year.format(new Date(value)) },
      minInterval: 365 * 24 * 3_600_000,
      splitNumber: Math.max(years, 1),
    };
  }
  return { type: "time", min: new Date(axis.min), max: new Date(axis.max) };
}

/** The data and options for `ha-chart-base`. Values can be negative, for
 * example a heat pump's saving in a month of cheap gas: those bars stack
 * downwards. Series are told apart by their ids, never by their names. */
export function barChart(chart: ChartInput) {
  // Align compared values to the main period's slots so a longer compared
  // period (such as January compared with February) never emits undefined slots.
  const compareTrimmed = chart.compare && {
    series: chart.compare.series.map((item) => ({ ...item, values: item.values.slice(0, chart.slots.length) })),
    labels: chart.compare.labels.slice(0, chart.slots.length),
  };
  // The legend names only what occurs: a series without a value in the
  // selection or the comparison, or a line without one, is left out.
  const shown = new Set(
    [...chart.series, ...(compareTrimmed?.series ?? [])].filter((item) => occurs(item.values)).map((item) => item.id)
  );
  const input: ChartInput = {
    ...chart,
    series: chart.series.filter((item) => shown.has(item.id)),
    compare: compareTrimmed && {
      ...compareTrimmed,
      series: compareTrimmed.series.filter((item) => shown.has(item.id)),
    },
    lines: (chart.lines ?? []).filter((line) => occurs(line.values)),
  };
  const lines = input.lines ?? [];
  const compare = input.compare;
  // Compared bars come first, so they stand left of the selection's.
  const bars = [
    ...(compare ? stackedBars(compare.series, input.slots, "compare", true) : []),
    ...stackedBars(input.series, input.slots, "main", false),
  ];
  // Lines explain the bars and stay behind them: thin, dashed, no symbols.
  const lineData = lines.map((line) => ({
    id: line.id,
    type: "line",
    name: line.name,
    yAxisIndex: 1,
    color: line.color,
    symbol: "none",
    showSymbol: false,
    step: line.step ? "middle" : false,
    lineStyle: { width: 1.5, type: line.dash ?? "dashed", color: line.color },
    z: 1,
    connectNulls: true,
    data: line.values.map((value, i) => [input.slots[i], value]),
  }));
  const data = [...bars, ...lineData];
  const lineFormat = new Map(lines.map((line) => [line.id, line.format]));
  const excluded = new Set(
    input.series
      .filter((series) => series.inTotal === false)
      .flatMap((series) => [series.id, COMPARE + series.id])
  );

  /** The bars of one period in the tooltip, with their total. */
  const section = (heading: string, params: TooltipParam[]): string => {
    const shown = params.filter((p) => valueOf(p));
    if (!shown.length) return "";
    const rows = shown.map(
      (p) => `${marker(String(p.color ?? ""))}${escape(p.seriesName ?? "")}: ${escape(input.format(valueOf(p) ?? 0))}`
    );
    const sum = shown
      .filter((p) => !excluded.has(p.seriesId ?? ""))
      .reduce((total, p) => total + (valueOf(p) ?? 0), 0);
    return (
      `<b>${escape(heading)}</b><br>${rows.join("<br>")}` +
      (shown.length > 1 ? `<br><b>${escape(input.total)}: ${escape(input.format(sum))}</b>` : "")
    );
  };

  const tooltip = (params: unknown): Node => {
    const list = (Array.isArray(params) ? params : [params]) as TooltipParam[];
    const element = document.createElement("div");
    if (!list.length) return element;
    const index = list[0].dataIndex;
    const isLine = (p: TooltipParam) => lineFormat.has(p.seriesId ?? "");
    const isCompared = (p: TooltipParam) => (p.seriesId ?? "").startsWith(COMPARE);
    const lineRows = list
      .filter((p) => isLine(p) && valueOf(p) !== null)
      .map(
        (p) =>
          `${marker(String(p.color ?? ""))}${escape(p.seriesName ?? "")}: ${escape(lineFormat.get(p.seriesId ?? "")?.(valueOf(p) ?? 0) ?? "")}`
      );
    const heading = input.labels[index] ?? "";
    const main = section(heading, list.filter((p) => !isLine(p) && !isCompared(p)));
    const compared = compare
      ? section(compare.labels[index] ?? "", list.filter((p) => isCompared(p)))
      : "";
    const parts = [main || `<b>${escape(heading)}</b>`];
    if (lineRows.length) parts[0] += `<br>${lineRows.join("<br>")}`;
    if (compared) parts.push(compared);
    element.innerHTML = parts.join("<br><br>");
    return element;
  };

  const barAxis = {
    type: "value",
    name: input.unit,
    nameGap: 2,
    nameTextStyle: { align: "left" },
    axisLabel: { formatter: input.tick },
    splitLine: { show: true },
  };
  const lineAxis = {
    type: "value",
    name: input.lineUnit ?? "",
    nameGap: 2,
    nameTextStyle: { align: "right" },
    axisLabel: { formatter: input.lineTick ?? input.tick },
    splitLine: { show: false },
  };
  if (lines.length) {
    // Bars stack, so each side's extent is the sum of a slot.
    const slots = input.slots.length;
    const own = stackedExtent(input.series, slots);
    const other = compare ? stackedExtent(compare.series, slots) : own;
    const lineValues = lines.flatMap((line) =>
      line.values.filter((value): value is number => value !== null)
    );
    const lineMin = Math.min(0, ...lineValues);
    const aligned = alignedAxes(
      { min: Math.min(own.min, other.min), max: Math.max(own.max, other.max) },
      { min: lineMin, max: Math.max(0, ...lineValues) }
    );
    if (aligned) {
      Object.assign(barAxis, aligned.bar);
      Object.assign(lineAxis, aligned.line);
      // A line that never goes below zero needs no ticks there.
      const lineTick = input.lineTick ?? input.tick;
      if (lineMin >= 0) {
        lineAxis.axisLabel = { formatter: (value: number) => (value < 0 ? "" : lineTick(value)) };
      }
    }
  }
  const options = {
    xAxis: timeAxis(input.axis),
    // One axis is given as an object, as HA's own energy graphs do.
    yAxis: lines.length ? [barAxis, lineAxis] : barAxis,
    grid: { top: 15, bottom: 0, left: 1, right: 1, containLabel: true },
    legend: {
      show: true,
      type: "custom",
      // A legend entry shows and hides the compared bars along with its own.
      data: [...input.series, ...lines].map((series) => ({
        id: series.id,
        secondaryIds: compare?.series.some((item) => item.id === series.id) ? [COMPARE + series.id] : [],
        name: series.name,
      })),
    },
    // HA renders the tooltip with lit, which shows a string as text. The axis
    // pointer stays ECharts' dashed line, which HA's chart theme colors.
    tooltip: { trigger: "axis", formatter: tooltip },
  };
  // ha-chart-base updates series with ECharts' replaceMerge, which keeps
  // existing ids at their old indices and appends new ones. A change in the
  // ordered series ids needs a fresh chart so stacks keep their order,
  // compared bars stay on the left, and a second y-axis comes and goes cleanly.
  const seriesKey = data.map((series) => series.id).join("\0");
  return { data, options, seriesKey };
}

export interface ShareItem {
  id: string;
  name: string;
  /** A real color: ECharts cannot read CSS variables. */
  color: string;
  value: number;
}

export interface ShareChartInput {
  items: ShareItem[];
  /** Label of the sum in the middle. */
  total: string;
  /** The sum and each value, with their unit. */
  format: (value: number) => string;
  percent: (value: number) => string;
  centerColor: string;
  labelColor: string;
  /** Parts hidden in the legend. */
  hidden: Set<string>;
  /** Each part's value in the compared period, shown as an inner ring. */
  compare?: number[];
  /** The compared period's name in the tooltip. */
  compared?: string;
}

/** Shares of a whole, in percent; zero when there is nothing. */
export function shares(values: number[]): number[] {
  const sum = values.reduce((total, value) => total + Math.max(0, value), 0);
  return values.map((value) => (sum > 0 ? (Math.max(0, value) / sum) * 100 : 0));
}

/** The angles of the parts of a ring: from twelve o'clock clockwise, as
 * ECharts' pie goes. */
function anglesOf(percents: number[]): Array<[number, number]> {
  const angles: Array<[number, number]> = [];
  let at = -Math.PI / 2;
  for (const p of percents) {
    const to = at + (p / 100) * 2 * Math.PI;
    angles.push([at, to]);
    at = to;
  }
  return angles;
}

/** The data and options for a donut like HA's devices graph in its pie mode:
 * a ring of parts with their labels outside and the sum in the middle. With a
 * compared period, that period forms a paler inner ring, as in HA. HA's
 * ECharts build loads the pie chart only for its own cards, so each part is a
 * custom series that draws its sector; a part hidden in the legend leaves the
 * ring to the others. The ring has a fixed diameter, so it is the same size
 * wherever the card sits. */
export function shareChart(input: ShareChartInput) {
  const values = input.items.map((item) => (input.hidden.has(item.id) ? 0 : item.value));
  const pct = shares(values);
  const sum = values.reduce((total, value) => total + Math.max(0, value), 0);
  const angles = anglesOf(pct);
  const compare = input.compare?.map((value, k) => (input.hidden.has(input.items[k].id) ? 0 : value));
  const comparePct = compare ? shares(compare) : [];
  const compareAngles = anglesOf(comparePct);
  // ECharts may keep the first renderItem of a series when the data changes,
  // so everything that changes travels in the data and is read with value().
  type Api = { getWidth(): number; getHeight(): number; value(dim: number): number };
  // HA's radii: 40 to 70 % of the space, or 50 to 70 % around the compared
  // period at 30 to 50 %.
  const ring = (api: Api) => {
    const r = Math.min(90, api.getWidth() / 2 - 8, api.getHeight() / 2 - 8);
    return { cx: api.getWidth() / 2, cy: api.getHeight() / 2, r, r0: (r * (compare ? 50 : 40)) / 70 };
  };
  const data: Array<Record<string, unknown>> = input.items.map((item, k) => ({
    id: item.id,
    type: "custom",
    name: item.name,
    coordinateSystem: "none",
    cursor: "default",
    color: withAlpha(item.color, 0.5),
    data: [[values[k], angles[k][0], angles[k][1], pct[k]]],
    renderItem: (_params: unknown, api: Api) => {
      const from = api.value(1);
      const to = api.value(2);
      if (!(to - from > 0)) return null;
      const g = ring(api);
      const children: Array<Record<string, unknown>> = [
        {
          type: "sector",
          shape: { ...g, startAngle: from, endAngle: to, cornerRadius: 4 },
          style: { fill: withAlpha(item.color, 0.5), stroke: item.color, lineWidth: 1 },
        },
      ];
      // Labels outside the ring, from 15 degrees up, as HA's pie.
      if (to - from >= (15 * Math.PI) / 180) {
        const mid = (from + to) / 2;
        const right = Math.cos(mid) >= 0;
        const p0 = [g.cx + Math.cos(mid) * g.r, g.cy + Math.sin(mid) * g.r];
        const p1 = [g.cx + Math.cos(mid) * (g.r + 10), g.cy + Math.sin(mid) * (g.r + 10)];
        const p2 = [p1[0] + (right ? 10 : -10), p1[1]];
        children.push(
          { type: "polyline", silent: true, shape: { points: [p0, p1, p2] }, style: { stroke: item.color, fill: "none" } },
          {
            type: "text",
            silent: true,
            x: p2[0] + (right ? 4 : -4),
            y: p2[1],
            style: {
              text: `${item.name}\n${input.percent(api.value(3))}`,
              fill: input.labelColor,
              fontSize: 12,
              lineHeight: 16,
              align: right ? "left" : "right",
              verticalAlign: "middle",
            },
          }
        );
      }
      return { type: "group", children };
    },
  }));
  if (compare) {
    input.items.forEach((item, k) => {
      data.push({
        id: `compare-${item.id}`,
        type: "custom",
        name: item.name,
        coordinateSystem: "none",
        cursor: "default",
        data: [[compare[k], compareAngles[k][0], compareAngles[k][1], comparePct[k]]],
        renderItem: (_params: unknown, api: Api) => {
          const from = api.value(1);
          const to = api.value(2);
          if (!(to - from > 0)) return null;
          const g = ring(api);
          return {
            type: "sector",
            shape: { cx: g.cx, cy: g.cy, r: g.r0, r0: (g.r * 30) / 70, startAngle: from, endAngle: to, cornerRadius: 4 },
            style: { fill: withAlpha(item.color, 0x32 / 255), stroke: withAlpha(item.color, 0x7f / 255), lineWidth: 1 },
          };
        },
      });
    });
  }
  data.push({
    id: "total",
    type: "custom",
    coordinateSystem: "none",
    silent: true,
    tooltip: { show: false },
    data: [[sum]],
    renderItem: (_params: unknown, api: Api) => {
      const g = ring(api);
      return {
        type: "text",
        x: g.cx,
        y: g.cy,
        // Inside the compared ring there is room for the amount only.
        style: {
          text: compare ? input.format(api.value(0)) : `${input.total}\n${input.format(api.value(0))}`,
          fill: input.centerColor,
          fontSize: compare ? 12 : 14,
          lineHeight: 24,
          fontWeight: "bold",
          align: "center",
          verticalAlign: "middle",
        },
      };
    },
  });
  const options = {
    xAxis: { show: false },
    yAxis: { show: false },
    // The card draws its own legend below the chart.
    legend: { show: false },
    tooltip: {
      show: true,
      trigger: "item",
      formatter: (p: { seriesId?: string; value?: number[] }): Node | string => {
        const compared = (p.seriesId ?? "").startsWith("compare-");
        const id = compared ? (p.seriesId ?? "").slice("compare-".length) : p.seriesId;
        const k = input.items.findIndex((item) => item.id === id);
        if (k < 0) return "";
        const item = input.items[k];
        const element = document.createElement("div");
        const value = p.value?.[0] ?? (compared ? (compare?.[k] ?? 0) : values[k]);
        const percent = p.value?.[3] ?? (compared ? comparePct[k] : pct[k]);
        element.innerHTML =
          `<b>${escape(item.name)}${compared && input.compared ? ` · ${escape(input.compared)}` : ""}</b>` +
          `<br>${marker(item.color)}${escape(input.format(value))} (${escape(input.percent(percent))})`;
        return element;
      },
    },
  };
  return { data, options };
}
