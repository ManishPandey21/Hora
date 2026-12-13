# Essentials card, more dashas, four languages — implementation plan

**Spec:** `docs/superpowers/specs/2026-12-13-essentials-dashas-languages-design.md`
**Branch:** `essentials-dashas-languages`

## Global constraints
- Zero-math rule: the new dashas are computed in the engine; nothing new goes to the LLM.
- Identifiers stay English in JSON; display goes through the glossary (`yogini`, `dasha_system` categories).
- Every non-English language passes the i18n tests (keys, placeholders, no 3+ English-word runs, glossary parity).

## Tasks
1. **Engine** — `engine/period_tree.py` (shared dated MD/AD builder), `yogini.py`, `ashtottari.py`,
   `chara.py`; `kundali.py` adds `dashas: {yogini, ashtottari, chara}`.
   Tests `tests/test_more_dashas.py`: start yogini per nakshatra (Ardra/Chitra/Shravana → Mangala,
   Ashwini → Bhramari, Mrigashira → Sankata), reference balances (Yogini 3.6046, Ashtottari
   (253°20′ − Moon)/40 × 17), Ashtottari group lords incl. Abhijit/Shravana → Saturn, applicability,
   Chara direction/years/second cycle/antardasha order, contiguous dates, one active period, ≥120 years.
2. **PDF** — `report._more_dashas` after the Vimshottari table; `pdf.dashas.*` and `pdf.th.*` keys in all
   catalogues; glossary `yogini` + `dasha_system`. Test: section present with native names (en/hi/ta).
3. **Frontend** — `lib/essentials.ts` (`topYogas`, `runningDasha`, node tests), `EssentialsCard.tsx`
   above the tabs with a "Detailed chapters" label, `DashaTab` system switch, `OtherDasha` type,
   tab renamed "Dashas"; `ess.*`/`dashas.*` UI keys in every language. Browser check on the reference chart.
4. **Languages** — `ml`, `bn`, `mr`, `gu`: messages, glossaries (backend = frontend), UI dictionaries,
   language menu, AI language rule, PDF/web/SVG font stacks; tests parametrised over `LANGS[1:]`.
   Checked by `check_lang.py` (agent-side), pytest, tsc, PDF render per language, browser smoke test.
5. **Review** — one fresh whole-branch review; fix Critical/Important with a failing test first.
