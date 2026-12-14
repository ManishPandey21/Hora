# Specialized Systems Phase 3: Krishnamurti Paddhati (KP) — design

## Intent
A third, independent reading in the KP style: whether an event is promised in the chart, read
from the sub-lord of the event's cusp, and when it is likely, read from dasha periods run by
the event's significators. Same zero-math rule: Python computes cusps, sub-lords, significators,
verdicts and windows; the AI only explains them.

## Decisions (user)
- Dedicated `backend/app/engine/kp_engine.py`; KP ayanamsa (`SIDM_KRISHNAMURTI`); Placidus cusps.
- Sub-lord table for all 9 planets and 12 cusps: sign lord → star lord → sub-lord, the sub-lords
  dividing each 13°20' nakshatra in Vimshottari proportions starting from the star lord.
- Four-level significators (A–D) and Ruling Planets computed in Python.
- A **KP tab** with the cusp sub-lord table, the planet significators table and an
  "Event promise & timing" AI reading; route `POST /api/predictions/kp`; PDF section `kp` in
  the "Specialized Systems" group.
- Event-by-event reading (approved with "Go ahead with Phase 3").

## Rules (builder's calls, stated to the user)
- **Ayanamsa:** the engine switches the process to KP ayanamsa, computes, and restores the
  chart's own ayanamsa in a `finally`. KP positions are recomputed, not borrowed from the chart.
- **Cusps:** `swe.houses_ex(jd, lat, lon, b"P", FLG_SIDEREAL)`. Placidus fails near the poles:
  for |latitude| > 66° KP returns `{"available": false, "reason": "latitude"}` and every surface
  shows "not available at this latitude".
- **House of a planet:** the Placidus bhava it falls in (from cusp n up to cusp n+1).
- **Owner of a house:** the sign lord of its cusp; a planet owns every house whose cusp sign it rules.
- **Significators of a house** (strongest first): A planets in the star of an occupant;
  B occupants; C planets in the star of the owner; D the owner. Rahu/Ketu own no sign, so they
  act for the lord of the sign they occupy and for every planet in the same sign, taking that
  planet's bhava and owned houses (at C and D). Added after the user's childhood illness in a
  Mercury–Rahu period fitted only with Rahu acting for Mars, owner of the 6th.
- **Houses a planet signifies:** A houses its star lord occupies, B the house it occupies,
  C houses its star lord owns, D houses it owns.
- **Promise of an event (softer rule, chosen by the user after testing the strict one against
  their own life events):** take the sub-lord of the event's cusp; judge the houses that sub-lord
  occupies or owns together with the houses its star lord occupies or owns. Promised if those
  include a house of the event group and none of its negating houses; "mixed" (indicated, with
  obstacles or delays) if both; "not promised" if only negating or none of the group.
- **Consistency note:** each event is judged from its own cusp, so the engine adds
  `notes: ["children_without_marriage"]` when children are indicated but marriage is not
  promised. The UI, PDF and AI reading show it as a sign the birth time may need checking.

  | event | cusp | group | negating |
  |---|---|---|---|
  | marriage | 7 | 2, 7, 11 | 1, 6, 10 |
  | job | 10 | 2, 6, 10, 11 | 1, 5, 9 |
  | property | 4 | 4, 11, 12 | 3, 10 |
  | children | 5 | 2, 5, 11 | 1, 4, 10 |
  | foreign travel | 12 | 3, 9, 12 | 2, 8, 11 |
  | health issue | 1 | 6, 8, 12 | 1, 5, 11 |
- **Timing:** Vimshottari from the KP Moon. From the as-of date, the next 20 years of
  Mahadasha–Antardasha periods in which the Mahadasha lord signifies a group house at any
  level and the Antardasha lord is a strong significator (level A or B: occupation, which KP
  ranks above ownership), falling back to any significator when the event has none at A/B
  (`windows_basis` "any"); up to 6 windows per event. A window's lord that is also a current Ruling Planet is flagged.
  Windows are only given for events that are promised or mixed.
- **Ruling Planets** for "now" at the chart's place: day lord (weekday changes at local sunrise),
  Ascendant sign / star / sub lord, Moon sign / star / sub lord; Rahu or Ketu is added when it
  occupies a sign ruled by one of them. The tab has a refresh button that recomputes them via
  `POST /api/kp/ruling` (latitude, longitude only).
- **AI payload:** events with verdicts and each event's sub-lord chain (cusp sub-lord, its star
  lord, the houses involved), windows (dates of future dasha periods), the Ruling Planets with the
  date they were cast, and each planet's bhava and A–D house lists. No name, birth date, place,
  degrees, or the sign/star/sub of every cusp and planet (together those pin the birth minute).
  The ★ marks follow the Ruling Planets shown, so a refresh updates them and the next AI reading.
- **Robustness:** a KP failure returns `{"available": false, "reason": "error"}` without breaking
  the chart; windows never start before birth.

## Approaches considered
1. Separate engine module fed by its own KP positions, joined into the kundali at the end of
   the build with the ayanamsa restored (chosen).
2. Reuse the chart's Lahiri positions with an offset (rejected: KP ayanamsa is defined on its own,
   and the cusps need a fresh house calculation anyway).
3. A general KP reading by the AI from raw tables (rejected: the verdicts would be the AI's math).

## Non-goals
KP horary (1–249 numbers), cuspal interlinks beyond the sub-lord's star lord, significator
filtering by planet strength, pratyantar-level timing, transit confirmation.
