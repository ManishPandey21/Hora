"""Load the famous-charts dataset and build each subject's chart with the engine."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta

from ..engine import kundali as kundali_engine
from ..engine import predictions as prediction_engine
from ..engine import remedies as remedies_engine

_HERE = os.path.dirname(__file__)
DEFAULT_DATASET = os.path.normpath(os.path.join(_HERE, "..", "..", "tests", "famous_charts.json"))
BASELINE_PATH = os.path.normpath(
    os.path.join(_HERE, "..", "..", "tests", "famous_charts_baseline.json")
)


def load_dataset(path: str | None = None) -> dict:
    with open(path or DEFAULT_DATASET, encoding="utf-8") as f:
        return json.load(f)


def birth_utc(subject: dict) -> datetime:
    """Naive UTC birth instant from the subject's local birth data."""
    b = subject["birth"]
    local = datetime.fromisoformat(f"{b['date']}T{b['time']}")
    return local - timedelta(hours=float(b["tz_offset_hours"]))


def build_subject_chart(
    subject: dict, engine_cfg: dict | None = None, with_reading: bool = False
) -> tuple[dict, datetime]:
    """Compute a subject's full Kundali. Returns (kundali, birth_utc_naive)."""
    cfg = engine_cfg or {}
    butc = birth_utc(subject)
    k = kundali_engine.build_kundali(
        name=subject.get("name", subject["blind_id"]),
        birth_dt_utc=butc,
        lat=float(subject["birth"]["lat"]),
        lon=float(subject["birth"]["lon"]),
        tz_offset_hours=float(subject["birth"]["tz_offset_hours"]),
        place_label=subject["birth"].get("place", ""),
        ayanamsa=cfg.get("ayanamsa", "lahiri"),
        node_type=cfg.get("node_type", "true"),
    )
    if with_reading:
        k["predictions"] = prediction_engine.build_rule_based(k)
        k["remedies"] = remedies_engine.build_remedies(k)
    return k, butc


def load_baseline() -> dict | None:
    if os.path.exists(BASELINE_PATH):
        with open(BASELINE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return None
