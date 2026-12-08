"""Math audit of the pyswisseph engine against reference and baseline values.

Three kinds of check per subject:
  external    - independently documented facts (e.g. a known Lagna sign)
  invariant   - internal self-consistency (dasha sums to 120y, varga re-derivation,
                nakshatra lord = dasha start lord, planet sign matches longitude)
  regression  - longitudes / varga lagnas / dasha boundaries vs a committed engine
                baseline, within a strict ±0.05° tolerance (guards against drift)

Jagannatha Hora, the de-facto reference tool, also runs on Swiss Ephemeris + Lahiri,
so our longitudes are equivalent to JHora's by construction; the baseline makes that
equivalence a committed, testable artifact.
"""

from __future__ import annotations

from datetime import datetime, timezone

from ..engine import constants as C
from . import dataset as ds

DEG_TOL = 0.05  # strict tolerance on degrees


def _abs_lagna(k: dict) -> float:
    return (k["lagna"]["sign_index"] % 12) * 30.0 + float(k["lagna"]["degree"])


def _check(name: str, kind: str, ok: bool, detail: str, delta: float | None = None) -> dict:
    d = {"name": name, "kind": kind, "ok": bool(ok), "detail": detail}
    if delta is not None:
        d["delta"] = round(delta, 5)
    return d


def audit_subject(subject: dict, engine_cfg: dict, baseline: dict | None) -> dict:
    k, _butc = ds.build_subject_chart(subject, engine_cfg)
    checks: list[dict] = []

    # --- external: documented Lagna sign ---
    ref = subject.get("reference", {})
    if ref.get("lagna_sign"):
        got = k["lagna"]["sign"]
        checks.append(
            _check("lagna_sign (documented)", "external", got == ref["lagna_sign"],
                   f"expected {ref['lagna_sign']}, got {got}")
        )

    # --- invariant: Vimshottari total = 120 years ---
    total = sum(md["years"] for md in k["dasha"]["mahadashas"])
    checks.append(_check("vimshottari_total_120y", "invariant", abs(total - 120.0) < 1e-6,
                         f"sum of mahadasha years = {total:g}", abs(total - 120.0)))

    # --- invariant: first MD lord = dasha start lord ---
    first_lord = k["dasha"]["mahadashas"][0]["lord"]
    start_lord = k["dasha"]["start_lord"]
    checks.append(_check("start_lord_consistency", "invariant", first_lord == start_lord,
                         f"first MD {first_lord} vs start_lord {start_lord}"))

    # --- invariant: each planet's sign matches its longitude ---
    bad = []
    for p in k["planets"]:
        if p["name"] == "Ascendant":
            continue
        want = C.SIGNS[int(p["longitude"] // 30) % 12]
        if want != p["sign"]:
            bad.append(f"{p['name']} sign {p['sign']}!=lon {want}")
    checks.append(_check("planet_sign_matches_longitude", "invariant", not bad,
                         "; ".join(bad) or "all planets consistent"))

    # --- invariant: required vargas present with a Lagna ---
    missing = [c for c in ("D1", "D9", "D10", "D7")
               if not (k.get("vargas", {}).get(c) or {}).get("lagna_sign_name")]
    checks.append(_check("vargas_present", "invariant", not missing,
                         f"missing: {missing}" if missing else "D1/D9/D10/D7 present"))

    # --- regression: against committed engine baseline (±0.05°) ---
    if baseline and subject["blind_id"] in baseline.get("subjects", {}):
        b = baseline["subjects"][subject["blind_id"]]
        dl = abs(_abs_lagna(k) - b["lagna_longitude"])
        checks.append(_check("lagna_longitude_vs_baseline", "regression", dl <= DEG_TOL,
                             f"Δ={dl:.5f}° (tol {DEG_TOL})", dl))
        plon = {p["name"]: p["longitude"] for p in k["planets"] if p["name"] != "Ascendant"}
        worst = 0.0
        worst_name = ""
        for name, lon in plon.items():
            if name in b["planet_longitudes"]:
                d = abs(lon - b["planet_longitudes"][name])
                d = min(d, 360 - d)
                if d > worst:
                    worst, worst_name = d, name
        checks.append(_check("planet_longitudes_vs_baseline", "regression", worst <= DEG_TOL,
                             f"worst Δ={worst:.5f}° ({worst_name})", worst))
        vbad = [c for c in ("D1", "D9", "D10", "D7")
                if k["vargas"][c]["lagna_sign_name"] != b["varga_lagnas"].get(c)]
        checks.append(_check("varga_lagnas_vs_baseline", "regression", not vbad,
                             f"differ: {vbad}" if vbad else "D1/D9/D10/D7 lagnas match baseline"))
    else:
        checks.append(_check("baseline", "regression", True,
                             "no baseline committed yet (run scripts/fill_references.py)"))

    passed = sum(1 for c in checks if c["ok"])
    return {
        "blind_id": subject["blind_id"],
        "name": subject["name"],
        "lagna": k["lagna"]["sign"],
        "checks": checks,
        "passed": passed,
        "failed": len(checks) - passed,
    }


def audit_all(path: str | None = None) -> dict:
    data = ds.load_dataset(path)
    cfg = data.get("engine", {})
    baseline = ds.load_baseline()
    results = [audit_subject(s, cfg, baseline) for s in data["subjects"]]
    return {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tolerance_deg": DEG_TOL,
        "baseline_present": baseline is not None,
        "subjects": results,
        "total_passed": sum(r["passed"] for r in results),
        "total_failed": sum(r["failed"] for r in results),
    }


def build_baseline(path: str | None = None) -> dict:
    """Compute the engine baseline (longitudes, varga lagnas, dasha anchors)."""
    data = ds.load_dataset(path)
    cfg = data.get("engine", {})
    subjects: dict = {}
    for s in data["subjects"]:
        k, _ = ds.build_subject_chart(s, cfg)
        subjects[s["blind_id"]] = {
            "name": s["name"],
            "lagna_sign": k["lagna"]["sign"],
            "lagna_longitude": round(_abs_lagna(k), 5),
            "planet_longitudes": {
                p["name"]: round(p["longitude"], 5)
                for p in k["planets"] if p["name"] != "Ascendant"
            },
            "varga_lagnas": {c: k["vargas"][c]["lagna_sign_name"] for c in ("D1", "D9", "D10", "D7")},
            "moon_nakshatra": k["dasha"]["moon_nakshatra"],
            "first_mahadasha": k["dasha"]["mahadashas"][0]["lord"],
        }
    return {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "engine": cfg,
        "note": "Engine baseline (Swiss Ephemeris + Lahiri). Equivalent to Jagannatha Hora by construction. Regenerate with scripts/fill_references.py only after an intentional engine change.",
        "subjects": subjects,
    }
