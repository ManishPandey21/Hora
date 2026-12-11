# Yoga assessment: status, strength, season

Approved 2026-12-11 in conversation.

## Why
A flat "yogas present" list tells a reader neither what is operating now nor how
much. Each yoga becomes a live object: formation status, a deterministic 0–100
strength, and its Dasha season. The AI reads the engine's verdict instead of
re-judging it.

## Layout (Yogas tab and PDF)
- **Yogas:** Active Now (sorted Full → Half → Quarter, amber reason pills) →
  Strong — Awaiting Season (by next activation date) → Softened — Awaiting Season.
- **Doshas:** Doshas to Note (running ones first with an "Active Now" pill, then
  upcoming "Peaks in …") → Cancelled / Neutralized (collapsed, with the rule).
  Empty state: "No major uncancelled doshas detected".
- Timing is the switch, strength the volume: a yoga whose planet runs the current
  MD, AD or PD is Active Now whatever its strength. A cancelled dosha stays in
  Cancelled even while its planet's period runs. Neecha Bhanga is a yoga.

## Rules
1. **Strength.** Per planet (max 80): Shadbala min(pct,150)/150 × 30; D1 dignity
   exalted 20, MT 18, own 17, great friend 14, friend 12, neutral 10, enemy 7,
   great enemy 5, debilitated 2 (10 with Neecha Bhanga); D9 dignity same scale × 0.75;
   own BAV bindus/8 × 15; combust −10. Yoga = 0.6·mean + 0.4·min of its planets.
   Conjunction yogas add closeness 20 (orb ≤ 6°) falling linearly to 0 at 30°;
   others are rescaled ×100/80. Bands: Full ≥ 67, Half 34–66, Quarter ≤ 33.
   Strong — Awaiting = Full; Softened — Awaiting = Half/Quarter.
2. **Reasons:** combust; debilitated (with or without Bhanga); enemy / great enemy /
   debilitated in D9; Shadbala < 100%; own bindus ≤ 3; waning Moon; conjunction
   wider than 12°; planet in 6/8/12 (not for Vipareeta).
3. **Season:** Active Now when a yoga planet is the current MD, AD or PD lord (level
   named). Badge: next MD–AD where both lords belong to the yoga; otherwise the
   next AD or MD of any one of its planets.
4. **Badges:** Yogakaraka / Functional Benefic / Malefic / Neutral, plus Maraka;
   Baadhaka = 11th lord (movable Lagna), 9th (fixed), 7th (dual); nodes "judged by
   dispositor".
5. **Cancellations:** Kemadruma Bhanga when a planet other than Sun/nodes is in a
   kendra from the Moon or Lagna, or Jupiter aspects the Moon. Mangal Dosha
   cancelled when Mars is in own/exaltation sign or joined/aspected by Jupiter
   (later popular rules, labelled). Grahan and Pitru only vary in intensity.
   Dosha intensity: Grahan by luminary–node orb (≤ 6° Full, ≤ 12° Half);
   Mangal from both Lagna and Moon Full, one Half; uncancelled Kemadruma Full;
   uncancelled debilitation Half; Pitru two reasons Half, one Quarter.
6. **AI and PDF:** payload carries bucket, score, band, reasons, season, badges;
   prompt Yogas rule says use the engine's status, band and season as given.
   PDF Yogas pages use the same groups.

## Approach
A new `yoga_assess.py` scores, buckets and dates the existing detector output.
Detectors and yoga names stay (tests, benchmark and rule-based text rely on them);
only Kemadruma and Mangal gain cancellation fields (`dosha_cancelled`). Rewriting
the detectors was rejected: same output, more risk.
