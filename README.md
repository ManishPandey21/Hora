# Jyotish Kundali — Vedic Birth Chart & Parashara (BPHS) Predictions

A responsive, production-ready web application that generates a high-precision
**Vedic Kundali (birth chart)** and delivers predictions grounded in the
classical **Brihat Parashara Hora Shastra (BPHS)**.

Astronomy is computed by a **Python FastAPI micro-service** powered by the
**Swiss Ephemeris** (`pyswisseph`) — guaranteeing exact sidereal longitudes,
nakshatra boundaries and Vimshottari Dasha timings. The **Next.js** frontend
renders interactive SVG charts, an interpretive dashboard, and an optional AI
synthesis layer that **only ever consumes the pre-computed JSON** — never raw
birth data — so the LLM cannot hallucinate the math.

```
┌─────────────────────────┐        JSON contract        ┌──────────────────────────┐
│  Next.js (App Router)   │  ───────────────────────▶   │  FastAPI + pyswisseph    │
│  • Birth form + geocode │   POST /api/kundali         │  (Swiss Ephemeris)       │
│  • SVG N/S Indian charts │   POST /api/rectify         │  • Sidereal positions    │
│  • Dashboard + Remedies  │  ◀───────────────────────   │  • Dignities, Vargas     │
│  • Rectify modal         │   full computed Kundali     │  • Vimshottari Dasha     │
│  • /api/predict (LLM)    │   + candidates / PDF bytes  │  • Yoga detection        │
│  • Complete PDF export   │   POST /api/export-pdf ───▶ │  • Functional nature     │
└─────────────────────────┘                             │  • Remedies · BTR sweep  │
         │  curated JSON only                            │  • WeasyPrint PDF report │
         ▼                                               └──────────────────────────┘
   LLM (Anthropic / OpenAI)  ← strict zero-math system prompt
   (predictions · remedies synthesis · rectification ranking)
```

## Features

- **Sidereal (Nirayana) positions** for Sun→Saturn, Rahu/Ketu (True or Mean
  node) and the Ascendant: exact degree (DMS), Rashi, Nakshatra, Pada, whole-sign
  house, retrograde and combustion status.
- **Planetary dignity**: Exalted / Debilitated (exact deep-exaltation degree),
  Moolatrikona, Own sign, plus the five-fold **Panchadha** (natural + temporal)
  relationship for friend/enemy judgement.
- **Divisional charts (Vargas)**: D1 Rashi, D2 Hora, D4 Chaturthamsha, D7 Saptamsha,
  D9 Navamsha, D10 Dashamsha, D24 Chaturvimshamsha by classical BPHS formulas, with
  per-planet D9 sign/dignity, **Vargottama** and **Pushkara Navamsha** flags (standard
  element table: Fire 20°–23°20′ & 26°40′–30°, Earth 6°40′–10° & 13°20′–16°40′,
  Air 16°40′–20° & 23°20′–26°40′, Water 0°–3°20′ & 6°40′–10°).
- **Parashari aspects (Graha Drishti)**: whole-sign full aspects (7th for all; Mars
  4/8, Jupiter 5/9, Saturn 3/10, Rahu/Ketu 5/7/9 as in Jagannatha Hora / modern
  Parashari practice) and conjunctions, pre-computed per planet and house.
- **Vimshottari Dasha** to Mahadasha → Antardasha → Pratyantardasha, dated from
  the Moon's exact nakshatra longitude, with the currently-active period flagged.
- **Shadbala & Bhava Bala** (BPHS ch. 27–28, per B.V. Raman's *Graha and Bhava Balas*):
  all six strengths (Sthana with Uchcha/Saptavargaja/Ojayugma/Kendradi/Drekkana;
  Dig; Kala with Nathonnata/Paksha/Tribhaga/Abda/Masa/Vara/Hora/Ayana/Yuddha;
  Chesta; Naisargika; Drik) in virupas and rupas, % of the BPHS minimum, rank, and
  Ishta/Kashta Phala; Bhava Bala per house (lord's Shadbala + Dig + Drishti) at
  Sripati bhava madhyas. Shown in a **Strength (Bala)** tab and in the PDF.
- **Ashtakavarga** (BPHS): Bhinnashtakavarga for the seven grahas from eight
  contributors (grahas + Lagna) with Prastara, Sarvashtakavarga (always 337),
  Trikona and Ekadhipatya Shodhana, and Rasi/Graha/Shodhya Pinda. Shown in an
  **Ashtakavarga** tab and in the PDF; SAV/BAV by house goes to the AI report
  with a pre-judged analysis (house grades, strongest/weakest houses,
  Purushartha totals, 11th > 10th > 12th checks, planets' own-sign bindus).
- **Varshaphal** (Tajika annual chart, for the year running on the as-of date):
  exact sidereal solar return at the birth place, Varsha Lagna and annual
  planets, Muntha, the five Panchadhikaris, Pancha-Vargiya Bala, Varsheshwara
  (strongest office-bearer aspecting the Varsha Lagna) and Mudda Dasha. Labelled
  as the later Tajika tradition, not BPHS. A dated `year_timeline` lists each
  Mudda period with the natal Vimshottari spans and slow-planet sign changes
  inside it; the tab's **AI synthesis** reads the year period by period from
  it, and the PDF includes that reading after the annual chart.
- **Gochar (transits) with Ashtakavarga** on the as-of date: all nine grahas
  counted from the natal Moon (and Lagna), classical favourable houses with
  Vedha / Vipareeta Vedha (Phaladeepika ch. 26), each planet's own natal BAV
  bindus and the SAV of the transit sign, Kakshya lord and bindu, and a combined
  verdict. Saturn's Sade Sati (with phases), Kantaka and Ashtama windows across
  the lifetime, Jupiter–Saturn double-transit houses, and dated sign changes of
  Jupiter, Saturn, Rahu and Ketu for the next three years.
- **Jaimini tools** (P.V.R. Narasimha Rao, *Vedic Astrology: An Integrated
  Approach*): 8 Chara Karakas and Karakamsa; Arudha Padas AL, A4, A10 and UL in
  D1/D4/D9/D10; Hora, Ghati and Sree Lagna (sunrise at the upper limb) with
  wealth and power Yogadas; and Narayana Dasa (rasi dasa with antardashas) whose
  periods are flagged when they hold or aspect AL, A10, UL, GL or HL, to
  cross-verify Vimshottari timing. Shown in the Jaimini tab and PDF pages, and
  passed to the AI report.
- **Yoga/Dosha detection**: Gajakesari, Budha-Aditya, the five Pancha Mahapurusha,
  Raja Yoga, Dhana Yoga, Vipareeta Raja Yoga (Harsha/Sarala/Vimala), Neecha Bhanga,
  Kemadruma, Mangal (Kuja) Dosha, Grahan Dosha, Pitru Dosha (popular rule).
- **Yoga assessment** (`yoga_assess.py`): every yoga is a live object with a
  status, a 0–100 strength score (Shadbala, D1/D9 dignity, own Ashtakavarga bindus,
  combustion, conjunction closeness → Full/Half/Quarter band) and a Dasha season.
  Yogas fall into Active Now (a yoga planet runs the current MD/AD/PD) → Strong —
  Awaiting Season → Softened — Awaiting Season, each with reason pills and a dated
  "Activates in …" badge; doshas sit in a separate "Doshas to Note" panel with a
  Cancelled / Neutralized subsection (Kemadruma Bhanga, Mangal cancellation).
  Planets carry functional badges, including Maraka and Baadhaka. The AI report
  uses the engine's status, band and season as given.
- **Interactive SVG charts** in both **North Indian (diamond)** and
  **South Indian (square)** styles with one-click toggle and hover tooltips.
- **Tabbed dashboard**: Overview & Charts · Vimshottari Dasha · Parashara
  Predictions · Yogas & Doshas · Strength (Bala) · Ashtakavarga · Varshaphal · Transits (Gochar) · Jaimini · **Remedies**.
- **Hybrid predictions**: a deterministic rule-based BPHS layer (always on) plus
  an optional AI **Detailed Parashara Hora Horoscope Report** (eight sections: chart
  architecture with a D1–D9–D10 varga cross-reference, all nine grahas in depth,
  yogas/doshas with how each active yoga manifests, the Rahu/Ketu karmic axis,
  seven life areas with dated Dasha timing, current/upcoming MD–AD analysis, the
  current year's Varshaphal, functionally-filtered remedies with mantras and daana),
  rendered with tables in both the web UI and the PDF.
- **Birth Time Rectification (BTR)** — correct an uncertain birth time from dated
  life events. The engine sweeps the uncertainty window (±15 / ±30 / custom) in
  1–5 min steps, isolates the slots where the D1/D9/D10/D7 Lagna or the
  Dasha–Antardasha lords on each event date shift, scores every candidate against
  the classical significators for that event, and (optionally) has the LLM rank
  the candidates. One click applies the rectified time and refreshes the whole
  chart with a **Rectified** badge.
- **BPHS Remedies (Upayas)** — the engine first classifies each planet's
  **functional nature** (Yogakaraka / functional benefic / malefic / maraka) from
  its lordships for the given Lagna, then recommends **mantras & worship**,
  **daana (charity)** and **gemstones** — gemstones only for functional
  benefics/yogakarakas, with explicit cautions against wearing stones for
  functional malefics or marakas.
- **Complete multi-page PDF report** rendered server-side with **WeasyPrint**:
  cover + birth profile (marked *Rectified* when applicable), vector D1/D9/D10/D7
  charts, planetary and full Vimshottari tables, yogas, the complete predictions
  and the remedies. A print-optimised stylesheet also covers the in-browser
  Print of the live dashboard.
- **Place autocomplete** (OpenStreetMap Nominatim) auto-filling latitude,
  longitude and the **historical UTC offset incl. DST** (IANA/ICU).
- Multiple ayanamsas (default **Lahiri / Chitrapaksha**).
- **Five languages** — English, हिन्दी (Hindi), తెలుగు (Telugu), தமிழ் (Tamil)
  and ಕನ್ನಡ (Kannada), chosen from the header menu (remembered in the browser).
  Screens, engine-written sentences, the three AI readings and the PDF all follow
  the chosen language. Standalone Jyotish terms show the English in brackets
  (`गुरु (Jupiter)`); the chart JSON keeps English identifiers, so calculations
  are unchanged. Changing the language recalculates the current chart, keeping
  a rectified birth time. Translations live in `backend/app/i18n/` (engine and
  PDF) and `frontend/src/i18n/` (screens); they were authored for this release
  and **await review by native speakers**.

## Repository layout

```
vedic-kundali/
├── backend/                     # Python FastAPI + Swiss Ephemeris
│   ├── app/
│   │   ├── main.py              # API: /api/kundali, /api/rectify,
│   │   │                        #      /api/export-pdf, /api/options, /health
│   │   ├── models.py           # Pydantic schemas (+ UTC conversion, Rectify/Export)
│   │   ├── svg_charts.py       # server-side N/S Indian SVG (for the PDF)
│   │   ├── report.py           # assembles the multi-page report HTML
│   │   ├── pdf.py              # HTML → PDF via WeasyPrint
│   │   └── engine/
│   │       ├── constants.py    # BPHS reference tables (lords, exaltation, …)
│   │       ├── core.py         # sidereal positions, ascendant, nakshatra
│   │       ├── dignity.py      # exaltation/own/MT + panchadha relations
│   │       ├── vargas.py       # D1/D2/D4/D7/D9/D10/D24 divisional charts
│   │       ├── aspects.py      # Parashari graha drishti + conjunctions
│   │       ├── shadbala.py     # Shadbala, Ishta/Kashta Phala, Bhava Bala
│   │       ├── ashtakavarga.py # BAV/SAV, Prastara, Shodhana, Shodhya Pinda
│   │       ├── varshaphal.py   # Tajika annual chart, Muntha, Year lord, Mudda Dasha
│   │       ├── gochar.py       # transits, Vedha, Ashtakavarga verdicts, Sade Sati
│   │       ├── jaimini.py      # chara karakas, arudhas, HL/GL/SL, yogada
│   │       ├── narayana.py     # Narayana Dasa (rasi dasa)
│   │       ├── dasha.py        # Vimshottari MD→AD→PD tree (+ active-at-date)
│   │       ├── yogas.py        # yoga/dosha detection
│   │       ├── yoga_assess.py  # status, strength band, dasha season
│   │       ├── functional.py   # functional benefic/malefic/yogakaraka/maraka
│   │       ├── remedies.py     # mantras · daana · gemstones (rule-based)
│   │       ├── rectify.py      # birth-time sweep + event scoring
│   │       ├── kundali.py      # orchestrator → master JSON
│   │       └── predictions.py  # rule-based BPHS reading
│   ├── tests/
│   │   ├── test_engine.py      # core correctness tests
│   │   └── test_modules.py     # D7 · functional · remedies · rectify
│   └── requirements.txt
├── frontend/                    # Next.js (App Router, TS, Tailwind)
│   └── src/
│       ├── app/
│       │   ├── page.tsx         # form → dashboard flow
│       │   └── api/
│       │       ├── kundali/     # proxy to the Python engine
│       │       ├── geocode/     # Nominatim + tz-lookup
│       │       ├── predict/     # LLM synthesis (zero-math prompt)
│       │       ├── remedies/    # LLM remedies synthesis (curated JSON)
│       │       ├── rectify/     # proxy + optional LLM candidate ranking
│       │       └── export-pdf/  # proxy, streams the PDF back
│       ├── components/          # BirthForm, Dashboard, RectifyModal, charts/, tabs/
│       └── lib/                 # types, display helpers, chart adapters, llm, markdown
├── docs/METHODOLOGY.md          # classical formulas & research notes
└── docker-compose.yml
```

## Quick start (local, without Docker)

**1 — Backend (Python ≥ 3.10):**

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

For Hindi, Telugu, Tamil or Kannada PDFs install the Noto fonts
(`sudo apt-get install fonts-noto-core` on Debian/Ubuntu; the Docker image
already includes them).

**2 — Frontend (Node ≥ 18):**

```bash
cd frontend
cp .env.local.example .env.local      # set BACKEND_URL + optional LLM key
npm install
npm run dev                            # http://localhost:3000
```

Open http://localhost:3000, enter birth details, and generate the chart.

## Quick start (Docker)

```bash
cp frontend/.env.local.example frontend/.env.local   # optional: add an LLM key
docker compose up --build
# frontend → http://localhost:3000   backend → http://localhost:8000
```

## Environment variables (frontend `.env.local`)

| Variable            | Purpose                                                        |
|---------------------|----------------------------------------------------------------|
| `BACKEND_URL`       | URL of the FastAPI engine (default `http://localhost:8000`).   |
| `ANTHROPIC_API_KEY` | Enables the AI synthesis layer (Claude Messages API).          |
| `ANTHROPIC_MODEL`   | Model id (default `claude-sonnet-5-5`).                        |
| `HORA_ANTHROPIC_API_KEY` | Alternative to `ANTHROPIC_API_KEY` for hosts that reserve that name; ignores a host-set `ANTHROPIC_BASE_URL` (use `HORA_ANTHROPIC_BASE_URL` to override). |
| `OPENAI_API_KEY`    | Alternative LLM provider (OpenAI-compatible).                  |
| `NOMINATIM_APP`     | Generic client name sent to Nominatim per OSM usage policy.    |

Without any LLM key the app runs fully on the deterministic rule-based layer.

### Serving Hora as part of Vanshavali

Hora is linked from Vanshavali's Jyotish page (vanshavali.app/jyotish, "Open Hora", set there by
`VITE_HORA_URL`). Two build-time settings link it back. Next.js inlines `NEXT_PUBLIC_*` values
into the bundle when it builds, so they go to `npm run build` (or `docker build --build-arg …`), not
to `.env.local` at start-up:

| Variable | Purpose |
|---|---|
| `NEXT_PUBLIC_VANSHAVALI_URL` | e.g. `https://vanshavali.app`. Shows a bar above the app with "Back to Vanshavali" and a **Donate** button that opens Vanshavali's support section (`/about#support`). Plain HTTPS without credentials only; unset or anything else hides the bar. Nothing typed into Hora goes with either link. |
| `NEXT_PUBLIC_BASE_PATH` | The sub-path when Hora shares a domain with Vanshavali, e.g. `/hora` (then point `VITE_HORA_URL` at `https://vanshavali.app/hora/` and route `/hora/*` to this app). Leave empty on its own (sub)domain such as `hora.vanshavali.app`. Pages, assets and the app's `/api/*` calls all move under it. Not `/jyotish`: Vanshavali serves its own guide there. |

```bash
docker build --build-arg NEXT_PUBLIC_VANSHAVALI_URL=https://vanshavali.app \
  --build-arg NEXT_PUBLIC_BASE_PATH=/hora -t hora-frontend ./frontend
```

## The zero-math rule

The LLM is **never** asked to compute positions from a birth date. The frontend
calls the Python engine, receives the complete computed Kundali, and the AI
routes pass a curated subset of *that* JSON to the model under a system prompt
that forbids re-deriving any number. This holds for **every** AI touchpoint:

- `/api/predict` — interpretive reading from the computed chart.
- `/api/varshaphal` — period-by-period Varshaphal synthesis from the annual
  chart and its engine-dated year timeline.
- `/api/remedies` — remedies synthesis from the pre-classified functional
  natures and the rule-based remedy set.
- `/api/rectify` — the Python engine sweeps the times, builds and scores each
  candidate chart; the LLM only **ranks and explains** the candidate JSONs it is
  handed and is explicitly forbidden to recompute any chart.

This is the single most important correctness guarantee in the design.

## Accuracy & validation

- Longitudes use the **Moshier** analytic ephemeris built into Swiss Ephemeris
  (no external `.se1` data files; arc-second accuracy across the historical
  range), so the service is self-contained.
- Houses are **whole-sign** (Rashi = Bhava), the BPHS standard.
- The engine is covered by 32 tests and was validated against the published
  chart of **M. K. Gandhi** (Libra Lagna, Virgo Sun, Venus-in-Libra Malavya
  Yoga) and by hand-computed varga/nakshatra/dasha cases.

```bash
cd backend && source .venv/bin/activate && PYTHONPATH=. pytest -q
```

See **[docs/METHODOLOGY.md](docs/METHODOLOGY.md)** for the classical formulas,
ayanamsa handling and tradition-dependent choices.

## Blind Validation & Benchmarking

A separate module (`backend/app/benchmark/`, CLI `scripts/benchmark.py`, and
`/api/benchmark/*` endpoints) stress-tests both halves of the system against
verified charts of well-known figures (`backend/tests/famous_charts.json`).

**1 — Engine math audit.** Runs the `pyswisseph` engine on each subject and checks
external facts (e.g. Gandhi's documented Libra Lagna), internal invariants
(Vimshottari sums to 120 y, each planet's sign matches its longitude, D1/D9/D10/D7
re-derivation) and a committed **engine baseline** within **±0.05°**. Jagannatha
Hora — the de-facto reference tool — also runs on Swiss Ephemeris + Lahiri, so our
longitudes are equivalent by construction; the baseline makes that a testable
artifact.

**2 — Strict blind protocol (zero-cheat).** Before any prediction, the chart is
**anonymised**: the name, place, lat/lon and **every calendar date/year** are
stripped, and dashas are converted to **age ranges** (e.g. *"Age 22.4–25.1: Jupiter
MD / Saturn AD"*) so a frontier LLM cannot recognise a famous birth date and
reverse-engineer the identity. A hard `assert_no_leak` gate refuses to send any
payload containing a 4-digit year or an identity token. The LLM returns a
structured BPHS prediction — core career/domain, personality/stature, and the top-5
predicted life-event **age windows**, each citing a BPHS rule.

**3 — Unmasking scorecard.** The locked blind prediction is scored 0–100 on
**Domain Match**, **Timing Accuracy** (age windows vs. real milestones, ±1 yr) and
**BPHS Grounding** (every cited placement must exist in the chart JSON — hallucinated
placements are detected and penalised), then exported as a Markdown/HTML
**Validation Report** (`Blind ID → Real Name → Predicted vs. Actual → Score → tuning
notes`).

```bash
cd backend && source .venv/bin/activate
python -m scripts.benchmark audit                 # math audit (offline)
python -m scripts.benchmark blind                 # blind predictions (needs an LLM key)
python -m scripts.benchmark evaluate              # score locked predictions
python -m scripts.benchmark all -o report.md      # audit → blind → evaluate → report
```

The blind step needs `ANTHROPIC_API_KEY` or `HORA_ANTHROPIC_API_KEY` (or `OPENAI_API_KEY`) in the engine env;
every other step is fully offline and deterministic.

## Disclaimer

Predictions describe classical Jyotisha tendencies and timing per *Brihat
Parashara Hora Shastra*. They are offered for reflection and cultural interest,
not as deterministic forecasts, and are not a substitute for professional advice.
