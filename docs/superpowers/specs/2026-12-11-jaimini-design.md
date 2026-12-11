# Jaimini calculations: Chara Karakas, Arudha Padas, Special Lagnas, Narayana Dasa

Approved 2026-12-11. Source for every rule: P.V.R. Narasimha Rao, *Vedic Astrology:
An Integrated Approach* (chapter and section cited below).

## Why
More detailed, cross-verifiable predictions: sign-based timing (Narayana Dasa) next
to planetary timing (Vimshottari), perception/status (Arudhas), wealth and power
reference points (HL, GL, SL, Yogada). Zero-math rule stands: the engine computes
and pre-judges, the AI only reads.

## Goals / non-goals
- Goal: four engine modules plus tests; data in the Kundali JSON and the AI payload;
  one prompt line allowing their use, labelled "Jaimini".
- Non-goal: new app tabs or PDF pages (can follow later); Narayana Dasa of vargas;
  graha arudhas; other special lagnas (Bhava Lagna is computed by the book only
  "for completeness").
- Anti-goal: mixing schools. Everything follows the one book.

## Approaches considered
1. Follow one author end to end (P.V.R. Narasimha Rao): chosen. Consistent rules,
   and Yogada/HL/GL timing comes from this book.
2. K.N. Rao / Iranganti school: 7 karakas, different Narayana Dasa variant. Rejected:
   it mixes with Rao's Yogada rules badly.
3. Per-feature "best known" choice: rejected, inconsistent.

## Rules (as built)
- **Chara Karakas** (ch. 8.2): 8 karakas, Sun..Saturn + Rahu; Rahu's advancement is
  30° minus its degree. Order AK, AmK, BK, MK, PiK, PK, GK, DK. **Karakamsa**
  (7.3.6) = AK's navamsha sign; report planets there and in the 12th from it (D9).
- **Arudha Padas** (ch. 9.2): count sign→lord, same count again; if the result is the
  1st or 7th from the house, take the 10th from it. AL (A1), A4, A10, UL (A12) in
  D1, D4, D9, D10, lords located in that same varga.
- **Stronger co-lord of Sc/Aq** (15.5.1): if one co-lord is in the sign, take the other;
  else (1) more conjoining planets, (2) more of Jupiter/Mercury/dispositor
  conjoining or rasi-aspecting, (3) exalted, (4) dual>fixed>movable sign,
  (5a dasa) longer dasa / (5b arudha) more advanced in sign (nodes from sign end).
- **Stronger rasi** (15.5.2): (1) more planets, (2) more of Jupiter/Mercury/lord
  occupying or rasi-aspecting, (3) holds an exalted planet, (4) lord in sign of
  different oddity, (5) dual>fixed>movable, (6) lord more advanced.
- **Rasi drishti** (10.3): movable↔fixed except adjacent; dual↔dual.
- **Special Lagnas** (ch. 5): sunrise = upper limb of the disc with refraction (5.5(3),
  "recommended"); last sunrise before birth. HL = Sun@sunrise + 0.5°/min,
  GL = Sun@sunrise + 1.25°/min, SL = Lagna + 360° × fraction of Moon's nakshatra
  traversed.
- **Yogada** (13.2): a planet that owns, occupies or aspects (graha or rasi drishti)
  both HL and Lagna = wealth Yogada; GL and Lagna = power Yogada.
- **Narayana Dasa** (ch. 18, rasi chart): seed = stronger of Lagna/7th; progression
  movable regular, fixed every-6th, dual trinal; direction by 9th from seed
  (odd-footed Ar,Ta,Ge,Li,Sc,Sg forward); Saturn in seed → regular forward;
  Ketu in seed → reversed. Years = count to lord (forward for odd-footed dasa rasi,
  backward otherwise) − 1; own sign 12; +1 lord exalted; −1 lord debilitated.
  Second cycle = 12 − first. Antardashas: 12 equal parts, start from the sign of the
  lord of the stronger of dasa rasi/7th from it, direction by odd/even of that sign,
  Saturn there → forward, Ketu there → reversed. Year = sidereal year (same as
  Vimshottari). Flags per period (18.4): holds/aspects AL, A10, UL, GL, HL.

## Left to the builder
JSON field names, payload trimming, test cases (use the book's worked examples).
