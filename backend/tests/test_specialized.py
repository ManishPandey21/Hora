"""Bhrigu Chakra Paddhati and Sudarshana Chakra (running year of life)."""
from datetime import date, datetime

import pytest

from app.engine import specialized as S
from app.engine.kundali import build_kundali


@pytest.mark.parametrize("birth,asof,completed", [
    (date(1979, 11, 21), date(2026, 12, 14), 47),
    (date(1979, 11, 21), date(2026, 11, 20), 46),
    (date(1979, 11, 21), date(2026, 11, 21), 47),     # birthday: the new year has begun
    (date(2000, 2, 29), date(2027, 2, 28), 27),       # leap-day births: the year turns on 28 Feb
    (date(2000, 2, 29), date(2027, 2, 27), 26),
    (date(2026, 12, 1), date(2026, 12, 14), 0),
])
def test_running_year(birth, asof, completed):
    y = S.running_year(birth, asof)
    assert y["completed_years"] == completed and y["running_year"] == completed + 1
    assert y["start"] <= asof.isoformat() < y["end"]


@pytest.mark.parametrize("n,house", [(1, 1), (12, 12), (13, 1), (47, 11), (48, 12), (49, 1)])
def test_bcp_house_of_running_year(n, house):
    assert S.bcp_house(n) == house


@pytest.fixture(scope="module")
def k():
    # 21 Nov 1979 06:51 IST, Scorpio Lagna, Moon in Scorpio, Sun in Scorpio.
    return build_kundali(name="t", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.671384,
                         lon=81.193991, tz_offset_hours=5.5, place_label="p",
                         asof_utc=datetime(2026, 12, 14, 6, 0))


def test_bcp_from_the_chart(k):
    b = k["specialized"]["bcp"]
    assert b["running_year"] == 48 and b["completed_years"] == 47
    assert b["house"] == 12 and b["sign"] == "Libra" and b["lord"] == "Venus"
    assert b["year_start"] == "2026-11-21" and b["year_end"] == "2027-11-21"
    ven = next(p for p in k["planets"] if p["name"] == "Venus")
    assert b["lord_house"] == ven["house"] and b["lord_sign"] == ven["sign"]
    assert b["occupants"] == [p["name"] for p in k["planets"] if p["house"] == 12 and p["name"] != "Ascendant"]
    want = sorted(p for p, a in k["aspects"]["by_planet"].items() if 12 in a["aspects_houses"])
    assert b["aspected_by"] == want
    assert b["sav"] == k["ashtakavarga"]["sav"]["by_house"][11]
    assert [r["running_year"] for r in b["upcoming"]] == list(range(48, 60))
    assert [r["house"] for r in b["upcoming"]][:3] == [12, 1, 2]
    assert b["upcoming"][1]["start"] == "2027-11-21"


def test_sudarshana_from_the_chart(k):
    s = k["specialized"]["sudarshana"]
    assert s["running_year"] == 48 and s["house_from_each"] == 12
    rings = {r["ring"]: r for r in s["rings"]}
    assert set(rings) == {"Lagna", "Moon", "Sun"}
    # All three references are in Scorpio (7): the 12th from Scorpio is Libra.
    for r in rings.values():
        assert r["base_sign_index"] == 7 and r["sign_index"] == 6 and r["sign"] == "Libra"
        assert r["lord"] == "Venus" and r["house_from_lagna"] == 12
    assert s["confluence"] == [{"sign": "Libra", "sign_index": 6, "rings": ["Lagna", "Moon", "Sun"]}]
    m = s["months"]
    assert len(m) == 12 and m[0]["start"] == s["year_start"] and m[-1]["end"] == s["year_end"]
    assert all(a["end"] == b["start"] for a, b in zip(m, m[1:]))
    assert [x["signs"]["Moon"] for x in m][:3] == ["Libra", "Scorpio", "Sagittarius"]
    assert sum(1 for x in m if x["current"]) == 1


def test_sudarshana_rings_differ_when_references_differ():
    s = S.sudarshana(lagna_sign=0, moon_sign=3, sun_sign=8, year=S.running_year(date(1990, 1, 1), date(1992, 6, 1)),
                     planets=[], asof=date(1992, 6, 1))
    rings = {r["ring"]: r["sign_index"] for r in s["rings"]}
    assert rings == {"Lagna": 2, "Moon": 5, "Sun": 10}      # 3rd year: 3rd sign from each
    assert s["confluence"] == []
    assert next(r for r in s["rings"] if r["ring"] == "Moon")["house_from_lagna"] == 6


def test_system_meta_names_the_convention(k):
    meta = k["specialized"]["system_meta"]
    assert "running year" in meta["age"]


def test_lordships_leave_out_the_activated_house(k):
    b = k["specialized"]["bcp"]                     # 12th house Libra, lord Venus owns 7 and 12
    assert b["lord_house_lordships"] == [7]


def test_before_birth_there_is_no_running_year():
    k = build_kundali(name="t", birth_dt_utc=datetime(2030, 5, 1, 6), lat=18.67, lon=81.19,
                      tz_offset_hours=5.5, place_label="p", asof_utc=datetime(2026, 12, 14, 6))
    assert k["specialized"] is None
