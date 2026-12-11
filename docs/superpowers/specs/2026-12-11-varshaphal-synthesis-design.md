# Varshaphal AI synthesis — design

## Intent
The main AI report covers Varshaphal in one short section (6). The user wants
**more depth on the year ahead** in a dedicated AI synthesis, generated on its
own, shown in the Varshaphal tab and included in the PDF. Section 6 of the main
report becomes a short summary.

## Approaches
- **A. Period by period (chosen).** The engine builds one dated timeline for the
  Varshaphal year: the nine Mudda Dasha periods, each with the natal Vimshottari
  periods and slow-planet sign changes that overlap it. The AI reads each period,
  then sums up the year by life area. Every date comes from the engine.
- B. Life areas only — shorter, but no sense of *when*.
- C. Month by month — Mudda periods (18–60 days) don't align with months, so
  timing would be split arbitrarily.

## Design
1. **Engine** (`backend/app/engine/varshaphal.py`): add `year_timeline` to the
   Varshaphal output. One entry per Mudda period:
   `{lord, start, end, current, natal: [{mahadasha, antardasha, pratyantardasha, from, to}],
   ingresses: [{planet, date, sign, house_from_moon, house_from_lagna, bav_bindus, sav}]}`.
   `natal` lists the Vimshottari MD–AD–PD spans clipped to the Mudda period;
   `ingresses` lists Gochar `upcoming_ingresses` whose date falls inside it.
   Built from the already-computed Vimshottari tree and Gochar ingresses, so
   the timeline is attached in `kundali.py` after both exist.
2. **Route** `frontend/src/app/api/varshaphal/route.ts`, modelled on
   `/api/remedies`: curated payload = the existing `varshaphal` block from
   `curate.ts` + `year_timeline` + natal Lagna, functional roles, natal planet
   houses/dignities, and `current_date`. No name, birth date or place.
3. **Prompt** `VARSHAPHAL_SYSTEM_PROMPT` (in `curate.ts` beside the main one):
   zero-math, use dates as given, label Tajika as a later annual tradition.
   Output headings: *Year at a Glance*, *Year Lord & Muntha*, one
   *### {Lord} Mudda · {from} – {to}* section per period (natal period running,
   transits, career / finances / relationships / health, one line of guidance;
   mark the current one), *The Year by Life Area*, *Key Dates*, *Guidance for the Year*.
4. **Main prompt section 6** shrinks to a short summary: Varsha Lagna, Muntha,
   Year Lord and the current Mudda period, in a few lines.
5. **Tab**: Varshaphal tab gets the same "Rule-based / AI synthesis" toggle as
   the Remedies tab; AI text cached in Dashboard state like `ai.rem`.
6. **PDF**: `varshaphal_markdown` in the export request; `report.py` renders it
   as "Varshaphal — AI Synthesis" right after the Varshaphal data pages.

## Builder's calls
- Model, token budget (~8k output) and markdown rendering reuse the existing helpers.
- If no LLM key is configured, the tab shows the same "not available" notice as Remedies.

## Verification
Backend tests for `year_timeline` (coverage of the year, clipping, ingress
placement); tsc + build; payload leak check; screenshot of the tab; generate the
synthesis for the user's chart, check every date against the payload, rebuild the PDF.
