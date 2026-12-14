# Specialized Systems, Phase 1: BCP, Sudarshana Chakra, Prashna

Approved 2026-12-14. Phases 2 (Bhrigu Nandi Nadi) and 3 (KP) follow as separate projects.

## Intent
Offer classical timing and question methods beside the Parashari reading. The engine computes
every value; the AI only interprets pre-computed JSON (zero-math rule).

## Decisions (the user's)
- Age is the **running year of life**: running year n = completed years + 1. The 1st year
  belongs to the 1st house. BCP house = ((n − 1) mod 12) + 1. Sudarshana: in year n each ring's
  active sign is the nth sign from its reference (Lagna, Moon, Sun).
- Prashna is a top-level tool (a fourth mode beside Kundali, Matching and Panchang) and needs no
  birth details.
- AI readings go through `POST /api/predictions/{method}` (website route; methods `bcp`,
  `sudarshana`, `prashna` now; `bnn`, `kp` later). The existing `/api/predict` is unchanged.
- PDF export gets a modal with two groups: Core Parashari & Jaimini, and Specialized Systems.

## Design (calls made by the builder)
- **Years** run birthday to birthday, by the local civil birth date. The chart's `as_of` date
  gives the current running year.
- **BCP** (`engine/specialized.py`, in the chart as `specialized.bcp`):
  - Current year: running year, age band dates, active house and its sign, occupants, the
    house lord and the lord's house and sign, planets aspecting the house (existing Parashari
    graha drishti), Ashtakavarga SAV of the house.
  - A 12-year table: the current year and the next 11 years, each with its house and dates.
- **Sudarshana** (`specialized.sudarshana`):
  - For the running year: the active sign in each ring, with its house from that reference,
    the sign's lord and the planets in it.
  - `confluence`: the signs where two or three rings agree.
  - Months: the year is split into 12 equal parts. Month k's sign is the year's sign + (k − 1)
    in each ring, with the start and end dates of each part.
- **Prashna** (`POST /api/prashna` in the engine; `engine/prashna.py`):
  - Input: time (default now), place (lat, lon, tz, label), ayanamsa, lang. Never a name or
    birth data. The question text never reaches the engine; it goes only to the AI route.
  - Output: the D1 and D9 charts (planets, Lagna, house lords), the Panchang for the day,
    the Arudha Lagna (existing `jaimini.arudha`), and the Moon's aspects.
  - Moon's aspects use Tajika rules: the aspects 0°, 60°, 90°, 120° and 180°, by degree. The
    orb is the mean of the two planets' deeptamshas (Sun 15, Moon 12, Mars 8, Mercury 7,
    Jupiter 9, Venus 7, Saturn 9).
  - An aspect is Ithasala (applying) when the gap to exactness is closing at the current speeds,
    and Isharafa (separating) when it is opening.
  - The response also gives the Moon's next sign change.
- **AI:**
  - Each method has its own short system prompt and a curated JSON payload.
  - Prashna asks for a verdict (Yes / No / Mixed) with reasons, from the Lagna lord, the
    question's house and its lord, the Moon and Ithasala.
  - No name, birth date or place goes to the AI (leak test). With no AI key, the screens show
    the computed tables only.
- **UI:**
  - A new "Specialized" tab holds BCP (active house card plus the 12-year strip) and Sudarshana
    (a three-ring SVG with the active signs highlighted, the confluence and the months table),
    each with an "AI reading" button.
  - Prashna mode: place picker, question box, "Ask now". It shows the chart, the key factors and
    then the AI answer.
- **PDF:**
  - New Specialized Systems sections (BCP and Sudarshana).
  - The export modal sends `sections`. Its default is every section ticked, which gives the
    same PDF as today plus the new sections.
  - `build_report_html(..., sections=None)` keeps old callers working.
- **Languages:** all new strings in nine languages.

## Non-goals
Daily Sudarshana; Prashna PDF; KP-style horary numbers (1–249); Tajika yogas beyond
Ithasala and Isharafa.

## Approaches considered
1. Compute BCP and Sudarshana in the browser from the chart JSON. Rejected: it breaks the
   rule that the engine does all computation, and the PDF would then need a second copy.
2. **Engine module computed with every chart** (chosen): this is small, it is tested in Python,
   and the PDF and AI routes read the same values.
3. A separate engine endpoint per method. Rejected for BCP and Sudarshana, which are cheap and
   tied to the birth chart. Kept for Prashna, which needs its own time and place.
