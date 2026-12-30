// Reactivity, editors, date selection, info cache, accessibility, and
// formatting regressions across the frontend cards.

import "./dom";

import assert from "node:assert/strict";
import { test } from "node:test";
import type { TemplateResult } from "lit";

import { ElectricityLensBreakdownCardEditor } from "../src/breakdown-editor";
import { ElectricityLensBreakdownCard } from "../src/electricity-lens-breakdown-card";
import { ElectricityLensFiguresCard } from "../src/electricity-lens-figures-card";
import { ElectricityLensFlowCard } from "../src/electricity-lens-flow-card";
import { ElectricityLensHistoryCard } from "../src/electricity-lens-history-card";
import { ElectricityLensSavingsCard } from "../src/electricity-lens-savings-card";
import { followEnergyDate } from "../src/energy-date";
import { explanation } from "../src/explain";
import { ElectricityLensFiguresCardEditor } from "../src/figures-editor";
import { splitUnit } from "../src/format";
import { ElectricityLensHistoryCardEditor } from "../src/history-editor";
import { loadInfo } from "../src/info";
import { localizer } from "../src/localize";
import type { FigureArea, FiguresInfo, HomeAssistant } from "../src/types";

const area = (
  id: string,
  kind: FigureArea["kind"],
  statistics: FigureArea["statistics"],
  name = id
): FigureArea => ({ id, kind, name, statistics });

const baseHass = (overrides: Partial<HomeAssistant> = {}): HomeAssistant =>
  ({
    language: "en",
    locale: { language: "en" },
    config: { currency: "EUR" },
    entities: {},
    states: {},
    themes: {},
    selectedTheme: null,
    connection: {},
    callWS: async () => ({}),
    ...overrides,
  }) as unknown as HomeAssistant;

const collectHtml = (value: unknown): string => {
  if (!value || typeof value !== "object") return String(value ?? "");
  if (Array.isArray(value)) return value.map(collectHtml).join("");
  if ("strings" in value && "values" in value) {
    const tpl = value as TemplateResult;
    return tpl.strings.reduce((acc, part, i) => acc + part + (i < tpl.values.length ? collectHtml(tpl.values[i]) : ""), "");
  }
  return "";
};

test("splitUnit splits Italian return values and unspaced percentages", () => {
  assert.deepEqual(splitUnit("2,5% all'anno"), ["2,5", "% all'anno"]);
  assert.deepEqual(splitUnit("2.5 % a year"), ["2.5", "% a year"]);
  assert.deepEqual(splitUnit("2,5 % p. a."), ["2,5", "% p. a."]);
  assert.deepEqual(splitUnit("45%"), ["45", "%"]);
  assert.deepEqual(splitUnit("45\u00a0%"), ["45", "%"]);
  assert.deepEqual(splitUnit("€437"), ["€437", ""]);
});

test("followEnergyDate waits for a dashboard's own collection before falling back to stale _energy", () => {
  const prevLocation = globalThis.location;
  const prevWindow = globalThis.window;
  const scheduled: Array<() => void> = [];
  let nextId = 1;
  Object.defineProperty(globalThis, "location", {
    configurable: true,
    value: { pathname: "/electricity-lens/costs" },
  });
  Object.defineProperty(globalThis, "window", {
    configurable: true,
    value: {
      setTimeout: (fn: () => void) => {
        scheduled.push(fn);
        return nextId++;
      },
      clearTimeout: () => undefined,
    },
  });
  try {
    let attachedTo = "";
    const makeCollection = (name: string) => ({
      subscribe: (cb: (data: { start: Date; end: Date }) => void) => {
        attachedTo = name;
        cb({ start: new Date("2025-05-01T00:00:00Z"), end: new Date("2025-05-02T00:00:00Z") });
        return () => undefined;
      },
    });
    const connection: Record<string, unknown> = { _energy: makeCollection("_energy") };
    const seen: unknown[] = [];

    const stop = followEnergyDate(connection, undefined, (range) => seen.push(range));
    // Must not attach to stale _energy on the first try.
    assert.equal(attachedTo, "");
    assert.equal(seen.length, 0);

    // Dashboard's own collection appears before fallback threshold.
    connection["_energy_electricity-lens"] = makeCollection("_energy_electricity-lens");
    scheduled.shift()?.();
    assert.equal(attachedTo, "_energy_electricity-lens");
    assert.equal(seen.length, 1);
    stop();

    // Without dashboard collection, falls back to _energy before emitting null.
    attachedTo = "";
    seen.length = 0;
    scheduled.length = 0;
    const conn2: Record<string, unknown> = { _energy: makeCollection("_energy") };
    const stop2 = followEnergyDate(conn2, undefined, (range) => seen.push(range));
    assert.equal(attachedTo, "");
    scheduled.shift()?.(); // try 1: still waits
    assert.equal(attachedTo, "");
    scheduled.shift()?.(); // try 2: falls back to _energy without null
    assert.equal(attachedTo, "_energy");
    assert.equal(seen.length, 1);
    assert.notEqual(seen[0], null);
    stop2();
  } finally {
    Object.defineProperty(globalThis, "location", { configurable: true, value: prevLocation });
    Object.defineProperty(globalThis, "window", { configurable: true, value: prevWindow });
  }
});

test("cards re-subscribe when collection_key or period changes", () => {
  const prevLocation = globalThis.location;
  const prevWindow = globalThis.window;
  Object.defineProperty(globalThis, "location", { configurable: true, value: { pathname: "/energy" } });
  Object.defineProperty(globalThis, "window", {
    configurable: true,
    value: { setTimeout: () => 1, clearTimeout: () => undefined },
  });
  try {
    const events: string[] = [];
    const makeCollection = (name: string) => ({
      subscribe: (cb: (data: { start: Date; end: Date }) => void) => {
        events.push(`sub:${name}`);
        cb({ start: new Date("2025-05-01T00:00:00Z"), end: new Date("2025-05-02T00:00:00Z") });
        return () => events.push(`unsub:${name}`);
      },
    });
    const connection = { _energy_a: makeCollection("a"), _energy_b: makeCollection("b") };
    const connection2 = { _energy_a: makeCollection("a2") };
    const card = new ElectricityLensFiguresCard() as unknown as {
      hass: HomeAssistant;
      isConnected: boolean;
      _infoLoading: boolean;
      setConfig(config: Record<string, unknown>): void;
      shouldUpdate(changed: Map<string, unknown>): boolean;
      willUpdate(changed: Map<string, unknown>): void;
      disconnectedCallback(): void;
    };
    Object.defineProperty(card, "isConnected", { value: true, configurable: true });
    card._infoLoading = true;
    const hass1 = baseHass({ connection });
    card.hass = hass1;
    card.setConfig({ type: "custom:electricity-lens-figures-card", area: "household", figure: "cost", collection_key: "energy_a" });
    assert.equal(card.shouldUpdate(new Map([["hass", undefined], ["_config", undefined]])), true);
    card.willUpdate(new Map([["hass", undefined], ["_config", undefined]]));

    // Pure hass.connection replacement (e.g. websocket reconnect) must pass shouldUpdate() and re-subscribe.
    const hass2 = { ...hass1, connection: connection2 } as unknown as HomeAssistant;
    card.hass = hass2;
    assert.equal(card.shouldUpdate(new Map([["hass", hass1]])), true);
    card.willUpdate(new Map([["hass", hass1]]));

    card.setConfig({ type: "custom:electricity-lens-figures-card", area: "household", figure: "cost", collection_key: "energy_b" });
    card.hass = hass1;
    assert.equal(card.shouldUpdate(new Map([["hass", hass2], ["_config", undefined]])), true);
    card.willUpdate(new Map([["hass", hass2], ["_config", undefined]]));

    card.setConfig({ type: "custom:electricity-lens-figures-card", area: "household", figure: "cost", period: "today" });
    assert.equal(card.shouldUpdate(new Map([["_config", undefined]])), true);
    card.willUpdate(new Map([["_config", undefined]]));
    card.disconnectedCallback();

    assert.deepEqual(events, ["sub:a", "unsub:a", "sub:a2", "unsub:a2", "sub:b", "unsub:b"]);
  } finally {
    Object.defineProperty(globalThis, "location", { configurable: true, value: prevLocation });
    Object.defineProperty(globalThis, "window", { configurable: true, value: prevWindow });
  }
});

test("figures editor ignores stale metadata responses and preserves config before info loads", () => {
  const editor = new ElectricityLensFiguresCardEditor() as unknown as {
    _config?: Record<string, unknown>;
    _info?: FiguresInfo | null;
    _metadata?: { id: string; value: unknown };
    _metadataFor?: string;
    _metadataLoaded(id: string, metadata: unknown): void;
    _changed(event: CustomEvent<{ value: Record<string, unknown> }>): void;
    dispatchEvent(event: Event): boolean;
  };
  const emitted: Array<Record<string, unknown>> = [];
  editor.dispatchEvent = (event: Event) => {
    emitted.push((event as CustomEvent<{ config: Record<string, unknown> }>).detail.config);
    return true;
  };

  // Race condition: switched from stat_a to stat_b, stat_b responded first, then stale stat_a arrives.
  editor._config = { type: "custom:electricity-lens-figures-card", statistic: "sensor.stat_b", value: "mean" };
  editor._metadataFor = "sensor.stat_b";
  editor._metadataLoaded("sensor.stat_b", { statistic_id: "sensor.stat_b", has_sum: false, mean_type: 1 });
  editor._metadataLoaded("sensor.stat_a", { statistic_id: "sensor.stat_a", has_sum: true, mean_type: 0 });

  assert.equal(editor._metadata?.id, "sensor.stat_b");
  assert.equal(emitted.length, 0);

  // Editing name before _info arrives preserves area and figure.
  editor._info = undefined;
  editor._config = { type: "custom:electricity-lens-figures-card", area: "household", figure: "solar_share" };
  editor._changed({
    detail: { value: { source: "energy", area: "household", name: "Self-sufficiency", period: "this_month" } },
  } as CustomEvent<{ value: Record<string, unknown> }>);

  assert.equal(emitted[0].area, "household");
  assert.equal(emitted[0].figure, "solar_share");
  assert.equal(emitted[0].name, "Self-sufficiency");
});

test("history and breakdown editors preserve config before info loads and support non-PV source splits", () => {
  const historyEditor = new ElectricityLensHistoryCardEditor() as unknown as {
    _config?: Record<string, unknown>;
    _info?: FiguresInfo | null;
    _changed(event: CustomEvent<{ value: Record<string, unknown> }>): void;
    dispatchEvent(event: Event): boolean;
  };
  let lastHistory: Record<string, unknown> | undefined;
  historyEditor.dispatchEvent = (event: Event) => {
    lastHistory = (event as CustomEvent<{ config: Record<string, unknown> }>).detail.config;
    return true;
  };
  historyEditor._info = undefined;
  historyEditor._config = {
    type: "custom:electricity-lens-history-card",
    area: "household",
    figure: "cost",
    stack: "bill",
    line: "grid_price",
    lines: [{ statistic: "sensor.temp" }],
  };
  historyEditor._changed({
    detail: { value: { title: "My bill", period: "this_year", area: "household" } },
  } as CustomEvent<{ value: Record<string, unknown> }>);
  assert.equal(lastHistory?.figure, "cost");
  assert.equal(lastHistory?.stack, "bill");
  assert.equal(lastHistory?.line, "grid_price");
  assert.deepEqual(lastHistory?.lines, [{ statistic: "sensor.temp" }]);

  const breakdownEditor = new ElectricityLensBreakdownCardEditor() as unknown as {
    _config?: Record<string, unknown>;
    _info?: FiguresInfo | null;
    _changed(event: CustomEvent<{ value: Record<string, unknown> }>): void;
    dispatchEvent(event: Event): boolean;
  };
  let lastBreakdown: Record<string, unknown> | undefined;
  breakdownEditor.dispatchEvent = (event: Event) => {
    lastBreakdown = (event as CustomEvent<{ config: Record<string, unknown> }>).detail.config;
    return true;
  };
  breakdownEditor._info = undefined;
  breakdownEditor._config = {
    type: "custom:electricity-lens-breakdown-card",
    area: "household",
    by: "source",
    figure: "energy",
  };
  breakdownEditor._changed({
    detail: { value: { title: "Mix" } },
  } as CustomEvent<{ value: Record<string, unknown> }>);
  assert.equal(lastBreakdown?.by, "source");

  // Non-PV household with cheap price level can still split by source.
  breakdownEditor._info = {
    calculating: false,
    levels: { cheap: 1, expensive: null },
    areas: [area("household", "household", { energy: ["s:e"], cheap: ["s:c"] })],
  };
  breakdownEditor._changed({
    detail: { value: { area: "household", by: "source" } },
  } as CustomEvent<{ value: Record<string, unknown> }>);
  assert.equal(lastBreakdown?.by, "source");
});

test("figures card request key distinguishes energy source from statistic source on the same id", () => {
  const card = new ElectricityLensFiguresCard() as unknown as {
    hass: HomeAssistant;
    _config?: Record<string, unknown>;
    _info?: FiguresInfo;
    _request(): { key: string; ids: string[]; statistics: string[] } | undefined;
  };
  card.hass = baseHass();
  card._info = {
    calculating: false,
    levels: { cheap: null, expensive: null },
    areas: [area("household", "household", { energy: ["sensor.grid"] })],
  };
  card._config = { type: "custom:electricity-lens-figures-card", period: "today", area: "household", figure: "energy" };
  const energyReq = card._request();
  card._config = { type: "custom:electricity-lens-figures-card", period: "today", statistic: "sensor.grid", value: "mean" };
  const statReq = card._request();

  assert.ok(energyReq && statReq);
  assert.deepEqual(energyReq.ids, statReq.ids);
  assert.notEqual(energyReq.key, statReq.key);
});

test("clickable figures card keeps info button outside role=button", () => {
  const card = new ElectricityLensFiguresCard() as unknown as {
    hass: HomeAssistant;
    _card(label: string, value: string, line?: string, entity?: string, info?: string[]): TemplateResult;
  };
  card.hass = baseHass();
  const markup = collectHtml(card._card("Solar", "80 % paid back", "of 10,000 €", "sensor.pv_payback", ["Explanation"]));
  const roleStart = markup.indexOf('role="button"');
  const infoStart = markup.indexOf('class="info-slot"');
  assert.ok(roleStart >= 0 && infoStart > roleStart);
  const between = markup.slice(roleStart, infoStart);
  assert.ok(!between.includes('class="info"'), "info button must not be nested inside role=button");
});

test("explain.ts removes window scroll listener on hide and light-dismiss toggle", () => {
  const prevWindow = globalThis.window;
  const listeners = new Set<unknown>();
  Object.defineProperty(globalThis, "window", {
    configurable: true,
    value: {
      innerWidth: 1024,
      innerHeight: 768,
      addEventListener: (_type: string, fn: unknown) => listeners.add(fn),
      removeEventListener: (_type: string, fn: unknown) => listeners.delete(fn),
    },
  });
  try {
    const tpl = explanation("Info", ["Details"]) as TemplateResult;
    const handlers = tpl.values.filter((v): v is (event: unknown) => void => typeof v === "function");
    const [onEnter, onLeave, onClick, , onToggle] = handlers;
    let open = false;
    const popover = {
      offsetWidth: 200,
      offsetHeight: 80,
      style: { left: "", top: "" },
      classList: {
        add: () => {
          open = true;
        },
        remove: () => {
          open = false;
        },
        contains: () => open,
      },
      getRootNode: () => ({ querySelector: () => button }),
    };
    const button = {
      dataset: {} as Record<string, string>,
      getBoundingClientRect: () => ({ right: 300, top: 40, bottom: 64 }),
      setAttribute: () => undefined,
      getRootNode: () => ({ querySelector: () => popover }),
    };

    onEnter({ pointerType: "mouse", currentTarget: button });
    assert.equal(listeners.size, 1);
    onLeave({ pointerType: "mouse", currentTarget: button });
    assert.equal(listeners.size, 0);

    onClick({ stopPropagation: () => undefined, currentTarget: button });
    assert.equal(listeners.size, 1);
    onToggle({ currentTarget: popover, newState: "closed" });
    assert.equal(listeners.size, 0);
  } finally {
    Object.defineProperty(globalThis, "window", { configurable: true, value: prevWindow });
  }
});

test("savings card table info describes reimbursed-only electric cars without combustion fuel text", () => {
  const prevGetComputedStyle = globalThis.getComputedStyle;
  Object.defineProperty(globalThis, "getComputedStyle", {
    configurable: true,
    value: () => ({ getPropertyValue: () => "" }),
  });
  try {
    const card = new ElectricityLensSavingsCard() as unknown as {
      hass: HomeAssistant;
      _info: FiguresInfo;
      _tableInfo(): Array<string | [string, string]>;
    };
    card.hass = baseHass({
      entities: {
        "sensor.wallbox_saving": {
          entity_id: "sensor.wallbox_saving",
          platform: "electricity_lens",
          translation_key: "saving",
        },
      },
      states: {
        "sensor.wallbox_saving": { state: "40", attributes: { category: "wallbox" } },
      },
    });
    card._info = {
      calculating: false,
      levels: { cheap: null, expensive: null },
      areas: [area("wallbox", "category", { energy: ["s:e"], reimbursement: ["s:r"], saving: ["s:s"] })],
    };

    const t = localizer("en");
    const rows = card._tableInfo();
    assert.deepEqual(rows, [[t("category.wallbox"), t("info.savings.wallbox_reimbursed")]]);
  } finally {
    Object.defineProperty(globalThis, "getComputedStyle", { configurable: true, value: prevGetComputedStyle });
  }
});

test("flow card schedules startup retry when integration is not loaded and clears it on disconnect", async () => {
  const realNow = Date.now;
  let now = 20_000_000;
  Date.now = () => now;
  try {
    const card = new ElectricityLensFlowCard() as unknown as {
      hass: HomeAssistant;
      isConnected: boolean;
      _retryTimer?: ReturnType<typeof setTimeout>;
      _loadInfo(): Promise<void>;
      disconnectedCallback(): void;
    };
    Object.defineProperty(card, "isConnected", { value: true, configurable: true });
    card.hass = baseHass({
      callWS: (async () => {
        throw new Error("not loaded");
      }) as unknown as HomeAssistant["callWS"],
    });
    await card._loadInfo();
    assert.notEqual(card._retryTimer, undefined);
    card.disconnectedCallback();
    assert.equal(card._retryTimer, undefined);
  } finally {
    Date.now = realNow;
  }
});

test("history and breakdown charts react to display changes and cards adopt refreshed cachedInfo", async () => {
  const prevGetComputedStyle = globalThis.getComputedStyle;
  let labelColor = "#212121";
  Object.defineProperty(globalThis, "getComputedStyle", {
    configurable: true,
    value: () => ({ getPropertyValue: (prop: string) => (prop === "--primary-text-color" ? labelColor : "") }),
  });
  try {
    const info1: FiguresInfo = {
      calculating: true,
      levels: { cheap: null, expensive: null },
      areas: [area("household", "household", { energy: ["s:e"], cost: ["s:c"] })],
    };
    const info2: FiguresInfo = {
      calculating: false,
      levels: { cheap: null, expensive: null },
      areas: [area("household", "household", { energy: ["s:e"], cost: ["s:c"] })],
    };

    const realNow = Date.now;
    let now = 30_000_000;
    Date.now = () => now;
    try {
      await loadInfo(baseHass({ callWS: (async () => info1) as unknown as HomeAssistant["callWS"] }));
      const cardB = new ElectricityLensFlowCard() as unknown as {
        hass: HomeAssistant;
        _info?: FiguresInfo | null;
        willUpdate(): void;
      };
      cardB.hass = baseHass();
      cardB.willUpdate();
      assert.equal(cardB._info, info1);

      // Another card refreshes the shared cache past RETRY_MS.
      now += 10_000;
      await loadInfo(baseHass({ callWS: (async () => info2) as unknown as HomeAssistant["callWS"] }));
      cardB.willUpdate();
      assert.equal(cardB._info, info2);
    } finally {
      Date.now = realNow;
    }

    // History card rebuilds _chart when line_name or language changes without reloading data.
    const history = new ElectricityLensHistoryCard() as unknown as {
      hass: HomeAssistant;
      _watchingChart: boolean;
      _config: Record<string, unknown>;
      _info: FiguresInfo;
      _loaded: Record<string, unknown>;
      _chart?: { options: { legend: { data: Array<{ name: string }> } } };
      _figurePlan(): Record<string, unknown>;
      willUpdate(changed: Map<string, unknown>): void;
    };
    history._watchingChart = true;
    history.hass = baseHass({ locale: { language: "en" } });
    history._info = info2;
    history._config = {
      type: "custom:electricity-lens-history-card",
      period: "today",
      area: "household",
      figure: "energy",
      line: "price",
      line_name: "Custom A",
    };
    const plan = history._figurePlan();
    const start = (plan.range as { start: number }).start;
    history._loaded = {
      key: plan.key,
      at: Date.now(),
      plan,
      slots: [start],
      rows: { "s:e": [{ start, change: 2 }], "s:c": [{ start, change: 0.6 }] },
      compareSlots: [],
      compareRows: {},
      metadata: {},
      failed: false,
    };
    history.willUpdate(new Map([["_loaded", undefined]]));
    assert.ok(history._chart?.options.legend.data.some((entry) => entry.name === "Custom A"));

    history._config = { ...history._config, line_name: "Custom B" };
    history.willUpdate(new Map([["_config", undefined]]));
    assert.ok(history._chart?.options.legend.data.some((entry) => entry.name === "Custom B"));

    // Breakdown ring chart rebuilds when theme color or currency changes, and
    // bars mode handles all-negative costs without hiding data.
    const breakdown = new ElectricityLensBreakdownCard() as unknown as {
      hass: HomeAssistant;
      _hasChart: boolean;
      _ringChart?: { key: string; chart: unknown };
      _config: Record<string, unknown>;
      _info: FiguresInfo;
      _sums: { key: string; at: number; values: Record<string, number>; metadata: Record<string, never> };
      _ring(parts: Array<{ id: string; name: string; color: string; value: number }>): TemplateResult;
      render(): TemplateResult;
    };
    breakdown._hasChart = true;
    breakdown.hass = baseHass({ config: { currency: "EUR" } });
    const ringParts = [{ id: "grid", name: "Grid", color: "#488fc2", value: 10 }];
    breakdown._ring(ringParts);
    const firstKey = breakdown._ringChart?.key;
    labelColor = "#ffffff";
    breakdown._ring(ringParts);
    const darkKey = breakdown._ringChart?.key;
    assert.notEqual(firstKey, darkKey);
    breakdown.hass = baseHass({ config: { currency: "CHF" } });
    breakdown._ring(ringParts);
    assert.notEqual(darkKey, breakdown._ringChart?.key);

    breakdown.hass = baseHass();
    breakdown._info = {
      calculating: false,
      levels: { cheap: 1, expensive: null },
      areas: [
        area("household", "household", { energy: ["s:he"], cost: ["s:hc"], cheap: ["s:hch"], cheap_cost: ["s:hcc"] }),
        area("other", "other", { energy: ["s:oe"], cost: ["s:oc"], cheap: ["s:och"], cheap_cost: ["s:occ"] }),
        area("dev", "device", { energy: ["s:de"], cost: ["s:dc"], cheap: ["s:dch"], cheap_cost: ["s:dcc"] }, "Wallbox"),
      ],
    };
    breakdown._config = {
      type: "custom:electricity-lens-breakdown-card",
      area: "household",
      by: "consumer",
      figure: "cost",
      display: "bars",
      color_by_source: true,
    };
    breakdown._sums = {
      key: "k",
      at: Date.now(),
      values: { "s:de": 5, "s:dc": -1, "s:dch": 5, "s:dcc": -1, "s:oe": 1, "s:oc": -0.2, "s:och": 1, "s:occ": -0.2 },
      metadata: {},
    };
    const rendered = collectHtml(breakdown.render());
    assert.ok(rendered.includes("Wallbox"));
    assert.ok(!rendered.includes("No data in this period."));
  } finally {
    Object.defineProperty(globalThis, "getComputedStyle", { configurable: true, value: prevGetComputedStyle });
  }
});
