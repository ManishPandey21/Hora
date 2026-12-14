"""Krishnamurti Paddhati: sub-lord chain, Placidus bhavas, four-level significators,
event promise from the cusp sub-lord, dasha windows and Ruling Planets."""
from datetime import datetime

import pytest
import swisseph as swe

from app.engine import core
from app.engine import kp_engine as K
from app.engine.kundali import build_kundali

REF = dict(name="", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.671384, lon=81.193991,
           tz_offset_hours=5.5, place_label="", asof_utc=datetime(2026, 12, 14, 6, 0))


@pytest.fixture(scope="module")
def ref():
    return build_kundali(**REF)


# --- sub-lord chain ---------------------------------------------------------------

@pytest.mark.parametrize("lon,chain", [
    (0.0, ("Mars", "Ketu", "Ketu")),            # Aries 0°: Ashwini, first sub is Ketu
    (0.5, ("Mars", "Ketu", "Ketu")),            # Ketu sub ends at 0°46'40"
    (0.78, ("Mars", "Ketu", "Venus")),          # Venus sub 0°46'40" to 3°0'0"
    (3.01, ("Mars", "Ketu", "Sun")),
    (13.34, ("Mars", "Venus", "Venus")),        # Bharani starts with its own lord
    (29.99, ("Mars", "Sun", "Rahu")),           # Krittika in Aries: Sun star; Rahu sub 29°13.20" to 31°13.20"
    (359.99, ("Jupiter", "Mercury", "Saturn")),  # Revati's last sub is Saturn
])
def test_sub_lord_chain(lon, chain):
    c = K.chain(lon)
    assert (c["sign_lord"], c["star_lord"], c["sub_lord"]) == chain


def test_sub_spans_follow_vimshottari_proportions():
    # Every nakshatra splits into 9 subs summing to 13°20'; Ketu's sub is 7/120 of it.
    edges = K.sub_edges(0)
    assert [e[0] for e in edges] == ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
    assert edges[0][2] == pytest.approx(40 / 3 * 7 / 120)
    assert edges[-1][2] == pytest.approx(40 / 3)


# --- bhavas -------------------------------------------------------------------------

def test_bhava_of_uses_placidus_cusp_ranges_and_wraps():
    cusps = [350.0 + 30 * i for i in range(12)]
    cusps = [c % 360 for c in cusps]
    assert K.bhava_of(355.0, cusps) == 1
    assert K.bhava_of(5.0, cusps) == 1     # wraps through 0°
    assert K.bhava_of(20.0, cusps) == 2
    assert K.bhava_of(349.0, cusps) == 12


# --- significators ------------------------------------------------------------------

def _pl(name, lon, bhava):
    return {"planet": name, "longitude": lon, "house": bhava, "star_lord": K.chain(lon)["star_lord"],
            "sign_lord": K.chain(lon)["sign_lord"]}


def test_planet_significations_four_levels():
    # Sun at 5° Aries (Ketu star) in bhava 1; Ketu in Libra in bhava 7. A node owns the
    # houses of the lord of its sign: Ketu in Libra owns Venus's 2 and 7.
    # Owners: cusp n in sign n-1, so cusp 1 Aries (Mars), cusp 5 Leo (Sun).
    cusp_signs = list(range(12))  # cusp n in sign n-1
    planets = {"Sun": _pl("Sun", 5.0, 1), "Ketu": _pl("Ketu", 185.0, 7), "Mars": _pl("Mars", 100.0, 4)}
    sig = K.significations(planets, cusp_signs)
    assert sig["Sun"] == {"A": [7], "B": [1], "C": [2, 7], "D": [5]}
    assert sig["Ketu"]["D"] == [2, 7]
    assert sig["Mars"]["D"] == [1, 8]


def test_house_significators_invert_planet_levels():
    sig = {"Sun": {"A": [7], "B": [1], "C": [], "D": [5]}, "Mars": {"A": [], "B": [1], "C": [5], "D": [1, 8]}}
    hs = K.house_significators(sig)
    assert hs[0] == {"house": 1, "A": [], "B": ["Sun", "Mars"], "C": [], "D": ["Mars"]}
    assert hs[4] == {"house": 5, "A": [], "B": [], "C": ["Mars"], "D": ["Sun"]}


# --- promise -------------------------------------------------------------------------

@pytest.mark.parametrize("houses,verdict", [
    ([2, 4], "promised"), ([7, 6], "mixed"), ([6], "not_promised"), ([3, 4], "not_promised"),
])
def test_verdict_for_marriage(houses, verdict):
    ev = next(e for e in K.EVENTS if e["id"] == "marriage")
    assert K.verdict(houses, ev) == verdict


def test_event_table():
    by = {e["id"]: e for e in K.EVENTS}
    assert list(by) == ["marriage", "job", "property", "children", "foreign_travel", "health_issue"]
    assert (by["marriage"]["cusp"], by["marriage"]["group"], by["marriage"]["negating"]) == (7, [2, 7, 11], [1, 6, 10])
    assert by["health_issue"]["group"] == [6, 8, 12] and by["health_issue"]["cusp"] == 1


# --- whole chart ---------------------------------------------------------------------

def test_reference_chart_cusps_match_swiss_placidus(ref):
    kp = ref["kp"]
    assert kp["available"] is True
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI, 0, 0)
    cusps, _ = swe.houses_ex(ref["meta"]["julian_day_ut"], REF["lat"], REF["lon"], b"P", swe.FLG_SIDEREAL)
    core.set_ayanamsa("lahiri")
    assert [c["longitude"] for c in kp["cusps"]] == pytest.approx([round(c, 4) for c in cusps[:12]], abs=1e-4)
    assert kp["cusps"][0]["sign"] == "Scorpio"  # KP Lagna stays in Scorpio for the reference chart
    assert len(kp["planets"]) == 9 and all(1 <= p["house"] <= 12 for p in kp["planets"])


def test_ayanamsa_is_restored_after_kp(ref):
    # The chart is Lahiri: its ayanamsa value must be Lahiri's, and a fresh calculation after the
    # build must still be in Lahiri.
    jd = ref["meta"]["julian_day_ut"]
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    lahiri = swe.get_ayanamsa_ut(jd)
    build_kundali(**REF)
    assert core.ayanamsa_value(jd) == pytest.approx(lahiri)
    assert ref["kp"]["ayanamsa_value"] != pytest.approx(lahiri, abs=1e-3)


def test_events_and_windows(ref):
    kp = ref["kp"]
    assert [e["id"] for e in kp["events"]] == [e["id"] for e in K.EVENTS]
    for e in kp["events"]:
        cusp = kp["cusps"][e["cusp"] - 1]
        assert e["sub_lord"] == cusp["sub_lord"]
        assert e["verdict"] in ("promised", "mixed", "not_promised")
        if e["verdict"] == "not_promised":
            assert e["windows"] == []
        assert len(e["windows"]) <= 6
        for w in e["windows"]:
            assert w["mahadasha"] in e["significators"]
            assert w["antardasha"] in (e["strong_significators"] or e["significators"])
            assert w["end"] > "2026-12-14" and w["start"] < "2046-12-14"
        assert set(e["strong_significators"]) <= set(e["significators"])


def test_strong_significators_are_the_occupation_levels(ref):
    kp = ref["kp"]
    by = {p["planet"]: p["signifies"] for p in kp["planets"]}
    job = next(e for e in kp["events"] if e["id"] == "job")
    assert job["strong_significators"] == [p for p in by if any(h in job["group"] for h in by[p]["A"] + by[p]["B"])]
    # Reference chart: only the Sun (star lord Saturn in the 10th) and Saturn (in the 10th) are strong.
    assert job["strong_significators"] == ["Sun", "Saturn"]
    assert all(w["antardasha"] in ("Sun", "Saturn") for w in job["windows"])


def test_windows_fall_back_to_all_significators_when_none_is_strong(ref):
    kp = ref["kp"]
    ch = next(e for e in kp["events"] if e["id"] == "children")
    assert ch["strong_significators"] == [] and ch["verdict"] == "promised"
    assert ch["windows_basis"] == "any" and ch["windows"]
    assert all(w["antardasha"] in ch["significators"] for w in ch["windows"])
    job = next(e for e in kp["events"] if e["id"] == "job")
    assert job["windows_basis"] == "strong"


def test_ruling_planets_shape(ref):
    rp = ref["kp"]["ruling_planets"]
    assert rp["day_lord"] == "Moon"  # 14 Dec 2026 is a Monday, after sunrise at 11:30 IST
    for k in ("asc", "moon"):
        assert set(rp[k]) == {"sign_lord", "star_lord", "sub_lord"}
    assert set(rp["planets"]) >= {rp["day_lord"], rp["asc"]["sign_lord"], rp["moon"]["star_lord"]}


def test_day_lord_changes_at_sunrise_not_midnight():
    # 14 Dec 2026, 05:00 IST (23:30 UT on the 13th) is before sunrise: still Sunday.
    rp = K.ruling_planets(datetime(2026, 12, 13, 23, 30), REF["lat"], REF["lon"], restore="lahiri")
    assert rp["day_lord"] == "Sun"


def test_high_latitude_is_unavailable():
    k = build_kundali(**{**REF, "lat": 70.0, "lon": 25.0})
    assert k["kp"] == {"available": False, "reason": "latitude"}


def test_no_degrees_or_identity_in_system_meta(ref):
    assert "1979" not in str(ref["kp"]["system_meta"])


# --- API -----------------------------------------------------------------------------------

def test_ruling_endpoint_returns_now_and_restores_ayanamsa():
    from app import main
    from app.models import KpRulingRequest
    core.set_ayanamsa("raman")
    swe.set_sid_mode(swe.SIDM_RAMAN, 0, 0)
    raman = swe.get_ayanamsa_ut(2461000.0)
    r = main.kp_ruling(KpRulingRequest(latitude=REF["lat"], longitude=REF["lon"], ayanamsa="raman"))
    assert set(r) == {"at", "day_lord", "asc", "moon", "nodes", "planets"}
    assert core.ayanamsa_value(2461000.0) == pytest.approx(raman)
    core.set_ayanamsa("lahiri")


def test_ruling_request_takes_only_coordinates():
    from pydantic import ValidationError
    from app.models import KpRulingRequest
    with pytest.raises(ValidationError):
        KpRulingRequest(latitude=10, longitude=10, name="x")
    with pytest.raises(ValidationError):
        KpRulingRequest(latitude=70, longitude=10)



# --- review fixes ------------------------------------------------------------------------

def test_windows_never_start_before_birth():
    k = build_kundali(**{**REF, "asof_utc": datetime(1970, 1, 1)})
    for e in k["kp"]["events"]:
        for w in e["windows"]:
            assert w["end"] > "1979-11-21", (e["id"], w)


def test_kp_failure_does_not_break_the_chart(monkeypatch):
    def boom(**kw):
        raise RuntimeError("x")
    monkeypatch.setattr(K, "_compute", boom)
    k = build_kundali(**REF)
    assert k["kp"] == {"available": False, "reason": "error"} and k["planets"]
    assert core.ayanamsa_value(k["meta"]["julian_day_ut"]) == pytest.approx(k["meta"]["ayanamsa_value"])


def test_chain_tolerates_a_full_circle_rounding():
    assert K.chain(-1e-15)["sign_lord"] == "Mars"
    assert K.chain(360.0)["star_lord"] == "Ketu"


def test_ruling_request_keeps_node_type():
    from app import main
    from app.models import KpRulingRequest
    r = main.kp_ruling(KpRulingRequest(latitude=REF["lat"], longitude=REF["lon"], node_type="mean"))
    assert r["planets"]
    with pytest.raises(Exception):
        KpRulingRequest(latitude=10, longitude=10, node_type="x")


# --- softer promise rule and the children/marriage consistency note ------------------------

def test_promise_uses_sub_lord_and_star_lord_houses(ref):
    kp = ref["kp"]
    by = {p["planet"]: p["signifies"] for p in kp["planets"]}
    own = lambda n: sorted(set(by[n]["B"] + by[n]["D"]))
    ev = {e["id"]: e for e in K.EVENTS}
    for e in kp["events"]:
        assert e["sub_lord_houses"] == own(e["sub_lord"])
        assert e["star_lord_houses"] == own(e["sub_lord_star_lord"])
        assert e["houses"] == sorted(set(e["sub_lord_houses"]) | set(e["star_lord_houses"]))
        assert e["verdict"] == K.verdict(e["houses"], ev[e["id"]])


def test_softer_rule_at_the_rectified_time():
    # 06:47:30 IST: the strict rule denied property; with the sub-lord's own houses it is mixed.
    k = build_kundali(**{**REF, "birth_dt_utc": datetime(1979, 11, 21, 1, 17, 30)})
    v = {e["id"]: e["verdict"] for e in k["kp"]["events"]}
    assert v == {"marriage": "mixed", "job": "mixed", "property": "mixed", "children": "promised",
                 "foreign_travel": "mixed", "health_issue": "mixed"}
    assert k["kp"]["notes"] == []


def test_children_without_marriage_note():
    # 06:50 IST: the 7th cusp sub-lord Mars denies marriage while the 5th promises children.
    k = build_kundali(**{**REF, "birth_dt_utc": datetime(1979, 11, 21, 1, 20)})
    v = {e["id"]: e["verdict"] for e in k["kp"]["events"]}
    assert v["marriage"] == "not_promised" and v["children"] != "not_promised"
    assert k["kp"]["notes"] == ["children_without_marriage"]


def test_notes_rule():
    assert K.consistency_notes({"marriage": "not_promised", "children": "mixed"}) == ["children_without_marriage"]
    assert K.consistency_notes({"marriage": "mixed", "children": "promised"}) == []
    assert K.consistency_notes({"marriage": "not_promised", "children": "not_promised"}) == []


# --- nodes act for the planets in their sign ----------------------------------------------

def test_node_acts_for_planets_in_its_sign():
    # Rahu in Leo with Mars (bhava 9, owns 1 and 6) and Jupiter (bhava 9, owns 2 and 5):
    # besides the Sun's houses (Leo's lord owns 5), Rahu takes on their bhavas and owned houses.
    cusp_signs = list(range(12))            # cusp n in sign n-1
    planets = {"Rahu": _pl("Rahu", 130.0, 9), "Mars": _pl("Mars", 127.0, 9),
               "Jupiter": _pl("Jupiter", 135.0, 9), "Venus": _pl("Venus", 200.0, 7),
               "Moon": _pl("Moon", 132.0, 9)}
    sig = K.significations(planets, cusp_signs)
    # Sun owns 5 (Leo); Mars owns 1, 8; Jupiter owns 9, 12; Moon owns 4; their bhava is 9.
    assert sig["Rahu"]["D"] == [1, 4, 5, 8, 9, 12]
    # a planet in Rahu's star gets the same houses at level C
    star_of_rahu = {"Sat": {**_pl("Saturn", 190.0, 7), "star_lord": "Rahu"}}
    assert K.significations({**planets, **star_of_rahu}, cusp_signs)["Sat"]["C"] == [1, 4, 5, 8, 9, 12]


def test_reference_rahu_signifies_disease_through_mars():
    # Rahu in Leo with Mars (owner of the 6th) and Jupiter (owner of 2 and 5), Leo's lord the Sun owns 10.
    k = build_kundali(**{**REF, "birth_dt_utc": datetime(1979, 11, 21, 1, 17, 30)})
    rahu = next(p for p in k["kp"]["planets"] if p["planet"] == "Rahu")
    assert rahu["signifies"]["D"] == [1, 2, 5, 6, 9, 10]
