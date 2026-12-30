// What the cards with sums share: they add up statistics over the period of
// the energy date selection on the same dashboard, this month without one, or
// over a fixed period. With the date selection's comparison they add up the
// compared period too, if they show it. What they show follows from the sums
// in each card.

import { type PropertyValues, type TemplateResult } from "lit";

import { followEnergyDate } from "./energy-date";
import { formatter, type Format } from "./format";
import { fixedRange, type Range } from "./history";
import { RETRY_MS, cachedInfo, infoStale, loadInfo } from "./info";
import { LensCard } from "./lens-card";
import { calculatingText, localizer, type Key, type Localize } from "./localize";
import { noCategoriesText, readCategories, readProgress } from "./model";
import { loadSums } from "./sums";
import type { FixedPeriod } from "./history";
import type { FiguresInfo, HomeAssistant, StatisticMetadata } from "./types";

/** The integration computes new hours every 15 minutes. */
const REFRESH_MS = 5 * 60 * 1000;

interface Sums {
  key: string;
  at: number;
  /** Null when they could not be loaded. */
  values: Record<string, number> | null;
  /** The same for the compared period, if the card shows one. */
  compare?: Record<string, number>;
  metadata: Record<string, StatisticMetadata>;
}

export const addUp = (values: Record<string, number>, ids: string[] | undefined): number =>
  (ids ?? []).reduce((total, id) => total + (values[id] ?? 0), 0);

export abstract class PeriodSumsCard extends LensCard {
  static properties = {
    hass: { attribute: false },
    _info: { state: true },
    _selected: { state: true },
    _compare: { state: true },
    _sums: { state: true },
  };

  hass?: HomeAssistant;
  protected _info?: FiguresInfo | null;
  private _infoLoading = false;
  /** The date selection's period; null without one, undefined until known. */
  private _selected?: Range | null;
  protected _sums?: Sums;
  private _loading?: string;
  private _unfollow?: () => void;
  private _followed?: { connection: object; key: string | undefined };
  private _retryTimer?: ReturnType<typeof setTimeout>;

  /** The statistics the card adds up. */
  protected abstract _ids(): string[];

  /** The period: the date selection's, or a fixed one. */
  protected _period(): "energy_date" | FixedPeriod {
    return "energy_date";
  }

  /** Whether the card shows the date selection's compared period. */
  protected _showsCompare(): boolean {
    return false;
  }

  /** Whether the card needs the integration's areas before it adds up. */
  protected _needsInfo(): boolean {
    return true;
  }

  /** Whether the card needs saving categories (sensors) to show anything. */
  protected _needsCategories(): boolean {
    return true;
  }

  /** Statistics whose names and units the card shows. */
  protected _described(): string[] {
    return [];
  }

  getCardSize(): number {
    return 4;
  }

  getGridOptions(): { columns: number; min_columns: number } {
    return { columns: 12, min_columns: 6 };
  }

  connectedCallback(): void {
    super.connectedCallback();
    this._follow();
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this._unfollow?.();
    this._unfollow = undefined;
    this._followed = undefined;
    clearTimeout(this._retryTimer);
    this._retryTimer = undefined;
  }

  protected get _localize(): Localize {
    return localizer(this.hass?.locale?.language ?? this.hass?.language ?? "en");
  }

  protected get _fmt(): Format {
    return formatter(this.hass?.locale, this.hass?.config.currency ?? "EUR");
  }

  /** The date selection's collection, if it has a key of its own. */
  protected _collectionKey?: string;

  /** The period compared with, while the date selection compares. */
  private _compare?: Range;

  private _follow(): void {
    const connection = this.hass?.connection;
    if (this._period() !== "energy_date" || !this.isConnected || !connection) {
      this._unfollow?.();
      this._unfollow = undefined;
      this._followed = undefined;
      return;
    }
    const key = this._collectionKey;
    if (this._unfollow && this._followed?.connection === connection && this._followed?.key === key) return;
    this._unfollow?.();
    this._selected = undefined;
    this._compare = undefined;
    this._followed = { connection, key };
    this._unfollow = followEnergyDate(connection, key, (range, compare) => {
      this._selected = range;
      this._compare = compare;
    });
  }

  /** The period added up; undefined while the date selection is not known. */
  protected _range(): Range | undefined {
    const period = this._period();
    if (period !== "energy_date") return fixedRange(period);
    if (this._selected === undefined) return undefined;
    return this._selected ?? fixedRange("this_month");
  }

  private async _loadInfo(): Promise<void> {
    if (!this.hass || this._infoLoading) return;
    this._infoLoading = true;
    this._info = await loadInfo(this.hass);
    this._infoLoading = false;
    clearTimeout(this._retryTimer);
    this._retryTimer = undefined;
    if (this.isConnected && (!this._info || this._info.calculating)) {
      this._retryTimer = setTimeout(() => void this._loadInfo(), RETRY_MS);
    }
  }

  private async _load(
    key: string,
    ids: string[],
    range: Range,
    compare: Range | undefined,
    described: string[]
  ): Promise<void> {
    if (!this.hass) return;
    const hass = this.hass;
    this._loading = key;
    const sums: Sums = { key, at: 0, values: null, metadata: {} };
    try {
      const [values, compared, metadata] = await Promise.all([
        loadSums(hass, ids, range),
        compare ? loadSums(hass, ids, compare) : Promise.resolve(undefined),
        described.length
          ? hass.callWS<StatisticMetadata[]>({ type: "recorder/get_statistics_metadata", statistic_ids: described })
          : Promise.resolve([]),
      ]);
      sums.values = values;
      sums.compare = compared;
      sums.metadata = Object.fromEntries(metadata.map((item) => [item.statistic_id, item]));
    } catch {
      // The card says so.
    }
    if (this._loading !== key) return;
    this._loading = undefined;
    this._sums = { ...sums, at: Date.now() };
  }

  protected willUpdate(_changed?: PropertyValues): void {
    if (!this.hass) return;
    this._follow();
    const cached = cachedInfo();
    if (cached !== undefined && cached !== this._info) this._info = cached;
    if (infoStale() && !this._infoLoading) void this._loadInfo();
    if (this._needsInfo()) {
      if (this.isConnected && this._info?.calculating && !this._retryTimer && !this._infoLoading) {
        this._retryTimer = setTimeout(() => void this._loadInfo(), RETRY_MS);
      }
      if (!this._info || this._info.calculating) return;
    }
    const range = this._range();
    if (!range) return;
    const compare = this._showsCompare() && this._period() === "energy_date" ? this._compare : undefined;
    const ids = [...new Set(this._ids())].sort();
    if (!ids.length) return;
    const described = [...new Set(this._described())].sort();
    const key = JSON.stringify([ids, range.start, range.end, compare?.start, compare?.end, described]);
    const stale = !this._sums || Date.now() - this._sums.at > REFRESH_MS;
    if (key !== this._loading && (key !== this._sums?.key || (stale && !this._loading))) {
      void this._load(key, ids, range, compare, described);
    }
  }

  /** What the card says instead of its table, if it has nothing to show yet. */
  protected _waiting(): Key | undefined {
    if (!this.hass) return undefined;
    if (this._needsCategories()) {
      const categories = readCategories(this.hass);
      if (!categories.length) return noCategoriesText(this.hass);
      if (categories.some((category) => category.calculating)) return "calculating";
    }
    if (this._info?.calculating) return "calculating";
    if (this._info === null) return "editor_not_loaded";
    if (this._info === undefined) return "loading";
    if (!this._ids().length) return "figures_unavailable";
    if (!this._sums) return "loading";
    return this._sums.values ? undefined : "history_failed";
  }

  /** The text of a waiting key, with the progress while the past is computed. */
  protected _waitingText(key: Key): string {
    if (key !== "calculating") return this._localize(key);
    return calculatingText(this._localize, readProgress(this.hass, this._info));
  }

  protected abstract render(): TemplateResult;
}
