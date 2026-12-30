// The history chart: how long its bars are, where "all years" begins, and how
// the compared period stands next to the selection.

import assert from "node:assert/strict";
import { test } from "node:test";

import { barChart, shareChart, timeAxis } from "../src/chart";
import { fromFirstValue, meansPerSlot, periodOf, slotsOf, valuesPerSlot } from "../src/history";

const range = (from: Date, to: Date) => ({ start: from.getTime(), end: to.getTime() - 1 });

test("bars are as long as in Home Assistant's energy graphs", () => {
  assert.equal(periodOf(range(new Date(2026, 4, 3), new Date(2026, 4, 4))), "hour");
  assert.equal(periodOf(range(new Date(2026, 4, 3), new Date(2026, 4, 6))), "hour");
  assert.equal(periodOf(range(new Date(2026, 4, 3), new Date(2026, 4, 10))), "day");
  assert.equal(periodOf(range(new Date(2026, 4, 1), new Date(2026, 5, 1))), "day");
  assert.equal(periodOf(range(new Date(2026, 0, 1), new Date(2027, 0, 1))), "month");
  assert.equal(periodOf(range(new Date(2026, 0, 1), new Date(2026, 2, 1))), "month");
  // Not whole months: days, however long.
  assert.equal(periodOf(range(new Date(2026, 0, 5), new Date(2026, 3, 5))), "day");
  // The change to summer time (in Europe on 29 March 2026) costs no day.
  assert.equal(periodOf(range(new Date(2026, 2, 28), new Date(2026, 2, 31))), "hour");
  assert.equal(periodOf(range(new Date(2026, 2, 28), new Date(2026, 3, 1))), "day");
});

test("the day after the period stays out of the last bar", () => {
  // Home Assistant also returns the day that begins at the end asked for.
  const period = range(new Date(2026, 8, 12), new Date(2026, 9, 12));
  const slots = slotsOf(period, periodOf(period));
  const rows = [
    { start: new Date(2026, 8, 12).getTime(), change: 1, mean: 10 },
    { start: new Date(2026, 9, 11).getTime(), change: 2, mean: 20 },
    { start: new Date(2026, 9, 12).getTime(), change: 4, mean: 40 },
  ];
  assert.equal(slots.length, 30);
  const values = valuesPerSlot(rows, slots, "day");
  assert.equal(values[0], 1);
  assert.equal(values[29], 2);
  assert.equal(values.reduce<number>((sum, value) => sum + (value ?? 0), 0), 3);
  assert.equal(meansPerSlot(rows, slots, "day")[29], 20);
  // Months: the January after a year stays out of its December.
  const year = range(new Date(2025, 0, 1), new Date(2026, 0, 1));
  const months = slotsOf(year, "month");
  const monthly = [
    { start: new Date(2025, 11, 1).getTime(), change: 5 },
    { start: new Date(2026, 0, 1).getTime(), change: 7 },
  ];
  assert.equal(valuesPerSlot(monthly, months, "month")[11], 5);
});

test("all years begin with the first value of any series", () => {
  assert.equal(fromFirstValue([[null, null, 3, 4], [null, 0, null, 1]], 4), 1);
  assert.equal(fromFirstValue([[null, null]], 2), 0);
});

test("compared bars stand left, paler, and go with their legend entry", () => {
  const series = [{ id: "solar", name: "Solar", color: "#ff9800", values: [1, 2] }];
  const chart = barChart({
    slots: [0, 86_400_000],
    axis: { min: 0, max: 86_400_000, language: "en" },
    labels: ["1", "2"],
    series,
    compare: { series: [{ ...series[0], values: [3, 4] }], labels: ["a", "b"] },
    unit: "kWh",
    total: "Total",
    format: String,
    tick: String,
  });
  const bars = chart.data as Array<{ id: string; stack: string; color: string }>;
  assert.deepEqual(
    bars.map((bar) => [bar.id, bar.stack, bar.color]),
    [
      ["compare-solar", "compare", "#ff980032"],
      ["solar", "main", "#ff98007f"],
    ]
  );
  assert.deepEqual(chart.options.legend.data, [{ id: "solar", secondaryIds: ["compare-solar"], name: "Solar" }]);
});

test("the legend names only what occurs in the selection or the comparison", () => {
  const chart = barChart({
    slots: [0, 86_400_000],
    axis: { min: 0, max: 86_400_000, language: "en" },
    labels: ["1", "2"],
    series: [
      { id: "cheap", name: "Grid cheap", color: "#90caf9", values: [1, 2] },
      { id: "expensive", name: "Grid expensive", color: "#1565c0", values: [0, null] },
      { id: "solar", name: "Solar", color: "#ff9800", values: [0, 0] },
    ],
    compare: {
      series: [
        { id: "cheap", name: "Grid cheap", color: "#90caf9", values: [1, 1] },
        { id: "expensive", name: "Grid expensive", color: "#1565c0", values: [0, 0] },
        { id: "solar", name: "Solar", color: "#ff9800", values: [0.4, 0] },
      ],
      labels: ["a", "b"],
    },
    lines: [{ id: "price", name: "Avg. grid price", color: "#9e9e9e", values: [null, null], format: String }],
    unit: "kWh",
    total: "Total",
    format: String,
    tick: String,
  });
  assert.deepEqual(
    chart.options.legend.data.map((entry) => entry.id),
    ["cheap", "solar"]
  );
});

test("seriesKey changes whenever the series list or order changes, and stays stable otherwise", () => {
  const base = {
    slots: [0, 86_400_000],
    axis: { min: 0, max: 86_400_000, language: "en" },
    labels: ["1", "2"],
    unit: "kWh",
    total: "Total",
    format: String,
    tick: String,
  };
  const withoutSolar = barChart({
    ...base,
    series: [
      { id: "solar", name: "Solar", color: "#ff9800", values: [0, 0] },
      { id: "cheap", name: "Grid cheap", color: "#90caf9", values: [1, 2] },
      { id: "grid", name: "Grid normal", color: "#488fc2", values: [3, 4] },
    ],
  });
  const withSolar = barChart({
    ...base,
    series: [
      { id: "solar", name: "Solar", color: "#ff9800", values: [2, 0] },
      { id: "cheap", name: "Grid cheap", color: "#90caf9", values: [1, 2] },
      { id: "grid", name: "Grid normal", color: "#488fc2", values: [3, 4] },
    ],
  });
  const sameSeriesDifferentValues = barChart({
    ...base,
    series: [
      { id: "solar", name: "Solar", color: "#ff9800", values: [0, 5] },
      { id: "cheap", name: "Grid cheap", color: "#90caf9", values: [2, 1] },
      { id: "grid", name: "Grid normal", color: "#488fc2", values: [6, 3] },
    ],
  });
  const withCompare = barChart({
    ...base,
    series: [
      { id: "solar", name: "Solar", color: "#ff9800", values: [2, 0] },
      { id: "cheap", name: "Grid cheap", color: "#90caf9", values: [1, 2] },
      { id: "grid", name: "Grid normal", color: "#488fc2", values: [3, 4] },
    ],
    compare: {
      series: [
        { id: "solar", name: "Solar", color: "#ff9800", values: [1, 1] },
        { id: "cheap", name: "Grid cheap", color: "#90caf9", values: [1, 1] },
        { id: "grid", name: "Grid normal", color: "#488fc2", values: [2, 2] },
      ],
      labels: ["a", "b"],
    },
  });
  const withLine = barChart({
    ...base,
    series: [
      { id: "solar", name: "Solar", color: "#ff9800", values: [2, 0] },
      { id: "cheap", name: "Grid cheap", color: "#90caf9", values: [1, 2] },
      { id: "grid", name: "Grid normal", color: "#488fc2", values: [3, 4] },
    ],
    lines: [{ id: "line_price", name: "Price", color: "#727272", values: [30, 28], format: String }],
  });

  assert.notEqual(withoutSolar.seriesKey, withSolar.seriesKey);
  assert.equal(withSolar.seriesKey, sameSeriesDifferentValues.seriesKey);
  assert.notEqual(withSolar.seriesKey, withCompare.seriesKey);
  assert.notEqual(withSolar.seriesKey, withLine.seriesKey);
});

test("stacked bars round only the outermost visible bar on each side, ignoring rounding dust", () => {
  const chart = barChart({
    slots: [0, 86_400_000],
    axis: { min: 0, max: 86_400_000, language: "en" },
    labels: ["1", "2"],
    series: [
      { id: "solar", name: "Solar", color: "#ff9800", values: [5, 2] },
      { id: "grid", name: "Grid", color: "#488fc2", values: [1e-15, 3] },
      { id: "export", name: "Export", color: "#8353d1", values: [-1, 0] },
    ],
    unit: "kWh",
    total: "Total",
    format: String,
    tick: String,
  });
  const [solar, grid, exported] = chart.data as Array<{
    data: Array<{ value: [number, number | null]; itemStyle?: { borderRadius?: number[]; borderWidth?: number } }>;
  }>;

  // Slot 0: grid is floating-point dust, so solar is the top positive bar and export is the bottom negative bar.
  assert.deepEqual(solar.data[0].itemStyle, { borderRadius: [4, 4, 0, 0] });
  assert.deepEqual(grid.data[0], { value: [0, 0], itemStyle: { borderWidth: 0 } });
  assert.deepEqual(exported.data[0].itemStyle, { borderRadius: [0, 0, 4, 4] });
  // Slot 1: grid sits on top of solar, so only grid gets the rounded top corners.
  assert.equal(solar.data[1].itemStyle, undefined);
  assert.deepEqual(grid.data[1].itemStyle, { borderRadius: [4, 4, 0, 0] });
  assert.deepEqual(exported.data[1].itemStyle, { borderWidth: 0 });
});

test("bars stand at their slot's start on a time axis, as Home Assistant's energy graphs", () => {
  const day = 86_400_000;
  const chart = barChart({
    slots: [0, day],
    axis: { min: 0, max: day, language: "en" },
    labels: ["1", "2"],
    series: [{ id: "grid", name: "Grid", color: "#488fc2", values: [1, null] }],
    lines: [{ id: "price", name: "Price", color: "#727272", values: [0.3, 0.2], format: String }],
    unit: "kWh",
    total: "Total",
    format: String,
    tick: String,
  });
  const [bars, line] = chart.data as Array<{ data: Array<{ value: unknown } | unknown[]> }>;
  assert.deepEqual(bars.data.map((item) => (item as { value: unknown }).value), [[0, 1], [day, null]]);
  assert.deepEqual(line.data, [[0, 0.3], [day, 0.2]]);
  // ha-chart-base labels a time axis by its range, as on Home Assistant's graphs.
  assert.equal((chart.options.xAxis as { type: string }).type, "time");
  assert.equal((chart.options.xAxis as { axisLabel?: unknown }).axisLabel, undefined);
});

test("months and years name themselves, January with its year", () => {
  const axis = timeAxis({
    min: new Date(2025, 10, 1).getTime(),
    max: new Date(2026, 1, 1).getTime(),
    period: "month",
    language: "en",
  }) as { axisLabel: { formatter: (value: number) => string } };
  assert.equal(axis.axisLabel.formatter(new Date(2025, 11, 1).getTime()), "December");
  assert.equal(axis.axisLabel.formatter(new Date(2026, 0, 1).getTime()), "{bold|January 2026}");
});

test("the compared period forms a paler inner ring", () => {
  const items = [
    { id: "solar", name: "Solar", color: "#ff9800", value: 3 },
    { id: "grid", name: "Grid", color: "#488fc2", value: 1 },
  ];
  const chart = shareChart({
    items,
    total: "Total",
    format: String,
    percent: String,
    centerColor: "#000",
    labelColor: "#000",
    hidden: new Set(["grid"]),
    compare: [1, 1],
  });
  const ids = (chart.data as Array<{ id: string; data: number[][] }>).map((series) => series.id);
  assert.deepEqual(ids, ["solar", "grid", "compare-solar", "compare-grid", "total"]);
  // A part hidden in the legend leaves both rings to the others.
  const compareGrid = (chart.data as Array<{ id: string; data: number[][] }>).find((s) => s.id === "compare-grid");
  assert.equal(compareGrid?.data[0][3], 0);
});

test("hourly slots step by exact hours and keep autumn DST hours separate", () => {
  const from = new Date(2026, 9, 25, 0, 0, 0, 0);
  const to = new Date(2026, 9, 26, 0, 0, 0, 0);
  const expectedHours = Math.round((to.getTime() - from.getTime()) / 3_600_000);
  const slots = slotsOf(range(from, to), "hour");

  assert.equal(slots.length, expectedHours);
  for (let i = 1; i < slots.length; i += 1) {
    assert.equal(slots[i] - slots[i - 1], 3_600_000);
  }
  const rows = [
    { start: slots[2], change: 1.5 },
    { start: slots[3], change: 2.5 },
  ];
  const values = valuesPerSlot(rows, slots, "hour");
  assert.equal(values[2], 1.5);
  assert.equal(values[3], 2.5);
});

test("compare mode trims extra compared slots so no undefined x-values appear", () => {
  const day = 86_400_000;
  const chart = barChart({
    slots: [0, day],
    axis: { min: 0, max: day, language: "en" },
    labels: ["Feb 1", "Feb 2"],
    series: [
      { id: "grid", name: "Grid", color: "#488fc2", values: [2, 3] },
      { id: "solar", name: "Solar", color: "#ff9800", values: [0, 0] },
    ],
    compare: {
      series: [
        { id: "grid", name: "Grid", color: "#488fc2", values: [1, 2, 9, 8] },
        { id: "solar", name: "Solar", color: "#ff9800", values: [0, 0, 5, 5] },
      ],
      labels: ["Jan 1", "Jan 2", "Jan 3", "Jan 4"],
    },
    unit: "kWh",
    total: "Total",
    format: String,
    tick: String,
  });
  const compareGrid = (
    chart.data as Array<{ id: string; data: Array<{ value: [number, number | null] }> }>
  ).find((s) => s.id === "compare-grid");
  assert.ok(compareGrid);
  assert.equal(compareGrid.data.length, 2);
  assert.ok(compareGrid.data.every((point) => typeof point.value[0] === "number"));
  // Solar occurred only on Jan 3-4 beyond Feb's slots, so it stays out of the legend.
  assert.deepEqual(
    chart.options.legend.data.map((entry) => entry.id),
    ["grid"]
  );
});

test("chart tooltips escape formatted values, units, and untrusted colors", () => {
  const originalDocument = globalThis.document;
  globalThis.document = {
    createElement: () => ({ innerHTML: "" }),
  } as unknown as Document;
  try {
    const bar = barChart({
      slots: [0],
      axis: { min: 0, max: 86_400_000, language: "en" },
      labels: ["Day 1"],
      series: [{ id: "grid", name: "<Grid>", color: "#488fc2", values: [5] }],
      lines: [{ id: "line", name: "Price", color: "#727272", values: [1], format: () => "1 <script>" }],
      unit: "kWh",
      total: "Total",
      format: (v) => `${v} <b>kWh</b>`,
      tick: String,
    });
    const barNode = bar.options.tooltip.formatter([
      { dataIndex: 0, seriesId: "grid", seriesName: "<Grid>", color: 'red" onclick="x()', value: [0, 5] },
      { dataIndex: 0, seriesId: "line", seriesName: "Price", color: "#727272", value: [0, 1] },
    ]) as unknown as { innerHTML: string };
    assert.ok(!barNode.innerHTML.includes("onclick"));
    assert.ok(!barNode.innerHTML.includes("<script>"));
    assert.ok(!barNode.innerHTML.includes("<b>kWh</b>"));

    const ring = shareChart({
      items: [{ id: "grid", name: "Grid", color: 'red" onclick="x()', value: 5 }],
      total: "Total",
      format: (v) => `${v} <img>`,
      percent: (v) => `${v}% <img>`,
      centerColor: "#000",
      labelColor: "#000",
      hidden: new Set(),
    });
    const ringNode = ring.options.tooltip.formatter({ seriesId: "grid", value: [5, 0, 1, 100] }) as unknown as {
      innerHTML: string;
    };
    assert.ok(!ringNode.innerHTML.includes("onclick"));
    assert.ok(!ringNode.innerHTML.includes("<img>"));
  } finally {
    globalThis.document = originalDocument;
  }
});
