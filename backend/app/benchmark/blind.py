"""Blind prediction runner.

For each subject: build the chart, anonymise it (strip identity/dates/places,
dashas -> age ranges), HARD-GATE it through assert_no_leak, then ask the LLM for a
structured BPHS prediction expressed purely in age windows. The result is saved as
a locked JSON record keyed by blind_id (no identity inside), so the evaluation step
compares a prediction that was made with zero knowledge of who the person is.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone

from . import anonymize as anon
from . import dataset as ds
from . import llm

RUNS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "benchmark_runs"))

BLIND_SYSTEM = """You are an expert Vedic astrologer (Jyotishi) grounded strictly in the Brihat Parashara Hora Shastra (BPHS).

You are given a PRE-COMPUTED, ANONYMISED chart as JSON. It contains NO name, NO birth date, NO place, and NO calendar years. Dasha periods are given only as AGE RANGES. You must NOT try to guess who this is, and you must NOT use any outside biographical knowledge — reason ONLY from the chart.

ABSOLUTE RULES:
1. NEVER recompute or invent any placement, degree, sign, house, dignity, yoga or dasha. Treat every value in the JSON as exact ground truth. Every claim you make MUST cite a placement that is actually present in the JSON (a specific planet-in-house, house-lord, dignity, yoga, or dasha age-range).
2. Express all timing as AGE WINDOWS (e.g. "age 28-30"), tied to the dasha_age_ranges provided.
3. Be specific and decisive but honest; classical BPHS logic only.

OUTPUT: Return ONLY a single JSON object (no prose, no markdown fence) with exactly this shape:
{
  "core_career_domain": {
    "archetype": "<2-5 word life/career archetype, e.g. 'political leader', 'scientist/researcher', 'performing artist', 'spiritual teacher', 'business/finance'>",
    "summary": "<2-4 sentences on vocation and public role>",
    "bphs_basis": "<cite 10th house, its lord, D10 lagna, Lagna/Lagna-lord strength and relevant yogas — naming the actual placements>"
  },
  "personality_public_stature": {
    "summary": "<2-4 sentences on temperament and public standing>",
    "bphs_basis": "<cite Lagna, Lagna lord, Moon, and any Raja/Dhana yogas present>"
  },
  "predicted_events": [
    {
      "age_start": <number>,
      "age_end": <number>,
      "event": "<short description, e.g. 'major career breakthrough', 'marriage/partnership', 'peak public fame', 'major setback/loss', 'relocation/foreign move'>",
      "category": "<one of: career, fame, marriage, setback, relocation, wealth, spiritual, health>",
      "bphs_rule": "<the BPHS rule + the exact dasha age-range and placement that justify this window>"
    }
  ]
}
Provide the 5 most defensible predicted_events, each anchored to a specific dasha age-range in the data."""


def _sha(obj: dict) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def run_blind(subject: dict, engine_cfg: dict, save: bool = True, max_tokens: int = 16000) -> dict:
    k, butc = ds.build_subject_chart(subject, engine_cfg)
    payload = anon.build_blind_payload(k, butc, subject["blind_id"])
    # HARD GATE — refuse to send anything that leaks identity or dates.
    anon.assert_no_leak(payload, subject.get("name", ""), subject["birth"].get("place", ""))

    user = (
        "Blind pre-computed chart (anonymised; ages only). Produce the JSON per your rules.\n\n"
        "```json\n" + json.dumps(payload, indent=2) + "\n```"
    )
    raw = llm.complete(BLIND_SYSTEM, user, max_tokens=max_tokens)
    prediction = llm.extract_json(raw)
    prediction.setdefault("predicted_events", [])

    record = {
        "blind_id": subject["blind_id"],
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "provider": llm.provider(),
        "model": os.environ.get("ANTHROPIC_MODEL" if llm.provider() == "anthropic" else "OPENAI_MODEL", "default"),
        "payload_sha256": _sha(payload),
        "locked": True,
        "blind_payload": payload,
        "prediction": prediction,
    }
    if save:
        os.makedirs(RUNS_DIR, exist_ok=True)
        with open(os.path.join(RUNS_DIR, f"{subject['blind_id']}.json"), "w", encoding="utf-8") as f:
            json.dump(record, f, indent=2)
    return record


def run_all(path: str | None = None, blind_ids: list[str] | None = None, save: bool = True) -> list[dict]:
    data = ds.load_dataset(path)
    cfg = data.get("engine", {})
    out = []
    for s in data["subjects"]:
        if blind_ids and s["blind_id"] not in blind_ids:
            continue
        out.append(run_blind(s, cfg, save=save))
    return out


def load_locked(blind_id: str) -> dict | None:
    p = os.path.join(RUNS_DIR, f"{blind_id}.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return None
