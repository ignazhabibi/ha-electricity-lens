// Follows the period of Home Assistant's energy date selection card, as HA's
// own energy cards do: that card keeps an energy data collection on the
// websocket connection, and its subscribers get the selected start and end.

import type { Range } from "./history";

interface EnergyData {
  start: Date;
  end?: Date;
  /** The period to compare with, when the date selection's compare is on. */
  startCompare?: Date;
  endCompare?: Date;
}

interface Collection {
  subscribe(callback: (data: EnergyData) => void): () => void;
}

const WAIT_MS = 500;
const WAIT_TRIES = 20;
/** Tries before the card assumes there is no date selection. It keeps
 * looking afterwards, since the date card may build its collection later. */
const ASSUME_NONE_AFTER = 2;

const isCollection = (value: unknown): value is Collection =>
  !!value && typeof (value as Collection).subscribe === "function";

/** Throws for a collection key Home Assistant's energy cards would refuse. */
export function checkCollectionKey(key: string | undefined): void {
  if (key !== undefined && !key.startsWith("energy_")) {
    throw new Error("Collection keys must start with energy_.");
  }
}

/** The date selection's collection: the one of the card's collection key, else
 * the one of this dashboard (HA keys it by the dashboard path), else the plain one.
 * On another dashboard, wait briefly for its own collection before falling back
 * to a stale plain `_energy` left over from HA's Energy dashboard. */
function findCollection(
  connection: object,
  collectionKey: string | undefined,
  allowDefault: boolean
): Collection | undefined {
  const path = location.pathname.split("/")[1] ?? "";
  const keys = connection as Record<string, unknown>;
  const candidates = collectionKey
    ? [`_${collectionKey}`]
    : path && path !== "energy"
      ? allowDefault
        ? [`_energy_${path}`, "_energy"]
        : [`_energy_${path}`]
      : ["_energy"];
  for (const key of candidates) {
    if (isCollection(keys[key])) return keys[key];
  }
  return undefined;
}

/** The end of today, for a selection that is still open. */
const endOfToday = (): number => new Date().setHours(24, 0, 0, 0) - 1;

/** Calls back with the selected period and the one to compare it with, or with
 * null while the dashboard has no date selection. Returns a function that
 * stops following. */
export function followEnergyDate(
  connection: object,
  collectionKey: string | undefined,
  callback: (range: Range | null, compare?: Range) => void
): () => void {
  let unsubscribe: (() => void) | undefined;
  let timer: number | undefined;
  let tries = 0;
  const attach = () => {
    const collection = findCollection(connection, collectionKey, tries >= ASSUME_NONE_AFTER);
    if (collection) {
      unsubscribe = collection.subscribe((data) =>
        callback(
          {
            start: new Date(data.start).getTime(),
            end: data.end ? new Date(data.end).getTime() : endOfToday(),
          },
          data.startCompare && data.endCompare
            ? { start: new Date(data.startCompare).getTime(), end: new Date(data.endCompare).getTime() }
            : undefined
        )
      );
      return;
    }
    if (tries === ASSUME_NONE_AFTER) callback(null);
    tries += 1;
    if (tries < WAIT_TRIES) timer = window.setTimeout(attach, WAIT_MS);
  };
  attach();
  return () => {
    window.clearTimeout(timer);
    unsubscribe?.();
  };
}
