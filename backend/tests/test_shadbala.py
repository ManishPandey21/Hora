"""Shadbala and Bhava Bala (BPHS / Raman conventions)."""

from datetime import datetime

import pytest

from app.engine import shadbala as S
from app.engine.kundali import build_kundali


@pytest.fixture(scope="module")
def k():
    # 21 Nov 1979 06:51 IST (Wednesday), Bacheli: Scorpio Lagna.
    return build_kundali(name="t", birth_dt_utc=datetime(1979, 11, 21, 1, 21),
                         lat=18.671384, lon=81.193991, tz_offset_hours=5.5,
                         place_label="p", asof_utc=datetime(2026, 12, 9))


def test_drishti_curve_continuity_and_specials():
    v = lambda a, p="Sun": S.drishti_value(a, p)
    assert v(0) == 0 and v(30) == 0 and v(60) == 15 and v(90) == 45
    assert v(120) == 30 and v(150) == 0 and v(180) == 60 and v(299.99) == pytest.approx(0, abs=0.01)
    assert S.drishti_value(90, "Mars") == 60          # 4th aspect full
    assert S.drishti_value(120, "Jupiter") == 60      # 5th aspect full
    assert S.drishti_value(240, "Jupiter") == 60      # 9th aspect full
    assert S.drishti_value(270, "Saturn") == 60       # 10th aspect full


def test_sripati_madhya_cardinals():
    bm = S.sripati_bhava_madhya(100.0, 10.0)
    assert bm[0] == 100.0 and bm[3] == 190.0 and bm[6] == 280.0 and bm[9] == 10.0
    assert bm[1] == pytest.approx(130.0) and bm[2] == pytest.approx(160.0)


def test_shadbala_structure_and_totals(k):
    sp = k["shadbala"]["planets"]
    assert set(sp) == set(S.SEVEN)
    for p, v in sp.items():
        parts = v["sthana"] + v["dig"] + v["kala"] + v["chesta"] + v["naisargika"] + v["drik"]
        assert parts == pytest.approx(v["total_virupas"], abs=0.05)
        assert v["rupas"] == pytest.approx(v["total_virupas"] / 60, abs=0.01)
        assert v["strength_pct"] == pytest.approx(v["rupas"] / S.REQUIRED_RUPAS[p] * 100, abs=0.2)
        assert 0 <= v["ishta_phala"] <= 60 and 0 <= v["kashta_phala"] <= 60
        assert 0 <= v["dig"] <= 60
    assert sorted(v["rank"] for v in sp.values()) == list(range(1, 8))


def test_kala_bala_day_lords(k):
    ctx = k["shadbala"]["context"]
    assert ctx["birth_by_day"] is True
    assert ctx["vara_lord"] == "Mercury"        # Wednesday
    assert ctx["hora_lord"] == "Mercury"        # first hora after sunrise
    assert ctx["tribhaga_lord"] == "Mercury"    # first third of the day
    kd = k["shadbala"]["planets"]["Mercury"]["kala_detail"]
    assert kd["vara"] == 45 and kd["hora"] == 60 and kd["tribhaga"] == 60 and kd["nathonnata"] == 60


def test_paksha_and_benefics(k):
    sp = k["shadbala"]["planets"]
    # Moon 15.84 deg ahead of the Sun: waxing, benefic; Mercury with the Sun: malefic.
    assert set(k["shadbala"]["context"]["natural_benefics"]) == {"Jupiter", "Venus", "Moon"}
    assert sp["Jupiter"]["kala_detail"]["paksha"] == pytest.approx(5.28, abs=0.02)
    assert sp["Sun"]["kala_detail"]["paksha"] == pytest.approx(54.72, abs=0.02)
    assert sp["Moon"]["kala_detail"]["paksha"] == pytest.approx(10.56, abs=0.04)  # doubled
    assert sp["Moon"]["chesta"] == pytest.approx(5.28, abs=0.02)                  # undoubled


def test_sthana_components(k):
    sp = k["shadbala"]["planets"]
    # Sun 4deg33' Scorpio vs deep debilitation Libra 10deg: 24.55deg / 3.
    assert sp["Sun"]["sthana_detail"]["uchcha"] == pytest.approx(8.18, abs=0.02)
    assert sp["Saturn"]["sthana_detail"]["kendradi"] == 30     # 11th house
    assert sp["Mercury"]["sthana_detail"]["ojayugma"] == 0     # even rasi, even navamsha
    assert sp["Moon"]["sthana_detail"]["drekkana"] == 15       # female in 3rd drekkana


def test_drik_bala_sun(k):
    # Jupiter +34.8, Mars -42.6, Saturn -63.0 (with +45 special) -> -70.8 / 4
    assert k["shadbala"]["planets"]["Sun"]["drik"] == pytest.approx(-17.7, abs=0.05)


def test_chesta_motion(k):
    sp = k["shadbala"]["planets"]
    assert sp["Mercury"]["chesta"] > 50      # retrograde near inferior conjunction
    assert sp["Venus"]["chesta"] < 20        # just past superior conjunction


def test_bhava_bala(k):
    rows = k["bhava_bala"]["houses"]
    assert [r["house"] for r in rows] == list(range(1, 13))
    sp = k["shadbala"]["planets"]
    for r in rows:
        assert r["lord_bala"] == sp[r["lord"]]["total_virupas"]
        assert r["total_virupas"] == pytest.approx(
            r["lord_bala"] + r["dig_bala"] + r["drishti_bala"], abs=0.05)
        assert 0 <= r["dig_bala"] <= 60
    tenth = rows[9]
    assert tenth["sign_class"] == "Chatushpada" and tenth["dig_bala"] == 60  # MC in Leo
    first = rows[0]
    assert first["sign_class"] == "Keeta" and first["dig_bala"] == 0         # Scorpio rising


def test_bhava_sign_classes():
    c = S._bhava_sign_class
    assert c(8 * 30 + 5) == "Nara" and c(8 * 30 + 20) == "Chatushpada"     # Sagittarius halves
    assert c(9 * 30 + 5) == "Chatushpada" and c(9 * 30 + 20) == "Jalachara"  # Capricorn halves
    assert c(7 * 30 + 1) == "Keeta" and c(3 * 30 + 1) == "Jalachara"


def test_yuddha_bala_real_conjunction():
    # Mars-Jupiter conjunction of 6 Apr 2000 (within 0.02 deg): a planetary war.
    kk = build_kundali(name="t", birth_dt_utc=datetime(2000, 4, 6, 6, 0),
                       lat=28.6, lon=77.2, tz_offset_hours=5.5, place_label="p")
    wars = kk["shadbala"]["context"]["planetary_wars"]
    assert len(wars) == 1 and set(wars[0]["planets"]) == {"Mars", "Jupiter"}
    sp = kk["shadbala"]["planets"]
    w, l = wars[0]["winner"], ({"Mars", "Jupiter"} - {wars[0]["winner"]}).pop()
    assert sp[w]["kala_detail"]["yuddha"] == -sp[l]["kala_detail"]["yuddha"] > 0
