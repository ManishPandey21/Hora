from datetime import datetime

import pytest

from app.engine import kalachakra as K
from tests.test_more_dashas import ASOF, BIRTH, MOON, _check_tree, _span_years

PADA = 360.0 / 108


def _lon(nak: int, pada: int, frac: float) -> float:
    """Longitude `frac` of the way through pada 1..4 of nakshatra 0..26."""
    return (nak * 4 + pada - 1 + frac) * PADA


SIGN_YEARS = {"Aries": 7, "Taurus": 16, "Gemini": 9, "Cancer": 21, "Leo": 5, "Virgo": 9,
              "Libra": 16, "Scorpio": 7, "Sagittarius": 10, "Capricorn": 4, "Aquarius": 4,
              "Pisces": 10}


def test_every_pada_has_nine_signs_and_the_bphs_paramayus():
    for nak in range(27):
        for pada in range(1, 5):
            info = K.pada_info(_lon(nak, pada, 0.5))
            assert len(info["signs"]) == 9
            assert info["paramayus"] == sum(SIGN_YEARS[s] for s in info["signs"])
            # savya padas 1..4 give 100, 85, 83, 86; apasavya the reverse
            want = [100, 85, 83, 86] if info["group"] == "savya" else [86, 83, 85, 100]
            assert info["paramayus"] == want[pada - 1]


@pytest.mark.parametrize("nak,group", [(0, "savya"), (1, "savya"), (2, "savya"), (3, "apasavya"),
                                       (4, "apasavya"), (5, "apasavya"), (6, "savya"), (9, "apasavya"),
                                       (21, "apasavya"), (26, "savya")])
def test_savya_and_apasavya_nakshatras(nak, group):
    assert K.pada_info(_lon(nak, 1, 0.5))["group"] == group


def test_bphs_tables_for_ashwini_bharani_and_rohini():
    a2 = K.pada_info(_lon(0, 2, 0.5))
    assert a2["signs"] == ["Capricorn", "Aquarius", "Pisces", "Scorpio", "Libra", "Virgo",
                           "Cancer", "Leo", "Gemini"]
    assert (a2["deha"], a2["jeeva"]) == ("Capricorn", "Gemini")
    b1 = K.pada_info(_lon(1, 1, 0.5))
    assert b1["signs"] == ["Scorpio", "Libra", "Virgo", "Cancer", "Leo", "Gemini", "Taurus",
                           "Aries", "Pisces"]
    r1 = K.pada_info(_lon(3, 1, 0.5))
    assert r1["signs"] == ["Sagittarius", "Capricorn", "Aquarius", "Pisces", "Aries", "Taurus",
                           "Gemini", "Leo", "Cancer"]
    # Apasavya: the last sign is Deha, the first Jeeva (BPHS: Rohini 1st pada, Cancer Deha, Sagittarius Jeeva)
    assert (r1["deha"], r1["jeeva"]) == ("Cancer", "Sagittarius")


def test_krittika_repeats_ashwini_and_ardra_repeats_rohini():
    for pada in range(1, 5):
        assert K.pada_info(_lon(2, pada, .5))["signs"] == K.pada_info(_lon(0, pada, .5))["signs"]
        assert K.pada_info(_lon(5, pada, .5))["signs"] == K.pada_info(_lon(3, pada, .5))["signs"]


def test_balance_walks_the_elapsed_paramayus_through_the_signs():
    # 15% of Ashwini 1 (100 yrs) = 15 yrs gone: Aries 7 + 8 of Taurus's 16.
    k = K.compute_kalachakra(_lon(0, 1, 0.15), BIRTH, ASOF)
    assert k["start_lord"] == "Taurus"
    assert k["balance_years"] == pytest.approx(8.0, abs=1e-6)
    first = k["mahadashas"][0]
    assert first["lord"] == "Taurus" and first["years"] == 16
    assert _span_years({"start": first["start"], "end": iso(BIRTH)}) == pytest.approx(8.0, abs=1e-2)
    lords = [m["lord"] for m in k["mahadashas"]]
    # rest of Ashwini 1, then Ashwini 2 (the next pada in the zodiac)
    assert lords[:9] == ["Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio",
                         "Sagittarius", "Capricorn"]
    assert k["mahadashas"][8]["nakshatra"] == "Ashwini" and k["mahadashas"][8]["pada"] == 2


def iso(dt: datetime) -> str:
    return dt.isoformat() + "Z"


def test_antardashas_run_from_the_md_sign_through_its_pada():
    k = K.compute_kalachakra(_lon(0, 1, 0.15), BIRTH, ASOF)
    ta = k["mahadashas"][0]
    ads = ta["antardashas"]
    assert [a["lord"] for a in ads] == ["Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra",
                                        "Scorpio", "Sagittarius", "Aries"]
    assert ads[1]["years"] == pytest.approx(16 * 9 / 100, abs=1e-4)


def test_gatis_are_marked_on_the_jumps():
    # Ashwini 2: Pi -> Sc (Simhavalokana), Vi -> Cn and Le -> Ge (Manduka)
    k = K.compute_kalachakra(_lon(0, 2, 0.01), BIRTH, ASOF)
    g = {m["lord"]: m.get("gati") for m in k["mahadashas"][:9]}
    assert g["Scorpio"] == "Simhavalokana"
    assert g["Cancer"] == "Manduka" and g["Gemini"] == "Manduka"
    assert g["Aquarius"] is None and g["Libra"] is None and g["Leo"] is None
    # Rohini 1: ... Gemini, Leo, Cancer -> Leo -> Cancer is Markati
    r = K.compute_kalachakra(_lon(3, 1, 0.01), BIRTH, ASOF)
    assert [m.get("gati") for m in r["mahadashas"][6:9]] == [None, "Manduka", "Markati"]
    assert r["deha"] == "Cancer" and r["jeeva"] == "Sagittarius" and r["group"] == "apasavya"


def test_gati_does_not_change_period_lengths():
    k = K.compute_kalachakra(_lon(0, 2, 0.01), BIRTH, ASOF)
    for m in k["mahadashas"]:
        assert m["years"] == SIGN_YEARS[m["lord"]]


def test_reference_chart_tree_is_consistent():
    k = K.compute_kalachakra(MOON, BIRTH, ASOF)
    assert k["system"] == "Kalachakra" and k["kind"] == "sign"
    assert k["moon_nakshatra"] == "Jyeshtha" and k["moon_pada"] == 2
    _check_tree(k)
    assert k["system_meta"]["source"].startswith("BPHS")


@pytest.mark.parametrize("lang", ["en", "hi"])
def test_pdf_shows_kalachakra_with_its_note_and_gatis(lang):
    from app import report
    from app.i18n import set_lang, t, term
    from app.main import compute_kundali
    from tests.test_i18n import _req
    k = compute_kundali(_req(lang))
    d = k["dashas"]["kalachakra"]
    set_lang(lang)
    try:
        html_ = report._more_dashas(k)
        assert t("pdf.dashas.system", system=term("dasha_system", "Kalachakra")) in html_
        assert t("pdf.dashas.kalachakra.gati") in html_
        gatis = [m["gati"] for m in d["mahadashas"] if m["gati"]]
        assert gatis and all(f"({term('kalachakra', g)})" in html_ for g in gatis)
    finally:
        set_lang("en")
