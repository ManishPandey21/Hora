# Save / Load Birth Details — Design

**Intent.** Let a user keep a person's birth details as a file on their own computer and load it back into the birth form later, so family or client charts need no retyping and no new place search.

**Goals**
- "Save details" button on the birth form downloads a JSON file named after the person.
- "Load details" button opens a file picker (.json), validates, and fills every form field, advanced settings included. It does not generate the chart; the user reviews and presses Generate.
- Place is restored exactly (label, latitude, longitude, IANA timezone) without geocoding.
- UTC offset: if the user set it by hand, the manual value is restored and kept; otherwise it is recomputed from place + date as today.
- New UI strings in all five languages.

**Non-goals.** No browser-remembered list of people, no server storage, no auto-generate on load.

**Anti-goals.** Data never leaves the browser. A bad or foreign file never half-fills or clears the form.

**Approaches considered**
1. *Downloadable JSON file* (picked) — survives clearing the browser, portable between PCs, can be emailed/backed up. Costs a file pick each time.
2. *Browser localStorage list* — one click, but tied to one browser; not "on the PC" in a way the user can keep.
3. *Both* — deferred; can be added later on the same file format.

**File format (version 1)**
```json
{ "app": "hora-birth-details", "version": 1,
  "name": "…", "date": "YYYY-MM-DD", "hour": 0-23, "minute": 0-59, "second": 0-59,
  "place": { "label": "…", "latitude": -90..90, "longitude": -180..180, "timezone": "IANA or empty" },
  "tz_offset_hours": number|null, "tz_manual": boolean,
  "ayanamsa": one of the form's ayanamsa ids, "node_type": "true"|"mean", "chart_style": "north"|"south" }
```
Time is stored in 24-hour form. On load the form switches to 24-hour display. Unknown extra keys are ignored. A missing/invalid required field rejects the whole file with a translated error.

**Rules**
- Save requires date and place (same messages as Generate).
- File name: the name with characters other than letters/digits replaced by `_` (native scripts kept), plus `_birth.json`; `birth_details.json` if there is no name.

**Left to the builder.** Button placement and styling (top of the form, beside the title), pure helper module with node-run tests (no frontend test runner exists yet).
