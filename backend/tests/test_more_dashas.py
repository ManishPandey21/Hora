from datetime import datetime

import pytest

from app.engine import constants as C
from app.engine import yogini, ashtottari, chara

BIRTH = datetime(1979, 11, 21, 1, 21)          # 06:51 IST
ASOF = datetime(2026, 12, 13)
MOON = 230.387951                               # Jyeshtha 2


def _span_years(node):
    s = datetime.fromisoformat(node["start"][:-1])
    e = datetime.fromisoformat(node["end"][:-1])
    return (e - s).days / C.SIDEREAL_YEAR_DAYS


def _check_tree(tree):
    mds = tree["mahadashas"]
    for a, b in zip(mds, mds[1:]):
        assert a["end"] == b["start"]
    for md in mds:
        ads = md["antardashas"]
        assert ads[0]["start"] == md["start"] and ads[-1]["end"] == md["end"]
        assert sum(a["years"] for a in ads) == pytest.approx(md["years"], abs=1e-3)
    assert sum(1 for m in mds if m["active"]) == 1
    act = next(m for m in mds if m["active"])
    assert tree["active"]["mahadasha"] == act["lord"]
    assert tree["active"]["antardasha"] == next(a["lord"] for a in act["antardashas"] if a["active"])
    # covers at least 120 years of life
    assert datetime.fromisoformat(mds[-1]["end"][:-1]).year >= BIRTH.year + 120


@pytest.mark.parametrize("nak,start", [(0, "Bhramari"), (5, "Mangala"), (13, "Mangala"),
                                       (21, "Mangala"), (4, "Sankata"), (17, "Bhadrika")])
def test_yogini_start(nak, start):
    lon = nak * 360 / 27 + 0.01
    assert yogini.compute_yogini(lon, BIRTH, ASOF)["start_lord"] == start


def test_yogini_reference_chart():
    y = yogini.compute_yogini(MOON, BIRTH, ASOF)
    assert y["system"] == "Yogini" and y["kind"] == "yogini"
    assert y["balance_years"] == pytest.approx(3.6046, abs=1e-3)
    first = y["mahadashas"][0]
    assert first["lord"] == "Bhadrika" and first["planet"] == "Mercury" and first["years"] == 5
    assert [m["lord"] for m in y["mahadashas"][:3]] == ["Bhadrika", "Ulka", "Siddha"]
    assert [a["lord"] for a in first["antardashas"][:2]] == ["Bhadrika", "Ulka"]
    assert first["antardashas"][1]["years"] == pytest.approx(5 * 6 / 36, abs=1e-4)
    assert sum(yogini.YEARS.values()) == 36
    _check_tree(y)


def test_ashtottari_reference_chart():
    a = ashtottari.compute_ashtottari(MOON, BIRTH, ASOF, lagna_sign=7, occ={"Mars": 7, "Rahu": 4})
    assert a["start_lord"] == "Mercury"
    assert a["balance_years"] == pytest.approx((19 * 40 / 3 - MOON) / 40 * 17, abs=1e-3)   # Mula ends 253°20′
    assert [m["lord"] for m in a["mahadashas"][:3]] == ["Mercury", "Saturn", "Jupiter"]
    md = a["mahadashas"][1]
    assert [x["lord"] for x in md["antardashas"]][:2] == ["Saturn", "Jupiter"]
    assert md["antardashas"][1]["years"] == pytest.approx(10 * 19 / 108, abs=1e-4)
    assert sum(ashtottari.YEARS.values()) == 108
    _check_tree(a)


@pytest.mark.parametrize("lon,lord", [
    (5 * 360 / 27 + 0.1, "Sun"),            # Ardra
    (9 * 360 / 27 + 0.1, "Moon"),           # Magha
    (277.0, "Saturn"),                       # Abhijit
    (282.0, "Saturn"),                       # Shravana
    (0.1, "Rahu"),                           # Ashwini
    (2 * 360 / 27 + 0.1, "Venus"),          # Krittika
])
def test_ashtottari_groups(lon, lord):
    assert ashtottari.compute_ashtottari(lon, BIRTH, ASOF, 0, {"Mars": 0, "Rahu": 0})["start_lord"] == lord




def test_ashtottari_applicability():
    # Lagna Scorpio, lord Mars in Scorpio; Rahu in Cancer = 9th from Mars -> trikona.
    a = ashtottari.compute_ashtottari(MOON, BIRTH, ASOF, 7, {"Mars": 7, "Rahu": 3})
    assert a["applicability"] == {"rahu_house_from_lagna_lord": 9, "rahu_in_lagna": False, "met": True}
    b = ashtottari.compute_ashtottari(MOON, BIRTH, ASOF, 7, {"Mars": 7, "Rahu": 8})
    assert b["applicability"]["met"] is False
    c = ashtottari.compute_ashtottari(MOON, BIRTH, ASOF, 7, {"Mars": 3, "Rahu": 7})
    assert c["applicability"]["rahu_in_lagna"] is True and c["applicability"]["met"] is False


def _occ_reference():
    # Reference chart sign indexes (Scorpio Lagna).
    return {"Sun": 7, "Moon": 7, "Mars": 4, "Mercury": 7, "Jupiter": 4, "Venus": 7,
            "Saturn": 5, "Rahu": 4, "Ketu": 10}


def test_chara_order_and_years():
    occ = _occ_reference()
    lon = {p: s * 30 + 10 for p, s in occ.items()}
    c = chara.compute_chara(occ, lon, 7, BIRTH, ASOF)
    assert c["kind"] == "sign" and c["direction"] == "backward"      # 9th = Cancer, even-footed
    signs = [m["lord"] for m in c["mahadashas"][:12]]
    assert signs[:3] == ["Scorpio", "Libra", "Virgo"]
    assert sorted(signs) == sorted(C.SIGNS)
    # Libra (odd-footed: count forward) to Venus in Scorpio = 2 -> 1 year.
    assert c["mahadashas"][1]["years"] == 1
    # Virgo (even-footed: count backward) to Mercury in Scorpio: Vi->Sc backward = 11 -> 10 years.
    assert c["mahadashas"][2]["years"] == 10
    # second cycle is 12 minus the first
    assert all(c["mahadashas"][i + 12]["years"] == 12 - c["mahadashas"][i]["years"] for i in range(12))
    assert c["mahadashas"][0]["start"] == BIRTH.isoformat() + "Z"


def test_chara_exaltation_and_own_sign():
    occ = {p: 0 for p in C.PLANETS}
    occ.update({"Sun": 0, "Mars": 0, "Ketu": 6, "Rahu": 0})
    lon = {p: s * 30 + 10 for p, s in occ.items()}
    c = chara.compute_chara(occ, lon, 0, BIRTH, ASOF)       # Aries Lagna, 9th Sagittarius odd -> forward
    assert c["direction"] == "forward"
    assert c["mahadashas"][0]["lord"] == "Aries" and c["mahadashas"][0]["years"] == 12   # Mars in Aries
    leo = next(m for m in c["mahadashas"][:12] if m["lord"] == "Leo")
    # Leo even-footed: count backward Leo -> Aries = 5, -1 = 4, Sun exalted +1 = 5
    assert leo["years"] == 5


def test_chara_antardashas_follow_the_9th_from_each_md_sign():
    occ = _occ_reference()
    lon = {p: s * 30 + 10 for p, s in occ.items()}
    c = chara.compute_chara(occ, lon, 7, BIRTH, ASOF)
    by = {m["lord"]: m for m in c["mahadashas"] if m["cycle"] == 1}
    # Libra: 9th = Gemini (odd-footed) -> forward, Scorpio first, Libra last.
    ads = [a["lord"] for a in by["Libra"]["antardashas"]]
    assert ads[0] == "Scorpio" and ads[-1] == "Libra" and len(ads) == 12
    # Virgo: 9th = Taurus (odd-footed) -> forward even though Virgo itself is even-footed.
    assert [a["lord"] for a in by["Virgo"]["antardashas"]][:2] == ["Libra", "Scorpio"]
    # Taurus: 9th = Capricorn (even-footed) -> backward although Taurus is odd-footed.
    assert [a["lord"] for a in by["Taurus"]["antardashas"]][:2] == ["Aries", "Pisces"]
    assert by["Taurus"]["antardashas"][-1]["lord"] == "Taurus"


def test_chara_system_meta_documents_the_rules():
    occ = _occ_reference()
    lon = {p: s * 30 + 10 for p, s in occ.items()}
    meta = chara.compute_chara(occ, lon, 7, BIRTH, ASOF)["system_meta"]
    assert meta["tradition"] == "K.N. Rao (Bharatiya Vidya Bhavan)"
    assert "9th from the Mahadasha sign" in meta["antardasha_rule"]
    assert "last" in meta["antardasha_rule"]
    assert "9th from the Lagna" in meta["direction_rule"]


ABHIJIT = (276 + 40 / 60, 280 + 53 / 60 + 20 / 3600)


@pytest.mark.parametrize("lon,balance", [
    (ABHIJIT[0], 5.0),                     # start of Abhijit: Abhijit + Shravana remain
    (ABHIJIT[1], 2.5),                     # start of Shravana's remaining span
    ((ABHIJIT[0] + ABHIJIT[1]) / 2, 3.75), # half of Abhijit left + Shravana
    (253 + 1 / 3, 10.0),                   # start of Purva Ashadha: the whole group
    (266 + 2 / 3 + 5, 2.5 * 0.5 + 5.0),    # middle of U.Ashadha's 10° (first 3 padas)
])
def test_ashtottari_abhijit_span_per_nakshatra(lon, balance):
    a = ashtottari.compute_ashtottari(lon, BIRTH, ASOF, 0, {"Mars": 0, "Rahu": 0})
    assert a["start_lord"] == "Saturn"
    assert a["balance_years"] == pytest.approx(balance, abs=1e-3)


def test_ashtottari_other_groups_unchanged():
    # Mercury group (Anuradha, Jyeshtha, Mula): equal spans, so per-nakshatra = arc method.
    a = ashtottari.compute_ashtottari(MOON, BIRTH, ASOF, 7, {"Mars": 7, "Rahu": 4})
    assert a["balance_years"] == pytest.approx((19 * 40 / 3 - MOON) / 40 * 17, abs=1e-3)


def test_ashtottari_applicable_flag_and_meta():
    from app.i18n import set_lang
    ok = ashtottari.compute_ashtottari(MOON, BIRTH, ASOF, 7, {"Mars": 7, "Rahu": 3})
    assert ok["applicable"] is True and "9th" in ok["applicable_reason"]
    bad = ashtottari.compute_ashtottari(MOON, BIRTH, ASOF, 7, {"Mars": 3, "Rahu": 7})
    assert bad["applicable"] is False and "not met" in bad["applicable_reason"]
    meta = ok["system_meta"]
    assert meta["abhijit_span"] == {"from": "276°40′00″", "to": "280°53′20″",
                                    "definition": "4th pada of Uttara Ashadha + first 1/15 of Shravana"}
    assert "BPHS" in meta["source"] and "Jagannatha Hora" in meta["source"]
    set_lang("hi")
    try:
        hi = ashtottari.compute_ashtottari(MOON, BIRTH, ASOF, 7, {"Mars": 7, "Rahu": 3})
        assert "राहु" in hi["applicable_reason"]
    finally:
        set_lang("en")


def test_kundali_carries_the_new_systems():
    from tests.test_i18n import _req
    from app.main import compute_kundali
    k = compute_kundali(_req("en"))
    assert set(k["dashas"]) == {"yogini", "ashtottari", "chara", "kalachakra"}
    assert k["dashas"]["yogini"]["start_lord"] == "Bhadrika"
    assert k["dashas"]["ashtottari"]["start_lord"] == "Mercury"
    assert k["dashas"]["chara"]["mahadashas"][0]["lord"] == "Scorpio"
    for tree in k["dashas"].values():
        _check_tree(tree)


@pytest.mark.parametrize("lang", ["en", "hi", "ta"])
def test_pdf_has_the_other_dasha_systems(lang):
    from tests.test_i18n import _req
    from app.main import compute_kundali
    from app import report
    from app.i18n import set_lang, t, term
    k = compute_kundali(_req(lang))
    set_lang(lang)
    try:
        html = report.build_report_html(k)
        assert t("pdf.dashas.title") in html
        assert term("yogini", "Bhadrika") in html and term("sign", "Scorpio") in html
        assert term("dasha_system", "Ashtottari") in html
        if lang != "en":
            assert term("yogini", "Bhadrika") != "Bhadrika"
    finally:
        set_lang("en")


def test_chara_skips_zero_year_dashas():
    # Sagittarius Lagna, Jupiter debilitated in Capricorn -> Sagittarius gets 0 years (cycle 1);
    # Mars in Aries -> Aries 12 in cycle 1, so 0 in cycle 2.
    occ = {p: 3 for p in C.PLANETS}
    occ.update({"Jupiter": 9, "Mars": 0, "Rahu": 2, "Ketu": 8})
    lon = {p: s * 30 + 10 for p, s in occ.items()}
    c = chara.compute_chara(occ, lon, 8, BIRTH, ASOF)
    assert all(m["years"] > 0 for m in c["mahadashas"])
    assert "Sagittarius" not in [m["lord"] for m in c["mahadashas"] if m["cycle"] == 1]
    assert "Aries" not in [m["lord"] for m in c["mahadashas"] if m["cycle"] == 2]
    assert "Aries" in [m["lord"] for m in c["mahadashas"] if m["cycle"] == 1]
    for a, b in zip(c["mahadashas"], c["mahadashas"][1:]):
        assert a["end"] == b["start"]


def test_last_antardasha_is_active_up_to_the_md_end():
    from app.engine.period_tree import build, add_years
    start = datetime(2000, 1, 1)
    plan = [("A", 1.0, [("x", 1 / 3), ("y", 1 / 3), ("z", 1 / 3)]), ("B", 1.0, [("q", 1.0)])]
    md_end = add_years(start, 1.0)
    from datetime import timedelta
    mds, active = build(plan, start, md_end - timedelta(microseconds=1))
    assert active == {"mahadasha": "A", "antardasha": "z"}


def test_pdf_section_escapes_values():
    from app import report
    from tests.test_i18n import _req
    from app.main import compute_kundali
    k = compute_kundali(_req("en"))
    k["dashas"]["chara"]["mahadashas"][0]["lord"] = "<script>x</script>"
    k["dashas"]["yogini"]["moon_nakshatra"] = "<b>n</b>"
    html_ = report._more_dashas(k)
    assert "<script>" not in html_ and "<b>n</b>" not in html_


@pytest.mark.parametrize("lang", ["en", "mr"])
def test_pdf_chara_states_co_lord_rule_and_marks_cycle_two(lang):
    from tests.test_i18n import _req
    from app.main import compute_kundali
    from app import report
    from app.i18n import set_lang, t
    k = compute_kundali(_req(lang))
    set_lang(lang)
    try:
        html_ = report._more_dashas(k)
        assert t("pdf.dashas.chara.colord") in html_
        n2 = sum(1 for m in k["dashas"]["chara"]["mahadashas"] if m["cycle"] == 2)
        assert html_.count(t("pdf.dashas.cycle2")) == n2 > 0
    finally:
        set_lang("en")
