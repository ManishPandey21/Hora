# Save / Load Birth Details Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Save the birth form to a JSON file and load it back.
**Architecture:** Pure helper `frontend/src/lib/birthFile.ts` (build, parse/validate, file name) tested with node's test runner; BirthForm wires two buttons to it.
**Tech Stack:** Next.js 15, TypeScript, node:test with `--experimental-strip-types`.
**Spec:** docs/superpowers/specs/2026-12-13-save-load-birth-details-design.md

## Global Constraints
- No backend change; nothing leaves the browser.
- Every new UI key exists in en/form.ts and hi/te/ta/kn (tsc enforces).
- `birthFile.ts` has no imports and only erasable TS syntax (node strip-types).

## Review Focus
- Manual tz offset survives save → load and is not overwritten by the auto effect.
- A 12-hour-mode form saves the correct 24-hour hour (e.g. 06 PM → 18).
- Invalid JSON / wrong app / out-of-range values leave the form untouched.
- Native-script names produce a usable file name.
- Loading the same file twice works (input value reset).

### Task 1: birthFile helper
**Files:** Create `frontend/src/lib/birthFile.ts`, `frontend/tests/birthFile.test.mjs`; Modify `frontend/package.json` (script `test`).
**Produces:** `type BirthFile`; `buildBirthFile(s: Omit<BirthFile,"app"|"version">): BirthFile`; `parseBirthFile(text: string): BirthFile | null`; `birthFileName(name: string): string`; `AYANAMSA_IDS`.
- [ ] Tests: round-trip; rejects bad JSON, wrong app, hour 24, lat 91, unknown ayanamsa, bad date; null offset accepted; file names "Manish Pandey"→"Manish_Pandey_birth.json", "मनीष"→"मनीष_birth.json", ""→"birth_details.json".
- [ ] Run `npm test` → FAIL (module missing); implement; run → PASS; commit.

### Task 2: BirthForm buttons + strings
**Files:** Modify `frontend/src/components/BirthForm.tsx`, `frontend/src/i18n/ui/en/form.ts`, `ui/{hi,te,ta,kn}.ts`.
- [ ] Keys: form.saveDetails, form.loadDetails, form.loadError, form.loaded.
- [ ] Save validates date+place, downloads Blob; Load reads file, parse, sets all state (use24h=true, tzTouched=tz_manual, tzOffset), shows "loaded" note or error.
- [ ] `npx tsc --noEmit`, `npm run build` pass; browser check save→load round trip with Playwright incl. manual offset; commit and push.
