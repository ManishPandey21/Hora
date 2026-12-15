// Specialized systems (BCP, Sudarshana Chakra, Prashna): AI payloads, prompts and
// small pure helpers. Kept free of "@/" runtime imports so node tests can load it.
import type { Kundali, Prashna } from "./types";
import { birthDay } from "./birthZone.ts";

/** Report sections the PDF export can include, mirroring backend report.SECTION_IDS. */
export const SECTION_GROUPS = {
  core: ["vimshottari", "yogini", "ashtottari", "chara", "kalachakra", "yogas", "strength",
         "ashtakavarga", "varshaphal", "gochar", "jaimini", "predictions"],
  specialized: ["bcp", "sudarshana", "bnn", "kp"],
} as const;

export type SectionId = (typeof SECTION_GROUPS)["core"][number] | (typeof SECTION_GROUPS)["specialized"][number];

export const ALL_SECTIONS: SectionId[] = [...SECTION_GROUPS.core, ...SECTION_GROUPS.specialized];

/** Chosen ids in report order (the order the backend renders them anyway). */
export function orderedSections(chosen: Iterable<SectionId>): SectionId[] {
  const set = new Set(chosen);
  return ALL_SECTIONS.filter((s) => set.has(s));
}

/** Which AI readings a PDF with these sections needs. */
export function aiNeeds(chosen: Iterable<SectionId>): { predictions: boolean; varshaphal: boolean } {
  const set = new Set(chosen);
  return { predictions: set.has("predictions"), varshaphal: set.has("varshaphal") };
}

export const AI_METHODS = ["bcp", "sudarshana", "bnn", "kp", "prashna"] as const;
export type AiMethod = (typeof AI_METHODS)[number];

export function isAiMethod(m: string): m is AiMethod {
  return (AI_METHODS as readonly string[]).includes(m);
}

/** Natal context shared by the BCP and Sudarshana readings: no name, birth date or place. */
function natal(k: Kundali) {
  return {
    lagna: { sign: k.lagna.sign, lord: k.lagna.lord },
    planets: k.planets
      .filter((p) => p.name !== "Ascendant")
      .map((p) => ({
        planet: p.name, sign: p.sign, house: p.house, dignity: p.dignity?.status,
        retrograde: p.retrograde, combust: p.combust,
      })),
    houses: k.house_lords.map((h) => ({
      house: h.house, sign: h.sign, lord: h.lord,
      occupants: k.planets.filter((p) => p.name !== "Ascendant" && p.house === h.house).map((p) => p.name),
    })),
  };
}

/** BCP payload. Year dates are left out: with the age they would give away the birthday. */
export function curateBcp(k: Kundali) {
  const b = k.specialized?.bcp;
  if (!b) return null;
  return {
    method: "Bhrigu Chakra Paddhati",
    rule: k.specialized!.system_meta.bcp,
    natal: natal(k),
    running_year_of_life: b.running_year,
    activated: {
      house: b.house, sign: b.sign, occupants: b.occupants,
      lord: b.lord, lord_placed_in_house: b.lord_house, lord_placed_in_sign: b.lord_sign,
      lord_also_rules_houses: b.lord_house_lordships, aspected_by: b.aspected_by,
      sarvashtakavarga_bindus: b.sav,
    },
    next_years: b.upcoming.slice(1).map((u) => ({ running_year: u.running_year, house: u.house, sign: u.sign })),
  };
}

/** Sudarshana payload: rings, confluence and the monthly progression (month numbers, not dates). */
export function curateSudarshana(k: Kundali) {
  const s = k.specialized?.sudarshana;
  if (!s) return null;
  return {
    method: "Sudarshana Chakra",
    rule: k.specialized!.system_meta.sudarshana,
    natal: natal(k),
    running_year_of_life: s.running_year,
    house_activated_from_each_ring: s.house_from_each,
    rings: s.rings.map((r) => ({
      ring: r.ring, base_sign: r.base_sign, activated_sign: r.sign, sign_lord: r.lord,
      house_from_lagna: r.house_from_lagna, occupants: r.occupants,
    })),
    confluence: s.confluence,
    months: s.months.map((m) => ({ month: m.month, signs: m.signs, current: m.current })),
  };
}

/** BNN payload: signs, degrees, links and transits only. No houses, lordships or Lagna, so
 *  the reading cannot drift into Parashari house logic; no name, birth date or place. */
export function curateBnn(k: Kundali) {
  const b = k.bnn;
  if (!b) return null;
  return {
    method: "Bhrigu Nandi Nadi",
    rules: b.system_meta,
    // No degrees: together they would give away the birth date and time; ahead/behind
    // inside a sign is already in each link's "position".
    directions: b.directions.map((d) => ({ direction: d.direction, signs: d.signs, planets: d.planets.map((p) => p.planet) })),
    karakas: b.karakas.map((c) => ({
      planet: c.planet, signifies: c.signifies, sign: c.sign,
      retrograde: c.retrograde, direction: c.direction, links: c.links,
    })),
    other_planets: b.planets
      .filter((p) => !b.karakas.some((c) => c.planet === p.planet))
      .map((p) => ({ planet: p.planet, sign: p.sign, retrograde: p.retrograde, links: p.links })),
    exchanges: b.exchanges,
    transits: b.transits,
  };
}

/** KP payload: verdicts, sub-lord chains, significators and dasha windows. No degrees or
 *  longitudes (cusps and planets together would give away the birth moment), no name or place. */
export function curateKp(k: Kundali) {
  const kp = k.kp;
  if (!kp || !kp.available) return null;
  const rp = kp.ruling_planets;
  return {
    method: "Krishnamurti Paddhati (KP)",
    rules: kp.system_meta,
    events: kp.events.map((e) => ({
      event: e.id, cusp: e.cusp, event_houses: e.group, negating_houses: e.negating,
      cusp_sub_lord: e.sub_lord, sub_lords_star_lord: e.sub_lord_star_lord,
      sub_lord_occupies_or_owns: e.sub_lord_houses ?? [], star_lord_occupies_or_owns: e.star_lord_houses,
      houses_judged: e.houses ?? e.star_lord_houses, verdict: e.verdict,
      significators: e.significators, strong_significators: e.strong_significators,
      windows_basis: e.windows_basis,
      // Stars follow the Ruling Planets given here (they may have been refreshed since the chart was cast).
      windows: e.windows.map((w) => ({ ...w, ruling: [...new Set([w.mahadasha, w.antardasha])].filter((l) => rp.planets.includes(l)) })),
    })),
    // Bhava and significations only: the sign, star and sub of every cusp and planet together
    // would pin down the birth minute.
    planets: kp.planets.map((p) => ({ planet: p.planet, bhava: p.house, signifies: p.signifies })),
    // Per house, the planets that signify it, strongest level (A) first.
    house_significators: kp.house_significators,
    ruling_planets: { cast_on: birthDay(rp.at, k.meta), day_lord: rp.day_lord, ascendant: rp.asc, moon: rp.moon, nodes_added: rp.nodes, planets: rp.planets },
    running_dasha: kp.dasha_now,
    consistency_notes: kp.notes ?? [],
  };
}

/** Prashna payload: the moment's chart and the question. No coordinates or place name. */
export function curatePrashna(p: Prashna, question: string) {
  return {
    question: question.trim().slice(0, 500),
    moment_local: p.moment_local,
    lagna: { sign: p.lagna.sign, degree: p.lagna.dms, nakshatra: p.lagna.nakshatra, lord: p.lagna.lord },
    planets: p.planets.map((x) => ({
      planet: x.name, sign: x.sign, degree: x.dms, house: x.house, dignity: x.dignity?.status,
      retrograde: x.retrograde, combust: x.combust, d9_sign: x.d9_sign,
    })),
    houses: p.house_lords.map((h) => ({
      house: h.house, sign: h.sign, lord: h.lord,
      occupants: p.planets.filter((x) => x.house === h.house).map((x) => x.name),
    })),
    navamsa_lagna: p.vargas.D9.lagna_sign_name,
    arudha_lagna: p.arudha_lagna,
    moon: {
      sign: p.moon.sign, house: p.moon.house, nakshatra: p.moon.nakshatra,
      aspects: p.moon.aspects, leaves_sign_at: p.moon.next_sign_change.at,
    },
    // Sunrise and sunset are left out: with the date they would pin down the place.
    panchang: {
      weekday: p.panchang.weekday,
      tithi: p.panchang.tithi && { name: p.panchang.tithi.name, paksha: p.panchang.tithi.paksha },
      nakshatra: p.panchang.nakshatra?.name ?? null,
      yoga: p.panchang.yoga?.name ?? null,
      karana: p.panchang.karana?.name ?? null,
      hora_lord: p.panchang.hora_lord,
      choghadiya: p.panchang.choghadiya && { name: p.panchang.choghadiya.name, quality: p.panchang.choghadiya.quality },
    },
    rules: p.system_meta,
  };
}

/** The verdict line the Prashna prompt asks for ("VERDICT: Yes|No|Mixed"), or null. */
export function parseVerdict(markdown: string): "yes" | "no" | "mixed" | null {
  const m = /^\s*\**\s*VERDICT\s*\**\s*[:：]\s*\**\s*(YES|NO|MIXED)\b/im.exec(markdown);
  return m ? (m[1].toLowerCase() as "yes" | "no" | "mixed") : null;
}

/** The markdown without its verdict line (the UI shows the verdict as a badge). */
export function stripVerdict(markdown: string): string {
  if (!parseVerdict(markdown)) return markdown.trim();
  return markdown.replace(/^\s*\**\s*VERDICT\s*\**\s*[:：].*$\n?/im, "").trim();
}

const COMMON = `
Use ONLY the pre-computed JSON. Never calculate positions, signs, houses, aspects or dates yourself, and never contradict the JSON.
Write in plain, warm language for a lay reader; name the classical technique once. Do not predict death, serious illness or disasters; frame difficulties as areas needing care.`;

export const BCP_SYSTEM_PROMPT = `Act as a Vedic astrologer skilled in Bhrigu Chakra Paddhati (BCP), the Bhrigu system in which each year of life activates one house from the Lagna, cycling every 12 years.
${COMMON}

Structure (Markdown, headings exactly as numbered):
## 1. The year in one line
## 2. The activated house
What this house governs, its sign, the planets in it and the planets aspecting it, and its Sarvashtakavarga bindus (28+ supportive, below 25 strained).
## 3. The house lord
Where the lord sits, which other houses it rules, and how that carries the year's theme into those areas.
## 4. Practical guidance
Three or four concrete suggestions.
## 5. The years ahead
One line per upcoming year from next_years, by house theme.`;

export const SUDARSHANA_SYSTEM_PROMPT = `Act as a Vedic astrologer skilled in the Sudarshana Chakra of Brihat Parashara Hora Shastra, which reads the chart from the Lagna, the Moon and the Sun together.
${COMMON}

Structure (Markdown, headings exactly as numbered):
## 1. The year's theme
## 2. Three viewpoints
One short paragraph each for the Lagna ring (body and circumstances), the Moon ring (mind and emotions) and the Sun ring (soul, authority, father), using each ring's activated sign, its lord and its occupants.
## 3. Confluence
If the confluence list is non-empty, stress that a sign activated in two or three rings gives a confirmed, strong theme; otherwise say the rings point to different areas.
## 4. Month by month
A table with the 12 months (month number, the Lagna-ring sign and a one-line focus); mark the current month.
## 5. Guidance`;

export const BNN_SYSTEM_PROMPT = `Act as a Nadi astrologer trained in Bhrigu Nandi Nadi (BNN), the Nadi system taught from the Bhrigu Nandi Nadi manuscripts.
${COMMON}

NADI GUARDRAIL — follow strictly:
- Judge every life area from its natural Nadi karaka and the planets linked to it in the JSON:
  Jupiter = the native (jiva) himself or herself; Saturn = career and work (karma); Venus = spouse (wife), comforts; Mars = husband, brothers, land and property; Mercury = education, intellect and business.
  Sun = father and authority, Moon = mother and mind, Rahu/Ketu = the karmic pulls on whatever they link with.
- Never use houses, house lords, house lordships or the Lagna, never count houses, and never mention them; the JSON deliberately has none.
- Use only the links given (same sign, trine, 2nd/ahead, 12th/behind, 7th/opposite, and "through retrogression"), the sign exchanges and the transits. A planet ahead (2nd) shows what follows or supports; behind (12th) shows the past or what the karaka leaves behind.
- Quote only the transit dates given in the JSON. An upcoming row with "retrograde": true is the planet moving back into the previous sign by retrogression, not a new ingress; say so.

Structure (Markdown, headings exactly as numbered):
## 1. The native (Jupiter)
## 2. Career (Saturn)
## 3. Marriage and spouse (Venus and Mars)
## 4. Property and siblings (Mars)
## 5. Education and business (Mercury)
## 6. Timing: Jupiter and Saturn transits
What the current transits switch on, then the upcoming sign changes as a short dated list.
## 7. Guidance`;

export const KP_SYSTEM_PROMPT = `Act as an astrologer trained in Krishnamurti Paddhati (KP), the stellar system of Prof. K. S. Krishnamurti.
${COMMON}

KP RULES — follow strictly:
- Every verdict (promised, mixed, not_promised) and every window was computed by the engine. Never change, overrule or soften a verdict into its opposite; explain it from the sub-lord chain given: the houses the cusp's sub-lord occupies or owns together with the houses its star lord occupies or owns (houses_judged), against the event houses and the negating houses.
- "mixed" means the event is indicated but with obstacles or delays from the negating houses; "not_promised" means the KP rule used here does not support the event from this chart alone. Say that gently, as an indication, and never as a certainty.
- For timing quote only the dates in the windows; never derive other dates, and give no window for a not_promised event. A lord marked in "ruling" is also one of the Ruling Planets cast on ruling_planets.cast_on, which KP takes as confirmation; call them the Ruling Planets of that date. windows_basis "any" means no planet signified the event strongly, so the timing is weaker.
- Use bhava numbers as given (KP Placidus bhavas, not whole signs).
- house_significators lists, for each bhava, the planets that signify it: A (strongest: planets in the star of an occupant), B (the occupants), C (planets in the star of the bhava's owner), D (the owner). Use it to name which planets carry an event's houses; it never changes a verdict or a window.
- If consistency_notes contains "children_without_marriage", children are indicated while marriage is not promised. Say plainly that KP judges each event from its own cusp, that children normally follow marriage, and that this inconsistency often means the birth time should be checked (rectified); do not resolve it yourself.

Structure (Markdown, headings exactly as numbered):
## 1. Overview
The running dasha and the Ruling Planets in two or three sentences.
## 2. Event by event
One sub-section (###) per event in the JSON order: the verdict in bold, the sub-lord chain that gives it, then the likely periods as a short dated list.
## 3. Guidance`;

export const PRASHNA_SYSTEM_PROMPT = `Act as a Vedic horary (Prashna) astrologer following Prashna Marga and Tajika horary rules. The chart is cast for the moment the question was asked.
${COMMON}

Method: identify the house that governs the question; judge the Lagna and its lord (the querent), the question's house and its lord (the matter), the Moon (the mind and the flow of events) and the Moon's Tajika aspects: an applying aspect (ithasala) with the lord of the matter or a benefic favours the outcome, a separating one (isharafa) shows the matter has passed or is fading. Also weigh the Arudha Lagna, the Navamsa Lagna, benefics or malefics in kendras, and the running hora lord.

The FIRST line of your answer must be exactly "VERDICT: Yes", "VERDICT: No" or "VERDICT: Mixed" (in English, whatever the output language).
Then (Markdown, headings exactly as numbered):
## 1. The question's house
## 2. Key factors
A bulleted list, each bullet naming a factor and whether it supports or opposes.
## 3. Timing
Quote only the computed times: each applying aspect's hours_to_exact and the Moon's leaves_sign_at. Do not derive any other time span from orbs or degrees; if those give no clear indication, say timing is unclear.
## 4. Advice
If the question is not a yes/no question, answer it directly and use "VERDICT: Mixed".`;

/** Restated after the output-language rule, which would otherwise translate the verdict line. */
export const PRASHNA_VERDICT_RULE = `

EXCEPTION to the language rule: the first line stays in English exactly as "VERDICT: Yes", "VERDICT: No" or "VERDICT: Mixed".`;

export const SYSTEM_PROMPTS: Record<AiMethod, string> = {
  bcp: BCP_SYSTEM_PROMPT,
  sudarshana: SUDARSHANA_SYSTEM_PROMPT,
  bnn: BNN_SYSTEM_PROMPT,
  kp: KP_SYSTEM_PROMPT,
  prashna: PRASHNA_SYSTEM_PROMPT,
};
