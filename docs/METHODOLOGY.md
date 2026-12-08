# Methodology & Classical Basis

This document records the classical *Brihat Parashara Hora Shastra* (BPHS) rules,
the Lahiri ayanamsa handling, and the divisional-chart (Varga) mathematics the
engine implements, together with the tradition-dependent choices made.

## 1. Sidereal framework (Nirayana)

Vedic astrology is **sidereal**: positions are measured against the fixed stars,
not the moving tropical equinox. The engine obtains tropical longitudes from the
Swiss Ephemeris and applies the **ayanamsa** (the tropical–sidereal offset):

```
sidereal_longitude = (tropical_longitude − ayanamsa) mod 360
```

`pyswisseph` does this internally when `FLG_SIDEREAL` is set after
`swe.set_sid_mode(...)`. Default mode is **Lahiri / Chitrapaksha**
(`SIDM_LAHIRI`), the Government of India standard; Raman, KP (Krishnamurti),
True Chitra, Yukteshwar and Fagan–Bradley are also selectable. Lahiri is ~23.7°
in 1990 and ~24.2° in 2024, drifting ≈50.3″/year.

**Ephemeris:** the Moshier analytic model (`FLG_MOSEPH`) is used so no external
`.se1` files are required; it is accurate to arc-seconds over the historically
relevant range — far beyond astrological need.

## 2. Houses — whole sign (Rashi = Bhava)

BPHS uses **whole-sign houses**: the sign occupied by the Lagna is the entire 1st
house, the next sign the 2nd, and so on. A planet's house is therefore:

```
house = ((planet_sign_index − lagna_sign_index) mod 12) + 1
```

The Ascendant degree itself is taken from Swiss Ephemeris `houses_ex(..., 'W',
FLG_SIDEREAL)` (`ascmc[0]`), decomposed into sign/degree/nakshatra/pada.

## 3. Nakshatra & Pada

The zodiac is divided into **27 nakshatras** of 13°20′ (= 800′) each; every
nakshatra has **4 padas** of 3°20′ (= 200′).

```
nakshatra_index = floor(longitude / 13.3333…) mod 27
pada            = floor((longitude mod 13.3333…) / 3.3333…) + 1   # 1..4
```

The Moon's nakshatra fixes the starting Vimshottari Dasha lord.

## 4. Planetary dignity

**Exaltation (Uchcha) / Debilitation (Neecha)** — deep-exaltation degree, with
debilitation the exact opposite sign and degree:

| Planet  | Exaltation      | Debilitation    |
|---------|-----------------|-----------------|
| Sun     | Aries 10°       | Libra 10°       |
| Moon    | Taurus 3°       | Scorpio 3°      |
| Mars    | Capricorn 28°   | Cancer 28°      |
| Mercury | Virgo 15°       | Pisces 15°      |
| Jupiter | Cancer 5°       | Capricorn 5°    |
| Venus   | Pisces 27°      | Virgo 27°       |
| Saturn  | Libra 20°       | Aries 20°       |

**Moolatrikona** spans (within the stated sign): Sun Leo 0–20°, Moon Taurus
4–30°, Mars Aries 0–12°, Mercury Virgo 16–20°, Jupiter Sagittarius 0–10°, Venus
Libra 0–15°, Saturn Aquarius 0–20°. Outside exaltation/MT/own-sign, the planet is
judged by its relationship to the sign's **dispositor (lord)**.

**Panchadha (five-fold) relationship** combines the **natural** relationship
(BPHS table) with the **temporal** one (a planet in the 2,3,4,10,11,12th from
another is its temporary friend; 1,5,6,7,8,9th an enemy):

```
compound = natural(+1/0/−1) + temporal(+1/−1)
 → +2 Great Friend · +1 Friend · 0 Neutral · −1 Enemy · −2 Great Enemy
```

**Combustion (Astangata)** — within these orbs of the Sun (reduced orbs when the
planet is retrograde): Moon 12°, Mars 17°, Mercury 14° (12° R), Jupiter 11°,
Venus 10° (8° R), Saturn 15°.

**Nodes:** Rahu/Ketu are always shown retrograde; their exaltation (tradition
varies) is taken as Rahu–Taurus / Ketu–Scorpio, and their relationships modelled
on Saturn / Mars respectively. These are flagged as school-dependent.

## 5. Divisional charts (Vargas)

A varga maps a longitude to a resulting sign; the full varga chart re-derives
whole-sign houses from the varga-Lagna.

- **D1 Rashi** — the sign itself.
- **D2 Hora** (Parashari) — two 15° halves. Odd signs: 0–15° → **Leo** (Sun's
  hora), 15–30° → **Cancer** (Moon's hora). Even signs: reversed.
- **D7 Saptamsha** — seven parts of 30°/7 (≈4°17′08″). Odd signs count the
  parts from the **same** sign; even signs from the **7th** from it; result =
  (start + part) mod 12. The varga for progeny / children.
- **D9 Navamsha** — nine 3°20′ parts. Start sign by element of the Rashi:
  Fire → Aries, Earth → Capricorn, Air → Libra, Water → Cancer; result =
  (start + part) mod 12. The key varga for marriage, dharma and inner strength.
- **D10 Dashamsha** — ten 3° parts. Odd signs start from the same sign; even
  signs from the 9th from it; result = (start + part) mod 12. Career/profession.

## 6. Vimshottari Dasha (120-year)

Lord cycle and durations (years): **Ketu 7, Venus 20, Sun 6, Moon 10, Mars 7,
Rahu 18, Jupiter 16, Saturn 19, Mercury 17** (Σ = 120).

```
start_lord      = nakshatra_lord(Moon)
balance_years   = (1 − fraction_elapsed_in_nakshatra) × years[start_lord]
```

The running Mahadasha is back-dated so its balance aligns with the birth instant.
Antardasha length = MD_years × AD_years / 120; Pratyantardasha length =
AD_years × PD_years / 120, each sub-period sequenced from its own lord. A
**solar year of 365.2425 days** is used for date arithmetic (modern convention;
some schools use a 360-day savana year — configurable via
`constants.SIDEREAL_YEAR_DAYS`).

## 7. Yogas & Doshas detected

| Yoga | Condition (from Lagna unless noted) |
|------|--------------------------------------|
| Gajakesari | Jupiter in a kendra (1/4/7/10) **from the Moon** |
| Budha-Aditya | Sun and Mercury in the same sign |
| Pancha Mahapurusha | Mars/Mercury/Jupiter/Venus/Saturn in own-or-exalted sign **and** in a kendra (Ruchaka/Bhadra/Hamsa/Malavya/Shasha) |
| Raja Yoga | A kendra lord and a trikona lord in conjunction or sign-exchange |
| Dhana Yoga | Lords of wealth houses (2/5/9/11) conjoined |
| Kemadruma | 2nd & 12th from Moon empty (excl. Sun/nodes) and Moon unconjoined |
| Mangal Dosha | Mars in 1/2/4/7/8/12 from Lagna and/or Moon |

Strength values are **indicative heuristics**, not a formal Shadbala. Classical
cancellations (Neecha Bhanga, Kemadruma breaks, etc.) may modify the final result
and are surfaced in the notes rather than silently applied.

## 8. Timezone handling

Birth time is civil/local; the frontend resolves the IANA zone from the place
(`tz-lookup`) and the **historical** UTC offset — including past DST — via the
ICU/Intl database for the specific birth date. The offset is user-overridable in
Advanced Settings for cases where a verified offset is known. The backend converts
local → UT before any astronomy.

## 9. Functional nature (benefic / malefic / yogakaraka / maraka)

Beyond a planet's *natural* benefic/malefic character, BPHS judges each graha
**functionally**, by the houses it rules **from the Ascendant**. This is a
deterministic, lordship-based classification (`engine/functional.py`) and is the
foundation of the Remedies layer.

```
owned_houses(planet) = sorted( ((own_sign − lagna_sign) mod 12) + 1 )
```

- **Yogakaraka** — a planet that lords **both** a kendra (4/7/10) **and** a
  trikona (5/9). The single most benefic functional role (e.g. Saturn for Taurus
  or Libra Lagna; Mars for Cancer or Leo Lagna).
- **Functional benefic / malefic** — scored from the owned houses: trikona
  (1/5/9) strongly benefic; trishadaya (3/6/11) malefic; the 8th mildly malefic;
  the 2nd/12th neutral. The **Kendradhipati** rule applies to kendra (4/7/10)
  lordship: a *natural benefic* owning a kendra loses benefic status, while a
  *natural malefic* owning one sheds malefice. The Lagna lord (house 1) leans
  benefic.
- **Maraka** — a planet lording the 2nd and/or 7th ("death-inflicting" houses);
  flagged independently of the benefic/malefic verdict.

Each planet carries a plain-language `reason` so the classification is auditable.

## 10. Remedies (Upayas)

`engine/remedies.py` turns the functional classification into concrete, classical
remedies, keyed off whether a planet is strong/weak and benefic/malefic. Each
graha has a curated record (ruling deity, *beej* mantra, auspicious day, metal,
finger, charity items, gemstone).

- **Mantras & worship** — recommended for **afflicted** planets (debilitated, in
  an enemy sign, combust, or placed in a dusthana 6/8/12): strengthening worship
  for afflicted functional benefics, pacifying worship for afflicted malefics.
- **Daana (charity)** — the traditional items/days for pacifying a troublesome
  planet.
- **Gemstones** — recommended **only** for functional benefics and yogakarakas
  (to amplify a supportive graha). For functional **malefics and marakas** the
  engine emits an explicit **caution** *against* wearing the stone, since a
  gemstone strengthens whatever it represents — strengthening a functional
  malefic is counter-productive. The recommended and caution sets are therefore
  disjoint by construction.

This is a rule-based layer; the optional `/api/remedies` LLM route only
*synthesises prose* from this pre-computed JSON (functional natures +
rule-based remedies) and never derives the classification itself.

## 11. Birth Time Rectification (BTR)

Rectification (`engine/rectify.py`) corrects an uncertain birth time by
correlating **dated life events** with the chart. All astronomy stays in Python;
the LLM, when present, only ranks and explains the candidates it is handed.

**Sweep & slotting.** The engine steps the birth time across the uncertainty
window (`base ± window_minutes`, in `step_minutes` increments) and, at each step,
computes a boundary-sensitive **signature**:

```
signature = ( D1-Lagna, D9-Lagna, D10-Lagna, D7-Lagna,
              [ (Mahadasha, Antardasha) active on each event date ] )
```

Contiguous steps with an identical signature collapse into one **slot**; only the
transitions — where a varga Lagna flips or a Dasha/Antardasha boundary is crossed
on an event date — produce distinct candidates. The representative time of each
slot (its midpoint) seeds one fully-built candidate Kundali.

**Event significators.** Each event type maps to classical karakas, houses and a
confirming varga:

| Event | Karaka(s) | House(s) | Varga |
|-------|-----------|----------|-------|
| Marriage | Venus | 7, 2 | D9 |
| Job Change | Saturn, Mercury, Sun | 10, 6 | D10 |
| Promotion | Sun, Jupiter | 10, 11 | D10 |
| Birth of Child | Jupiter | 5 | D7 |
| Property Purchase | Mars, Saturn, Venus | 4 | D1 |
| Relocation | Moon, Rahu | 4, 12, 3 | D1 |

The set of **relevant significators** for an event is its karakas plus the lords
of its houses (computed from the candidate's own Lagna).

**Scoring.** For each event the active Mahadasha/Antardasha on that date are
compared to the relevant significators:

```
+2  Antardasha lord is a significator   (the finer, decisive timing lord)
+1  Mahadasha lord is a significator
```

A candidate's score is summed over all events and expressed as `match_pct`
(normalised to the best possible score). Candidates are returned best-first.

**Honest ties.** When the dasha lords do not change across the window (common for
a narrow ±15 min window), candidates tie on dasha score and are separated only by
their varga-Lagna differences — surfaced for the AI or the user to adjudicate.
The UI labels the ranking *AI-ranked* when an LLM key is present and
*engine-scored* otherwise, rather than overstating certainty. Applying a
candidate re-runs the full pipeline on the chosen time and flags the chart
**Rectified**.

## 12. Complete PDF report

`/api/export-pdf` renders a self-contained, multi-page report entirely
server-side — no headless browser. `svg_charts.py` draws the North/South Indian
charts as vector SVG (mirroring the frontend geometry), `report.py` assembles the
HTML (cover + birth profile marked *Rectified* when applicable, D1/D9/D10/D7
charts, planetary and full Vimshottari tables, yogas, predictions, remedies) with
an embedded A4 print stylesheet, and `pdf.py` converts it with **WeasyPrint**.
Because the report is built from the already-computed Kundali JSON, the PDF and
the live dashboard can never disagree.

## 13. Blind validation & benchmarking

The benchmark module (`app/benchmark/`) validates the engine and the prediction
pipeline against verified charts of well-known figures without letting the AI cheat.

**Math audit.** Three check kinds per subject: *external* (independently documented
facts such as a known Lagna sign), *invariant* (Vimshottari total = 120 y; nakshatra
lord = dasha start lord; every planet's sign equals ⌊longitude/30⌋; D1/D9/D10/D7
re-derivation), and *regression* against a committed engine baseline within **±0.05°**.
Because Jagannatha Hora also uses Swiss Ephemeris + Lahiri, our longitudes equal its
by construction; the committed baseline (`tests/famous_charts_baseline.json`,
regenerated only on an intentional engine change) turns that into a testable artifact.

**Anti-leakage (zero-cheat).** Frontier models can recognise a famous birth date and
reverse-engineer the person, so the blind payload is stripped of the name, place,
latitude/longitude and **all calendar dates/years**. Vimshottari periods are converted
to **age ranges** relative to birth:

```
age = (period_boundary − birth_instant) / 365.2425 days
```

A hard gate, `assert_no_leak`, scans the serialised payload for any 4-digit year
(1500–2099) and for identity tokens derived from the name/place, and refuses to send a
leaking payload. The model receives only D1/D9/D10/D7 positions, dignities, functional
natures, yogas and the age-range dashas, and is instructed to reason solely from the
chart and output structured JSON (core career/domain from the 10th + D10 + Lagna-lord
strength; personality/stature from Lagna, Moon and Raja/Dhana yogas; the top-5
life-event age windows, each citing a BPHS rule).

**Scorecard.** After the blind prediction is locked, the subject is unmasked and scored
0–100 on three axes: **Domain Match** (archetype → canonical domain tags), **Timing
Accuracy** (predicted age windows vs. real milestone ages, ±1 year), and **BPHS
Grounding** (each cited placement — planet-in-house/sign, dignity, yoga — is parsed and
verified against the chart JSON; contradictions are reported as hallucinations and
penalised). The overall score weights timing 0.40, domain 0.35, grounding 0.25, and the
results export as a Markdown/HTML validation report with per-subject tuning notes.

## References

- *Brihat Parashara Hora Shastra* (tr. R. Santhanam / G. C. Sharma).
- Swiss Ephemeris documentation, Astrodienst.
- N. C. Lahiri, *Indian Ephemeris*; Calendar Reform Committee (Lahiri ayanamsa).
