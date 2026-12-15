// Trims the Yogini, Ashtottari, Chara and Kalachakra dashas for LLM prompts: the running
// Mahadasha/Antardasha and the next three Antardashas per system — selected,
// never computed (zero-math rule). The full trees stay in the chart for the UI.
import type { DashaNode, OtherDasha } from "./types";
import { birthDay, type ZoneMeta } from "./birthZone.ts";

type Systems = Partial<Record<"yogini" | "ashtottari" | "chara" | "kalachakra", OtherDasha>>;

const UPCOMING = 3;

function trim(d: OtherDasha, born?: string, zone?: ZoneMeta) {
  // Dates are the birth place's calendar days, as on screen and in the PDF.
  // A period that starts at birth would leak the birth date to the LLM.
  const day = (iso: string) => (born && birthDay(iso, zone) === born ? "birth" : birthDay(iso, zone));
  const flat: { md: DashaNode; ad: DashaNode }[] = [];
  for (const md of d.mahadashas) for (const ad of md.antardashas ?? []) flat.push({ md, ad });
  const i = flat.findIndex((x) => x.md.active && x.ad.active);
  const cur = i >= 0 ? flat[i] : null;
  return {
    current: cur
      ? {
          mahadasha: cur.md.lord,
          ...(cur.md.planet ? { mahadasha_planet: cur.md.planet } : {}),
          ...(cur.md.gati ? { mahadasha_gati: cur.md.gati } : {}),
          mahadasha_period: { from: day(cur.md.start), to: day(cur.md.end) },
          antardasha: cur.ad.lord,
          antardasha_period: { from: day(cur.ad.start), to: day(cur.ad.end) },
        }
      : null,
    upcoming: (i >= 0 ? flat.slice(i + 1, i + 1 + UPCOMING) : []).map(({ md, ad }) => ({
      mahadasha: md.lord,
      ...(md.gati ? { mahadasha_gati: md.gati } : {}),
      antardasha: ad.lord,
      from: day(ad.start),
      to: day(ad.end),
    })),
    ...(d.system === "Kalachakra"
      ? {
          pada_table: {
            moon_nakshatra: d.moon_nakshatra,
            moon_pada: d.moon_pada,
            group: d.group,
            paramayus: d.paramayus,
            deha: d.deha,
            jeeva: d.jeeva,
          },
        }
      : {}),
    ...(d.applicable !== undefined ? { applicable: d.applicable, applicable_reason: d.applicable_reason } : {}),
  };
}

export function secondaryDashas(s: Systems | undefined, birthUtc?: string, zone?: ZoneMeta) {
  const born = birthUtc ? birthDay(birthUtc, zone) : undefined;
  if (!s) return undefined;
  const out: Partial<Record<keyof Systems, ReturnType<typeof trim>>> = {};
  for (const key of ["yogini", "ashtottari", "chara", "kalachakra"] as const) {
    const d = s[key];
    if (d) out[key] = trim(d, born, zone);
  }
  return out;
}
