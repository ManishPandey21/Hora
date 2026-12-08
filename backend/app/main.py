"""FastAPI service: high-precision Vedic (Parashara) calculations.

The LLM never touches this service. The Next.js frontend calls /api/kundali,
receives the complete pre-computed JSON, and only *that* JSON is later handed
to the LLM for synthesis.
"""

from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .models import KundaliRequest
from .engine import kundali as kundali_engine
from .engine import predictions as prediction_engine
from .engine import constants as C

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
                   {"D1": "Rashi", "D2": "Hora", "D9": "Navamsha", "D10": "Dashamsha"}.items()],
        "node_types": ["true", "mean"],
        "chart_styles": ["north", "south"],
        "signs": C.SIGNS,
        "nakshatras": C.NAKSHATRAS,
        "planets": C.PLANETS,
    }


@app.post("/api/kundali")
def compute_kundali(req: KundaliRequest) -> dict:
    try:
        k = kundali_engine.build_kundali(
            name=req.name,
            birth_dt_utc=req.birth_datetime_utc(),
            lat=req.latitude,
            lon=req.longitude,
            tz_offset_hours=req.tz_offset_hours,
            place_label=req.place_label,
            ayanamsa=req.ayanamsa,
            node_type=req.node_type,
            varga_list=req.vargas,
            asof_utc=req.asof_utc(),
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"calculation error: {exc}") from exc

    rule_based = prediction_engine.build_rule_based(k)
    k["predictions"] = rule_based
    return k
