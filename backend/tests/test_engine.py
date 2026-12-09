"""
Correctness tests. These pin the classical formulas to values verifiable by
hand, plus structural invariants of a full chart build.

Run: cd backend && pytest -q
"""

from datetime import datetime

import pytest

from app.engine import core, vargas, dasha, constants as C
from app.engine import kundali as kengine


# --------------------------------------------------------------------------- #
# Astronomy
# --------------------------------------------------------------------------- #
def test_ayanamsa_lahiri_1990():
    core.set_ayanamsa("lahiri")
    jd = core.julian_day_ut(1990, 1, 1, 12.0)
    ay = core.ayanamsa_value(jd)
    # Lahiri ayanamsa in 1990 is ~23.71 deg.
    assert 23.69 < ay < 23.74


def test_rahu_ketu_opposite():
    core.set_ayanamsa("lahiri")
    jd = core.julian_day_ut(1985, 6, 15, 6.0)
    pos = core.compute_planets(jd, node_type="true")
    sep = abs(pos["Rahu"].longitude - pos["Ketu"].longitude) % 360.0
    assert abs(sep - 180.0) < 1e-6


def test_combustion_flag_structure():
    core.set_ayanamsa("lahiri")
    jd = core.julian_day_ut(2000, 1, 1, 0.0)
    pos = core.compute_planets(jd)
    # Sun is never combust; nodes never combust.
    assert pos["Sun"].combust is False
    assert pos["Rahu"].combust is False


# --------------------------------------------------------------------------- #
# Nakshatra / pada decomposition
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("lon,nak,pada", [
    (0.0, "Ashwini", 1),
    (3.4, "Ashwini", 2),
    (13.3334, "Bharani", 1),
    (26.6667, "Krittika", 1),
    (120.5, "Magha", 1),       # just past the 120deg Ashlesha/Magha boundary
    (359.9, "Revati", 4),
])
def test_nakshatra_decomposition(lon, nak, pada):
    si, d, ni, p = core._decompose(lon)
    assert C.NAKSHATRAS[ni] == nak
    assert p == pada


# --------------------------------------------------------------------------- #
# Vargas (by construction)
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("lon,expected_sign", [
    (0.0, "Aries"),         # fire, part 0
    (29.9, "Sagittarius"),  # fire Aries start, part 8 -> idx 8
    (30.0, "Capricorn"),    # Taurus earth start Cap, part 0
    (90.0, "Cancer"),       # Cancer water start Cancer, part 0
    (60.0, "Libra"),        # Gemini air start Libra, part 0
])
def test_navamsa(lon, expected_sign):
    assert C.SIGNS[vargas.d9_navamsa_sign(lon)] == expected_sign


@pytest.mark.parametrize("lon,expected_sign", [
    (5.0, "Leo"),      # Aries odd, first half -> Leo
    (20.0, "Cancer"),  # Aries odd, second half -> Cancer
    (35.0, "Cancer"),  # Taurus even, first half -> Cancer
    (50.0, "Leo"),     # Taurus even, second half -> Leo
])
def test_hora(lon, expected_sign):
    assert C.SIGNS[vargas.d2_hora_sign(lon)] == expected_sign


@pytest.mark.parametrize("lon,expected_sign", [
    (5.0, "Taurus"),     # Aries odd start Aries, part1 -> Taurus
    (35.0, "Aquarius"),  # Taurus even start (1+8)=Cap, part1 -> Aquarius
])
def test_dashamsa(lon, expected_sign):
    assert C.SIGNS[vargas.d10_dashamsa_sign(lon)] == expected_sign


# --------------------------------------------------------------------------- #
# Vimshottari Dasha
# --------------------------------------------------------------------------- #
def test_dasha_balance_and_proportions():
    birth = datetime(1990, 8, 20, 6, 30, 0)
    # Moon at 10 deg -> within Ashwini (0-13.333), lord Ketu.
    out = dasha.compute_vimshottari(10.0, birth)
    assert out["start_lord"] == "Ketu"
    assert 0 < out["balance_years"] <= C.VIMSHOTTARI_YEARS["Ketu"]

    maha = out["mahadashas"]
    # Full cycle = 9 mahadashas summing to 120 years.
    assert len(maha) == 9
    assert abs(sum(m["years"] for m in maha) - 120.0) < 1e-9

    # Antardasha years within each MD sum to the MD length.
    for m in maha:
        ad_sum = sum(a["years"] for a in m["antardashas"])
        assert abs(ad_sum - m["years"]) < 1e-3
        # Pratyantar within each AD sum to AD length.
        for a in m["antardashas"]:
            pd_sum = sum(p["years"] for p in a["pratyantardashas"])
            assert abs(pd_sum - a["years"]) < 1e-3


def test_dasha_active_path_consistent():
    birth = datetime(1990, 8, 20, 6, 30, 0)
    asof = datetime(2026, 1, 1)
    out = dasha.compute_vimshottari(10.0, birth, asof)
    act = out["active"]
    if act["mahadasha"]:
        md = next(m for m in out["mahadashas"] if m["lord"] == act["mahadasha"])
        assert md["active"]


# --------------------------------------------------------------------------- #
# Full build invariants
# --------------------------------------------------------------------------- #
def test_full_build():
    k = kengine.build_kundali(
        name="Test",
        birth_dt_utc=datetime(1990, 8, 20, 1, 0, 0),  # ~06:30 IST
        lat=28.6139, lon=77.2090, tz_offset_hours=5.5,
        place_label="New Delhi, India",
        ayanamsa="lahiri", node_type="true",
    )
    # Lagna always house 1.
    assert k["lagna"]["sign_index"] in range(12)
    # Every planet has a 1..12 whole-sign house.
    for p in k["planets"]:
        if p["name"] == "Ascendant":
            continue
        assert 1 <= p["house"] <= 12
        assert p["dignity"]["status"]
    # Vargas present.
    assert set(k["vargas"].keys()) == {"D1", "D2", "D4", "D7", "D9", "D10", "D24"}
    # D1 lagna sign equals rashi lagna.
    assert k["vargas"]["D1"]["lagna_sign"] == k["lagna"]["sign_index"]
    # Dasha + yogas present.
    assert k["dasha"]["mahadashas"]
    assert isinstance(k["yogas"], list)
    assert "predictions" not in k  # predictions attached at API layer only
