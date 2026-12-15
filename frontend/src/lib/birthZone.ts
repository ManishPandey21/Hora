// Calendar dates on the birth place's clock. The engine keeps moments (dasha
// boundaries, ruling-planet times …) as UTC instants ("…Z"); the screen, the
// PDF and the AI payload all turn them into dates in the zone the chart was
// computed with (meta.timezone, DST-aware, else the fixed meta.tz_offset_hours),
// so all three show the same day. No "@/" imports: node tests load this file.

export interface ZoneMeta {
  tz_offset_hours: number;
  timezone?: string | null;
}

const pad = (n: number) => String(n).padStart(2, "0");

function wallParts(ms: number, z?: ZoneMeta): string | null {
  if (!z?.timezone) return null;
  try {
    const parts = new Intl.DateTimeFormat("en-US", {
      timeZone: z.timezone, hourCycle: "h23",
      year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", second: "2-digit",
    }).formatToParts(new Date(ms)).reduce((acc, p) => {
      if (p.type !== "literal") acc[p.type] = p.value;
      return acc;
    }, {} as Record<string, string>);
    return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}:${parts.second}Z`;
  } catch {
    return null; // unknown zone: use the offset
  }
}

/** Birth-place wall clock for an instant, written as "YYYY-MM-DDTHH:MM:SSZ" so it can be
 *  shown with T.date(…, { utc: true }). A plain date is returned as its midnight. */
export function birthWall(iso: string, z?: ZoneMeta): string {
  if (!iso.includes("T")) return `${iso.slice(0, 10)}T00:00:00Z`;
  const ms = Date.parse(/[zZ]|[+-]\d\d:\d\d$/.test(iso) ? iso : iso + "Z");
  if (Number.isNaN(ms)) return iso;
  const named = wallParts(ms, z);
  if (named) return named;
  const d = new Date(ms + (z?.tz_offset_hours ?? 0) * 3600e3);
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}T${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())}Z`;
}

/** YYYY-MM-DD at the birth place (a plain date is returned unchanged). */
export function birthDay(iso: string, z?: ZoneMeta): string {
  return iso.includes("T") ? birthWall(iso, z).slice(0, 10) : iso.slice(0, 10);
}

/** A time the engine already gives on the birth place's clock ("YYYY-MM-DD",
 *  "YYYY-MM-DD HH:MM:SS" or "YYYY-MM-DDTHH:MM:SS", no zone) in the same
 *  "…Z" form as birthWall, without shifting it, for T.date(…, { utc: true }). */
export function localWall(s: string): string {
  const m = /^(\d{4}-\d\d-\d\d)(?:[ T](\d\d:\d\d(?::\d\d)?))?/.exec(s);
  if (!m) return s;
  const t = m[2] ? (m[2].length === 5 ? `${m[2]}:00` : m[2]) : "00:00:00";
  return `${m[1]}T${t}Z`;
}

/** "HH:MM:SS" of a birth-place local time as the engine gives it ("" for a plain date). */
export function localClock(s: string): string {
  const m = /[ T](\d\d:\d\d(?::\d\d)?)/.exec(s);
  return m ? m[1] : "";
}
