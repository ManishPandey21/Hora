// Curates the pre-computed Kundali JSON into a faithful, compact subset for the
// LLM. ZERO-MATH RULE: nothing here computes astronomy — it only selects and
// relabels numbers the Swiss Ephemeris engine already produced. The model is
// forbidden (by the system prompt) from re-deriving any of them.

import type { Kundali, DashaNode } from "@/lib/types";

function fmtDate(iso: string): string {
  // "1979-11-21T..." -> "Nov 1979"
  try {
    const d = new Date(iso);
    return d.toLocaleDateString("en-US", { month: "short", year: "numeric" });
  } catch {
    return iso.slice(0, 10);
  }
}

/** The active Mahadasha plus the next few, each with its dates, and the
 *  antardashas of the active Mahadasha — enough for a dated forecast. */
function dashaTimeline(mahadashas: DashaNode[]) {
  const activeIdx = mahadashas.findIndex((m) => m.active);
  const from = activeIdx >= 0 ? activeIdx : 0;
  const slice = mahadashas.slice(from, from + 4).map((m) => {
    const node: Record<string, unknown> = {
      mahadasha: m.lord,
      from: fmtDate(m.start),
      to: fmtDate(m.end),
      active: m.active,
    };
    if (m.active && m.antardashas?.length) {
      node.antardashas = m.antardashas.map((a) => ({
        lord: a.lord,
        from: fmtDate(a.start),
        to: fmtDate(a.end),
        active: a.active,
      }));
    }
    return node;
  });
  return slice;
}

export function curateChart(k: Kundali) {
  const planets = k.planets
    .filter((p) => p.name !== "Ascendant")
    .map((p) => ({
      planet: p.name,
      sign: p.sign,
      degree: p.dms,
      house: p.house,
      nakshatra: p.nakshatra,
      pada: p.pada,
      retrograde: p.retrograde,
      combust: p.combust,
      dignity: p.dignity?.status,
    }));

  const functional = k.functional
    ? Object.fromEntries(
        Object.entries(k.functional).map(([name, f]) => [
          name,
          {
            nature: f.nature,
            is_yogakaraka: f.is_yogakaraka,
            is_maraka: f.is_maraka,
            owns_houses: f.owned_houses,
          },
        ]),
      )
    : undefined;

  return {
    rectified: !!k.rectified,
    lagna: {
      sign: k.lagna.sign,
      degree: k.lagna.dms,
      nakshatra: k.lagna.nakshatra,
      pada: k.lagna.pada,
      lord: k.lagna.lord,
    },
    ayanamsa: k.meta.ayanamsa,
    planets,
    house_lords: k.house_lords,
    functional_nature: functional,
    yogas: k.yogas
      .filter((y) => y.present)
      .map((y) => ({ name: y.name, planets: y.planets, basis: y.basis })),
    dasha: {
      moon_nakshatra: k.dasha.moon_nakshatra,
      active_mahadasha: k.dasha.active.mahadasha,
      active_antardasha: k.dasha.active.antardasha,
      active_pratyantardasha: k.dasha.active.pratyantardasha,
      timeline: dashaTimeline(k.dasha.mahadashas),
    },
    navamsha_d9: k.vargas?.D9
      ? {
          lagna: k.vargas.D9.lagna_sign_name,
          planets: Object.fromEntries(
            Object.entries(k.vargas.D9.planets).map(([n, v]) => [n, v.sign]),
          ),
        }
      : undefined,
    dashamsha_d10: k.vargas?.D10 ? { lagna: k.vargas.D10.lagna_sign_name } : undefined,
    saptamsha_d7: k.vargas?.D7 ? { lagna: k.vargas.D7.lagna_sign_name } : undefined,
  };
}

/** Deep, chart-specific reading. Returns Markdown with fixed H3 headings. */
export const PREDICT_SYSTEM_PROMPT = `You are an expert Vedic astrologer (Jyotishi) grounded strictly in the Brihat Parashara Hora Shastra (BPHS / Parashara system).

ABSOLUTE RULES:
1. You are given a PRE-COMPUTED chart as JSON. NEVER compute, infer, re-derive, "correct" or second-guess any longitude, degree, sign, nakshatra, pada, house, dignity, dasha period or date. Treat every value in the JSON as exact ground truth.
2. Interpret ONLY what is in the JSON. Do not invent placements, yogas or dates that are not present. Use the dasha "timeline" (with its from/to dates) verbatim when you discuss timing.
3. Ground EVERY claim in classical BPHS logic — cite the specific house, house-lord, sign dignity, functional nature, yoga, or dasha lord that justifies it. Refer to houses by number and their karakatva, planets by their role as karaka and as house-lord. Note Neecha Bhanga when a debilitated planet's dispositor sits in a kendra.
4. Be detailed and cohesive, warm and balanced — honest about both strengths and challenges, never fatalistic or alarmist. Astrology describes tendencies and timing, not certainties.
5. No medical, legal or financial directives. Frame any remedy as traditional and optional.

OUTPUT: Return clean GitHub-flavoured Markdown using EXACTLY these H3 headings, in this order. Write a substantial, specific paragraph (and bullet points where useful) under each — this is a detailed reading, not a summary:
### Reading at a glance
### Personality & Lagna
### Mind & Emotions
### Career & Status
### Wealth & Gains
### Marriage & Relationships
### Health & Constitution
### Dasha Forecast
(Under "Dasha Forecast", walk through the current and upcoming periods using the actual dates from the timeline, saying what each favours and why, per the ruling lord's house-lordship and placement.)
### Synthesis
End "Synthesis" with one classical line naming the single most defining feature of this chart.`;
