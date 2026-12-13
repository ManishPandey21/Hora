// Pure helpers for the Panchang and Muhurta screens. The engine returns
// wall-clock times at the place as offset-free ISO strings
// ("2026-03-03T06:44:12"), so they are read as text and never passed through
// the browser's time zone. Nothing here computes astronomy.

/** "HH:MM" from a local ISO string. */
export function hm(iso: string | null | undefined): string {
  return iso ? iso.slice(11, 16) : "—";
}

/** Whether an end time falls after the Panchang date (shown with a marker). */
export function isNextDay(iso: string, day: string): boolean {
  return iso.slice(0, 10) > day;
}

const pad = (n: number) => String(n).padStart(2, "0");

/** The date and local ISO time at a place with the given UTC offset. */
export function placeNow(tzHours: number, now: Date = new Date()): { date: string; iso: string } {
  const t = new Date(now.getTime() + tzHours * 3600_000);
  const date = `${t.getUTCFullYear()}-${pad(t.getUTCMonth() + 1)}-${pad(t.getUTCDate())}`;
  return { date, iso: `${date}T${pad(t.getUTCHours())}:${pad(t.getUTCMinutes())}:${pad(t.getUTCSeconds())}` };
}

/** Index of the period running at `nowIso` (start inclusive, end exclusive), or -1. */
export function activeIndex(rows: { start: string; end: string }[], nowIso: string): number {
  return rows.findIndex((r) => r.start <= nowIso && nowIso < r.end);
}

type MoonCarrier = { meta: { ayanamsa: string }; planets: { name: string; nakshatra_index: number; sign_index: number }[] };

export type Natal = { natal_nakshatra_index: number; natal_moon_sign_index: number; ayanamsa: string };

/** Only the natal Moon's nakshatra and sign indices (with the chart's ayanamsa, so
 *  the day's Moon is measured the same way): no name, date or place leaves the chart. */
export function natalFromKundali(k: MoonCarrier | null | undefined): Natal | null {
  const moon = k?.planets.find((p) => p.name === "Moon");
  return k && moon
    ? { natal_nakshatra_index: moon.nakshatra_index, natal_moon_sign_index: moon.sign_index, ayanamsa: k.meta.ayanamsa }
    : null;
}

const WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

/** English weekday of the calendar date of a local ISO time (a window after
 *  midnight belongs to the previous Vedic day but is shown by its own date). */
export function civilWeekday(iso: string): string {
  return WEEKDAYS[new Date(`${iso.slice(0, 10)}T00:00:00Z`).getUTCDay()];
}

export type ScoreBand = "excellent" | "good" | "fair";

/** A window's grade for display: at least 70% excellent, at least 40% good. */
export function scoreBand(score: number, max: number): ScoreBand {
  const r = max > 0 ? score / max : 0;
  return r >= 0.7 ? "excellent" : r >= 0.4 ? "good" : "fair";
}
