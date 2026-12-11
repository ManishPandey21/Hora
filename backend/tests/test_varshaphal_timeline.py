from datetime import datetime

from app.engine.kundali import build_kundali
from app.engine.varshaphal import year_timeline

_USER = build_kundali(name="x", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.671384, lon=81.193991,
                      tz_offset_hours=5.5, place_label="p", asof_utc=datetime(2026, 12, 11))


def test_timeline_matches_mudda_and_is_contiguous():
    v = _USER["varshaphal"]
    tl = v["year_timeline"]
    assert [(t["lord"], t["start"], t["end"]) for t in tl] == \
        [(m["lord"], m["start"], m["end"]) for m in v["mudda_dasha"]]
    assert sum(t["current"] for t in tl) == 1
    for t in tl:
        n = t["natal"]
        assert n and n[0]["from"] == t["start"] and n[-1]["to"] == t["end"]
        for a, b in zip(n, n[1:]):
            assert a["to"] == b["from"]
        for i in t["ingresses"]:
            assert t["start"] <= i["date"] < t["end"]
    first = tl[0]["natal"][0]
    assert (first["mahadasha"], first["antardasha"]) == ("Moon", "Rahu")


def test_ingress_on_boundary_goes_to_later_period_and_empty_dasha():
    mudda = [{"lord": "Sun", "start": "2027-01-01", "end": "2027-02-01", "current": True},
             {"lord": "Moon", "start": "2027-02-01", "end": "2027-03-01", "current": False}]
    ing = [{"planet": "Saturn", "date": "2027-02-01", "sign": "Aries"},
           {"planet": "Jupiter", "date": "2028-01-01", "sign": "Leo"}]
    tl = year_timeline(mudda, [], ing)
    assert tl[0]["ingresses"] == [] and [i["planet"] for i in tl[1]["ingresses"]] == ["Saturn"]
    assert tl[0]["natal"] == [] and tl[1]["natal"] == []


def test_pratyantardasha_change_splits_period():
    pd = lambda l, s, e: {"lord": l, "start": s + "T00:00:00Z", "end": e + "T00:00:00Z"}
    mds = [{"lord": "Moon", "start": "2025-01-01T00:00:00Z", "end": "2035-01-01T00:00:00Z", "antardashas": [
        {"lord": "Rahu", "start": "2026-01-01T00:00:00Z", "end": "2028-01-01T00:00:00Z", "pratyantardashas": [
            pd("Jupiter", "2026-01-01", "2027-01-15"), pd("Saturn", "2027-01-15", "2028-01-01")]}]}]
    tl = year_timeline([{"lord": "Sun", "start": "2027-01-01", "end": "2027-02-01"}], mds, [])
    assert [(n["pratyantardasha"], n["from"], n["to"]) for n in tl[0]["natal"]] == \
        [("Jupiter", "2027-01-01", "2027-01-15"), ("Saturn", "2027-01-15", "2027-02-01")]
    assert tl[0]["current"] is False
