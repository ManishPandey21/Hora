"""Prashna (horary): chart at the moment of the question, Arudha Lagna, Panchang
at the moment, and the Moon's Tajika aspects (Ithasala / Isharafa)."""
from datetime import datetime

import pytest

from app.engine import prashna as Q
from app.engine.jaimini import arudha


def P(name, lon, speed):
    return {"name": name, "longitude": lon, "speed": speed}


def test_deeptamsha_orbs():
    assert Q.DEEPTAMSHA == {"Sun": 15, "Moon": 12, "Mars": 8, "Mercury": 7, "Jupiter": 9, "Venus": 7, "Saturn": 9}


def test_applying_sextile_is_ithasala():
    # Moon 10°, Saturn 72°: 62° apart; the faster Moon closes the 2° gap to an exact sextile.
    a = Q.moon_aspects(P("Moon", 10, 13.2), [P("Saturn", 72, 0.03)])
    assert a == [{"planet": "Saturn", "aspect": "sextile", "angle": 60, "orb": 2.0, "allowed_orb": 10.5,
                  "state": "ithasala", "hours_to_exact": 3.6}]          # 2° at 13.17°/day


def test_separating_aspect_has_no_time_to_exact():
    a = Q.moon_aspects(P("Moon", 10, 13.2), [P("Jupiter", 66, 0.1)])
    assert a[0]["hours_to_exact"] is None


def test_separating_sextile_is_isharafa():
    a = Q.moon_aspects(P("Moon", 10, 13.2), [P("Jupiter", 66, 0.1)])
    assert a[0]["aspect"] == "sextile" and a[0]["state"] == "isharafa" and a[0]["orb"] == 4.0


def test_trine_on_the_far_side_and_opposition():
    # Moon 300°, Mars 60°: Mars is 120° ahead (via 360) -> trine; Moon at 182° vs Venus 0° -> opposition.
    a = Q.moon_aspects(P("Moon", 300, 12.0), [P("Mars", 61, 0.7)])
    assert a[0]["aspect"] == "trine" and a[0]["orb"] == 1.0 and a[0]["state"] == "ithasala"
    a = Q.moon_aspects(P("Moon", 182, 12.0), [P("Venus", 0, 1.2)])
    assert a[0]["aspect"] == "opposition" and a[0]["state"] == "isharafa"


def test_out_of_orb_and_nodes_are_ignored():
    assert Q.moon_aspects(P("Moon", 10, 13), [P("Mercury", 81, 1.0)]) == []          # 71°, orb 9.5
    assert Q.moon_aspects(P("Moon", 10, 13), [P("Rahu", 10, -0.05)]) == []


def test_retrograde_planet_closing_on_the_moon_is_ithasala():
    # Mercury retrograde 3° ahead of the Moon: both motions close the gap -> applying conjunction.
    a = Q.moon_aspects(P("Moon", 100, 11.8), [P("Mercury", 103, -0.5)])
    assert a[0]["aspect"] == "conjunction" and a[0]["state"] == "ithasala"


@pytest.fixture(scope="module")
def q():
    return Q.compute_prashna(at_utc=datetime(2026, 12, 14, 6, 30), lat=28.6139, lon=77.2090, tz=5.5)


def test_prashna_chart(q):
    assert q["moment_local"] == "2026-12-14T12:00:00"
    lagna = q["lagna"]
    lord = next(p for p in q["planets"] if p["name"] == lagna["lord"])
    assert q["arudha_lagna"]["sign_index"] == arudha(lagna["sign_index"], lord["sign_index"])
    assert len(q["house_lords"]) == 12
    assert q["navamsa"]["lagna_sign_index"] in range(12) and len(q["navamsa"]["planets"]) == 9
    assert {p["name"] for p in q["planets"]} >= {"Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"}


def test_prashna_panchang_at_the_moment(q):
    now = q["panchang"]
    assert now["weekday"] == "Monday"
    for limb in ("tithi", "nakshatra", "yoga", "karana"):
        assert now[limb]["end"] > q["moment_local"]
    assert now["hora_lord"] in {"Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"}
    assert now["choghadiya"]["name"]


def test_prashna_moon_next_sign(q):
    nxt = q["moon"]["next_sign_change"]
    assert nxt["at"] > q["moment_local"]
    assert nxt["sign_index"] == (q["moon"]["sign_index"] + 1) % 12


def test_before_sunrise_uses_the_previous_vedic_day():
    q = Q.compute_prashna(at_utc=datetime(2026, 12, 13, 23, 0), lat=28.6139, lon=77.2090, tz=5.5)   # 04:30 IST Mon
    assert q["panchang"]["weekday"] == "Sunday"       # Vedic day still Sunday until sunrise


def test_no_personal_fields():
    q = Q.compute_prashna(at_utc=datetime(2026, 12, 14, 6, 30), lat=28.6, lon=77.2, tz=5.5)
    assert not {"name", "birth_utc", "question"} & set(q) and "name" not in q["meta"]


# ------------------------------------------------------------------ API
from fastapi import HTTPException  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from app import main  # noqa: E402
from app.models import PrashnaRequest  # noqa: E402

BASE = {"latitude": 28.6139, "longitude": 77.2090, "tz_offset_hours": 5.5, "place_label": "New Delhi"}


def test_prashna_endpoint_at_a_given_time():
    r = main.prashna(PrashnaRequest(**BASE, at_utc="2026-12-14T06:30:00Z", lang="hi"))
    assert r["moment_local"] == "2026-12-14T12:00:00" and r["meta"]["lang"] == "hi" and r["meta"]["place"] == "New Delhi"


def test_prashna_endpoint_defaults_to_now():
    r = main.prashna(PrashnaRequest(**BASE))
    now = datetime.utcnow()
    got = datetime.fromisoformat(r["moment_utc"].rstrip("Z"))
    assert abs((got - now).total_seconds()) < 120


@pytest.mark.parametrize("body", [
    {"at_utc": "2026-12-14 06:30"}, {"at_utc": "2026-12-14T06:30:00+05:30"}, {"at_utc": "1500-01-01T00:00:00Z"},
    {"latitude": 70}, {"lang": "xx"}, {"question": "Will I get the job?"},
])
def test_prashna_rejects_bad_input(body):
    with pytest.raises(ValidationError):
        PrashnaRequest(**{**BASE, **body})


def test_prashna_engine_value_error_is_422(monkeypatch):
    def polar(**kw):
        raise ValueError("the sun does not rise and set here on this date (polar day or night)")
    monkeypatch.setattr(main.prashna_engine, "compute_prashna", polar)
    with pytest.raises(HTTPException) as e:
        main.prashna(PrashnaRequest(**BASE))
    assert e.value.status_code == 422
