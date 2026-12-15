"""Ashtakavarga: BAV/SAV invariants, shodhana rules and Shodhya Pinda."""

from datetime import datetime

import pytest

from app.engine import ashtakavarga as A
from app.engine.kundali import build_kundali

CHARTS = [
    (datetime(1979, 11, 21, 1, 21), 18.671384, 81.193991),
    (datetime(1869, 10, 2, 2, 41), 21.64, 69.6),
    (datetime(2000, 4, 6, 6, 0), 28.6, 77.2),
    (datetime(1961, 8, 5, 5, 24), 21.3, -157.86),
]


@pytest.fixture(scope="module")
def k():
    return build_kundali(name="t", birth_dt_utc=CHARTS[0][0], lat=CHARTS[0][1],
                         lon=CHARTS[0][2], tz_offset_hours=5.5, place_label="p")


def test_table_totals_are_classical():
    for p, contrib in A.BAV_TABLE.items():
        assert sum(len(v) for v in contrib.values()) == A.BAV_TOTALS[p]
    assert sum(A.BAV_TOTALS.values()) == A.SAV_TOTAL == 337


@pytest.mark.parametrize("dt,lat,lon", CHARTS)
def test_fixed_totals_every_chart(dt, lat, lon):
    av = build_kundali(name="t", birth_dt_utc=dt, lat=lat, lon=lon,
                       tz_offset_hours=0, place_label="p")["ashtakavarga"]
    for p, v in av["bav"].items():
        assert v["total"] == A.BAV_TOTALS[p]
        assert all(0 <= x <= 8 for x in v["by_sign"])
        assert [sum(col) for col in zip(*v["prastara"].values())] == v["by_sign"]
    assert av["sav"]["total"] == 337
    assert av["sav"]["by_sign"] == [sum(v["by_sign"][i] for v in av["bav"].values())
                                    for i in range(12)]


def test_hand_checked_cells(k):
    av = k["ashtakavarga"]
    # Sun's BAV in Scorpio: only the Sun (1st from itself) and Mars (4th from Leo).
    assert av["bav"]["Sun"]["by_sign"][7] == 2
    pr = av["bav"]["Sun"]["prastara"]
    assert pr["Sun"][7] == 1 and pr["Mars"][7] == 1 and pr["Saturn"][7] == 0
    assert av["sav"]["by_house"][10] == 43           # 11th house (Virgo) SAV
    assert av["sav"]["by_house"][0] == av["sav"]["by_sign"][7]


def test_trikona_shodhana():
    vals = [4, 3, 5, 2, 6, 3, 1, 4, 5, 2, 2, 7]
    out = A.trikona_shodhana(vals)
    for g in A._TRINES:
        assert min(out[s] for s in g) == 0
        assert [vals[s] - out[s] for s in g] == [min(vals[s] for s in g)] * 3


def test_ekadhipatya_rules():
    base = [0] * 12
    def run(a, b, occ):  # Aries/Scorpio pair (Mars)
        v = list(base); v[0], v[7] = a, b
        r = A.ekadhipatya_shodhana(v, occ)
        return r[0], r[7]
    assert run(3, 2, {0, 7}) == (3, 2)     # both occupied: unchanged
    assert run(0, 4, set()) == (0, 4)      # a zero: unchanged
    assert run(5, 2, {0}) == (5, 0)        # occupied greater: empty -> 0
    assert run(2, 2, {0}) == (2, 0)        # equal: empty -> 0
    assert run(2, 5, {0}) == (2, 2)        # occupied smaller: empty -> occupied's
    assert run(3, 3, set()) == (0, 0)      # both empty, equal -> 0
    assert run(3, 5, set()) == (3, 3)      # both empty, unequal -> smaller
    v = [1] * 12
    assert A.ekadhipatya_shodhana(v, set())[3] == 1 and A.ekadhipatya_shodhana(v, set())[4] == 1  # Cancer/Leo untouched


def test_shodhya_pinda(k):
    av = k["ashtakavarga"]
    signs = {p["name"]: p["sign_index"] for p in k["planets"]}
    for p, v in av["bav"].items():
        eka = v["ekadhipatya_shodhita"]
        assert v["rasi_pinda"] == sum(x * g for x, g in zip(eka, A.RASI_GUNAKARA))
        assert v["graha_pinda"] == sum(eka[signs[q]] * A.GRAHA_GUNAKARA[q] for q in A.SEVEN)
        assert v["shodhya_pinda"] == v["rasi_pinda"] + v["graha_pinda"]


def test_pdf_section(k):
    from app.report import _ashtakavarga
    html = _ashtakavarga(k)
    assert "<h2>Ashtakavarga</h2>" in html and "Shodhya Pinda" in html
    # BAV grid: head + 7 grahas + Lagna + SAV; reduced SAV: head + 2 rows;
    # reading: Purushartha row + planet grades head + 7; pinda: head + 7.
    assert ">337<" in html and html.count("<tr>") == (1 + 7 + 1 + 1) + (1 + 2) + (1 + 1 + 7) + (1 + 7)
    a = k["ashtakavarga"]["analysis"]
    assert "Ashtakavarga reading" in html
    assert ", ".join(map(str, a["strongest_houses"])) in html
    for n in ("kendra", "trikona", "dusthana"):
        assert f"<strong>{a['checks'][n + '_total']}</strong>" in html
    av = k["ashtakavarga"]
    assert f"<strong>{av['lagna_bav']['total']}</strong>" in html
    assert "Reduced Sarvashtakavarga" in html
    assert f"<strong>{av['sav']['ekadhipatya_total']}</strong>" in html
    assert f"<strong>{av['sav']['trikona_total']}</strong>" in html


def test_analysis(k):
    a = k["ashtakavarga"]["analysis"]
    assert a["strongest_houses"][0] == 11 and a["weakest_houses"][0] == 12
    assert sum(a["purushartha"].values()) == 337
    assert a["checks"]["11th_exceeds_10th"] and a["checks"]["1st_exceeds_12th"]
    assert a["planets"]["Jupiter"]["bindus_in_own_sign"] == 7
    assert a["planets"]["Jupiter"]["grade"] == "strong"


# ---------------------------------------------------------- Lagnashtakavarga
def test_lagna_table_is_bphs_66_66_to_68():
    assert A.LAGNA_BAV_TABLE == {
        "Sun": (3, 4, 6, 10, 11, 12), "Moon": (3, 6, 10, 11, 12), "Mars": (1, 3, 6, 10, 11),
        "Mercury": (1, 2, 4, 6, 8, 10, 11), "Jupiter": (1, 2, 4, 5, 6, 7, 9, 10, 11),
        "Venus": (1, 2, 3, 4, 5, 8, 9), "Saturn": (1, 3, 4, 6, 10, 11), "Lagna": (3, 6, 10, 11),
    }
    assert sum(len(v) for v in A.LAGNA_BAV_TABLE.values()) == A.LAGNA_BAV_TOTAL == 49


@pytest.mark.parametrize("dt,lat,lon", CHARTS)
def test_lagna_bav_every_chart(dt, lat, lon):
    av = build_kundali(name="t", birth_dt_utc=dt, lat=lat, lon=lon,
                       tz_offset_hours=0, place_label="p")["ashtakavarga"]
    lb = av["lagna_bav"]
    assert lb["total"] == 49 and sum(lb["by_sign"]) == 49
    assert [sum(col) for col in zip(*lb["prastara"].values())] == lb["by_sign"]
    assert lb["by_house"][0] == lb["by_sign"][av["lagna_sign"]] == lb["bindus_in_own_sign"]
    assert lb["trikona_shodhita"] == A.trikona_shodhana(lb["by_sign"])
    # Kept out of the SAV, which is the seven grahas' 337.
    assert av["sav"]["total"] == 337


def test_lagna_bav_hand_checked(k):
    # Scorpio Lagna (7). Sun in Scorpio gives the 3rd = Capricorn (9); the Lagna gives its
    # 3rd too; Moon in Scorpio also gives the 3rd: Capricorn gets those plus any others.
    lb = k["ashtakavarga"]["lagna_bav"]
    pr = lb["prastara"]
    assert pr["Lagna"][9] == 1 and pr["Lagna"][7] == 0   # Lagna gives 3rd, not 1st
    assert pr["Lagna"][(7 + 5) % 12] == 1 and pr["Lagna"][(7 + 9) % 12] == 1 and pr["Lagna"][(7 + 10) % 12] == 1


# -------------------------------------------------- Sarvashtakavarga reductions
@pytest.mark.parametrize("dt,lat,lon", CHARTS)
def test_reduced_sav_is_sum_of_reduced_bavs(dt, lat, lon):
    k = build_kundali(name="t", birth_dt_utc=dt, lat=lat, lon=lon, tz_offset_hours=0, place_label="p")
    av = k["ashtakavarga"]
    sav = av["sav"]
    for stage in ("trikona_shodhita", "ekadhipatya_shodhita"):
        want = [sum(av["bav"][p][stage][i] for p in A.SEVEN) for i in range(12)]
        assert sav[stage] == want
        assert sav[stage.replace("shodhita", "total")] == sum(want)
        lag = av["lagna_sign"]
        assert sav[stage.replace("shodhita", "by_house")] == [want[(lag + h) % 12] for h in range(12)]
    assert all(r <= t for r, t in zip(sav["ekadhipatya_shodhita"], sav["trikona_shodhita"]))
    assert all(t <= s for t, s in zip(sav["trikona_shodhita"], sav["by_sign"]))


def test_system_meta_documents_the_rules(k):
    m = k["ashtakavarga"]["system_meta"]
    assert "66.66" in m["lagna_bav_source"]
    assert "sum" in m["sav_reduction_rule"] and "seven" in m["sav_reduction_rule"]
    assert "337" in m["sav_scope"]
