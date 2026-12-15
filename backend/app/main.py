"""FastAPI service: high-precision Vedic (Parashara) calculations.

The LLM never touches this service. The Next.js frontend calls /api/kundali,
receives the complete pre-computed JSON, and only *that* JSON is later handed
to the LLM for synthesis.
"""

from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware

from .i18n import LANGS, set_lang
from urllib.parse import quote

from .models import (PanchangRequest, MuhurtaRequest, PanchangExportRequest, PrashnaRequest, KpRulingRequest,
                     KundaliRequest, RectifyRequest, ExportRequest, MatchRequest,
                     MatchExportRequest, EVENT_TYPES)
from .engine import kundali as kundali_engine
from .engine import predictions as prediction_engine
from .engine import remedies as remedies_engine
from .engine import rectify as rectify_engine
from .engine import matching as matching_engine
from .engine import panchang as panchang_engine
from .engine import muhurta as muhurta_engine
from .engine import prashna as prashna_engine
from .engine import kp_engine
from .engine import constants as C
from . import report as report_builder
from . import report_match
from . import report_panchang
from . import pdf as pdf_render
from .benchmark import audit as bench_audit
from .benchmark import blind as bench_blind
from .benchmark import dataset as bench_dataset
from .benchmark import evaluate as bench_eval
from .benchmark import report as bench_report
from .benchmark import llm as bench_llm
from pydantic import BaseModel
from typing import Optional

app = FastAPI(
    title="Vedic Kundali Engine",
    description="BPHS/Parashara sidereal calculations via Swiss Ephemeris.",
    version="1.0.0",
)

_origins = os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins] + ["*"] if os.environ.get("CORS_ALLOW_ALL") else [o.strip() for o in _origins],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "engine": "pyswisseph"}


@app.get("/api/options")
def options() -> dict:
    """Static reference data the frontend needs for form dropdowns."""
    return {
        "ayanamsas": list(C.AYANAMSA_MODES.keys()),
        "vargas": [{"id": k, "name": v} for k, v in
                   {"D1": "Rashi", "D2": "Hora", "D4": "Chaturthamsha",
                    "D7": "Saptamsha", "D9": "Navamsha", "D10": "Dashamsha",
                    "D24": "Chaturvimshamsha"}.items()],
        "event_types": list(EVENT_TYPES),
        "node_types": ["true", "mean"],
        "chart_styles": ["north", "south"],
        "signs": C.SIGNS,
        "nakshatras": C.NAKSHATRAS,
        "planets": C.PLANETS,
    }


@app.post("/api/kundali")
def compute_kundali(req: KundaliRequest) -> dict:
    set_lang(req.lang)
    try:
        k = kundali_engine.build_kundali(
            name=req.name,
            birth_dt_utc=req.birth_datetime_utc(),
            lat=req.latitude,
            lon=req.longitude,
            tz_offset_hours=req.tz_offset_hours,
            timezone_name=req.timezone,
            place_label=req.place_label,
            ayanamsa=req.ayanamsa,
            node_type=req.node_type,
            varga_list=req.vargas,
            asof_utc=req.asof_utc(),
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"calculation error: {exc}") from exc

    k["meta"]["lang"] = req.lang
    k["predictions"] = prediction_engine.build_rule_based(k)
    k["remedies"] = remedies_engine.build_remedies(k)
    return k


@app.post("/api/rectify")
def rectify_birth_time(req: RectifyRequest) -> dict:
    """Pure-math time sweep + BPHS event correlation. No AI here."""
    from datetime import datetime

    set_lang(req.lang)
    base_local = datetime(req.year, req.month, req.day, req.hour, req.minute, req.second)
    try:
        result = rectify_engine.rectify(
            name=req.name, base_local=base_local, tz_offset_hours=req.tz_offset_hours,
            lat=req.latitude, lon=req.longitude, place_label=req.place_label,
            ayanamsa=req.ayanamsa, node_type=req.node_type,
            window_minutes=req.window_minutes, step_minutes=req.step_minutes,
            events=req.events, max_candidates=req.max_candidates,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"rectification error: {exc}") from exc
    return result


@app.post("/api/export-pdf")
def export_pdf(req: ExportRequest) -> Response:
    """Render the complete multi-page PDF from a pre-computed Kundali."""
    lang = (req.kundali.get("meta") or {}).get("lang", "en")
    set_lang(lang if lang in LANGS else "en")
    try:
        html_str = report_builder.build_report_html(
            req.kundali, chart_style=req.chart_style, rectified=req.rectified,
            predictions_markdown=req.predictions_markdown,
            remedies_markdown=req.remedies_markdown,
            varshaphal_markdown=req.varshaphal_markdown,
            sections=req.sections,
        )
        pdf_bytes = pdf_render.render_pdf(html_str)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"pdf render error: {exc}") from exc

    name = (req.kundali.get("meta", {}).get("name") or "kundali").replace(" ", "_")
    # Headers are latin-1: an ASCII fallback plus the UTF-8 name (RFC 6266),
    # so a name typed in any Indian script still downloads.
    disposition = _pdf_disposition(f"{name}_kundali_report.pdf", "kundali_report.pdf")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": disposition},
    )


def _pdf_disposition(filename: str, fallback: str) -> str:
    """Content-Disposition with an ASCII fallback plus the UTF-8 name (RFC 6266)."""
    filename = "".join(ch for ch in filename if ch.isprintable())
    ascii_name = filename.encode("ascii", "ignore").decode().replace('"', "").strip("_") or fallback
    return f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{quote(filename)}'


@app.post("/api/match")
def match(req: MatchRequest) -> dict:
    """Ashtakoota (36 points) + 10 Porutham for a bride and a groom."""
    set_lang(req.lang)
    try:
        return matching_engine.compute_match(req.bride, req.groom)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"matching error: {exc}") from exc


@app.post("/api/export-match-pdf")
def export_match_pdf(req: MatchExportRequest) -> Response:
    """Render a computed match as a PDF (nothing is recomputed)."""
    lang = (req.match.get("meta") or {}).get("lang", "en")
    set_lang(lang if lang in LANGS else "en")
    try:
        page = report_match.build_match_html(req.match)
    except (KeyError, TypeError, AttributeError) as exc:
        raise HTTPException(status_code=422, detail=f"not a match result: {exc}") from exc
    try:
        pdf_bytes = pdf_render.render_pdf(page)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"pdf render error: {exc}") from exc
    names = [(req.match.get(w) or {}).get("name") or "" for w in ("bride", "groom")]
    stem = "_".join(n.strip().replace(" ", "_") for n in names if n.strip()) or "kundali"
    return Response(content=pdf_bytes, media_type="application/pdf",
                    headers={"Content-Disposition": _pdf_disposition(f"{stem}_matching.pdf", "matching_report.pdf")})


@app.post("/api/panchang")
def panchang(req: PanchangRequest) -> dict:
    """Panchang for one civil date at a place (sunrise to next sunrise)."""
    from datetime import date as _date

    set_lang(req.lang)
    try:
        p = panchang_engine.compute_panchang(_date.fromisoformat(req.date), req.latitude, req.longitude,
                                             req.tz_offset_hours, req.ayanamsa)
    except ValueError as exc:  # e.g. polar day or night: no sunrise to anchor the day
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"panchang error: {exc}") from exc
    p["meta"] = {"lang": req.lang, "place": req.place_label}
    return p


@app.post("/api/muhurta")
def muhurta(req: MuhurtaRequest) -> dict:
    """Ranked muhurta windows for an activity; personalised with the natal Moon only."""
    from datetime import date as _date

    set_lang(req.lang)
    natal = None
    if req.natal_nakshatra_index is not None:
        natal = {"nakshatra_index": req.natal_nakshatra_index, "moon_sign_index": req.natal_moon_sign_index}
    try:
        m = muhurta_engine.find_muhurta(req.activity, _date.fromisoformat(req.start_date), req.days,
                                        req.latitude, req.longitude, req.tz_offset_hours,
                                        natal=natal, direction=req.direction, ayanamsa=req.ayanamsa,
                                        tz_name=req.timezone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"muhurta error: {exc}") from exc
    m["meta"] = {"lang": req.lang, "place": req.place_label}
    return m


@app.post("/api/prashna")
def prashna(req: PrashnaRequest) -> dict:
    """Horary chart for the moment (default now) and place; no birth data, no question text."""
    from datetime import datetime as _dt, timezone as _tz

    set_lang(req.lang)
    at = _dt.fromisoformat(req.at_utc[:-1]) if req.at_utc else _dt.now(_tz.utc).replace(tzinfo=None)
    try:
        q = prashna_engine.compute_prashna(at_utc=at, lat=req.latitude, lon=req.longitude,
                                           tz=req.tz_offset_hours, ayanamsa=req.ayanamsa)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"prashna error: {exc}") from exc
    q["meta"] = {**q.get("meta", {}), "lang": req.lang, "place": req.place_label}
    return q


@app.post("/api/kp/ruling")
def kp_ruling(req: KpRulingRequest) -> dict:
    """KP Ruling Planets for this moment at the given place."""
    from datetime import datetime as _dt, timezone as _tz

    now = _dt.now(_tz.utc).replace(tzinfo=None)
    return kp_engine.ruling_planets(now, req.latitude, req.longitude, restore=req.ayanamsa,
                                    node_type=req.node_type)


@app.post("/api/export-panchang-pdf")
def export_panchang_pdf(req: PanchangExportRequest) -> Response:
    """Render a computed Panchang day as a PDF (nothing is recomputed)."""
    lang = (req.panchang.get("meta") or {}).get("lang", "en")
    set_lang(lang if lang in LANGS else "en")
    try:
        page = report_panchang.build_panchang_html(req.panchang)
    except (KeyError, TypeError, AttributeError, ValueError, IndexError) as exc:
        raise HTTPException(status_code=422, detail=f"not a panchang result: {exc}") from exc
    try:
        pdf_bytes = pdf_render.render_pdf(page)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"pdf render error: {exc}") from exc
    place = str((req.panchang.get("meta") or {}).get("place") or "").split(",")[0].strip().replace(" ", "_")
    stem = "_".join(x for x in ("panchang", str(req.panchang.get("date", "")), place) if x)
    return Response(content=pdf_bytes, media_type="application/pdf",
                    headers={"Content-Disposition": _pdf_disposition(f"{stem}.pdf", "panchang.pdf")})


# ----------------------------------------------------------------------------- #
# Blind Validation & Benchmarking module
# ----------------------------------------------------------------------------- #
class BenchmarkRunRequest(BaseModel):
    blind_ids: Optional[list[str]] = None  # subset to run; None = all


@app.get("/api/benchmark/dataset")
def benchmark_dataset() -> dict:
    """List the benchmark subjects (identities visible — this is an admin tool)."""
    data = bench_dataset.load_dataset()
    return {
        "engine": data.get("engine", {}),
        "subjects": [
            {
                "blind_id": s["blind_id"], "name": s["name"], "domain": s["domain"],
                "domain_tags": s.get("domain_tags", []),
                "milestones": len(s.get("milestones", [])),
                "rodden": s["birth"].get("rodden"),
                "has_locked_run": bench_blind.load_locked(s["blind_id"]) is not None,
            }
            for s in data["subjects"]
        ],
    }


@app.get("/api/benchmark/audit")
def benchmark_audit() -> dict:
    """Run the pyswisseph math audit against the committed baseline/reference."""
    return bench_audit.audit_all()


@app.post("/api/benchmark/run")
def benchmark_run(req: BenchmarkRunRequest) -> dict:
    """Run the BLIND prediction protocol (anonymise -> LLM -> locked JSON).

    Requires an LLM key in the service env (ANTHROPIC_API_KEY / OPENAI_API_KEY).
    Only the anonymised, date-stripped, age-range chart JSON reaches the model.
    """
    if not bench_llm.has_llm():
        raise HTTPException(
            status_code=503,
            detail="No LLM key configured in the engine env (ANTHROPIC_API_KEY or HORA_ANTHROPIC_API_KEY / OPENAI_API_KEY).",
        )
    try:
        runs = bench_blind.run_all(blind_ids=req.blind_ids)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"blind run failed: {exc}") from exc
    return {
        "provider": bench_llm.provider(),
        "locked": [
            {
                "blind_id": r["blind_id"],
                "payload_sha256": r["payload_sha256"],
                "archetype": r["prediction"].get("core_career_domain", {}).get("archetype"),
                "events": len(r["prediction"].get("predicted_events", [])),
            }
            for r in runs
        ],
    }


@app.post("/api/benchmark/evaluate")
def benchmark_evaluate() -> dict:
    """Unmask locked predictions and score them (domain / timing / grounding)."""
    return bench_eval.evaluate_all()


@app.get("/api/benchmark/report")
def benchmark_report_endpoint() -> dict:
    """Return the full validation report as Markdown + HTML."""
    audit_res = bench_audit.audit_all()
    eval_res = bench_eval.evaluate_all()
    return {
        "markdown": bench_report.report_markdown(audit_res, eval_res),
        "html": bench_report.report_html(audit_res, eval_res),
        "audit": audit_res,
        "evaluation": eval_res,
    }
