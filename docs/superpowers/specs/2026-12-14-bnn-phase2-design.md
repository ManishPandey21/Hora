# Specialized Systems Phase 2: Bhrigu Nandi Nadi (BNN) — design

## Intent
A second, independent reading of the natal chart in the Nadi style: life areas judged from
natural karakas and the planets linked to them, not from Parashari house lordship. Same
zero-math rule as everywhere: the engine computes every link and transit; the AI interprets.

## Decisions (user)
- Directional trines count from **Aries** (signs, not houses): East = Aries/Leo/Sagittarius,
  South = Taurus/Virgo/Capricorn, West = Gemini/Libra/Aquarius, North = Cancer/Scorpio/Pisces.
  The Lagna is not used.
- Nadi karakas for the reading: Jupiter = native, Saturn = career, Venus = spouse (wife),
  Mars = husband / brothers / property, Mercury = education / business. The prompt forbids
  house lordships.
- Lives in the Specialized tab, PDF section `bnn` in "Specialized Systems", AI at
  `POST /api/predictions/bnn`.

## Rules (builder's calls, stated to the user)
- Links between two planets by sign distance from the first: same sign (conjunction),
  5th/9th (trine), 2nd (ahead), 12th (behind), 7th (opposite). Priority when several apply
  through the retrograde rule: conjunction > trine > 2nd/12th > 7th.
- Retrograde rule: a retrograde planet (not Rahu/Ketu) also acts from the sign before it;
  a link found only that way is flagged `via_retrograde`.
- In the same sign, the planet with the higher degree is "ahead".
- Sign exchanges (parivartana) listed separately.
- Transits: current Jupiter and Saturn sign and the natal planets they activate (same sign,
  trine, 7th); every Jupiter/Saturn sign change in the next 3 years (taken from the Gochar
  block) with the natal planets it will activate.
- AI payload: no name, birth date or place; no house numbers or lordships at all.

## Approaches considered
1. New engine module `bnn.py`, fed from the already-computed planets and Gochar block (chosen:
   no new ephemeris work, testable as pure functions).
2. Compute transits afresh in BNN (rejected: duplicates Gochar).
3. Let the AI find the combinations from raw positions (rejected: breaks the zero-math rule).

## Non-goals
Nadi sutras/rule books by planet pair, progression of Jupiter by 1 sign/year (a later
variant), KP (Phase 3).
