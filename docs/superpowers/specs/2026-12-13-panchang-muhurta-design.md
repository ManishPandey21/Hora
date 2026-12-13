# Panchang and Muhurta finder — design

Approved: "Build both Panchang and the Muhurta finder, go ahead".

## Why
Daily use: the app should answer "what is today like?" and "when should I do X?",
not only cast a chart.

## What the user sees
A third mode pill, **Panchang**, beside Kundali and Matching, with two sub-tabs.

1. **Panchang (day view)** — date + place (defaults: today, the loaded chart's place).
   - Five limbs with end times: Tithi (+ paksha), Vara, Nakshatra (+ pada), Yoga, Karana;
     every change between this sunrise and the next is listed.
   - Sunrise, sunset, moonrise, moonset; Sun and Moon signs; lunar month (amanta and
     purnimanta, adhika flag), Vikram and Shaka samvat.
   - Inauspicious periods: Rahu Kaal, Yamaganda, Gulika Kaal, Durmuhurta; auspicious:
     Abhijit muhurta (not on Wednesday).
   - Day and night Choghadiya (8 + 8) and the 24 Horas.
   - A PDF of the day.
2. **Muhurta finder** — activity (marriage, griha pravesh, vehicle purchase, business
   start, travel, naming), date range ≤ 90 days, place, optional travel direction.
   - Ranked windows (start–end, local time) with every rule shown as met / not met.
   - With a chart loaded: Tara Bala and Chandra Bala from the natal Moon (only the
     natal nakshatra and sign index are sent — no personal data).

## Rules (documented in code and in the response's `rules` block)
- Lahiri sidereal, whole-day = sunrise to next sunrise, upper-limb sunrise with refraction.
- Tithi = (Moon − Sun)/12°; Karana = half-tithi (Kimstughna, 7 movable ×8, Shakuni,
  Chatushpada, Naga); Yoga = (Sun + Moon sidereal)/13°20′; Vara = weekday at sunrise.
- Lunar month: amanta month named from the Sun's sign at the preceding new moon
  (Sun in Pisces → Chaitra); adhika when the Sun keeps its sign across both new moons.
- Rahu Kaal / Yamaganda / Gulika: daytime ÷ 8, the weekday's segment (standard tables).
  Abhijit: the 8th of 15 day muhurtas. Durmuhurta: the weekday's muhurtas (standard table).
- Choghadiya: daytime ÷ 8 from the weekday's starting choghadiya; night likewise.
  Horas: weekday lord at sunrise, Chaldean order, day/night halves ÷ 12.
- Muhurta (simplified from Muhurta Chintamani; the UI says to confirm with a priest):
  per activity, favoured nakshatras, tithis and weekdays; everywhere excluded: Rikta
  tithis (4, 9, 14), Amavasya, Vishti karana, Vyatipata and Vaidhriti yogas, Rahu Kaal;
  marriage and griha pravesh also excluded in Kharmas (Sun in Sagittarius or Pisces)
  and while Jupiter or Venus is combust. Travel: Disha Shool by weekday and direction.
  Score = soft factors (Shukla paksha, good Tara/Chandra Bala, Abhijit or
  Amrit/Shubh/Labh choghadiya overlap). Windows < 30 min dropped.

## Non-goals
Lagna shuddhi / per-ascendant marriage muhurta, Varjyam, regional calendars
(solar Tamil/Bengali months), festivals list, AI text.

## Approaches
- New engine modules (`panchang.py`, `muhurta.py`) on Swiss Ephemeris with bisection for
  end times (chosen) vs. a third-party panchang library (no new dependency, same ephemeris
  as the rest of the app).
- Frontend: a new `PanchangView` mode with its own small place picker (chosen) vs.
  refactoring BirthForm's place search (riskier for the existing forms).
- Translations: English first, then one translator per language as before.
