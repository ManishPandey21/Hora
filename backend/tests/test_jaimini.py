"""Jaimini primitives, checked against the worked examples in P.V.R. Narasimha Rao,
"Vedic Astrology: An Integrated Approach"."""

from app.engine import jaimini as J


def _lon(sign: int, d: int, m: int = 0) -> float:
    return sign * 30 + d + m / 60


def test_rasi_aspects():                      # section 10.3
    assert sorted(J.rasi_aspects(0)) == [4, 7, 10]
    assert sorted(J.rasi_aspects(1)) == [3, 6, 9]
    assert sorted(J.rasi_aspects(2)) == [5, 8, 11]
    for s in range(12):                      # symmetric
        assert all(s in J.rasi_aspects(t) for t in J.rasi_aspects(s))


def test_odd_footed():
    assert [s for s in range(12) if J.odd_footed(s)] == [0, 1, 2, 6, 7, 8]


def test_karakas_example_28():
    lon = {"Sun": _lon(2, 12, 47), "Moon": _lon(0, 20, 28), "Mars": _lon(2, 13, 51),
           "Mercury": _lon(2, 25, 18), "Jupiter": _lon(1, 5, 40), "Venus": _lon(2, 17, 21),
           "Saturn": _lon(1, 2, 28), "Rahu": _lon(3, 1, 43), "Ketu": _lon(9, 1, 43)}
    ks = J.chara_karakas(lon)
    assert [k["planet"] for k in ks] == ["Rahu", "Mercury", "Moon", "Venus", "Mars",
                                         "Sun", "Jupiter", "Saturn"]
    assert [k["symbol"] for k in ks] == ["AK", "AmK", "BK", "MK", "PiK", "PK", "GK", "DK"]
    assert abs(ks[0]["advancement"] - (28 + 17 / 60)) < 1e-3


def test_arudha_example_29():                 # section 9.2
    assert J.arudha(5, 11) == 2               # Vi lagna, Mercury in Pi -> AL Ge (exception)
    assert J.arudha(9, 0) == 0                # Cp, Saturn in Ar -> Cn is 7th -> Ar
    assert J.arudha(0, 0) == 9                # Ar, Mars in Ar -> Cp
    assert J.arudha(6, 11) == 4               # Li, Venus in Pi -> Le
    assert J.arudha(4, 11) == 6               # Le, Sun in Pi -> Li (UL)


def test_special_lagnas_examples():           # Examples 8, 9, 10
    r = J.special_lagnas(_lon(9, 24, 17), 766, _lon(5, 25, 5), _lon(6, 13, 6))
    assert abs(r["hl"] - _lon(10, 17, 17)) < 0.01
    assert abs(r["gl"] - _lon(5, 21, 47)) < 0.01
    assert abs(r["sl"] - _lon(11, 18, 47)) < 0.05


def _occ(**kw):
    base = {"Sun": 4, "Moon": 4, "Mars": 4, "Mercury": 4, "Jupiter": 4, "Venus": 4,
            "Saturn": 4, "Rahu": 4, "Ketu": 10}
    base.update(kw)
    return base


def test_stronger_lord_basic_rule():          # 15.5.1: co-lord in the sign -> the other
    occ = _occ(Saturn=10, Rahu=3, Ketu=9)
    assert J.stronger_lord(10, occ, {p: s * 30 + 5 for p, s in occ.items()}) == "Rahu"
    assert J.stronger_lord(0, occ, {}) == "Mars"


def test_stronger_lord_more_company():        # rule 1: Saturn in Pi with Mars+Sun beats Rahu+Jup
    occ = {"Saturn": 11, "Mars": 11, "Sun": 11, "Rahu": 0, "Jupiter": 0, "Ketu": 6,
           "Moon": 2, "Mercury": 3, "Venus": 5}
    lon = {p: s * 30 + 5 for p, s in occ.items()}
    assert J.stronger_lord(10, occ, lon) == "Saturn"


def test_stronger_lord_jup_merc_dispositor(): # rule 2 example: Saturn+Mercury in Ge vs Rahu Ar
    occ = {"Saturn": 2, "Mercury": 2, "Rahu": 0, "Mars": 4, "Jupiter": 1, "Ketu": 6,
           "Sun": 8, "Moon": 9, "Venus": 11}
    lon = {p: s * 30 + 5 for p, s in occ.items()}
    # Rahu is "with" nobody, Saturn with Mercury -> rule 1 already gives Saturn
    assert J.stronger_lord(10, occ, lon) == "Saturn"


def test_stronger_rasi_rules():               # 15.5.2
    occ = {"Saturn": 0, "Jupiter": 0, "Venus": 6, "Mars": 3, "Sun": 3, "Moon": 9,
           "Mercury": 9, "Rahu": 2, "Ketu": 8}
    lon = {p: s * 30 + 5 for p, s in occ.items()}
    assert J.stronger_rasi(0, 6, occ, lon) == 0                        # rule 1
    occ2 = {"Jupiter": 0, "Mercury": 1, "Venus": 1, "Mars": 5, "Sun": 3, "Moon": 3,
            "Saturn": 9, "Rahu": 9, "Ketu": 6}     # one planet each in Ar and Li
    lon2 = {p: s * 30 + 5 for p, s in occ2.items()}
    # Ar holds Jupiter (1); Li is rasi-aspected by Mercury and lord Venus from Ta (2)
    assert J.stronger_rasi(0, 6, occ2, lon2) == 6
