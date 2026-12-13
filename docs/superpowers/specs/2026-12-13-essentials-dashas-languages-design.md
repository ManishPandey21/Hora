# Essentials card, more dasha systems, four more languages — design

Requested as one batch ("plan and execute"). Three independent parts, built in
this order because part 3 must translate the strings parts 1 and 2 add.

## 1. Essentials first

**Why:** the dashboard opens straight into detail; a newcomer needs the five
facts that matter before the chapters.

- A card at the top of the dashboard, above the tabs: Lagna (sign, degree,
  lord), Moon sign and nakshatra-pada, the running Vimshottari
  Mahadasha › Antardasha (with the Antardasha end date), and the three
  highest-scoring yogas from `yoga_assessment` (name, Full/Half/Quarter band,
  "active now" chip).
- The tab bar gets a small heading "Detailed chapters" so the tabs read as
  advanced material below the summary.
- Frontend only: every value already exists in the chart JSON. Shown in print.
- Non-goal: new calculations, AI text in the card.

## 2. More dasha systems

**Why:** Vimshottari and Narayana only; serious users cross-check with
Yogini, Ashtottari and Chara.

Rules (recorded in the module docstrings):

- **Yogini (36 years):** Mangala/Moon 1, Pingala/Sun 2, Dhanya/Jupiter 3,
  Bhramari/Mars 4, Bhadrika/Mercury 5, Ulka/Saturn 6, Siddha/Venus 7,
  Sankata/Rahu 8. Start yogini = (Janma nakshatra number + 3) mod 8, 0 → Sankata.
  Balance = unelapsed fraction of the nakshatra × years. Antardashas start with
  the Mahadasha yogini, length MD × AD / 36. Cycles repeat to cover 120 years.
- **Ashtottari (108 years):** Sun 6, Moon 15, Mars 8, Mercury 17, Saturn 10,
  Jupiter 19, Rahu 12, Venus 21, in that order. Nakshatra groups from Ardra
  (Sun 4, Moon 3, Mars 4, Mercury 3, Saturn 4 incl. Abhijit, Jupiter 3, Rahu 4,
  Venus 3). Abhijit = 276°40′–280°53′20″. Balance = unelapsed arc of the
  lord's nakshatra group ÷ the group's arc × years. Antardashas from the MD
  lord in order, MD × AD / 108. Applicability reported, not enforced: BPHS
  (Rahu in a kendra or trikona from the Lagna lord, not in the Lagna).
- **Chara (K.N. Rao):** signs from the Lagna, forward if the 9th from Lagna is
  odd-footed (Ar Ta Ge Li Sc Sg), else backward. Years: count from the sign to
  its lord (forward for odd-footed signs, backward otherwise) minus 1, 12 when
  the lord is in the sign, +1 exalted, −1 debilitated; Sc/Aq take the
  stronger co-lord (reusing the Jaimini helpers). Second cycle = 12 − first.
  Antardashas: 12 equal parts beginning with the sign after the MD sign, in the
  MD sign's direction, ending with the MD sign itself.
- Two levels (MD, AD) for the new systems; Vimshottari keeps three.
- UI: a system switch in the Dasha tab (Vimshottari | Yogini | Ashtottari |
  Chara). Narayana stays in the Jaimini tab. The PDF gets a compact
  Mahadasha table for each new system.
- Non-goals: Kalachakra (later), feeding the new systems to AI prompts.

## 3. Malayalam, Bengali, Marathi, Gujarati

- Codes `ml`, `bn`, `mr`, `gu`, added everywhere the five current languages are
  listed: backend `LANGS`, message catalogues, glossaries (backend +
  identical frontend copy), frontend UI dictionaries (typed, so tsc enforces
  completeness), language menu (native names), AI output-language rule, PDF and
  web font stacks (Noto Sans/Serif Malayalam, Bengali, Gujarati; Marathi uses
  Devanagari).
- Existing tests are parametrised over every non-English language, so key
  parity, placeholder parity, "no English sentences" and glossary parity cover
  the new ones.
- Translations use standard Jyotisha vocabulary for each language (e.g.
  Marathi uses Marathi forms, not Hindi). Western digits, as today.

## Approaches considered

- Essentials card in the backend (pre-ranked list) vs. frontend from existing
  JSON: frontend, since no new data is needed.
- New dashas inside `dasha.py` vs. one module per system: one small module per
  system (`yogini.py`, `ashtottari.py`, `chara.py`) with a shared node shape.
- Translations by hand vs. one translator per language in parallel: parallel,
  then checked by the i18n tests and a script/English-run scan.
