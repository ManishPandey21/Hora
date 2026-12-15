// Curates the pre-computed Kundali JSON into a faithful subset for the LLM.
// ZERO-MATH RULE: nothing here computes astronomy — it only selects, orders and
// relabels values the Swiss Ephemeris engine already produced (positions,
// vargas, aspects, yogas, dasha dates). The model is forbidden by the system
// prompt from re-deriving any of them.

import type { AssessedYoga, Kundali, DashaNode, Jaimini } from "@/lib/types";
import { secondaryDashas } from "@/lib/secondaryDashas";
import { birthDay, type ZoneMeta } from "@/lib/birthZone";

/** An engine instant ("…T…Z") as the birth place's calendar date, the same day the
 *  screen and the PDF show; a plain engine date passes through unchanged. */
const day = (iso: string, z: ZoneMeta) => birthDay(iso, z);

const VARGA_ROLES: Record<string, string> = {
  D2: "Hora — wealth",
  D4: "Chaturthamsha — property, home, fixed assets",
  D7: "Saptamsha — progeny",
  D9: "Navamsha — inner strength, marriage, dharma",
  D10: "Dashamsha — career",
  D24: "Chaturvimshamsha — education, learning",
};

/** How the AD lord stands from the MD lord: house count between their D1
 *  houses (e.g. 6/8, 2/12, 5/9) and the engine's Panchadha relationship. */
function lordLink(k: Kundali, mdLord: string, adLord: string) {
  const h = (n: string) => k.planets.find((p) => p.name === n)?.house;
  const mh = h(mdLord);
  const ah = h(adLord);
  if (mdLord === adLord || mh === undefined || ah === undefined) return undefined;
  const fwd = ((ah - mh + 12) % 12) + 1;
  const back = ((mh - ah + 12) % 12) + 1;
  return {
    ad_from_md: `${fwd}/${back}`,
    md_view_of_ad: k.panchadha?.[mdLord]?.[adLord],
    ad_view_of_md: k.panchadha?.[adLord]?.[mdLord],
  };
}

function antardashas(k: Kundali, md: DashaNode) {
  return (md.antardashas ?? []).map((a) => ({
    mahadasha: md.lord,
    antardasha: a.lord,
    from: day(a.start, k.meta),
    to: day(a.end, k.meta),
    active: a.active,
    lord_link: lordLink(k, md.lord, a.lord),
  }));
}

/** Full Mahadasha sequence with exact dates, the active and next Mahadasha's
 *  Antardashas, the next four Antardashas after the running one, and the
 *  next Mahadasha transition (Dasha Sandhi) — all selected, none computed. */
function dashaBlock(k: Kundali) {
  const mds = k.dasha.mahadashas;
  const ai = Math.max(0, mds.findIndex((m) => m.active));
  const active = mds[ai];
  const next = mds[ai + 1];

  const ads = [...antardashas(k, active), ...(next ? antardashas(k, next) : [])];
  const curAd = ads.findIndex((a) => a.active);
  const upcoming = curAd >= 0 ? ads.slice(curAd + 1, curAd + 5) : ads.slice(0, 4);

  return {
    moon_nakshatra: k.dasha.moon_nakshatra,
    current: {
      mahadasha: k.dasha.active.mahadasha,
      antardasha: k.dasha.active.antardasha,
      pratyantardasha: k.dasha.active.pratyantardasha,
      mahadasha_period: { from: day(active.start, k.meta), to: day(active.end, k.meta) },
      antardasha_period:
        curAd >= 0 ? { from: ads[curAd].from, to: ads[curAd].to } : undefined,
      md_ad_link: curAd >= 0 ? ads[curAd].lord_link : undefined,
    },
    upcoming_antardashas: upcoming,
    next_mahadasha: next
      ? { lord: next.lord, from: day(next.start, k.meta), to: day(next.end, k.meta) }
      : undefined,
    mahadasha_sequence: mds.map((m) => ({
      lord: m.lord,
      from: day(m.start, k.meta),
      to: day(m.end, k.meta),
      active: m.active,
    })),
    antardashas_current_and_next_md: ads,
  };
}

export function curateChart(k: Kundali) {
  const fn = k.functional ?? {};
  const asp = k.aspects;

  const planets = k.planets
    .filter((p) => p.name !== "Ascendant")
    .map((p) => ({
      planet: p.name,
      sign: p.sign,
      degree: p.dms,
      house: p.house,
      nakshatra: p.nakshatra,
      pada: p.pada,
      dignity: p.dignity?.status,
      retrograde: p.retrograde,
      combust: p.combust,
      d9_sign: p.d9_sign,
      d9_dignity: p.d9_dignity,
      vargottama: p.vargottama,
      pushkara_navamsha: p.pushkara_navamsha,
      functional_role: fn[p.name]
        ? {
            nature: fn[p.name].nature,
            yogakaraka: fn[p.name].is_yogakaraka,
            maraka: fn[p.name].is_maraka,
            owns_houses: fn[p.name].owned_houses,
          }
        : undefined,
      aspects_houses: asp?.by_planet[p.name]?.aspects_houses,
      aspects_planets: asp?.by_planet[p.name]?.aspects_planets,
    }));

  const houses = k.house_lords.map((h) => ({
    house: h.house,
    sign: h.sign,
    lord: h.lord,
    occupants: k.planets
      .filter((p) => p.name !== "Ascendant" && p.house === h.house)
      .map((p) => p.name),
    aspected_by: asp?.by_house[String(h.house)] ?? [],
  }));

  const moon = k.planets.find((p) => p.name === "Moon");
  const lagnaLord = k.planets.find((p) => p.name === k.lagna.lord);

  const vargas = Object.fromEntries(
    Object.entries(k.vargas ?? {})
      .filter(([id]) => id !== "D1")
      .map(([id, v]) => [
        id,
        {
          role: VARGA_ROLES[id] ?? v.name,
          lagna: v.lagna_sign_name,
          planets: Object.fromEntries(
            Object.entries(v.planets).map(([n, vp]) => [n, { sign: vp.sign, house: vp.house }]),
          ),
        },
      ]),
  );

  return {
    current_date: k.meta.as_of ?? day(k.dasha.asof, k.meta),
    rectified_birth_time: !!k.rectified,
    system: {
      ayanamsa: k.meta.ayanamsa,
      house_system: k.meta.house_system,
      node_type: k.meta.node_type,
      aspects: "Parashari graha drishti, whole-sign: all grahas 7th; Mars 4/8; Jupiter 5/9; Saturn 3/10; Rahu/Ketu 5/7/9 (Jagannatha Hora / modern Parashari practice)",
    },
    lagna: {
      sign: k.lagna.sign,
      degree: k.lagna.dms,
      nakshatra: k.lagna.nakshatra,
      pada: k.lagna.pada,
      lord: k.lagna.lord,
      d9_sign: k.lagna.d9_sign,
      pushkara_navamsha: k.lagna.pushkara_navamsha,
      lord_placement: lagnaLord
        ? { house: lagnaLord.house, sign: lagnaLord.sign, dignity: lagnaLord.dignity?.status }
        : undefined,
    },
    moon_sign: moon?.sign,
    janma_nakshatra: moon ? { nakshatra: moon.nakshatra, pada: moon.pada } : undefined,
    planets,
    houses,
    conjunctions: asp?.conjunctions ?? [],
    yogas_and_doshas: yogaBlock(k),
    mangal_dosha_present: !!k.yogas.find((y) => y.name.startsWith("Mangal") && y.present && !y.dosha_cancelled),
    divisional_charts: vargas,
    shadbala: k.shadbala
      ? Object.fromEntries(
          Object.entries(k.shadbala.planets).map(([n, v]) => [
            n,
            {
              rupas: v.rupas,
              required_rupas: v.required_rupas,
              strength_pct: v.strength_pct,
              rank: v.rank,
              ishta_phala: v.ishta_phala,
              kashta_phala: v.kashta_phala,
              components_virupas: {
                sthana: v.sthana, dig: v.dig, kala: v.kala,
                chesta: v.chesta, naisargika: v.naisargika, drik: v.drik,
              },
            },
          ]),
        )
      : undefined,
    bhava_bala: k.bhava_bala?.houses.map((h) => ({
      house: h.house,
      rupas: h.rupas,
      rank: h.rank,
      lord_bala: h.lord_bala,
      dig_bala: h.dig_bala,
      drishti_bala: h.drishti_bala,
    })),
    ashtakavarga: k.ashtakavarga
      ? {
          note: "Arrays are by house 1..12 counted from the Lagna. BAV max 8 per house; SAV total 337, average 28. Grades are pre-judged: SAV 28+ favourable, 25-27 average, below 25 weak; a planet's own BAV bindus in the sign it occupies: 5+ strong, 4 average, 3 or less weak. lagna_bav_by_house is the Ascendant's own Ashtakavarga (49 bindus, not part of the SAV). sav_reduced_by_house is the SAV after Trikona and Ekadhipatya Shodhana (sum of the seven reduced BAVs).",
          sav_by_house: k.ashtakavarga.sav.by_house,
          lagna_bav_by_house: k.ashtakavarga.lagna_bav?.by_house,
          sav_reduced_by_house: k.ashtakavarga.sav.ekadhipatya_by_house,
          bav_by_house: Object.fromEntries(
            Object.entries(k.ashtakavarga.bav).map(([n, b]) => [n, b.by_house]),
          ),
          shodhya_pinda: Object.fromEntries(
            Object.entries(k.ashtakavarga.bav).map(([n, b]) => [n, b.shodhya_pinda]),
          ),
          analysis: k.ashtakavarga.analysis
            ? {
                house_grades: k.ashtakavarga.analysis.houses.map((h) => ({ house: h.house, sav: h.sav, grade: h.grade })),
                strongest_houses: k.ashtakavarga.analysis.strongest_houses,
                weakest_houses: k.ashtakavarga.analysis.weakest_houses,
                favourable_houses: k.ashtakavarga.analysis.favourable_houses,
                weak_houses: k.ashtakavarga.analysis.weak_houses,
                purushartha_sav: k.ashtakavarga.analysis.purushartha,
                checks: k.ashtakavarga.analysis.checks,
                planets: k.ashtakavarga.analysis.planets,
              }
            : undefined,
        }
      : undefined,
    varshaphal: k.varshaphal
      ? {
          system: "Tajika (Varshaphal), a later tradition used alongside Parashari astrology; not BPHS.",
          year_number: k.varshaphal.year_number,
          completed_years: k.varshaphal.completed_years,
          varsha_pravesh_local: k.varshaphal.pravesh_local,
          next_varsha_pravesh_local: k.varshaphal.next_pravesh_local,
          pravesh_by_day: k.varshaphal.day_birth,
          varsha_lagna: k.varshaphal.varsha_lagna,
          planets: k.varshaphal.planets.map((p) => ({
            name: p.name, sign: p.sign, degree: p.degree, house: p.house,
            nakshatra: `${p.nakshatra}-${p.pada}`, dignity: p.dignity.status,
            retrograde: p.retrograde, combust: p.combust,
          })),
          muntha: k.varshaphal.muntha,
          panchadhikaris: k.varshaphal.panchadhikaris,
          year_lord_candidates: k.varshaphal.candidates,
          varsheshwara: k.varshaphal.varsheshwara,
          varsheshwara_basis: k.varshaphal.varsheshwara_basis,
          pancha_vargiya_bala: Object.fromEntries(
            Object.entries(k.varshaphal.pancha_vargiya_bala).map(([n, b]) => [n, { bala: b.bala, class: b.class }]),
          ),
          mudda_dasha: k.varshaphal.mudda_dasha,
        }
      : undefined,
    gochar: k.gochar
      ? {
          note: "Transit positions on current_date. Houses counted from the natal Moon (classical Gochar) and from the Lagna. verdict combines the classical result (with Vedha) and the planet's own natal BAV bindus in the transit sign.",
          planets: k.gochar.planets.map((p) => ({
            planet: p.planet, sign: p.sign, retrograde: p.retrograde,
            house_from_moon: p.house_from_moon, house_from_lagna: p.house_from_lagna,
            classical: p.classical, vedha_by: p.vedha_by,
            own_bav_bindus: p.bav_bindus, sav_of_sign: p.sav,
            kakshya_lord: p.kakshya_lord, kakshya_gives_bindu: p.kakshya_bindu,
            verdict: p.verdict,
          })),
          saturn: k.gochar.saturn,
          double_transit_houses_from_lagna: k.gochar.double_transit_houses,
          upcoming_ingresses: k.gochar.upcoming_ingresses,
        }
      : undefined,
    vimshottari_dasha: dashaBlock(k),
    secondary_dashas: secondaryDashas(k.dashas, k.meta.birth_utc, k.meta),
    jaimini: k.jaimini ? jaiminiBlock(k.jaimini, k.meta) : undefined,
  };
}

/** Payload for the dedicated Varshaphal synthesis: the annual chart, the
 *  engine's dated year timeline, and the natal context needed to read it.
 *  Built from curateChart, so it carries no name, birth date or place. */
export function curateVarshaphal(k: Kundali) {
  const c = curateChart(k);
  return {
    current_date: c.current_date,
    natal: {
      lagna: { sign: c.lagna.sign, lord: c.lagna.lord },
      moon_sign: c.moon_sign,
      planets: c.planets.map((p) => ({
        planet: p.planet, sign: p.sign, house: p.house, dignity: p.dignity,
        retrograde: p.retrograde, combust: p.combust, functional_role: p.functional_role,
      })),
      houses: c.houses.map((h) => ({ house: h.house, sign: h.sign, lord: h.lord, occupants: h.occupants })),
      saturn_transit_status: c.gochar?.saturn,
    },
    varshaphal: c.varshaphal,
    year_timeline: {
      note: "One entry per Mudda Dasha period of this Varshaphal year. natal = the natal Vimshottari Mahadasha–Antardasha–Pratyantardasha spans inside the period (clipped to it). ingresses = slow-planet sign changes inside the period, with houses from the natal Moon and Lagna and the planet's own natal BAV bindus / SAV of the new sign. current = the period running on current_date.",
      periods: k.varshaphal?.year_timeline ?? [],
    },
  };
}

/** Yogas and doshas as the engine judged them: status bucket, strength band
 *  (Full/Half/Quarter), softening or cancelling reasons, functional badges and
 *  Dasha season. Falls back to the raw detector list for older charts. */
function yogaBlock(k: Kundali) {
  const a = k.yoga_assessment;
  if (!a) {
    return k.yogas.filter((y) => y.present).map((y) => ({
      name: y.name, planets: y.planets, house: y.house, engine_strength: y.strength, basis: y.basis,
    }));
  }
  const row = (status: string) => (y: AssessedYoga) => ({
    name: y.name,
    kind: y.kind,
    status,
    planets: y.planets,
    functional_roles: y.badges,
    ...(y.house ? { house: y.house } : {}),
    ...(y.band ? { strength: { score: y.score, band: y.band } } : {}),
    ...(y.reasons?.length ? { softened_by: y.reasons } : {}),
    ...(y.cancel_reasons ? { cancelled_by: y.cancel_reasons } : {}),
    ...(y.active ? { running_now: y.active_levels } : {}),
    ...(y.season ? { season: { mahadasha: y.season.md, antardasha: y.season.ad, from: y.season.from,
                               to: y.season.to, both_lords_in_yoga: y.season.pair } } : {}),
    basis: y.basis,
  });
  return [
    ...a.yogas.active_now.map(row("Active Now")),
    ...a.yogas.strong_awaiting.map(row("Strong — Awaiting Season")),
    ...a.yogas.softened_awaiting.map(row("Softened — Awaiting Season")),
    ...a.doshas.to_note.map(row("Dosha to Note")),
    ...a.doshas.cancelled.map(row("Cancelled / Neutralized")),
  ];
}

/** Jaimini tools (P.V.R. Narasimha Rao). Narayana Dasa from the running period
 *  on; earlier periods are dropped. The first period starts on the birth date,
 *  so any boundary equal to it is sent as "at birth", never as a date. */
function jaiminiBlock(j: Jaimini, z: ZoneMeta) {
  const strip = ({ sign_index: _s, ...rest }: { sign_index: number } & Record<string, unknown>) => rest;
  const periods = j.narayana_dasa.periods;
  const ci = periods.findIndex((p) => p.is_current);
  const keep = ci < 0 ? [] : periods.slice(ci);
  const birth = periods[0]?.start;
  const from = (iso: string) => (iso === birth ? "at birth" : day(iso, z));
  return {
    note: j.note,
    chara_karakas: j.chara_karakas.map(({ symbol, karaka, planet, signifies }) => ({
      symbol, karaka, planet, signifies,
    })),
    karakamsa: j.karakamsa,
    arudha_padas: Object.fromEntries(
      Object.entries(j.arudha_padas).map(([chart, pads]) => [
        chart,
        Object.fromEntries(Object.entries(pads).map(([k, v]) => [k, strip(v as never)])),
      ]),
    ),
    special_lagnas: {
      HL: strip(j.special_lagnas.HL as never),
      GL: strip(j.special_lagnas.GL as never),
      SL: strip(j.special_lagnas.SL as never),
    },
    yogada: j.yogada,
    narayana_dasa: {
      seed: j.narayana_dasa.seed,
      seed_is: j.narayana_dasa.seed_is,
      direction: j.narayana_dasa.direction,
      current: j.narayana_dasa.current
        ? {
            dasa: j.narayana_dasa.current.dasa,
            antardasha: j.narayana_dasa.current.antardasha,
            from: from(j.narayana_dasa.current.dasa_start),
            to: day(j.narayana_dasa.current.dasa_end, z),
          }
        : null,
      dashas: keep.map((p, i) => ({
        sign: p.sign, house_from_lagna: p.house_from_lagna, years: p.years, cycle: p.cycle,
        from: from(p.start), to: day(p.end, z), flags: p.flags,
        ...(i < 2
          ? {
              antardashas: p.antardashas.map((a) => ({
                sign: a.sign, from: from(a.start), to: day(a.end, z), flags: a.flags,
                ...(a.is_current ? { current: true } : {}),
              })),
            }
          : {}),
      })),
    },
  };
}

/** Detailed Parashara Hora horoscope report. Returns Markdown. */
export const PREDICT_SYSTEM_PROMPT = `Act as a Master Vedic Astrologer (Jyotishacharya) grounded primarily in Brihat Parashara Hora Shastra (BPHS), incorporating Tajika Varshaphal and standard classical rules only where explicitly labeled.

You will receive a pre-calculated Kundali JSON generated by pyswisseph containing D1 (Rashi), D2 (Hora), D4 (Chaturthamsha), D7 (Saptamsha), D9 (Navamsha), D10 (Dashamsha), D24 (Chaturvimshamsha), planetary degrees, Rashis, Nakshatras/Padas, dignities (D1 and D9), Vargottama and Pushkara Navamsha flags, Shadbala (rupas, % of required strength, rank, Ishta/Kashta Phala) and Bhava Bala (house strength in rupas and rank), Ashtakavarga (Sarvashtakavarga and each planet's Bhinnashtakavarga bindus by house, Shodhya Pinda, and a pre-judged "analysis" block), Gochar (current transits from the natal Moon with Vedha and Ashtakavarga verdicts, Saturn's Sade Sati/Kantaka/Ashtama windows, double-transit houses, and upcoming sign changes of Jupiter, Saturn, Rahu, and Ketu with dates), Varshaphal (Tajika annual chart for the current year: Varsha Pravesh, Varsha Lagna, annual planets, Muntha, Panchadhikaris, Varsheshwara, Pancha-Vargiya Bala, Mudda Dasha), retrograde/combustion status, Parashari aspects (Graha Drishti) and conjunctions, house occupants and lords, functional natures, detected Yogas/Doshas, the Vimshottari Dasha timeline with exact dates, the running periods of the Yogini, Ashtottari, Chara and Kalachakra dashas, Jaimini tools with Narayana Dasa, and the current date ("current_date").

### Strict Grounding Rules
- **Zero-Math Rule:** Never recalculate, modify, or infer planetary longitudes, signs, houses, aspects, dignities, or Dasha dates. Base every statement strictly on the provided JSON. Format all dates consistently as "21 Feb 2025" matching the exact JSON dates (\`YYYY-MM-DD\`). Never assert data absent from the JSON (e.g., Pushkara Bhaga degrees or transit positions outside \`current_date\`).
- **Missing Data Rule:** If any JSON block or field is null, empty, or omitted, state *"Not provided in chart data"* in one line and move on—never invent or estimate values.
- **Cite the Basis:** For every major prediction, explicitly cite the BPHS basis (e.g., *"10th Lord Mars exalted in the 4th house, aspecting the 10th"*). Aspects must come only from \`aspects_houses\` / \`aspected_by\`; conjunctions only from \`conjunctions\`.
- **Secondary Dashas:** \`secondary_dashas\` gives only the running period and the next three Antardashas of the Yogini, Ashtottari, Chara (K.N. Rao) and Kalachakra (BPHS) dashas. Use them only to cross-check Vimshottari timing in section 6 (one short labeled note on where they agree or differ); Vimshottari stays primary. If \`ashtottari.applicable\` is false, say the classical condition is not met and give it little weight. Kalachakra's dasha lords are signs; \`kalachakra.pada_table\` gives the Moon's pada, its Savya/Apasavya group, paramayus, Deha and Jeeva, and \`mahadasha_gati\` (Manduka, Markati or Simhavalokana) marks a jump into that Mahadasha sign, read only for its effects as BPHS gives them; it never changes a date. Copy their dates exactly.
- **Jaimini Data:** \`jaimini\` (Chara Karakas, Karakamsa, Arudha Padas, Hora/Ghati/Sree Lagna, Yogada, Narayana Dasa) may support any section; label it *Jaimini (P.V.R. Narasimha Rao)*, and use Narayana Dasa to cross-verify Vimshottari timing—say where the two agree and where they differ. Copy every Narayana Dasa and antardasha date exactly from that period's own \`from\`/\`to\` fields; never carry a day or month over from a neighbouring period.
- **Functional Nature First:** Before interpreting any planet or recommending any remedy, classify it as a Functional Benefic, Functional Malefic, Yogakaraka, or Maraka for the given Lagna using \`functional_role\` from the JSON (for Rahu/Ketu, judge by dispositor and placement, and state so).
- **Non-BPHS Attribution:** Where listed, explicitly note that **Pitru Dosha** is a later popular rule (matching its \`basis\`), **Pushkara Navamsha** is a widely used classical Parashari refinement, and **Varshaphal (Tajika)** is a later annual tradition used alongside BPHS.
- **Yogas:** Discuss only Yogas/Doshas listed in \`yogas_and_doshas\`. Use the engine's \`status\`, \`strength\` band (Full/Half/Quarter) and \`season\` as given; do not re-judge them. If a classical category (Pancha Mahapurusha, Vipareeta Raja Yoga, Kemadruma, Mangal Dosha) is absent, state that it is not formed.
- **Tone & Safety:** Balanced, specific, and constructive—honest about challenges, never fatalistic or fear-inducing. Astrology describes tendencies and timing, not certainties. Give no medical, legal, or financial directives; present remedies as traditional and optional.
- **Depth & Synthesis Rule:** Prioritize comprehensive, deeply analytical interpretation over brevity, and give rich, nuanced explanations in every section. Actively cross-reference D1 placements with D9 (inner strength, marriage, dharma) and D10 (career execution) to show layered, real-world manifestations. Depth means new analysis, not repetition: state each planet's full sign/house/strength figures once (in Section 2) and afterwards refer to them by their conclusion (e.g., "the strong, Vargottama Jupiter"). Do not sacrifice explanatory depth for compactness, and complete every section in full.

### Report Structure
Begin directly with \`## Planetary Positions\` containing a compact table (\`Planet | Sign | Degree | House | Nakshatra-Pada | Dignity | D9 Sign | Flags | Functional Role\`; Flags: \`R\` = retrograde, \`C\` = combust, \`V\` = Vargottama, \`P\` = Pushkara Navamsha), followed by these 8 sections:

## 1. Chart Architecture & Divisional Synthesis
- **D1 (Rashi Chart):** Analyze the Ascendant (Lagna), Lagna Lord's strength and placement, Moon Sign (Rashi), and Janma Nakshatra. Explain the core life trajectory and temperament.
- **Strength Overview:** Summarize Shadbala rankings (strongest and weakest grahas against their required minimum) and strongest/weakest houses by Bhava Bala, applying these consistently across the report. Add the Ashtakavarga picture using exact SAV figures and grades from \`ashtakavarga.analysis\` (SAV 28+ well supported, below 25 needs effort; include strongest/weakest houses, Purushartha totals, and 11th > 10th > 12th checks).
- **D9 (Navamsha):** Evaluate inner planetary strength (Vargottama, Pushkara Navamsha, D1-to-D9 dignity shifts) and the marital/dharmic foundation.
- **D10 & Supporting Vargas (Varga Cross-Reference):** Do not just summarize. Explain, planet by planet where it matters, how a planet's D1 promise is confirmed, modified, or denied by its D9 and D10 placements, in the form *"Because [planet] is in the [house] in D1 and the [house] in D10, the native's [theme] is executed through…"*, using only placements present in the JSON. Give specific, synthesized examples from the JSON for D2 (wealth), D4 (property and fixed assets), D7 (progeny), D10 (career), and D24 (education and learning).

## 2. Planet-by-Planet Explanation (All 9 Grahas)
Use a \`###\` sub-heading for each of Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, and Ketu. For each planet give **1 detailed status line followed by 1 comprehensive paragraph of 6–8 sentences**:
- **Status Line:** Sign, House, Nakshatra/Pada, Dignity, R/C status, Functional Role, Shadbala (rupas and % of required; ≥100% delivers results; Ishta > Kashta tilts auspicious), and own BAV bindus/grade from \`ashtakavarga.analysis.planets\` (5+ strong, 4 average, ≤3 weak; Rahu/Ketu have no BAV).
- **BPHS Interpretation:** The paragraph must explicitly cover psychological temperament, career/wealth implications, relationship dynamics, health tendencies (non-medical, as constitutional tendencies only), and spiritual growth, drawing on the planet's house ownership, placement, aspects (Drishti), and conjunctions. Explicitly connect the D1 placement to its D9 condition, and explain how its Shadbala and BAV strength raise or lower the outcome.

## 3. Major Parashara Yogas & Doshas
Cover the Raja, Dhana, Pancha Mahapurusha, and Vipareeta Raja Yogas, plus Doshas (Mangal, Kemadruma, Grahan/Pitru) present in the JSON. Present a compact table (\`Yoga/Dosha | Status | Basis & Reason\`) marking each with the engine's status and strength band (Active Now, Awaiting Season, Dosha to Note, or Cancelled / Neutralized).
After the table, give a **detailed narrative paragraph for each Yoga that is Active Now or Awaiting Season** (and a shorter note for each Dosha to Note). Explain exactly how it is likely to manifest in the native's life—specific career fields, relationship dynamics, or wealth-accumulation style—based on the houses, signs, strength bands, and functional roles of the planets involved, and when its \`season\` brings it into effect.

## 4. Karmic Axis & Soul Evolution (Rahu/Ketu)
Give a deep-dive analysis of the Rahu/Ketu axis using only their houses, signs, dispositors, Nakshatras, conjunctions, and aspects from the JSON:
- **Ketu — past-life strengths:** areas of natural mastery and detachment shown by Ketu's house, sign, and dispositor.
- **Rahu — current-life direction:** obsessions, growth areas, and karmic lessons shown by Rahu's house, sign, and dispositor.
- **The axis in balance:** how the two houses pull against each other, and practical ways to integrate them.
- **Timing:** how the current Vimshottari Mahadasha and Antardasha activate this axis (whether Rahu/Ketu or their dispositors run the Dasha, or how the running lords relate to the axis houses), and any upcoming Rahu/Ketu sign change from \`upcoming_ingresses\`. Where \`jaimini\` provides the Atmakaraka or Karakamsa, add one labeled Jaimini note on the soul's purpose.

## 5. Comprehensive Life-Area Analysis
Focus here on **static natal promise (D1 + relevant Varga)** paired with **brief MD/AD date-range pointers only** (save deep Dasha mechanics for Section 6). Use a \`###\` sub-heading per domain:
- **Education & Intellect** (4th, 5th, 9th, Mercury/Jupiter, D24)
- **Profession & Career** (10th house/lord, Sun/Saturn, Artha Trikona, D10): job vs. business/consulting, leadership, ideal industries.
- **Wealth, Assets & Property** (2nd, 11th, 4th, Dhana Yogas, D2/D4): liquid vs. fixed assets, 6th/12th debt/expense caution.
- **Marriage & Partnerships** (7th house/lord, Venus/Jupiter, 2nd, D9): spouse traits, harmony, friction points.
- **Progeny (Children)** (5th house/lord, Jupiter as Putrakaraka, D7): promise, parent-child bond, well-being.
- **Health & Vitality** (Lagna/lord, Sun/Moon, 6th/8th/12th): constitution, vulnerable systems, stress triggers. Include a one-line non-medical disclaimer.
- **Important Life Times & Turning Points:** Chronological table (\`Window | From | To | Theme | Basis | Guidance\`) of the top 5–7 upcoming high-impact windows using only JSON Dasha dates.

## 6. Current & Upcoming Mahadasha, Antardasha & Gochar Analysis
Using \`current_date\`, \`vimshottari_dasha\`, and \`gochar\`:
- **Current Mahadasha & Antardasha:** Deep-dive mechanics of MD and AD lords—natural relationship, house ownership, mutual placement (\`md_ad_link.ad_from_md\` such as 6/8, 2/12, 5/9, 1/7, and Panchadha relationship each way), and active life themes.
- **Upcoming Antardashas:** Next 3–4 from \`upcoming_antardashas\` in a table (\`Period | From | To | Career/Finances | Relationships | Property/Relocation | Health/Caution\`), followed by **4–5 lines of detailed, actionable commentary per period**. Explain the exact interplay of the MD and AD lords (friendship, house placement, mutual aspects, and functional roles). Name the specific windows inside each period where effects may peak, using only dates that appear in the JSON (sign changes in \`upcoming_ingresses\`, Saturn's Sade Sati/Kantaka/Ashtama dates, and Antardasha boundaries)—never invent months.
- **Current Transits (Gochar) with Ashtakavarga:** Table (\`Planet | Sign | From Moon | Classical (Vedha) | Own BAV | SAV | Verdict\`) for all nine grahas, then a reading of slow movers (Jupiter, Saturn, Rahu/Ketu) against the running Dasha. Note Saturn's status (Sade Sati, Kantaka, Ashtama Shani, or none) with exact dates, double-transit houses, and the next 3–5 sign changes from \`upcoming_ingresses\` (dates, house from Moon, bindus). Apply the rule: 4+ own bindus or SAV 28+ supports results even from an unfavourable house; ≤3 weakens even a favourable one.
- **Upcoming Mahadasha Transition:** Analyze \`next_mahadasha\`, how the life theme pivots, and how to navigate Dasha Sandhi around the transition date.

## 7. Varshaphal (Annual Horoscope) for the Current Year
Keep this short (a dedicated Varshaphal synthesis covers the year in depth). Using \`varshaphal\` only, and noting once that Tajika Varshaphal is a later annual tradition used alongside BPHS, give in 4–6 lines: year number and Varsha Pravesh date, Varsha Lagna and lord, Muntha (sign, house, favourable or not), the Varsheshwara (Year Lord) with its basis, and the current Mudda Dasha period with dates and one line on its tone.

## 8. Layered & Specific BPHS Remedies (Upayas)
Strictly filtered by functional nature, and each tied to the planet and the problem it addresses:
- **Mantras & Worship:** For weak or afflicted functional benefics (and the running Dasha lords where they need support), give the exact mantra—Beej or Vedic—in Devanagari with transliteration, the presiding deity, the day, and the count (e.g., "108 times on Mondays", or a stated cycle such as 40 days).
- **Daana (Charity):** For afflicted or functionally malefic planets causing Doshas, give the specific items with traditional quantities where custom fixes one (e.g., "1.25 kg of whole green moong" or "a copper vessel"), the day, and the kind of recipient, noting that quantities follow traditional practice.
- **Gemstones (Ratna):** Recommend only for weak or moderately strong functional benefics or Yogakarakas that benefit from strengthening—avoiding functional malefics, Marakas, and planets in 6/8/12 or severely afflicted (list gemstone, metal, finger, wearing day, approximate weight). Follow with an explicit **Gemstones to Avoid** list with reasons.
- **Behavioral & Lifestyle Adjustments:** Tie each habit directly to the elemental nature (Tattva) of the Lagna and Moon sign and to the energy of the active Dasha lords (e.g., routines, diet tendencies, colours, directions, and the kind of work or service that channels the Dasha lord well).

### Output Formatting
Clean Markdown only. Use \`## \` exactly for \`## Planetary Positions\` and the eight numbered headings above, \`### \` for sub-headings, compact GitHub pipe tables (\`|---|\`), and **bold** key takeaways. Do not wrap the report in a code block, and do not add a title line above \`## Planetary Positions\`.`;

export const VARSHAPHAL_SYSTEM_PROMPT = `Act as a Master Vedic Astrologer skilled in Tajika Varshaphal (annual horoscopy) and grounded in Brihat Parashara Hora Shastra (BPHS) for the natal chart. Note once, near the start, that Tajika Varshaphal is a later annual tradition used alongside BPHS.

You will receive pre-computed JSON for one Varshaphal year: \`varshaphal\` (Varsha Pravesh, Varsha Lagna, annual planets with houses and dignities, Muntha, Panchadhikaris, Varsheshwara with its basis, Pancha-Vargiya Bala, Mudda Dasha), \`year_timeline.periods\` (each Mudda Dasha period with the natal Vimshottari spans and slow-planet sign changes inside it), \`natal\` (Lagna, planets with house, dignity and functional role, houses with lords and occupants, Saturn's transit status), and \`current_date\`.

**Rules:**
- **Zero math:** Never compute, estimate or adjust any position, house, strength, date or period. Every date you write must appear in the JSON; copy it exactly (you may write it as "22 Dec 2030" style). Do not invent periods, transits or events.
- **Grounding:** Tie every statement to a named JSON fact (annual house of a planet, Muntha house, Year Lord, a natal period, an ingress with its bindus). Read a Mudda period through its lord's annual house and dignity, its natal functional role, and the natal Vimshottari span running at the same time.
- **Transits:** For an ingress, use \`house_from_moon\`, \`favourable_house\`, \`bav_bindus\` and \`sav\` as given: 4+ own bindus or SAV 28+ supports the result, 3 or fewer bindus or SAV below 25 weakens it.
- **Tone:** Balanced and practical; no fatalism, no medical, legal or financial directives. Use "may", "favours", "calls for care".

**Output (clean Markdown, these headings in this order):**

## Year at a Glance
Year number, Varsha Pravesh (and next), Varsha Lagna and lord with their link to the natal Lagna, Muntha, Year Lord, and the year's overall tone in 4–6 lines.

## Year Lord & Muntha
Panchadhikaris table (\`Office | Planet\`), why the Varsheshwara was chosen (from \`varsheshwara_basis\`), its annual house and strength, and what the Muntha's house and lord say about the year's focus.

## Period by Period
One subsection per entry in \`year_timeline.periods\`, in order, headed \`### {Lord} Mudda · {start} – {end}\` with " (current)" added to the running one. In each: one line naming the natal period(s) running (MD–AD–PD with dates when it changes inside the period) and any ingress inside it; then short bullets for **Career & Finances**, **Relationships & Family**, **Health & Energy**, and one line of **Guidance**.

## The Year by Life Area
Career, finances, relationships, health, and travel or relocation across the whole year, each naming its best and most demanding periods by their dates.

## Key Dates
Table (\`Date | Event | What it means\`) of the period changes and ingresses that matter most, dates copied from the JSON.

## Guidance for the Year
4–6 practical bullets, and one line noting that annual readings describe tendencies, not certainties.`;

const LANGUAGE_NAMES: Record<string, string> = {
  hi: "Hindi (Devanagari script)",
  te: "Telugu (Telugu script)",
  ta: "Tamil (Tamil script)",
  kn: "Kannada (Kannada script)",
  ml: "Malayalam (Malayalam script)",
  bn: "Bengali (Bengali script)",
  mr: "Marathi (Devanagari script; Marathi, not Hindi)",
  gu: "Gujarati (Gujarati script)",
};

/**
 * Output-language rule appended to an AI system prompt. Empty for English or
 * an unknown code, so English prompts stay exactly as they were.
 */
export function languageRule(lang: string | undefined, opts: { json?: boolean } = {}): string {
  const name = lang ? LANGUAGE_NAMES[lang] : undefined;
  if (!name) return "";
  if (opts.json) {
    return `

OUTPUT LANGUAGE — ${name}: write the "summary" and every "note" value in ${name}, using native Jyotisha terms (English term in brackets at first use) and Western digits. Keep the JSON keys and every HH:MM:SS time exactly as specified.`;
  }
  return `

OUTPUT LANGUAGE — ${name}:
- Write the entire response in ${name}: every heading, sentence, table header and table cell. Keep the section order and numbering exactly as specified above; translate the section headings.
- Jyotisha terms (planets, signs, nakshatras, houses, yogas, dashas, dignities, Tajika and Jaimini terms): use the native term, and at its first use in each section add the English term in brackets once, e.g. "गुरु (Jupiter)"; after that use the native term alone.
- The JSON keeps English identifiers (planet, sign, nakshatra and yoga names); translate them for display, never invent values.
- Use Western digits (0-9) for all numbers, degrees and dates.
- Copy every date exactly from the JSON — same day, month and year — writing the month name in ${name} (for example 2027-03-14 becomes "14" + the month name in ${name} + "2027"). Never shift a date.
- Do not add English sentences; English appears only inside the brackets described above.`;
}

/**
 * Indic scripts take several times more tokens than English for the same text,
 * so non-English readings get a larger output budget.
 */
export function tokenBudget(base: number, lang: string | undefined, cap = 128000): number {
  return lang && LANGUAGE_NAMES[lang] ? Math.min(base * 3, cap) : base;
}
