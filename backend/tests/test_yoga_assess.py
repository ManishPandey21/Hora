"""Yoga assessment: strength, bands, season, buckets, dosha cancellations."""

from datetime import datetime

import pytest

from app.engine import core, yogas
from app.engine import yoga_assess as Y
from app.engine.kundali import build_kundali


def _p(name, status="Neutral's Sign", d9="Neutral's Sign", combust=False):
    return {"name": name, "dignity": {"status": status}, "d9_dignity": d9, "combust": combust}


def test_score_planet_extremes():
    assert Y.score_planet(_p("Jupiter", "Exalted", "Exalted"), 150, 8, bhanga=False) == pytest.approx(80)
    # 100% Shadbala -> 20; neutral D1 10; neutral D9 7.5; 4 bindus 7.5
    assert Y.score_planet(_p("Venus"), 100, 4, bhanga=False) == pytest.approx(45)
    deb = _p("Moon", "Debilitated", "Neutral's Sign")
    assert Y.score_planet(deb, 0, 0, bhanga=True) - Y.score_planet(deb, 0, 0, bhanga=False) == pytest.approx(8)
    # combust costs 10, never below 0
    assert Y.score_planet(_p("Mercury", combust=True), 100, 4, False) == pytest.approx(35)
    assert Y.score_planet(_p("Mercury", "Debilitated", "Debilitated", True), 0, 0, False) == 0


def test_closeness_and_bands():
    assert Y.closeness_points(3) == 20 and Y.closeness_points(6) == 20
    assert Y.closeness_points(18) == pytest.approx(10) and Y.closeness_points(30) == 0
    assert [Y.band(s) for s in (67, 66, 34, 33)] == ["Full", "Half", "Half", "Quarter"]


def test_baadhaka():
    assert Y.baadhaka(7) == "Moon"        # fixed Scorpio -> 9th lord
    assert Y.baadhaka(0) == "Saturn"      # movable Aries -> 11th (Aquarius)
    assert Y.baadhaka(2) == "Jupiter"     # dual Gemini -> 7th (Sagittarius)


def _pos():
    jd = core.julian_day_ut(1979, 11, 21, 1.35)
    return core.compute_planets(jd)


def test_kemadruma_bhanga_reported():
    pos = _pos()
    # Isolate the Moon in Aries (0): nobody in Pi/Ar/Ta except Sun and nodes.
    places = {"Moon": 0, "Sun": 1, "Mars": 3, "Mercury": 4, "Jupiter": 5, "Venus": 6,
              "Saturn": 8, "Rahu": 9, "Ketu": 3}
    for n, s in places.items():
        pos[n].sign_index = s
    k = yogas.detect_kemadruma(pos, 2)            # Mars in Cancer = 4th from Moon
    assert k and k["present"] and k["dosha_cancelled"]
    assert any("Mars" in r for r in k["cancel_reasons"])
    # Off every kendra of the Moon (Ar) and of the Gemini Lagna; Jupiter in Aq
    # does not aspect Aries.
    for n, s in {"Mars": 4, "Venus": 7, "Saturn": 10, "Jupiter": 10}.items():
        pos[n].sign_index = s
    k2 = yogas.detect_kemadruma(pos, 2)
    assert k2 and k2["present"] and not k2["dosha_cancelled"]


def test_mangal_cancelled_in_own_sign():
    pos = _pos()
    pos["Mars"].sign_index = 0
    pos["Jupiter"].sign_index = 5
    m = yogas.detect_mangal_dosha(pos, 0)          # Mars in the 1st, in Aries
    assert m["present"] and m["dosha_cancelled"]
    assert "own" in " ".join(m["cancel_reasons"]).lower()


@pytest.fixture(scope="module")
def k():
    return build_kundali(name="t", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.671384,
                         lon=81.193991, tz_offset_hours=5.5, place_label="p",
                         asof_utc=datetime(2026, 12, 11))


def test_user_chart_buckets(k):
    a = k["yoga_assessment"]
    active = a["yogas"]["active_now"]
    names = [(y["name"], tuple(y["planets"])) for y in active]
    assert ("Gajakesari Yoga", ("Jupiter", "Moon")) in names
    assert ("Neecha Bhanga (Moon)", ("Moon",)) in names
    assert [y["score"] for y in active] == sorted((y["score"] for y in active), reverse=True)
    gk = next(y for y in active if y["name"] == "Gajakesari Yoga")
    assert "Mahadasha (Moon)" in gk["active_levels"] and "Pratyantardasha (Jupiter)" in gk["active_levels"]
    waiting = a["yogas"]["strong_awaiting"] + a["yogas"]["softened_awaiting"]
    sm = next(y for y in waiting if set(y["planets"]) == {"Sun", "Mars"})
    assert sm["season"]["md"] == "Mars" and sm["season"]["ad"] == "Sun" and sm["season"]["pair"]
    ba = next(y for y in a["yogas"]["softened_awaiting"] if y["name"] == "Budha-Aditya Yoga")
    assert any("combust" in r for r in ba["reasons"])
    assert a["doshas"]["to_note"] == [] and a["doshas"]["cancelled"] == []


def test_user_chart_badges_and_scores(k):
    a = k["yoga_assessment"]
    every = [y for b in a["yogas"].values() for y in b]
    for y in every:
        assert 0 <= y["score"] <= 100 and y["band"] in ("Full", "Half", "Quarter")
        for p in y["planets"]:
            assert y["badges"][p]
    gk = next(y for y in every if y["name"] == "Gajakesari Yoga")
    assert "Baadhaka" in gk["badges"]["Moon"] and "Maraka" in gk["badges"]["Jupiter"]
