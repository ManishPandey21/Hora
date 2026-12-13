# Kundali Matching Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ashtakoota (36) + 10 Porutham matching for two people, on screen and PDF, five languages.
**Architecture:** Pure rule engine `backend/app/engine/matching.py` + `/api/match` and `/api/export-match-pdf`; frontend mode switch with a MatchView that embeds two BirthForms.
**Tech Stack:** FastAPI, pyswisseph, WeasyPrint, Next.js 15.
**Spec:** docs/superpowers/specs/2026-12-13-kundali-matching-design.md

## Global Constraints
- Rule tables are the mainstream versions verified against public calculators; each table carries a source comment; variants are not implemented.
- Directions: Ashtakoota and Porutham counts run from the bride's nakshatra/sign to the groom's unless the rule says otherwise.
- Score is raw; cancellations are reported beside it.
- Every new message key exists in en/hi/te/ta/kn (existing test_i18n parity tests); every new glossary key in all four glossaries and the frontend copy.
- No third-party calls; no LLM.

## Review Focus
- Same nakshatra for both people (Nadi dosha + Tara/Dina special cases).
- Sagittarius/Capricorn Vashya split by Moon degree half.
- Bride and groom swapped gives the documented asymmetric results (Varna, Gana, Vashya, Dina, Mahendra, Stree Deergha).
- Language switch on the match screen recomputes and keeps the result on failure.
- PDF in a native script with native-script names downloads.

### Task 1: Matching engine
**Files:** Create `backend/app/engine/matching.py`, `backend/tests/test_matching.py`.
**Produces:** `ashtakoota(b: dict, g: dict) -> dict`, `porutham(b, g) -> dict`, `compute_match(bride: KundaliRequest, groom: KundaliRequest) -> dict`. Person dict: `{sign_index, nak_index, moon_lon}`.
- [ ] Tests: each koota on hand-checked pairs; totals for 2 public calculator fixtures; same-nakshatra Nadi case + cancellation; Vashya halves; Rajju/Vedha; swap asymmetry; Mangal mutual cancellation.
- [ ] RED, implement, GREEN, commit.

### Task 2: API, i18n, PDF
**Files:** Modify `backend/app/main.py`, `models.py`, `i18n/messages/*.json`, `i18n/glossary/*.json` (+ frontend copy); Create `backend/app/report_match.py`.
- [ ] Tests: `/api/match` via `main.match(...)` returns 36-scale total in every language with no missing keys; PDF bytes start with %PDF for en and hi with native names; glossary parity tests stay green.
- [ ] RED, implement, GREEN, commit.

### Task 3: Frontend
**Files:** Create `frontend/src/components/MatchView.tsx`, `frontend/src/app/api/match/route.ts`, `frontend/src/app/api/export-match-pdf/route.ts`, `frontend/src/i18n/ui/en/match.ts`; Modify `BirthForm.tsx` (embedded mode), `app/page.tsx` (mode switch), `lib/types.ts`, `ui/en.ts`, `ui/{hi,te,ta,kn}.ts`.
- [ ] tsc + build pass; Playwright: load two saved files, Check match, total shown, switch to Hindi recomputes, PDF downloads; commit; push.
