"""Gochar (transits) with Vedha and Ashtakavarga."""

from datetime import datetime

import pytest

from app.engine import gochar as G
from app.engine import core
from app.engine.kundali import build_kundali


@pytest.fixture(scope="module")
def k():
    return build_kundali(name="t", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.671384,
                         lon=81.193991, tz_offset_hours=5.5, place_label="p",
                         asof_utc=datetime(2026, 12, 10))


def test_tables_are_consistent():
    for p, fav in G.FAVOURABLE.items():
        assert set(G.VEDHA[p]) == fav
        assert all(1 <= v <= 12 for v in G.VEDHA[p].values())


def test_transit_rows(k):
    g = k["gochar"]
    assert [p["planet"] for p in g["planets"]][:2] == ["Sun", "Moon"] and len(g["planets"]) == 9
    av = k["ashtakavarga"]
    for p in g["planets"]:
        assert p["house_from_moon"] == (p["sign_index"] - 7) % 12 + 1      # natal Moon in Scorpio
        assert p["sav"] == av["sav"]["by_sign"][p["sign_index"]]
        if p["bav_bindus"] is not None:
            assert p["bav_bindus"] == av["bav"][p["planet"]]["by_sign"][p["sign_index"]]
            assert p["kakshya_lord"] == G.KAKSHYA_LORDS[p["kakshya"] - 1]
        assert p["favourable_house"] == (p["house_from_moon"] in G.FAVOURABLE[p["planet"]])


def test_vedha_logic(k):
    rows = {p["planet"]: p for p in k["gochar"]["planets"]}
    # Venus in the 12th (favourable) is blocked by Rahu in the 3rd (its vedha house).
    assert rows["Venus"]["classical"].startswith("obstructed") and rows["Venus"]["vedha_by"] == ["Rahu"]
    # Jupiter in the 10th (unfavourable) is relieved by Ketu in the 9th (vipareeta vedha).
    assert rows["Jupiter"]["classical"].startswith("relieved") and rows["Jupiter"]["vedha_by"] == ["Ketu"]
    for p in rows.values():
        for q in p["vedha_by"]:
            assert frozenset({p["planet"], q}) not in G.NO_VEDHA


def test_saturn_windows_match_history(k):
    s = k["gochar"]["saturn"]
    spans = [(w["from"][:7], w["to"][:7]) for w in s["sade_sati"]]
    assert ("2011-11", "2020-01") in spans            # Saturn Libra -> Sagittarius
    assert s["status"] == "none" and s["house_from_moon"] == 5
    assert any(w["from"].startswith("2022-04") for w in s["kantaka_shani"])  # Saturn into Aquarius


def test_ingress_bisection_is_exact():
    core.set_ayanamsa("lahiri")
    jd0 = core.julian_day_ut(2027, 1, 1, 0)
    (jd, sign), *_ = G.ingresses("Saturn", jd0, jd0 + 400, step=4.0)
    assert sign == 0                                   # Aries
    assert G._sign(jd - 0.01, "Saturn", "true") == 11 and G._sign(jd + 0.01, "Saturn", "true") == 0


def test_verdicts():
    assert G._verdict("favourable", 5) == "good"
    assert G._verdict("favourable", 2) == "mildly good"
    assert G._verdict("unfavourable", 6) == "mitigated"
    assert G._verdict("unfavourable", 1) == "difficult"
    assert G._verdict("obstructed", 7) == "mixed"


def test_rectify_can_skip_transits():
    k2 = build_kundali(name="t", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.67, lon=81.19,
                       tz_offset_hours=5.5, place_label="p", include_transits=False)
    assert k2["gochar"] is None


def test_pdf_section(k):
    from app.report import _gochar
    html = _gochar(k)
    assert "Gochar (Transits) with Ashtakavarga" in html and "Sade Sati" in html
    assert html.count("<tr>") >= 1 + 9 + 1 + len(k["gochar"]["saturn"]["sade_sati"])
