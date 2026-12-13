from datetime import date, datetime

import pytest

from app.engine import panchang as P

DELHI = dict(lat=28.6139, lon=77.2090, tz=5.5)


def _t(s):
    return datetime.fromisoformat(s)


def _utc(s):  # local IST string -> naive UTC datetime
    from datetime import timedelta
    return _t(s) - timedelta(hours=5.5)


@pytest.fixture(scope="module")
def holi():
    return P.compute_panchang(date(2026, 3, 3), **DELHI)


def test_holi_purnima_ends_at_the_full_moon(holi):
    first = holi["tithi"][0]
    assert (first["index"], first["name"], first["paksha"]) == (15, "Purnima", "Shukla")
    # Full moon (total lunar eclipse) 2026-03-03 ~11:38 UTC
    end = _utc(first["end"])
    assert abs((end - datetime(2026, 3, 3, 11, 38)).total_seconds()) < 15 * 60
    assert holi["tithi"][1]["paksha"] == "Krishna" and holi["tithi"][1]["index"] == 16


def test_holi_weekday_month_samvat(holi):
    assert holi["weekday"] == "Tuesday"
    assert holi["lunar_month"]["amanta"] == "Phalguna" and holi["lunar_month"]["adhika"] is False
    assert holi["samvat"] == {"vikram": 2082, "shaka": 1947}
    # Purnima's Vishti half ended before sunrise; Bava ends with the tithi.
    assert holi["karana"][0]["name"] == "Bava"
    assert holi["karana"][0]["end"] == holi["tithi"][0]["end"]


def test_new_moon_ends_amavasya():
    p = P.compute_panchang(date(2026, 1, 18), **DELHI)
    ama = next(x for x in p["tithi"] if x["index"] == 30)
    assert ama["name"] == "Amavasya"
    assert abs((_utc(ama["end"]) - datetime(2026, 1, 18, 19, 52)).total_seconds()) < 15 * 60


def test_adhika_jyeshtha_2026():
    p = P.compute_panchang(date(2026, 6, 1), **DELHI)
    assert p["lunar_month"]["amanta"] == "Jyeshtha" and p["lunar_month"]["adhika"] is True
    assert P.compute_panchang(date(2026, 4, 1), **DELHI)["samvat"]["vikram"] == 2083


@pytest.mark.parametrize("d,rise,sset", [
    (date(2026, 6, 21), "05:24", "19:22"),
    (date(2026, 12, 21), "07:10", "17:29"),
])
def test_delhi_sunrise_sunset(d, rise, sset):
    p = P.compute_panchang(d, **DELHI)
    for key, want in (("sunrise", rise), ("sunset", sset)):
        got = _t(p[key])
        w = datetime.combine(d, datetime.strptime(want, "%H:%M").time())
        assert abs((got - w).total_seconds()) < 3 * 60, (key, p[key])


def test_rahu_kaal_and_periods(holi):
    rise, sset = _t(holi["sunrise"]), _t(holi["sunset"])
    part = (sset - rise) / 8
    rk = holi["periods"]["rahu_kaal"]
    assert abs((_t(rk["start"]) - (rise + 6 * part)).total_seconds()) < 2      # Tuesday: 7th part
    yg, gk = holi["periods"]["yamaganda"], holi["periods"]["gulika"]
    assert abs((_t(yg["start"]) - (rise + 2 * part)).total_seconds()) < 2      # Tuesday: 3rd part
    assert abs((_t(gk["start"]) - (rise + 4 * part)).total_seconds()) < 2      # Tuesday: 5th part
    ab = holi["periods"]["abhijit"]
    mid = rise + (sset - rise) / 2
    assert _t(ab["start"]) < mid < _t(ab["end"])
    assert len(holi["periods"]["durmuhurta"]) == 2                               # Tuesday: day 4 + night 7


def test_abhijit_absent_on_wednesday():
    p = P.compute_panchang(date(2026, 3, 4), **DELHI)
    assert p["weekday"] == "Wednesday" and p["periods"]["abhijit"] is None


def test_choghadiya_and_hora(holi):
    day = [c["name"] for c in holi["choghadiya"]["day"]]
    night = [c["name"] for c in holi["choghadiya"]["night"]]
    assert day == ["Rog", "Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog"]
    assert night == ["Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Char", "Rog", "Kaal"]
    assert holi["choghadiya"]["day"][4]["quality"] == "good" and holi["choghadiya"]["day"][0]["quality"] == "bad"
    horas = [h["lord"] for h in holi["hora"]]
    assert len(horas) == 24 and horas[:3] == ["Mars", "Sun", "Venus"]
    assert holi["hora"][0]["start"] == holi["sunrise"] and holi["hora"][-1]["end"] == holi["next_sunrise"]


def test_day_is_covered_without_gaps(holi):
    for key in ("tithi", "nakshatra", "yoga", "karana"):
        rows = holi[key]
        assert _t(rows[-1]["end"]) >= _t(holi["next_sunrise"]), key
        for a, b in zip(rows, rows[1:]):
            assert _t(a["end"]) < _t(b["end"])
    assert holi["nakshatra"][0]["name"] in P.NAKSHATRAS
    assert holi["yoga"][0]["name"] in P.YOGAS and len(P.YOGAS) == 27


@pytest.mark.parametrize("elong,name", [(0.1, "Kimstughna"), (6.1, "Bava"), (42.1, "Vishti"),
                                         (342.1, "Shakuni"), (348.1, "Chatushpada"), (354.1, "Naga")])
def test_karana_names(elong, name):
    assert P.karana_name(int(elong // 6)) == name


@pytest.mark.parametrize("d,vikram", [(date(2027, 1, 1), 2083), (date(2027, 1, 5), 2083), (date(2027, 1, 10), 2083),
                                      (date(2026, 12, 13), 2083), (date(2026, 3, 3), 2082), (date(2026, 4, 1), 2083)])
def test_vikram_samvat_across_january(d, vikram):
    p = P.compute_panchang(d, 28.6139, 77.2090, 5.5)
    assert p["samvat"] == {"vikram": vikram, "shaka": vikram - 135}


def test_polar_day_is_a_clear_value_error():
    with pytest.raises(ValueError, match="sun"):
        P.compute_panchang(date(2026, 6, 21), 65.9, 25.0, 3.0)
