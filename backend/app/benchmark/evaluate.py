"""Automated unmasking & ground-truth scorecard.

After a blind prediction is locked, this step reveals the real identity and scores
the prediction on three 0-100 metrics:

  Domain Match    - did the blind reading identify the right career/life archetype?
  Timing Accuracy - do predicted age windows align with real milestones (±1 year)?
  BPHS Grounding  - does every cited rule reference a placement actually present in
                    the chart JSON (zero hallucinated placements)?

Scoring is deterministic (no key needed). A keyword map turns an archetype into
canonical domain tags; grounding is checked by extracting placement claims
(planet-in-house, planet-in-sign, dignity, yoga) from the cited rules and verifying
them against the blind payload.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from . import anonymize as anon
from . import blind as blind_mod
from . import dataset as ds

PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio",
         "Sagittarius", "Capricorn", "Aquarius", "Pisces"]

# canonical domain tag -> keyword stems
TAG_KEYWORDS = {
    "politics": ["politic", "statesman", "stateswoman", "president", "prime minister", "minister",
                 "govern", "public office", "head of state", "leader of", "ruler", "power"],
    "law": ["law", "legal", "advocate", "barrister", "jurist", "court"],
    "science": ["scien", "physic", "research", "academ", "scholar", "invent", "mathemat", "intellect"],
    "arts": ["art", "actor", "acting", "actress", "film", "cinema", "entertain", "performer",
             "performing", "star", "stardom", "musician", "singer", "celebrity", "beauty", "glamour"],
    "spirituality": ["spiritual", "monk", "monastic", "religi", "philosoph", "guru", "saint",
                     "sage", "teacher", "preacher", "renunci", "dharma", "yogi"],
    "activism": ["activ", "reform", "social change", "movement", "non-violent", "nonviolent"],
    "business": ["business", "finance", "entrepreneur", "commerce", "trade", "merchant", "wealth"],
    "public-leadership": ["leader", "leadership", "public", "mass", "orator", "influence"],
}

# milestone type -> acceptable predicted categories
TYPE_TO_CATEGORIES = {
    "Career Rise": {"career", "wealth", "fame"},
    "Peak Fame": {"fame", "career"},
    "Achievement": {"career", "fame", "wealth", "spiritual"},
    "Marriage": {"marriage"},
    "Relocation": {"relocation"},
    "Major Setback": {"setback", "health"},
}


# ------------------------------ domain match ------------------------------- #
def _infer_tags(text: str) -> set[str]:
    t = text.lower()
    return {tag for tag, kws in TAG_KEYWORDS.items() if any(kw in t for kw in kws)}


def score_domain(prediction: dict, subject: dict) -> dict:
    cd = prediction.get("core_career_domain", {}) or {}
    blob = " ".join([cd.get("archetype", ""), cd.get("summary", ""),
                     (prediction.get("personality_public_stature", {}) or {}).get("summary", "")])
    predicted = _infer_tags(blob)
    actual = set(subject.get("domain_tags", []))
    hits = predicted & actual
    # primary archetype credit (60) + tag overlap credit (40)
    primary = 60 if hits else 0
    overlap = round(40 * (len(hits) / max(1, len(actual))))
    score = min(100, primary + overlap)
    return {
        "score": score,
        "predicted_archetype": cd.get("archetype", ""),
        "predicted_tags": sorted(predicted),
        "actual_tags": sorted(actual),
        "matched_tags": sorted(hits),
    }


# ----------------------------- timing accuracy ----------------------------- #
def score_timing(prediction: dict, subject: dict, birth_dt: datetime, tol: float = 1.0) -> dict:
    events = prediction.get("predicted_events", []) or []
    windows = [(float(e.get("age_start", -99)), float(e.get("age_end", -99)),
                (e.get("category") or "").lower(), e.get("event", "")) for e in events]
    rows = []
    matched = 0
    for m in subject.get("milestones", []):
        age = anon.relative_age(m["date"], birth_dt)
        hit = None
        for (a0, a1, cat, desc) in windows:
            if a0 - tol <= age <= a1 + tol:
                cat_ok = cat in TYPE_TO_CATEGORIES.get(m["type"], set()) if cat else False
                hit = {"age": age, "window": f"{a0:.1f}-{a1:.1f}", "event": desc,
                       "category_match": cat_ok}
                break
        if hit:
            matched += 1
        rows.append({"milestone": m["label"], "type": m["type"], "age": round(age, 1),
                     "matched": bool(hit), **({"by": hit} if hit else {})})
    total = len(subject.get("milestones", []))
    return {
        "score": round(100 * matched / total) if total else 0,
        "matched": matched, "total": total, "tolerance_years": tol, "rows": rows,
    }


# ----------------------------- BPHS grounding ------------------------------ #
def _chart_maps(payload: dict) -> dict:
    house = {p["planet"]: p["house"] for p in payload["planets"]}
    sign = {p["planet"]: p["sign"] for p in payload["planets"]}
    dignity = {p["planet"]: (p.get("dignity") or "") for p in payload["planets"]}
    retro = {p["planet"]: p.get("retrograde", False) for p in payload["planets"]}
    combust = {p["planet"]: p.get("combust", False) for p in payload["planets"]}
    yogas = {y["name"].lower() for y in payload.get("yogas", [])}
    return {"house": house, "sign": sign, "dignity": dignity, "retro": retro,
            "combust": combust, "yogas": yogas}


_PLANET_ALT = "|".join(PLANETS)
_SIGN_ALT = "|".join(SIGNS)
_RE_HOUSE = re.compile(rf"\b({_PLANET_ALT})\b[^.;,]{{0,30}}?\bin\b[^.;,]{{0,12}}?\b(\d{{1,2}})(?:st|nd|rd|th)\b", re.I)
# cardinal form: "<Planet> ... house 10"
_RE_HOUSE_CARD = re.compile(rf"\b({_PLANET_ALT})\b[^.;,]{{0,30}}?\bhouse\s+(\d{{1,2}})\b", re.I)
_RE_SIGN = re.compile(rf"\b({_PLANET_ALT})\b[^.;,]{{0,20}}?\bin\b\s+({_SIGN_ALT})\b", re.I)
_RE_DIGNITY = re.compile(rf"\b({_PLANET_ALT})\b[^.;,]{{0,24}}?\b(exalt|debilitat|retrograde|combust)", re.I)


def _norm_planet(p: str) -> str:
    return p.capitalize()


def check_grounding(prediction: dict, payload: dict) -> dict:
    maps = _chart_maps(payload)
    claims: list[dict] = []

    def verify(text: str):
        seen_house: set[tuple[str, int]] = set()
        for rx in (_RE_HOUSE, _RE_HOUSE_CARD):
            for m in rx.finditer(text):
                pl, h = _norm_planet(m.group(1)), int(m.group(2))
                if pl in maps["house"] and (pl, h) not in seen_house:
                    seen_house.add((pl, h))
                    ok = maps["house"][pl] == h
                    claims.append({"claim": f"{pl} in house {h}", "ok": ok,
                                   "actual": f"house {maps['house'][pl]}"})
        for m in _RE_SIGN.finditer(text):
            pl, sg = _norm_planet(m.group(1)), m.group(2).capitalize()
            if pl in maps["sign"]:
                ok = maps["sign"][pl] == sg
                claims.append({"claim": f"{pl} in {sg}", "ok": ok, "actual": maps["sign"][pl]})
        for m in _RE_DIGNITY.finditer(text):
            pl, state = _norm_planet(m.group(1)), m.group(2).lower()
            if pl in maps["dignity"]:
                dg = maps["dignity"][pl].lower()
                if state.startswith("exalt"):
                    ok = "exalt" in dg
                elif state.startswith("debilitat"):
                    ok = "debilitat" in dg
                elif state == "retrograde":
                    ok = maps["retro"].get(pl, False)
                else:
                    ok = maps["combust"].get(pl, False)
                claims.append({"claim": f"{pl} {state}", "ok": ok,
                               "actual": maps["dignity"][pl] or "(no special dignity)"})

    texts = []
    cd = prediction.get("core_career_domain", {}) or {}
    pp = prediction.get("personality_public_stature", {}) or {}
    texts += [cd.get("bphs_basis", ""), pp.get("bphs_basis", "")]
    texts += [e.get("bphs_rule", "") for e in prediction.get("predicted_events", []) or []]
    for t in texts:
        if t:
            verify(t)

    total = len(claims)
    correct = sum(1 for c in claims if c["ok"])
    hallucinations = [c for c in claims if not c["ok"]]
    if total == 0:
        score = 50
    else:
        score = round(100 * correct / total)
    return {
        "score": score, "verifiable_claims": total, "correct": correct,
        "hallucinations": hallucinations,
        "note": "no verifiable placement claims extracted" if total == 0 else "",
    }


# ------------------------------ orchestration ------------------------------ #
def evaluate_subject(subject: dict, engine_cfg: dict, locked: dict) -> dict:
    _k, butc = ds.build_subject_chart(subject, engine_cfg)
    prediction = locked["prediction"]
    payload = locked["blind_payload"]
    dom = score_domain(prediction, subject)
    tim = score_timing(prediction, subject, butc)
    grd = check_grounding(prediction, payload)
    overall = round(0.35 * dom["score"] + 0.40 * tim["score"] + 0.25 * grd["score"])
    return {
        "blind_id": subject["blind_id"],
        "name": subject["name"],
        "actual_domain": subject["domain"],
        "scores": {"domain": dom["score"], "timing": tim["score"],
                   "grounding": grd["score"], "overall": overall},
        "domain": dom, "timing": tim, "grounding": grd,
        "prediction": prediction,
        "payload_sha256": locked.get("payload_sha256"),
        "model": locked.get("model"),
    }


def evaluate_all(path: str | None = None) -> dict:
    data = ds.load_dataset(path)
    cfg = data.get("engine", {})
    results = []
    missing = []
    for s in data["subjects"]:
        locked = blind_mod.load_locked(s["blind_id"])
        if not locked:
            missing.append(s["blind_id"])
            continue
        results.append(evaluate_subject(s, cfg, locked))
    agg = {"domain": 0, "timing": 0, "grounding": 0, "overall": 0}
    if results:
        for key in agg:
            agg[key] = round(sum(r["scores"][key] for r in results) / len(results))
    return {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "evaluated": len(results),
        "missing_locked_runs": missing,
        "averages": agg,
        "subjects": results,
    }
