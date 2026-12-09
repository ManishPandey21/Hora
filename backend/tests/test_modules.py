"""Tests for the rectification, functional-nature, remedies and D7 modules."""

from datetime import datetime

import pytest

from app.engine import vargas, functional, remedies, rectify, kundali as kengine, constants as C
from app.models import LifeEvent


# --------------------------- D7 Saptamsha ---------------------------------- #
@pytest.mark.parametrize("lon,expected", [
    (0.0, "Aries"),      # Aries odd, part 0 -> Aries
    (29.9, "Libra"),     # Aries odd, part 6 -> Aries+6 = Libra
    (31.0, "Scorpio"),   # Taurus even, part 0 -> 7th from Taurus = Scorpio
])
def test_d7(lon, expected):
    assert C.SIGNS[vargas.d7_saptamsa_sign(lon)] == expected


def test_vargas_include_d7():
    k = kengine.build_kundali(
        name="T", birth_dt_utc=datetime(1990, 8, 20, 1, 0, 0),
        lat=28.6, lon=77.2, tz_offset_hours=5.5, place_label="Delhi",
        ayanamsa="lahiri", node_type="true",
    )
    assert "D7" in k["vargas"]
    assert set(k["vargas"].keys()) >= {"D1", "D7", "D9", "D10"}


# --------------------------- Functional nature ----------------------------- #
def test_yogakaraka_saturn_taurus():
    # Taurus Lagna: Saturn owns 9th (Cap) & 10th (Aq) -> Yogakaraka.
    f = functional.classify(1)
    assert f["Saturn"]["is_yogakaraka"] is True
    assert f["Saturn"]["nature"] == "Yogakaraka"


def test_maraka_venus_aries():
    # Aries Lagna: Venus owns 2nd (Taurus) & 7th (Libra) -> Maraka.
    f = functional.classify(0)
    assert f["Venus"]["is_maraka"] is True


def test_lagna_lord_benefic():
    # Mars (Aries lord) should be a functional benefic for Aries.
    f = functional.classify(0)
    assert f["Mars"]["nature"] in ("Benefic", "Yogakaraka")


# ------------------------------- Remedies ---------------------------------- #
def test_remedies_structure_and_separation():
    k = kengine.build_kundali(
        name="T", birth_dt_utc=datetime(1990, 8, 20, 1, 0, 0),
        lat=28.6, lon=77.2, tz_offset_hours=5.5, place_label="Delhi",
        ayanamsa="lahiri", node_type="true",
    )
    r = remedies.build_remedies(k)
    assert set(r.keys()) >= {"functional", "mantras", "daana", "gemstones", "notes"}
    rec_planets = {g["planet"] for g in r["gemstones"]["recommended"]}
    caut_planets = {g["planet"] for g in r["gemstones"]["cautions"]}
    # A planet cannot be both recommended and cautioned.
    assert rec_planets.isdisjoint(caut_planets)
    # Every recommended gem is for a functional benefic/yogakaraka.
    for g in r["gemstones"]["recommended"]:
        assert r["functional"][g["planet"]]["nature"] in ("Benefic", "Yogakaraka")


# ----------------------------- Rectification ------------------------------- #
def test_rectify_produces_scored_candidates():
    events = [
        LifeEvent(type="Marriage", date="2015-02-10"),
        LifeEvent(type="Birth of Child", date="2018-11-05"),
        LifeEvent(type="Promotion", date="2021-07-01"),
    ]
    result = rectify.rectify(
        name="T", base_local=datetime(1990, 8, 20, 6, 30, 0),
        tz_offset_hours=5.5, lat=28.6139, lon=77.2090, place_label="New Delhi",
        ayanamsa="lahiri", node_type="true",
        window_minutes=10, step_minutes=2, events=events, max_candidates=8,
    )
    cands = result["candidates"]
    assert len(cands) >= 1
    # sorted by score desc
    scores = [c["score"] for c in cands]
    assert scores == sorted(scores, reverse=True)
    assert result["best_index"] == 0
    for c in cands:
        assert "kundali" in c and c["kundali"]["lagna"]["sign"]
        assert len(c["events_fit"]) == 3
        # trimmed dasha (no pratyantar) keeps payload lean
        md0 = c["kundali"]["dasha"]["mahadashas"][0]
        assert "pratyantardashas" not in md0["antardashas"][0]
        assert 0 <= c["match_pct"] <= 100


# --------------------------- report markdown (_md) ------------------------- #
def test_md_strips_heading_markers():
    """Regression: '##'/'###' markers must be removed, not rendered literally."""
    from app import report
    html = report._md("## Reading at a glance\n\nScorpio **Lagna** with Mars.\n\n### Career\n- point one\n- point two")
    assert "##" not in html                     # no literal hash markers leak through
    assert '<h2 class="md">Reading at a glance</h2>' in html
    assert '<h3 class="md">Career</h3>' in html
    assert "<strong>Lagna</strong>" in html     # inline bold works
    assert "<li>point one</li>" in html and "<li>point two</li>" in html
