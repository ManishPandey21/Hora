from datetime import date, datetime

import pytest

from app.engine import muhurta as M
from app.engine import panchang as P

DELHI = dict(lat=28.6139, lon=77.2090, tz=5.5)


def _t(s):
    return datetime.fromisoformat(s)


@pytest.fixture(scope="module")
def marriage():
    return M.find_muhurta("marriage", date(2027, 1, 20), 30, **DELHI)


def test_windows_pass_every_hard_rule(marriage):
    w = marriage["windows"]
    assert w, "expected some marriage windows in Jan-Feb 2027"
    rules = M.ACTIVITIES["marriage"]
    for x in w:
        assert all(c["ok"] for c in x["checks"] if c["hard"]), x
        assert x["nakshatra"] in rules["nakshatras"]
        assert ((x["tithi"] - 1) % 15) + 1 in rules["tithis"] and x["tithi"] != 30
        assert x["karana"] != "Vishti" and x["yoga"] not in ("Vyatipata", "Vaidhriti")
        assert x["weekday"] not in rules["bad_weekdays"]
        assert (_t(x["end"]) - _t(x["start"])).total_seconds() >= 30 * 60


def test_windows_avoid_rahu_kaal_and_bad_periods(marriage):
    for x in marriage["windows"][:15]:
        p = P.compute_panchang(date.fromisoformat(x["date"]), **DELHI)
        bad = [p["periods"][k] for k in ("rahu_kaal", "yamaganda", "gulika")] + p["periods"]["durmuhurta"]
        for b in bad:
            assert _t(x["end"]) <= _t(b["start"]) or _t(x["start"]) >= _t(b["end"]), (x, b)


def test_ranked_by_score_then_time(marriage):
    keys = [(-x["score"], x["start"]) for x in marriage["windows"]]
    assert keys == sorted(keys)


def test_kharmas_blocks_marriage():
    r = M.find_muhurta("marriage", date(2026, 12, 20), 10, **DELHI)
    assert r["windows"] == []
    assert any("kharmas" in d["reasons"] for d in r["blocked_days"])


def test_daytime_only_activity_stays_in_daylight():
    r = M.find_muhurta("vehicle", date(2027, 2, 1), 20, **DELHI)
    assert r["windows"]
    for x in r["windows"]:
        p = P.compute_panchang(date.fromisoformat(x["date"]), **DELHI)
        assert _t(p["sunrise"]) <= _t(x["start"]) and _t(x["end"]) <= _t(p["sunset"])


def test_tara_and_chandra_bala():
    assert M.tara(0, 2) == (3, "Vipat")             # Ashwini -> Krittika
    assert M.tara(0, 0) == (1, "Janma")
    assert M.tara(26, 7) == (9, "Parama Mitra")      # Revati -> Pushya: 9th
    assert M.chandra_house(7, 7) == 1 and M.chandra_house(7, 2) == 8
    natal = {"nakshatra_index": 17, "moon_sign_index": 7}        # Jyeshtha, Scorpio
    r = M.find_muhurta("business", date(2027, 2, 1), 30, natal=natal, **DELHI)
    assert r["personalised"] is True
    for x in r["windows"]:
        tnum, _ = M.tara(17, M.NAKS.index(x["nakshatra"]))
        assert tnum not in (3, 5, 7)
        assert M.chandra_house(7, M.SIGNS.index(x["moon_sign"])) not in (4, 8, 12)
        names = {c["rule"] for c in x["checks"]}
        assert {"tara_bala", "chandra_bala"} <= names


def test_disha_shool_for_travel():
    r = M.find_muhurta("travel", date(2027, 2, 1), 21, direction="east", **DELHI)
    assert r["windows"]
    assert all(x["weekday"] not in ("Monday", "Saturday") for x in r["windows"])


def test_limits_and_unknown_activity():
    with pytest.raises(ValueError):
        M.find_muhurta("marriage", date(2027, 1, 1), 91, **DELHI)
    with pytest.raises(ValueError):
        M.find_muhurta("party", date(2027, 1, 1), 5, **DELHI)


def test_rules_block_is_returned(marriage):
    r = marriage["rules"]
    assert r["activity"] == "marriage" and "Muhurta Chintamani" in r["source"]
    assert r["hard"] and r["soft"]


def test_max_score_matches_soft_checks():
    for natal in (None, {"nakshatra_index": 17, "moon_sign_index": 7}):
        r = M.find_muhurta("naming", date(2027, 2, 1), 15, natal=natal, **DELHI)
        for x in r["windows"]:
            assert r["max_score"] == sum(1 for c in x["checks"] if not c["hard"])
            assert x["score"] <= r["max_score"]


def test_ayanamsa_reaches_every_day(monkeypatch):
    from app.engine import panchang as P
    seen = []
    real = P.compute_panchang
    monkeypatch.setattr(P, "compute_panchang", lambda *a, **k: seen.append(k.get("ayanamsa", a[4] if len(a) > 4 else "lahiri")) or real(*a, **k))
    M.find_muhurta("travel", date(2027, 2, 1), 2, 28.61, 77.21, 5.5, ayanamsa="raman")
    assert seen and set(seen) == {"raman"}


def test_dst_zone_uses_each_days_offset():
    # London: GMT until 28 Mar 2027, BST after. Sunrise-bound windows must keep wall-clock sense.
    m = M.find_muhurta("travel", date(2027, 3, 20), 20, 51.5074, -0.1278, 0.0, tz_name="Europe/London")
    before = [w for w in m["windows"] if w["date"] < "2027-03-28"]
    after = [w for w in m["windows"] if w["date"] > "2027-03-29"]
    assert before and after
    # Every window lies within the local day: no daytime window starts before 04:00 local.
    for w in m["windows"]:
        assert "04:00" <= w["start"][11:16] or w["start"][11:16] < "04:00" and w["start"][:10] > w["date"]
    p_after = P.compute_panchang(date(2027, 4, 5), 51.5074, -0.1278, 1.0)
    m2 = M.find_muhurta("travel", date(2027, 4, 5), 1, 51.5074, -0.1278, 0.0, tz_name="Europe/London")
    assert all(w["start"] >= p_after["sunrise"] for w in m2["windows"])


def test_touching_pieces_are_merged():
    m = M.find_muhurta("travel", date(2026, 12, 1), 30, 28.6139, 77.2090, 5.5)
    ws = sorted(m["windows"], key=lambda w: w["start"])
    assert all(a["end"] != b["start"] for a, b in zip(ws, ws[1:]))
    assert m["total_windows"] == len(ws) or m["total_windows"] > len(ws)


def test_merged_window_soft_checks_are_conservative():
    m = M.find_muhurta("travel", date(2026, 12, 1), 30, 28.6139, 77.2090, 5.5)
    for w in m["windows"]:
        assert w["score"] == sum(1 for c in w["checks"] if not c["hard"] and c["ok"])
        assert all(c["ok"] for c in w["checks"] if c["hard"])


def test_direction_only_for_travel():
    with pytest.raises(ValueError):
        M.find_muhurta("marriage", date(2026, 12, 1), 5, 28.61, 77.21, 5.5, direction="east")
