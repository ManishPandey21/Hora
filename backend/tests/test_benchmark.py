"""Tests for the Blind Validation & Benchmarking module.

No network / LLM is used: the blind runner is exercised with a hand-built
prediction, and scoring/grounding/anonymisation are checked deterministically.
"""

from datetime import datetime

import pytest

from app.benchmark import anonymize as anon
from app.benchmark import audit as audit_mod
from app.benchmark import dataset as ds
from app.benchmark import evaluate as ev


# ------------------------------ anonymiser --------------------------------- #
def test_relative_age_and_ranges():
    birth = datetime(1990, 1, 1)
    assert anon.relative_age("2012-01-01", birth) == pytest.approx(22.0, abs=0.1)
    mds = [{
        "lord": "Jupiter", "start": "2012-05-01", "end": "2016-05-01", "years": 16,
        "antardashas": [
            {"lord": "Saturn", "start": "2012-05-01", "end": "2014-11-01"},
            {"lord": "Mercury", "start": "2014-11-01", "end": "2016-05-01"},
        ],
    }]
    ranges = anon.dashas_to_age_ranges(mds, birth)
    assert ranges[0]["mahadasha"] == "Jupiter" and ranges[0]["antardasha"] == "Saturn"
    assert "Age" in ranges[0]["label"] and "Jupiter" in ranges[0]["label"]
    assert ranges[0]["age_start"] == pytest.approx(22.3, abs=0.2)


def test_blind_payload_has_no_identity_or_dates():
    data = ds.load_dataset()
    s = data["subjects"][0]
    k, butc = ds.build_subject_chart(s, data["engine"])
    bp = anon.build_blind_payload(k, butc, s["blind_id"])
    # hard gate must pass
    anon.assert_no_leak(bp, s["name"], s["birth"]["place"])
    # explicit: no 4-digit year anywhere, no name/place tokens, no lat/lon/meta
    assert not anon.find_leaks(bp, anon.leak_terms(s["name"], s["birth"]["place"]))
    assert "meta" not in bp and "birth" not in bp
    assert bp["blind_id"] == "Subject_A"


def test_leak_gate_catches_a_year_and_name():
    with pytest.raises(AssertionError):
        anon.assert_no_leak({"note": "born in 1869"}, "Gandhi", "Porbandar")
    with pytest.raises(AssertionError):
        anon.assert_no_leak({"who": "gandhi was here"}, "Gandhi", "Porbandar")


# -------------------------------- audit ------------------------------------ #
def test_audit_all_passes_with_baseline():
    res = audit_mod.audit_all()
    assert res["baseline_present"] is True
    assert res["total_failed"] == 0
    # Gandhi's documented Libra Lagna must be asserted as an external check
    a = next(r for r in res["subjects"] if r["blind_id"] == "Subject_A")
    assert a["lagna"] == "Libra"
    assert any(c["name"].startswith("lagna_sign") and c["kind"] == "external" and c["ok"]
               for c in a["checks"])


# ------------------------------- scoring ----------------------------------- #
def _payload_for(blind_id="Subject_A"):
    data = ds.load_dataset()
    s = next(x for x in data["subjects"] if x["blind_id"] == blind_id)
    k, butc = ds.build_subject_chart(s, data["engine"])
    return s, anon.build_blind_payload(k, butc, s["blind_id"]), butc


def test_grounding_detects_true_and_hallucinated_placements():
    s, payload, _ = _payload_for("Subject_A")
    # Gandhi: find a real placement from the payload to cite truthfully
    sun = next(p for p in payload["planets"] if p["planet"] == "Sun")
    true_claim = f"Sun in house {sun['house']} drives the vocation."
    false_claim = "Mars in house 99 gives aggression."  # impossible -> but house 99 won't match
    # use a concrete wrong house (not Mars's real one)
    mars = next(p for p in payload["planets"] if p["planet"] == "Mars")
    wrong_house = 1 if mars["house"] != 1 else 2
    false_claim = f"Mars in house {wrong_house} gives aggression."
    prediction = {
        "core_career_domain": {"bphs_basis": true_claim},
        "personality_public_stature": {"bphs_basis": false_claim},
        "predicted_events": [],
    }
    grd = ev.check_grounding(prediction, payload)
    assert grd["verifiable_claims"] == 2
    assert grd["correct"] == 1
    assert any(not h["ok"] for h in grd["hallucinations"])
    assert grd["score"] == 50  # 1 of 2 correct


def test_timing_matches_within_tolerance():
    s, _payload, butc = _payload_for("Subject_A")
    # Gandhi "called to the bar" ~ age 21.7; a window 21-23 should match within ±1
    prediction = {"predicted_events": [
        {"age_start": 21, "age_end": 23, "event": "career start", "category": "career"},
    ]}
    tim = ev.score_timing(prediction, s, butc)
    assert tim["matched"] >= 1
    assert 0 <= tim["score"] <= 100


def test_domain_match_rewards_correct_archetype():
    s, _payload, _ = _payload_for("Subject_A")  # politics
    good = {"core_career_domain": {"archetype": "political leader", "summary": "governance and public office"},
            "personality_public_stature": {"summary": "a mass leader"}}
    bad = {"core_career_domain": {"archetype": "software engineer", "summary": "writes code"},
           "personality_public_stature": {"summary": "quiet coder"}}
    assert ev.score_domain(good, s)["score"] > ev.score_domain(bad, s)["score"]
