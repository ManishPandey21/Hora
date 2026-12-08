# Methodology & Classical Basis

This document records the classical *Brihat Parashara Hora Shastra* (BPHS) rules,
the Lahiri ayanamsa handling, and the divisional-chart (Varga) mathematics the
engine implements, together with the tradition-dependent choices made.

## 1. Sidereal framework (Nirayana)

Vedic astrology is **sidereal**: positions are measured against the fixed stars,
not the moving tropical equinox. The engine obtains tropical longitudes from the
Swiss Ephemeris and applies the **ayanamsa** (the tropical–sidereal offset):

```
sidereal_longitude = (tropical_longitude − ayanamsa) mod 360
```

`pyswisseph` does this internally when `FLG_SIDEREAL` is set after
`swe.set_sid_mode(...)`. Default mode is **Lahiri / Chitrapaksha**
(`SIDM_LAHIRI`), the Government of India standard; Raman, KP (Krishnamurti),
True Chitra, Yukteshwar and Fagan–Bradley are also selectable. Lahiri is ~23.7°
in 1990 and ~24.2° in 2024, drifting ≈50.3″/year.

**Ephemeris:** the Moshier analytic model (`FLG_MOSEPH`) is used so no external
`.se1` files are required; it is accurate to arc-seconds over the historically
relevant range — far beyond astrological need.

## 2. Houses — whole sign (Rashi = Bhava)

BPHS uses **whole-sign houses**: the sign occupied by the Lagna is the entire 1st
house, the next sign the 2nd, and so on. A planet's house is therefore:

```
house = ((planet_sign_index − lagna_sign_index) mod 12) + 1
```

The Ascendant degree itself is taken from Swiss Ephemeris `houses_ex(..., 'W',
FLG_SIDEREAL)` (`ascmc[0]`), decomposed into sign/degree/nakshatra/pada.

## 3. Nakshatra & Pada

The zodiac is divided into **27 nakshatras** of 13°20′ (= 800′) each; every
nakshatra has **4 padas** of 3°20′ (= 200′).

```
nakshatra_index = floor(longitude / 13.3333…) mod 27
pada            = floor((longitude mod 13.3333…) / 3.3333…) + 1   # 1..4
```

The Moon's nakshatra fixes the starting Vimshottari Dasha lord.

## 4. Planetary dignity

**Exaltation (Uchcha) / Debilitation (Neecha)** — deep-exaltation degree, with
debilitation the exact opposite sign and degree:

| Planet  | Exaltation      | Debilitation    |
|---------|-----------------|-----------------|
| Sun     | Aries 10°       | Libra 10°       |
| Moon    | Taurus 3°       | Scorpio 3°      |
| Mars    | Capricorn 28°   | Cancer 28°      |
| Mercury | Virgo 15°       | Pisces 15°      |
| Jupiter | Cancer 5°       | Capricorn 5°    |
| Venus   | Pisces 27°      | Virgo 27°       |
| Saturn  | Libra 20°       | Aries 20°       |

**Moolatrikona** spans (within the stated sign): Sun Leo 0–20°, Moon Taurus
4–30°, Mars Aries 0–12°, Mercury Virgo 16–20°, Jupiter Sagittarius 0–10°, Venus
Libra 0–15°, Saturn Aquarius 0–20°. Outside exaltation/MT/own-sign, the planet is
judged by its relationship to the sign's **dispositor (lord)**.

**Panchadha (five-fold) relationship** combines the **natural** relationship
(BPHS table) with the **temporal** one (a planet in the 2,3,4,10,11,12th from
another is its temporary friend; 1,5,6,7,8,9th an enemy):

```
compound = natural(+1/0/−1) + temporal(+1/−1)
 → +2 Great Friend · +1 Friend · 0 Neutral · −1 Enemy · −2 Great Enemy
```

**Combustion (Astangata)** — within these orbs of the Sun (reduced orbs when the
planet is retrograde): Moon 12°, Mars 17°, Mercury 14° (12° R), Jupiter 11°,
Venus 10° (8° R), Saturn 15°.

**Nodes:** Rahu/Ketu are always shown retrograde; their exaltation (tradition
varies) is taken as Rahu–Taurus / Ketu–Scorpio, and their relationships modelled
on Saturn / Mars respectively. These are flagged as school-dependent.

## 5. Divisional charts (Vargas)

A varga maps a longitude to a resulting sign; the full varga chart re-derives
whole-sign houses from the varga-Lagna.

- **D1 Rashi** — the sign itself.
- **D2 Hora** (Parashari) — two 15° halves. Odd signs: 0–15° → **Leo** (Sun's
  hora), 15–30° → **Cancer** (Moon's hora). Even signs: reversed.
- **D9 Navamsha** — nine 3°20′ parts. Start sign by element of the Rashi:
  Fire → Aries, Earth → Capricorn, Air → Libra, Water → Cancer; result =
  (start + part) mod 12. The key varga for marriage, dharma and inner strength.
- **D10 Dashamsha** — ten 3° parts. Odd signs start from the same sign; even
  signs from the 9th from it; result = (start + part) mod 12. Career/profession.

## 6. Vimshottari Dasha (120-year)

Lord cycle and durations (years): **Ketu 7, Venus 20, Sun 6, Moon 10, Mars 7,
Rahu 18, Jupiter 16, Saturn 19, Mercury 17** (Σ = 120).

```
start_lord      = nakshatra_lord(Moon)
balance_years   = (1 − fraction_elapsed_in_nakshatra) × years[start_lord]
```

The running Mahadasha is back-dated so its balance aligns with the birth instant.
Antardasha length = MD_years × AD_years / 120; Pratyantardasha length =
AD_years × PD_years / 120, each sub-period sequenced from its own lord. A
**solar year of 365.2425 days** is used for date arithmetic (modern convention;
some schools use a 360-day savana year — configurable via
`constants.SIDEREAL_YEAR_DAYS`).

## 7. Yogas & Doshas detected

| Yoga | Condition (from Lagna unless noted) |
|------|--------------------------------------|
| Gajakesari | Jupiter in a kendra (1/4/7/10) **from the Moon** |
| Budha-Aditya | Sun and Mercury in the same sign |
| Pancha Mahapurusha | Mars/Mercury/Jupiter/Venus/Saturn in own-or-exalted sign **and** in a kendra (Ruchaka/Bhadra/Hamsa/Malavya/Shasha) |
| Raja Yoga | A kendra lord and a trikona lord in conjunction or sign-exchange |
| Dhana Yoga | Lords of wealth houses (2/5/9/11) conjoined |
| Kemadruma | 2nd & 12th from Moon empty (excl. Sun/nodes) and Moon unconjoined |
| Mangal Dosha | Mars in 1/2/4/7/8/12 from Lagna and/or Moon |

Strength values are **indicative heuristics**, not a formal Shadbala. Classical
cancellations (Neecha Bhanga, Kemadruma breaks, etc.) may modify the final result
and are surfaced in the notes rather than silently applied.

## 8. Timezone handling

Birth time is civil/local; the frontend resolves the IANA zone from the place
(`tz-lookup`) and the **historical** UTC offset — including past DST — via the
ICU/Intl database for the specific birth date. The offset is user-overridable in
Advanced Settings for cases where a verified offset is known. The backend converts
local → UT before any astronomy.

## References

- *Brihat Parashara Hora Shastra* (tr. R. Santhanam / G. C. Sharma).
- Swiss Ephemeris documentation, Astrodienst.
- N. C. Lahiri, *Indian Ephemeris*; Calendar Reform Committee (Lahiri ayanamsa).
