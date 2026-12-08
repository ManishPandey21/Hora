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
- **Divisional charts (Vargas)**: D1 Rashi, D2 Hora, D7 Saptamsha, D9 Navamsha,
  D10 Dashamsha by classical BPHS formulas.
- **Vimshottari Dasha** to Mahadasha → Antardasha → Pratyantardasha, dated from
  the Moon's exact nakshatra longitude, with the currently-active period flagged.
- **Yoga/Dosha detection**: Gajakesari, Budha-Aditya, the five Pancha Mahapurusha,
  Raja Yoga, Dhana Yoga, Kemadruma, Mangal (Kuja) Dosha.
- **Interactive SVG charts** in both **North Indian (diamond)** and
  **South Indian (square)** styles with one-click toggle and hover tooltips.
- **Tabbed dashboard**: Overview & Charts · Vimshottari Dasha · Parashara
  Predictions · Yogas & Doshas · **Remedies**.
- **Hybrid predictions**: a deterministic rule-based BPHS layer (always on) plus
  an optional, toggleable AI synthesis layer.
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
│   │       ├── vargas.py       # D1/D2/D7/D9/D10 divisional charts
│   │       ├── dasha.py        # Vimshottari MD→AD→PD tree (+ active-at-date)
│   │       ├── yogas.py        # yoga/dosha detection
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
| `OPENAI_API_KEY`    | Alternative LLM provider (OpenAI-compatible).                  |
| `NOMINATIM_APP`     | Generic client name sent to Nominatim per OSM usage policy.    |

Without any LLM key the app runs fully on the deterministic rule-based layer.

## The zero-math rule

The LLM is **never** asked to compute positions from a birth date. The frontend
calls the Python engine, receives the complete computed Kundali, and the AI
routes pass a curated subset of *that* JSON to the model under a system prompt
that forbids re-deriving any number. This holds for **every** AI touchpoint:

- `/api/predict` — interpretive reading from the computed chart.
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

## Disclaimer

Predictions describe classical Jyotisha tendencies and timing per *Brihat
Parashara Hora Shastra*. They are offered for reflection and cultural interest,
not as deterministic forecasts, and are not a substitute for professional advice.
