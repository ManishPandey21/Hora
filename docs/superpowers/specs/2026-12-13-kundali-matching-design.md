# Kundali Matching (Guna Milan + 10 Porutham) — Design

**Intent.** Let a user check marriage compatibility between two people — the way families
use printed Kundali Milan reports — in all five app languages, on screen and as a PDF.
Both the North Indian 36-point Ashtakoota and the South Indian 10 Porutham are shown,
because many of the app's users are Telugu, Tamil and Kannada speakers.

## Goals
- A **Kundali | Matching** switch in the header. Matching shows two birth forms
  (Bride, Groom), each with its own Load details, and one "Check match" button.
- Ashtakoota: total out of 36 with a verdict band; a table of the 8 kootas with each
  person's value, points / max and one plain line of meaning.
- Dosha checks: Nadi, Bhakoot, Gana dosha shown as present / cancelled with the rule.
  The 36-point total is shown raw (not adjusted by cancellations), as mainstream software does.
- 10 Porutham: each item Match / Partial / No match with a one-line reason; summary
  "N of 10 matched"; Rajju and Vedha flagged as essential.
- Additional checks: Mangal Dosha for both (existing per-chart rule) with mutual
  cancellation when both have it; 7th house sign and lord placement and Venus for each.
- Download PDF of the same content in the selected language.
- All text localized (en, hi, te, ta, kn); terms follow the app's "native (English)" style.

## Non-goals
- No AI synthesis in this version; all explanations are fixed translated text.
- No adjustment of the score by cancellations; no regional sub-variants beyond the one
  stated rule set; no saving of match results (birth details use the existing save/load).

## Anti-goals
- A verdict that contradicts mainstream calculators on the same Moon positions.
- Anything leaving the user's server: no third-party calls.

## Constraints
- Sidereal Moon from the existing engine (same ayanamsa/node settings as the form).
- Zero-math rule unaffected (no LLM involved).
- Sources: Guna Milan and Porutham come from muhurta texts (Muhurta Chintamani tradition),
  not BPHS; the report says so and names the rule set.

## Approaches considered
1. **Backend engine module + endpoint, frontend renders localized output** (picked) —
   same pattern as every other feature: the engine computes, i18n catalogues localize,
   WeasyPrint renders the PDF. One source of truth for rules.
2. Compute matching in the browser (TypeScript) — duplicates tables, and the PDF still
   needs the backend.
3. Build two full kundalis and match from them — wasteful (Shadbala, Varshaphal etc.);
   matching needs only Moon, Mars, Venus, Jupiter, Lagna.

## The how (decided)
- `backend/app/engine/matching.py`: pure rule functions over (moon sign, nakshatra,
  moon longitude) for each koota/porutham; `compute_match(bride, groom)` builds light
  positions with `core` and reuses `yogas.detect_mangal_dosha`.
- `POST /api/match` with `{bride, groom, lang}` (each a KundaliRequest);
  `POST /api/export-match-pdf` with `{match}` → PDF. Next.js proxies `/api/match`,
  `/api/export-match-pdf`.
- BirthForm gets an embedded mode (title, no submit button, reports its current input).
- Page-level mode switch; MatchView recomputes on language change.
- New terms in a `match` glossary category (backend + frontend copies), sentences in
  `match.*` message keys.

## Left to the builder
- Layout details of the result screen and PDF; exact wording of meanings.
