"""Varshaphal (Tajika annual chart)."""

from datetime import datetime

import pytest
import swisseph as swe

from app.engine import varshaphal as V
from app.engine.kundali import build_kundali

BIRTH = datetime(1979, 11, 21, 1, 21)


@pytest.fixture(scope="module")
def k():
    return build_kundali(name="t", birth_dt_utc=BIRTH, lat=18.671384, lon=81.193991,
                         tz_offset_hours=5.5, place_label="p", asof_utc=datetime(2026, 12, 10))


def test_hadda_table_is_complete():
    totals = {}
    for sign in V.HADDA:
        prev = 0
        for lord, end in sign:
            assert end > prev
            totals[lord] = totals.get(lord, 0) + end - prev
            prev = end
        assert prev == 30
    assert totals == {"Jupiter": 79, "Venus": 82, "Mercury": 76, "Mars": 66, "Saturn": 57}


def test_solar_return_matches_natal_sun(k):
    v = k["varshaphal"]
    natal = next(p for p in k["planets"] if p["name"] == "Sun")["longitude"]
    jd = swe.julday(2026, 11, 21, 2 + 31 / 60 + 9 / 3600)
    lon, _ = V._sun_lon(jd)
    assert abs(lon - natal) < 1e-3
    assert v["pravesh_local"].startswith("2026-11-21 08:01")
    assert v["completed_years"] == 47 and v["year_number"] == 48


def test_muntha_and_offices(k):
    v = k["varshaphal"]
    assert v["muntha"]["sign"] == "Libra"            # Scorpio + 47 signs
    assert v["muntha"]["house"] == 12                 # from a Scorpio Varsha Lagna
    off = v["panchadhikaris"]
    assert off["Janma Lagna lord"] == "Mars" and off["Muntha lord"] == "Venus"
    assert v["varsheshwara"] in off.values()


def test_year_lord_must_aspect_lagna_when_possible(k):
    v = k["varshaphal"]
    chosen = next(c for c in v["candidates"] if c["planet"] == v["varsheshwara"])
    assert chosen["aspect_to_lagna"]
    asp = [c for c in v["candidates"] if c["aspect_to_lagna"]]
    assert chosen["pancha_vargiya_bala"] == max(c["pancha_vargiya_bala"] for c in asp)


def test_pancha_vargiya_bounds_and_uchcha():
    b = V.pancha_vargiya("Sun", 10.0)                 # Sun at deep exaltation (Aries 10)
    assert b["uchcha"] == 20.0
    assert V.pancha_vargiya("Sun", 190.0)["uchcha"] == 0.0
    for lon in range(0, 360, 7):
        for p in V.SEVEN:
            x = V.pancha_vargiya(p, float(lon))
            assert 0 < x["bala"] <= 20 and x["total"] == pytest.approx(
                sum(x[c] for c in ("kshetra", "uchcha", "hadda", "drekkana", "navamsha")), abs=0.02)


def test_mudda_dasha_covers_the_year(k):
    v = k["varshaphal"]
    md = v["mudda_dasha"]
    assert md[0]["lord"] == "Venus"                   # (Jyeshtha 18 + 47 - 2) mod 9 = 0
    assert md[0]["start"] == "2026-11-21" and md[-1]["end"] == "2027-11-21"
    assert all(a["end"] == b["start"] for a, b in zip(md, md[1:]))
    assert sum(1 for m in md if m["current"]) == 1


def test_tajika_relation():
    assert V.tajika_relation("Sun", "Jupiter") == "friend"
    assert V.tajika_relation("Venus", "Saturn") == "friend"
    assert V.tajika_relation("Mars", "Mercury") == "enemy"


def test_pdf_section(k):
    from app.report import _varshaphal
    html = _varshaphal(k)
    assert "Varshaphal (Annual Chart)" in html and "Mudda Dasha" in html
    assert "<strong>" + k["varshaphal"]["varsheshwara"] + "</strong>" in html
