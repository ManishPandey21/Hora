// Save/load format for birth details kept on the user's own computer.
// No imports and only erasable TypeScript so node can run the tests directly.

export const AYANAMSA_IDS = ["lahiri", "raman", "krishnamurti", "true_chitra", "yukteshwar", "fagan_bradley"];

export interface BirthFilePlace {
  label: string;
  latitude: number;
  longitude: number;
  timezone: string;
}

export interface BirthFile {
  app: "hora-birth-details";
  version: 1;
  name: string;
  date: string; // YYYY-MM-DD
  hour: number; // 0-23
  minute: number;
  second: number;
  place: BirthFilePlace;
  tz_offset_hours: number | null;
  tz_manual: boolean;
  ayanamsa: string;
  node_type: "true" | "mean";
  chart_style: "north" | "south";
}

export function buildBirthFile(s: Omit<BirthFile, "app" | "version">): BirthFile {
  return {
    app: "hora-birth-details",
    version: 1,
    name: s.name,
    date: s.date,
    hour: s.hour,
    minute: s.minute,
    second: s.second,
    place: {
      label: s.place.label,
      latitude: s.place.latitude,
      longitude: s.place.longitude,
      timezone: s.place.timezone,
    },
    tz_offset_hours: s.tz_offset_hours,
    tz_manual: s.tz_manual,
    ayanamsa: s.ayanamsa,
    node_type: s.node_type,
    chart_style: s.chart_style,
  };
}

const isInt = (v: unknown, lo: number, hi: number): v is number =>
  typeof v === "number" && Number.isInteger(v) && v >= lo && v <= hi;
const isNum = (v: unknown, lo: number, hi: number): v is number =>
  typeof v === "number" && Number.isFinite(v) && v >= lo && v <= hi;

function validDate(s: unknown): s is string {
  if (typeof s !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
  const [y, m, d] = s.split("-").map(Number);
  if (y < 1 || m < 1 || m > 12 || d < 1) return false;
  const dim = new Date(Date.UTC(2000, m, 0)).getUTCDate(); // leap-agnostic max
  return d <= dim;
}

/** Parse and validate a saved file; null if it is not a valid version-1 birth file. */
export function parseBirthFile(text: string): BirthFile | null {
  let o: any;
  try {
    o = JSON.parse(text);
  } catch {
    return null;
  }
  if (!o || typeof o !== "object" || Array.isArray(o)) return null;
  if (o.app !== "hora-birth-details" || o.version !== 1) return null;
  const p = o.place;
  if (
    typeof o.name !== "string" ||
    !validDate(o.date) ||
    !isInt(o.hour, 0, 23) ||
    !isInt(o.minute, 0, 59) ||
    !isInt(o.second, 0, 59) ||
    !p || typeof p !== "object" ||
    typeof p.label !== "string" || !p.label.trim() ||
    !isNum(p.latitude, -90, 90) ||
    !isNum(p.longitude, -180, 180) ||
    typeof p.timezone !== "string" ||
    !(o.tz_offset_hours === null || isNum(o.tz_offset_hours, -14, 14)) ||
    typeof o.tz_manual !== "boolean" ||
    !AYANAMSA_IDS.includes(o.ayanamsa) ||
    (o.node_type !== "true" && o.node_type !== "mean") ||
    (o.chart_style !== "north" && o.chart_style !== "south")
  )
    return null;
  return buildBirthFile(o);
}

/** File name from the person's name; native scripts are kept. */
export function birthFileName(name: string): string {
  const base = name.trim().replace(/[^\p{L}\p{M}\p{N}]+/gu, "_").replace(/^_+|_+$/g, "");
  return base ? `${base}_birth.json` : "birth_details.json";
}
