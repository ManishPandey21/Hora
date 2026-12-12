# Localization (Hindi, Telugu, Tamil, Kannada) — design

## Intent
Let people who read Hindi, Telugu, Tamil or Kannada more comfortably than
English use the whole app — screens, engine-written sentences, AI reports and
the PDF — in their language. Approved by the user: a language menu, all of the
app translated (also without an API key), traditional Jyotish terms with the
English term in brackets, AI writing directly in the language, Indic fonts in
the PDF, Western digits, translations shipped as machine-authored pending
native review.

## Goals
- Language menu (English · हिन्दी · తెలుగు · தமிழ் · ಕನ್ನಡ) in the header, remembered
  across visits (localStorage); switching re-renders everything in that language.
- Every screen label, every engine-built sentence, all three AI texts and the
  whole PDF appear in the chosen language.
- Jyotish terms use each language's traditional form from one glossary per
  language (planets, signs, nakshatras, yogas, dignities, houses, dasha levels,
  Tajika offices, karakas, months).

## Non-goals
- The admin benchmark page stays English (developer tool).
- User-entered name and place are never translated.
- Native digits, RTL, per-language date systems (Vikram Samvat etc.).

## Anti-goals
- Breaking the zero-math rule or the date checks: the AI still copies every date
  from the JSON; only month names change.
- Changing English output: with `lang=en` every string stays byte-identical, so
  existing tests and the benchmark stay valid.
- Engine logic comparing translated text: identifiers stay English.

## Approaches
- **A. Translate at the source (chosen).** Frontend dictionaries for screen
  labels; the backend builds its sentences from a per-language message catalogue
  when the chart is computed with a `lang`; one shared glossary for terms; the
  AI prompts get a language rule. Works without an API key, deterministic.
- B. Engine stays English, the AI translates everything on the fly — needs a
  key, slow, inconsistent wording, costs on every view.
- C. Frontend-only, matching the engine's English sentences with patterns —
  fragile; any wording change in the engine silently falls back to English.

## Design
1. **Identifiers stay English.** Planet, sign, nakshatra, yoga names, dignity
   statuses, bands, offices remain English in the JSON (code and tests compare
   them). They are translated only for display, through the glossary.
2. **Glossary** — `backend/app/i18n/glossary/{hi,te,ta,kn}.json`, categories:
   `planet, planet_abbr, sign, nakshatra, yoga, dignity, band, house_ordinal,
   dasha_level, office, karaka, weekday, month, term` (Lagna, Muntha, Rasi…).
   An identical copy lives in `frontend/src/i18n/glossary/`; a test fails if they
   differ.
3. **Term display (bracket rule).** Where a term stands alone — table cells,
   chips, card titles, headings — it shows as `गुरु (Jupiter)`. Inside a sentence
   it is native only (`गुरु`), because the bracketed label is always on the same
   card or row. AI texts: native term with the English in brackets at its first
   use in each section, native only after that. *(Builder's refinement of
   "first time on each page": a per-page first-use rule is unreliable in React
   re-renders; this gives the same help without flicker.)*
4. **Backend sentences** — `backend/app/i18n/__init__.py` with a context-local
   language (`set_lang`, `t(key, **params)`, `term(category, id)`) and catalogues
   `messages/{en,hi,te,ta,kn}.json`. Every display sentence in the engine and in
   `report.py` moves into `en.json` verbatim and is produced by `t()`. Fields
   covered: yoga `basis`, `cancel_reasons`, `cancel_rule_note`, yoga-assessment
   `reasons`/season `label`, rule-based predictions and summary, remedies text,
   functional `reason`, Gochar `classical`/verdict text and `conventions`,
   Ashtakavarga analysis text, Varshaphal `varsheshwara_basis`/`conventions`,
   Jaimini notes, all PDF headings, labels and captions.
5. **API** — `KundaliRequest.lang: "en"|"hi"|"te"|"ta"|"kn"` (default `en`),
   echoed as `meta.lang`. The PDF renders in `kundali.meta.lang`.
6. **Frontend** — `frontend/src/i18n/`: `ui/en.ts` (source keys) and
   `ui/{hi,te,ta,kn}.ts` typed against it so a missing key fails `tsc`;
   `LanguageProvider` + `useT()` → `t(key, params)`, `term(category, id)`,
   `termLabel(category, id)` (bracketed form). Changing the language re-submits
   the last birth request (same time, rectified or not) with the new `lang`;
   the Dashboard remounts, which clears cached AI texts.
7. **AI** — `/api/predict`, `/api/varshaphal`, `/api/remedies`, `/api/rectify`
   append a language rule when `meta.lang ≠ en`: write entirely in the language;
   bracket rule as above; Western digits; dates copied from the JSON with the
   month name in the language; section headings translated but kept in order.
8. **PDF** — `fonts-noto-core` added to `backend/Dockerfile`; CSS font stacks
   gain Noto Sans/Serif Devanagari, Telugu, Tamil and Kannada.
9. **Translation quality** — authored per language from the English catalogues
   and the glossary; README states they await native review.

## Builder's calls
- Chart SVG uses `planet_abbr` (e.g. सू, చం) so the diamonds stay legible.
- Language names in the menu are written in their own script.
- A completeness test computes a chart in each language and fails if a display
  field still holds an English sentence.

## Verification
pytest (English output unchanged, catalogue keys/placeholders match en,
glossaries identical, completeness per language); `tsc` + build; screenshots of
each language; leak check on all payloads; one PDF per language checked for
missing glyphs; AI report in one Indic language with the date check (month names
mapped through the glossary).
