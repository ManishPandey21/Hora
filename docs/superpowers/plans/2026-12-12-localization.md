# Localization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The whole app — screens, engine sentences, AI texts and PDF — in English, Hindi, Telugu, Tamil or Kannada, chosen from a header menu.

**Architecture:** English identifiers stay in the JSON. The backend builds display sentences from per-language message catalogues (`t()`, context-local language) and translates terms through a shared glossary; the frontend uses typed dictionaries and the same glossary; AI prompts get a language rule; the PDF uses Noto Indic fonts.

**Tech Stack:** FastAPI + pyswisseph + WeasyPrint (pytest via `backend/.venv/bin/python`), Next.js 15 / TypeScript.

**Spec:** `docs/superpowers/specs/2026-12-12-localization-design.md`

## Global Constraints
- Languages: `en`, `hi`, `te`, `ta`, `kn`; default `en`.
- `lang=en` output byte-identical to today (all existing tests + `scripts/benchmark.py audit` unchanged).
- Identifiers (planet/sign/nakshatra/yoga names, dignity status, band, offices) never translated in the JSON.
- Bracket rule: standalone term → `native (English)`; inside sentences → native only; AI → bracket at first use per section.
- Western digits everywhere; dates keep their numbers, month names via glossary `month`.
- Zero-math rule and leak checks unchanged; no name/birth date/place in any AI payload.
- Admin benchmark page stays English.

## Review Focus
- Switching language on a rectified chart → the new-language chart keeps the rectified time, not the original.
- Switching language after AI texts were generated → old-language AI texts are not reused in the tab or the PDF.
- A message key missing in one language → falls back to English for that string, never crashes or prints the key.
- PDF in each script → no missing-glyph boxes (Noto fonts actually selected for that script).
- Planet abbreviations in the chart diamonds → still fit in each script.

---

### Task 1: Backend i18n core + glossaries

**Files:** Create `backend/app/i18n/__init__.py`, `backend/app/i18n/glossary/{hi,te,ta,kn}.json`, `backend/app/i18n/messages/en.json`; Test `backend/tests/test_i18n.py`

**Interfaces — Produces:** `set_lang(lang: str) -> None`; `get_lang() -> str`; `t(key: str, **params) -> str` (missing key in lang → en; missing in en → KeyError); `term(category: str, ident: str) -> str` (native, en → ident); `term_label(category, ident) -> str` (`"native (English)"`, en → ident); `LANGS = ("en","hi","te","ta","kn")`.
- [ ] Tests: `set_lang("hi"); term("planet","Jupiter") == "गुरु"`, `term_label(...) == "गुरु (Jupiter)"`; en returns ident; unknown ident returns ident; each glossary has the same categories/keys; `t` falls back to en for a missing key; contextvar isolation (a thread without `set_lang` sees `en`).
- [ ] Implement; glossary categories `planet, planet_abbr, sign, nakshatra, yoga, dignity, band, house_ordinal, dasha_level, office, karaka, weekday, month, term`; commit.

### Task 2: Engine and report sentences through `t()`

**Files:** Modify `engine/{yogas,yoga_assess,predictions,remedies,functional,gochar,ashtakavarga,varshaphal,jaimini,narayana}.py`, `report.py`, `models.py`, `main.py`; extend `messages/en.json`; Test `tests/test_i18n.py`

**Interfaces — Produces:** `KundaliRequest.lang: Literal[*LANGS] = "en"`; `meta.lang`; `/api/kundali` and `/api/export-pdf` call `set_lang` (PDF from `kundali["meta"]["lang"]`). Sentence params that are terms are passed through `term()`.
- [ ] Every display string moved verbatim into `en.json` (keys like `yoga.gajakesari.basis`, `assess.reason.combust`, `pdf.h.yogas`).
- [ ] Tests: full suite + benchmark audit unchanged; `meta.lang` echoed.
- [ ] Commit.

### Task 3: Translations of backend catalogue

**Files:** Create `backend/app/i18n/messages/{hi,te,ta,kn}.json`; Test `tests/test_i18n.py`
- [ ] Tests: each catalogue has exactly en's keys and the same `{placeholders}` per key; completeness — build the user chart with each lang, walk display fields (yoga basis/reasons/cancel, predictions, remedies, gochar text, varshaphal basis/conventions, jaimini notes) and fail if any contains 3+ consecutive ASCII words; `report.build_report_html` in each lang contains no en-only heading.
- [ ] Commit.

### Task 4: Frontend i18n, menu, glossary display

**Files:** Create `frontend/src/i18n/{index.tsx,ui/en.ts,ui/hi.ts,ui/te.ts,ui/ta.ts,ui/kn.ts,glossary/*.json}`; Modify `app/page.tsx`, `app/layout.tsx`, all components except `app/admin/**`; `api/kundali/route.ts` passes `lang`; Test `backend/tests/test_i18n.py::test_glossaries_match_frontend`
**Interfaces — Produces:** `LanguageProvider`, `useT(): { lang, setLang, t(key, params?), term(cat, id), termLabel(cat, id) }`; `ui/xx.ts` typed `Record<keyof typeof en, string>`.
- [ ] Language menu in header (own-script names), localStorage `hora.lang`; change re-submits last request (incl. rectified time) with `lang`; `<Dashboard key={lang+…}>` remounts.
- [ ] `tsc`, build, glossary-equality test; commit.

### Task 5: AI language rule

**Files:** Modify `frontend/src/lib/curate.ts` (`languageRule(lang): string`), `api/{predict,varshaphal,remedies,rectify}/route.ts`
- [ ] Rule appended to each system prompt when `meta.lang !== "en"`; text per spec item 7; `tsc`; leak check on all payloads in each lang; commit.

### Task 6: PDF fonts, docs, ship

**Files:** Modify `backend/Dockerfile` (`fonts-noto-core`), `report.py` CSS font stacks, `README.md`
- [ ] Install `fonts-noto-core` locally; render the user chart PDF in all five langs, check `pdffonts` lists Noto for the script and text extraction shows the script; screenshot each lang; generate one AI report in Hindi and run the date check with glossary month mapping; push.
