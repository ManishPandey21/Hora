# Varshaphal AI Synthesis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A dedicated, period-by-period AI synthesis of the Varshaphal year, shown in the Varshaphal tab and the PDF; main-report section 6 becomes a short summary.

**Architecture:** The engine attaches `varshaphal.year_timeline` (Mudda periods × overlapping natal Vimshottari spans × slow-planet ingresses). A new `/api/varshaphal` route sends a curated, birth-data-free payload with `VARSHAPHAL_SYSTEM_PROMPT`. The tab gets a Rule-based / AI toggle; the PDF renders the markdown after the Varshaphal data pages.

**Tech Stack:** FastAPI + pyswisseph backend (pytest via `.venv/bin/python`), Next.js 15 / TypeScript frontend.

**Spec:** `docs/superpowers/specs/2026-12-11-varshaphal-synthesis-design.md`

## Global Constraints
- Zero-math: the LLM gets only engine-computed JSON; every date in the timeline comes from the engine.
- Payload never contains name, birth date/year or place.
- Tajika labelled "a later annual tradition used alongside BPHS".
- Output budget ~8000 tokens via existing `llmComplete`.
- Commits end with the session attribution lines; no model identifiers in committed files.

## Review Focus
- Mudda period with no ingresses → `ingresses: []`, not missing.
- Mudda period spanning a Pratyantardasha change → two `natal` entries, clipped to the period.
- Ingress dated exactly on a period boundary → belongs to the period that starts that day (start ≤ date < end).
- Charts whose dasha tree ends before the year's end (very old charts) → `natal` may be empty; no crash.
- No LLM key → tab shows the "unavailable" notice; PDF still renders without the AI section.

---

### Task 1: Engine `year_timeline`

**Files:** Modify `backend/app/engine/varshaphal.py`, `backend/app/engine/kundali.py`; Test `backend/tests/test_varshaphal_timeline.py`

**Interfaces:** Produces `year_timeline(mudda: list[dict], mahadashas: list[dict], ingresses: list[dict]) -> list[dict]`; entries `{lord, start, end, current, natal: [{mahadasha, antardasha, pratyantardasha, from, to}], ingresses: [{planet, date, sign, house_from_moon, house_from_lagna, bav_bindus, sav, favourable_house}]}`. Dates `YYYY-MM-DD`. `kundali.py` sets `varsha["year_timeline"]` after `vim` and `transits` exist.

- [ ] Tests: 9–10 entries matching `mudda_dasha` start/end; each period's natal spans are contiguous, first `from` == period start, last `to` == period end; every ingress date lies in [start, end); an ingress on a boundary lands in the later period; empty mahadashas → `natal == []`.
- [ ] Run, see fail; implement (clip PD spans by date string comparison); run full suite green; commit.

### Task 2: Route, prompt, payload; shorten section 6

**Files:** Modify `frontend/src/lib/curate.ts`, `frontend/src/lib/types.ts`; Create `frontend/src/app/api/varshaphal/route.ts`

**Interfaces:** `curateVarshaphal(k: Kundali)` → `{current_date, natal: {lagna, functional roles, planets(house, sign, dignity)}, varshaphal: <existing block>, year_timeline}`; `VARSHAPHAL_SYSTEM_PROMPT` with headings Year at a Glance / Year Lord & Muntha / `### {Lord} Mudda · {from} – {to}` per period / The Year by Life Area / Key Dates / Guidance for the Year. Route returns `{available, markdown}` like `/api/remedies`.
- [ ] Section 6 of `PREDICT_SYSTEM_PROMPT` → a few lines: Varsha Lagna, Muntha, Year Lord, current Mudda period.
- [ ] `npx tsc --noEmit` passes; leak check on child/old/user charts; commit.

### Task 3: Tab toggle and PDF

**Files:** Modify `VarshaphalTab.tsx`, `Dashboard.tsx`, `backend/app/models.py`, `backend/app/main.py`, `backend/app/report.py`; Test `backend/tests/test_report_features.py`

**Interfaces:** `ExportRequest.varshaphal_markdown: str | None`; `build_report_html(..., varshaphal_markdown=None)` renders "Varshaphal — AI Synthesis" right after `_varshaphal`. Dashboard holds `aiVarsha` state; `gatherAi` fetches it in parallel with the report when missing.
- [ ] Test: section present with markdown, absent without; full suite green; `npm run build`; screenshot; commit.

### Task 4: Ship
- [ ] README; push; generate synthesis for the user chart, check dates against payload, rebuild PDF.
