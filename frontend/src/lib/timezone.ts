// Historical UTC-offset resolution for a wall-clock birth time in an IANA zone.
// Uses the ICU/Intl historical TZ database, which includes past DST rules.

export function offsetHoursFor(
  timeZone: string,
  y: number, mo: number, d: number, h: number, mi: number,
): number {
  try {
    // Probe: treat the wall time as if it were UTC, then ask ICU what that
    // instant's wall time is in the target zone; the delta is the offset.
    const probe = new Date(Date.UTC(y, mo - 1, d, h, mi, 0));
    const dtf = new Intl.DateTimeFormat("en-US", {
      timeZone,
      hourCycle: "h23",
      year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", second: "2-digit",
    });
    const parts = dtf.formatToParts(probe).reduce((acc, p) => {
      if (p.type !== "literal") acc[p.type] = p.value;
      return acc;
    }, {} as Record<string, string>);
    const asLocal = Date.UTC(
      +parts.year, +parts.month - 1, +parts.day,
      +parts.hour, +parts.minute, +parts.second,
    );
    const offsetMin = (asLocal - probe.getTime()) / 60000;
    return Math.round((offsetMin / 60) * 100) / 100;
  } catch {
    return 0;
  }
}

export function formatOffset(hours: number): string {
  const sign = hours >= 0 ? "+" : "-";
  const abs = Math.abs(hours);
  const hh = Math.floor(abs);
  const mm = Math.round((abs - hh) * 60);
  return `UTC${sign}${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
}

/** UTC offset (hours) in force in an IANA zone at one instant, or null if the zone is unknown. */
export function offsetAtInstant(timeZone: string, at: Date): number | null {
  try {
    const name = new Intl.DateTimeFormat("en-US", { timeZone, timeZoneName: "longOffset" })
      .formatToParts(at).find((p) => p.type === "timeZoneName")?.value ?? "";
    if (name === "GMT") return 0;
    const m = /^GMT([+-])(\d{1,2})(?::(\d{2}))?$/.exec(name);
    if (!m) return null;
    const h = Number(m[2]) + Number(m[3] ?? 0) / 60;
    return m[1] === "-" ? -h : h;
  } catch {
    return null;
  }
}
