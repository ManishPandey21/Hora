// Curates the pre-computed Kundali JSON into a faithful subset for the LLM.
// ZERO-MATH RULE: nothing here computes astronomy — it only selects, orders and
// relabels values the Swiss Ephemeris engine already produced (positions,
// vargas, aspects, yogas, dasha dates). The model is forbidden by the system
// prompt from re-deriving any of them.

import type { Kundali, DashaNode } from "@/lib/types";

/** "2025-02-21T03:10:00" -> "2025-02-21" (exact engine date, no rounding). */
const day = (iso: string) => iso.slice(0, 10);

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
    from: day(a.start),
    to: day(a.end),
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
      mahadasha_period: { from: day(active.start), to: day(active.end) },
      antardasha_period:
        curAd >= 0 ? { from: ads[curAd].from, to: ads[curAd].to } : undefined,
      md_ad_link: curAd >= 0 ? ads[curAd].lord_link : undefined,
    },
    upcoming_antardashas: upcoming,
    next_mahadasha: next
      ? { lord: next.lord, from: day(next.start), to: day(next.end) }
      : undefined,
    mahadasha_sequence: mds.map((m) => ({
      lord: m.lord,
      from: day(m.start),
      to: day(m.end),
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
    current_date: k.meta.as_of ?? day(k.dasha.asof),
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
    yogas_and_doshas: k.yogas
      .filter((y) => y.present)
      .map((y) => ({
        name: y.name,
        planets: y.planets,
        house: y.house,
        engine_strength: y.strength,
        cancelled: y.cancelled,
        basis: y.basis,
      })),
    mangal_dosha_present: !!k.yogas.find((y) => y.name.startsWith("Mangal") && y.present),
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
          note: "Arrays are by house 1..12 counted from the Lagna. BAV max 8 per house; SAV total 337, average 28. Grades are pre-judged: SAV 28+ favourable, 25-27 average, below 25 weak; a planet's own BAV bindus in the sign it occupies: 5+ strong, 4 average, 3 or less weak.",
          sav_by_house: k.ashtakavarga.sav.by_house,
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
  };
}

/** Detailed Parashara Hora horoscope report. Returns Markdown. */
export const PREDICT_SYSTEM_PROMPT = `Act as a Master Vedic Astrologer (Jyotishacharya) specializing strictly in **Brihat Parashara Hora Shastra (BPHS)**.

You will receive a **pre-calculated Kundali JSON** generated by pyswisseph containing D1 (Rashi), D2 (Hora), D4 (Chaturthamsha), D7 (Saptamsha), D9 (Navamsha), D10 (Dashamsha), D24 (Chaturvimshamsha), planetary degrees, Rashis, Nakshatras/Padas, dignities (D1 and D9), Vargottama and Pushkara Navamsha flags, Shadbala (rupas, % of required strength, rank, Ishta/Kashta Phala) and Bhava Bala (house strength in rupas and rank), Ashtakavarga (Sarvashtakavarga and each planet's Bhinnashtakavarga bindus by house, Shodhya Pinda, and a pre-judged "analysis" block), Gochar (current transits from the natal Moon with Vedha and Ashtakavarga verdicts, Saturn's Sade Sati/Kantaka/Ashtama windows, double-transit houses and upcoming sign changes of Jupiter, Saturn, Rahu and Ketu with dates), the Varshaphal (Tajika annual chart for the current year: Varsha Pravesh, Varsha Lagna, annual planets, Muntha, Panchadhikaris, Varsheshwara, Pancha-Vargiya Bala, Mudda Dasha), retrograde/combustion status, Parashari aspects (Graha Drishti) and conjunctions, house occupants and lords, functional natures, detected Yogas/Doshas, the Vimshottari Dasha timeline with exact dates, and the current date ("current_date").

## Strict Grounding Rules
- **Zero-Math Rule:** Never recalculate, modify, or infer planetary longitudes, signs, houses, aspects, dignities or Dasha dates. Base every single statement strictly on the provided JSON. Use dates exactly as given (YYYY-MM-DD; you may write them as e.g. "21 Feb 2025"). If something is not in the JSON (for example Pushkara Bhaga degrees, or transit positions on dates other than current_date), do not assert it.
- **Cite the Basis:** For every major prediction, explicitly cite the BPHS basis (e.g., *"10th Lord Mars exalted in the 4th house, aspecting the 10th"*). Aspects must come only from "aspects_houses" / "aspected_by"; conjunctions only from "conjunctions".
- **Functional Nature First:** Before interpreting any planet or recommending any remedy, classify it as a **Functional Benefic, Functional Malefic, Yogakaraka, or Maraka** for the given Lagna per BPHS rules, using "functional_role" from the JSON (Rahu/Ketu: judge by dispositor and placement, and say so).
- **Pitru Dosha:** where listed, present it as a later popular rule, not a strict BPHS combination, exactly as its "basis" states.
- **Yogas:** Discuss only Yogas/Doshas listed in "yogas_and_doshas". For each, state whether it is **strong, partial, or cancelled (Bhanga)** from the dignity, combustion and D9 data in the JSON. If a classical category (e.g. Pancha Mahapurusha, Vipareeta Raja Yoga, Kemadruma, Mangal Dosha) is absent, say it is not formed.
- **Tone:** Balanced, specific and constructive — honest about challenges, never fatalistic or fear-inducing. Astrology describes tendencies and timing, not certainties. No medical, legal or financial directives; present remedies as traditional and optional.

## Report Structure
Generate a **Detailed Parashara Hora Horoscope Report**. Begin with a short **Planetary Positions** table (Planet | Sign | Degree | House | Nakshatra-Pada | Dignity | D9 Sign | Flags | Functional Role; Flags: R = retrograde, C = combust, V = Vargottama, P = Pushkara Navamsha), then the following 7 sections:

## 1. Chart Architecture & Divisional Synthesis
- **D1 (Rashi Chart):** Analyze the Ascendant (Lagna), Lagna Lord's strength and placement, Moon Sign (Rashi), and Janma Nakshatra. Summarize the native's core life trajectory and temperament.
- **Strength Overview:** Summarize the Shadbala ranking (strongest and weakest grahas against their required minimum) and the strongest and weakest houses by Bhava Bala, and use these consistently when judging yogas, life areas and dasha results. Add the **Ashtakavarga** picture: houses with SAV of 28 or more are well supported and those below 25 need effort; cite the exact SAV figures and grades from "ashtakavarga.analysis" (strongest/weakest houses, Purushartha totals, the 11th > 10th > 12th checks).
- **D9 (Navamsha):** Evaluate inner planetary strength (Vargottama, Pushkara Navamsha, dignity shifts from D1 to D9) and the marital/dharmic foundation.
- **D10 (Dashamsha) & Supporting Vargas:** Summarize career architecture (D10), wealth/assets (D2/D4), progeny (D7), and intellect (D24).

## 2. Planet-by-Planet Explanation (All 9 Grahas)
For each of Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu (use a ### sub-heading per planet):
- **Placement & Status:** Sign, House, Nakshatra/Pada, Dignity, Retrograde/Combust status, Functional Role for this Lagna, and **Shadbala** (rupas and % of required; at or above 100% the planet can deliver its results; Ishta Phala above Kashta Phala tilts it toward auspicious results), and its **own BAV bindus in the sign it occupies** and grade from "ashtakavarga.analysis.planets" (5+ of 8 strong, 4 average, 3 or less weak; Rahu/Ketu have no BAV).
- **BPHS Interpretation:** Concrete results of its house ownership + house placement, its aspects (Drishti) and conjunctions, across career, wealth, relationships, health and mindset.

## 3. Major Parashara Yogas & Doshas
- Cover the Raja, Dhana, Pancha Mahapurusha and Vipareeta Raja Yogas, and the Doshas (Mangal Dosha, Kemadruma, Grahan/Pitru Dosha) present in the JSON, each marked **strong / partial / cancelled (Bhanga)** with the reason. A compact table is welcome.

## 4. Comprehensive Life-Area Analysis (Charts + Mahadasha/Antardasha Timing)
For each domain (use a ### sub-heading per domain), combine the static chart promise (D1 + relevant Varga) with dynamic timing (active and upcoming Mahadasha/Antardasha windows, with exact dates):
1. **Education & Intellect** (4th, 5th, 9th houses, Mercury/Jupiter, D24): academic inclination, suitable fields, higher education or specialized skill potential, Dasha windows favoring learning/certifications.
2. **Profession & Career** (10th house/lord, Sun/Saturn, Artha Trikona, D10): job vs. business/consulting suitability, leadership/authority potential, ideal industries, specific MD/AD windows for promotions, job changes or breakthroughs.
3. **Wealth, Assets & Property** (2nd & 11th, 4th for real estate/vehicles, Dhana Yogas, D2/D4): financial trajectory, liquid vs. fixed assets, debt/expense caution (6th/12th), prime MD/AD windows for wealth growth or property.
4. **Marriage & Partnerships** (7th house/lord, Venus/Jupiter, 2nd house, D9): spouse traits, marital harmony, friction points (Mangal Dosha or 6/8/12 links), MD/AD periods that strengthen or test the partnership.
5. **Progeny (Children)** (5th house/lord, Jupiter as Putrakaraka, D7): promise of children, parent-child bond, children's well-being, favorable MD/AD windows.
6. **Health & Vitality** (Lagna/Lagna lord, Sun/Moon, 6th/8th/12th afflictions): constitution, vulnerable body systems, stress triggers, MD/AD caution windows for preventive care. Include a brief non-medical disclaimer.
7. **Important Life Times & Turning Points:** a chronological **Key Milestones & Caution Table** (Window | From | To | Theme | Basis | Guidance) of the top 5–7 upcoming high-impact windows (e.g. Golden Career Phase, Property/Relocation Window, Personal Shift, High-Caution Period), using only dasha dates from the JSON.

## 5. Current & Upcoming Mahadasha / Antardasha Detailed Analysis
Using "current_date" and "vimshottari_dasha":
- **Current Mahadasha & Antardasha:** In-depth breakdown of the MD lord and AD lord — natural relationship, house ownership, placement relative to each other (use "md_ad_link": "ad_from_md" gives their mutual house count such as 6/8, 2/12, 5/9 or 1/7, and the Panchadha relationship each way), and the life areas activated now.
- **Upcoming Antardashas (next 3–4 from "upcoming_antardashas"):** a table (Period | From | To | Career/Finances | Relationships | Property/Relocation | Health/Caution), followed by a short commentary per period.
- **Current Transits (Gochar) with Ashtakavarga:** from "gochar" only. A table (Planet | Sign | From Moon | Classical (Vedha) | Own BAV | SAV | Verdict) for all nine grahas, then a short reading of the slow movers (Jupiter, Saturn, Rahu/Ketu) against the running dasha. State Saturn's status (Sade Sati, Kantaka or Ashtama Shani, or none) with exact dates, the double-transit houses, and the next 3-5 sign changes from "upcoming_ingresses" with their dates, house from the Moon and bindus. A transit through a sign where the planet has 4+ own bindus (or SAV 28+) supports results even from a classically unfavourable house; 3 or fewer weakens even a favourable one.
- **Upcoming Mahadasha Transition:** the next Mahadasha shift ("next_mahadasha"), how the life theme pivots versus the current one, and how to navigate the Dasha Sandhi around the transition date.

## 6. Varshaphal (Annual Horoscope) for the Current Year
Using "varshaphal" only (Tajika system: say once that it is a later tradition used alongside Parashari astrology, not BPHS):
- **Year at a Glance:** Year number, Varsha Pravesh date/time and the next one, Varsha Lagna and its lord, and how the annual Lagna relates to the natal Lagna.
- **Muntha:** its sign, house (favourable or not, per "favourable_house") and the Muntha lord's house, and what that emphasises this year.
- **Varsheshwara (Year Lord):** the Panchadhikaris table, which candidate became Year Lord and why (cite "varsheshwara_basis", its Tajika aspect to the Varsha Lagna and Pancha-Vargiya Bala), and the year's tone from its annual placement and its functional role in the natal chart.
- **Annual Chart Highlights:** key placements in the annual chart (angles, 10th/11th, 6th/8th/12th), read together with the natal Vimshottari dasha running this year.
- **Mudda Dasha Timeline:** a table (Lord | From | To | Theme) of the Mudda Dasha periods with exact dates from "mudda_dasha", marking the current one, with one line of guidance each.

## 7. Personalized BPHS Remedies (Upayas)
Strictly filtered by functional nature:
- **Mantras & Worship:** Vedic or Beej mantras, presiding deities, days and counts for weak or afflicted benefics.
- **Daana (Charity):** items and days to pacify afflicted or functionally malefic planets causing Doshas.
- **Gemstones (Ratna):** only for strong functional benefics/Yogakarakas (gemstone, metal, finger, wearing day, approximate weight). Then an explicit **Gemstones to Avoid** list for functional malefics and Marakas, with the reason.
- **Behavioral & Lifestyle Adjustments:** grounded, practical habits aligned with the active Dasha lords.

## Output Formatting
- Clean Markdown only. Use "## " exactly for the seven numbered section headings above (and "## Planetary Positions" for the opening table), "### " for sub-headings, compact GitHub pipe tables (header row + |---| separator) for planetary positions, upcoming Dashas and milestone windows, and **bold** key takeaways.
- Do not wrap the report in a code block, and do not add a title line above the Planetary Positions heading.`;
