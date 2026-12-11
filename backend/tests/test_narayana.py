"""Narayana Dasa against P.V.R. Narasimha Rao, "Vedic Astrology: An Integrated
Approach", chapter 18 (Table 40, Examples 66 and 67)."""

from datetime import datetime

from app.engine import narayana as N

# Example 66: Sun Cn, Moon Ta (exalted), Mars/Mercury/Venus Le, Jupiter Sc, Saturn Ta.
# Nodes are not given in the book; placed where they touch none of the tested signs.
EX66 = {"Sun": 3, "Moon": 1, "Mars": 4, "Mercury": 4, "Jupiter": 7, "Venus": 4,
        "Saturn": 1, "Rahu": 2, "Ketu": 8}
LON66 = {p: s * 30 + 10 for p, s in EX66.items()}


def test_progression_table_40():
    assert N.progression(7, {}) == [7, 2, 9, 4, 11, 6, 1, 8, 3, 10, 5, 0]
    assert N.progression(7, {"Saturn": 7}) == [7, 8, 9, 10, 11, 0, 1, 2, 3, 4, 5, 6]
    assert N.progression(7, {"Ketu": 7}) == [7, 0, 5, 10, 3, 8, 1, 6, 11, 4, 9, 2]
    assert N.progression(11, {}) == [11, 3, 7, 8, 0, 4, 5, 9, 1, 2, 6, 10]
    assert N.progression(11, {"Ketu": 11}) == [11, 7, 3, 2, 10, 6, 5, 1, 9, 8, 4, 0]
    assert N.progression(9, {}) == [9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 11, 10]
    assert N.progression(2, {}) == [2, 10, 6, 5, 1, 9, 8, 4, 0, 11, 7, 3]
    assert N.progression(3, {"Ketu": 3}) == [3, 4, 5, 6, 7, 8, 9, 10, 11, 0, 1, 2]


def test_years_example_66():
    exp = {4: 1, 9: 8, 2: 2, 0: 4, 5: 1, 3: 3, 8: 11, 1: 3, 6: 10, 11: 4}
    assert {s: N.dasa_years(s, EX66, LON66) for s in exp} == exp


def test_years_own_sign_and_exalted_edge():
    occ = dict(EX66, Mercury=5)                 # Mercury exalted in his own Virgo
    assert N.dasa_years(5, occ, LON66) == 12     # flat 12 (Ex 68: "Vi (12 years)")
    occ = dict(EX66, Venus=5)                    # Libra lord debilitated 12th forward
    assert N.dasa_years(6, occ, LON66) == 10     # count 12 -> 11, -1 debilitated


def test_antar_example_67():
    # Cp dasa, Cn stronger (more planets), Moon in Ta -> start Ta, even sign -> backward
    occ = {"Saturn": 4, "Moon": 1, "Sun": 3, "Mars": 3, "Mercury": 0, "Jupiter": 6,
           "Venus": 6, "Rahu": 5, "Ketu": 11}
    lon = {p: s * 30 + 10 for p, s in occ.items()}
    assert N.antar_sequence(9, occ, lon) == [1, 0, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2]
    occ_k = dict(occ, Ketu=3)                    # Ketu in the seed (Cn) reverses
    lon_k = {p: s * 30 + 10 for p, s in occ_k.items()}
    assert N.antar_sequence(9, occ_k, lon_k) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0]


def test_full_dasa_example_66():
    out = N.compute_narayana(EX66, LON66, 10, datetime(1912, 8, 1), datetime(1990, 1, 1), {})
    assert out["seed"] == "Leo" and out["direction"] == "forward"
    first = out["periods"][:12]
    assert [p["sign"] for p in first[:4]] == ["Leo", "Capricorn", "Gemini", "Scorpio"]
    second = out["periods"][12:]
    for a, b in zip(first, second):
        assert b["sign"] == a["sign"] and a["years"] + b["years"] == 12
        assert b["cycle"] == 2
    assert out["periods"][1]["start"][:7] == "1913-08"      # Le dasa is 1 year
    cur = [p for p in out["periods"] if p["is_current"]]
    assert len(cur) == 1 and out["current"]["dasa"] == cur[0]["sign"]
    for p in out["periods"]:
        assert len(p["antardashas"]) == 12


def test_zero_year_and_beyond_cycles():
    out = N.compute_narayana(EX66, LON66, 10, datetime(1912, 8, 1), datetime(2200, 1, 1), {})
    assert out["current"] is None
    assert all(p["years"] >= 0 for p in out["periods"])


def test_reference_flags():
    out = N.compute_narayana(EX66, LON66, 10, datetime(1912, 8, 1), datetime(1990, 1, 1),
                             {"A10": 9, "GL": 2})
    cp = next(p for p in out["periods"] if p["sign"] == "Capricorn")
    assert "A10 in sign" in cp["flags"]
    le = next(p for p in out["periods"] if p["sign"] == "Leo")
    assert le["flags"] == ["A10 aspected"]       # Le rasi-aspects Cp, not Ge


def test_nodes_exalt_per_book_table_6():
    # Aq dasa (even-footed, counted backward); Rahu the lord (Saturn sits in Aq)
    occ = dict(EX66, Saturn=10, Rahu=2, Ketu=8)  # Rahu exalted in Gemini
    lon = {p: s * 30 + 10 for p, s in occ.items()}
    assert N.dasa_years(10, occ, lon) == 8 + 1   # count Aq->Ge backward 9, -1, +1 exalted


def test_both_co_lords_in_scorpio_give_12():
    occ = dict(EX66, Mars=7, Ketu=7, Rahu=1)
    lon = {p: s * 30 + 10 for p, s in occ.items()}
    assert N.dasa_years(7, occ, lon) == 12


def test_zero_year_dasa_kept():
    occ = dict(EX66, Jupiter=9)                  # Sg lord debilitated, count 2 -> 0
    lon = {p: s * 30 + 10 for p, s in occ.items()}
    assert N.dasa_years(8, occ, lon) == 0
    out = N.compute_narayana(occ, lon, 10, datetime(1912, 8, 1), datetime(1990, 1, 1), {})
    sg = [p for p in out["periods"] if p["sign"] == "Sagittarius"]
    assert [p["years"] for p in sg] == [0, 12] and sg[0]["start"] == sg[0]["end"]
    assert sum(p["is_current"] for p in out["periods"]) == 1
