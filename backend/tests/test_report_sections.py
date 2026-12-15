"""PDF export: selectable sections and the Specialized Systems (BCP, Sudarshana) pages."""
from datetime import datetime

import pytest
from pydantic import ValidationError

from app.engine.kundali import build_kundali
from app.i18n import LANGS, set_lang, t, term
from app.models import ExportRequest
from app.report import SECTION_IDS, build_report_html


@pytest.fixture(scope="module")
def k():
    return build_kundali(name="t", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.671384,
                         lon=81.193991, tz_offset_hours=5.5, place_label="p",
                         asof_utc=datetime(2026, 12, 14, 6, 0))


def test_section_ids():
    assert SECTION_IDS["core"] == ["vimshottari", "yogini", "ashtottari", "chara", "kalachakra", "yogas", "strength",
                                   "ashtakavarga", "varshaphal", "gochar", "jaimini", "predictions"]
    assert SECTION_IDS["specialized"] == ["bcp", "sudarshana", "bnn", "kp"]


def test_default_is_everything(k):
    set_lang("en")
    h = build_report_html(k)
    for key in ("pdf.sp.bcp.title", "pdf.sp.sud.title", "pdf.sp.bnn.title", "pdf.sp.kp.title", "pdf.av.title"):
        assert t(key) in h
    assert h == build_report_html(k, sections=SECTION_IDS["core"] + SECTION_IDS["specialized"])


def test_only_chosen_sections(k):
    set_lang("en")
    h = build_report_html(k, sections=["bcp"])
    assert t("pdf.sp.bcp.title") in h and t("pdf.sp.sud.title") not in h
    assert t("pdf.av.title") not in h
    assert "Libra" in h and "2026" in h                       # the active BCP sign and year dates


def test_chara_only_among_secondary_dashas(k):
    set_lang("en")
    h = build_report_html(k, sections=["chara"])
    def head(key):
        return t("pdf.dashas.system", system=term("dasha_system", k["dashas"][key]["system"]))
    assert head("chara") in h and head("yogini") not in h and head("ashtottari") not in h
    assert f"<h3>{head('kalachakra')}</h3>" not in h and f"<h3>{head('chara')}</h3>" in h


def test_sudarshana_page(k):
    set_lang("en")
    h = build_report_html(k, sections=["sudarshana"])
    assert "<svg" in h and t("pdf.sp.sud.months") in h
    assert h.count("sud-active") == 3                         # one highlighted sector per ring


@pytest.mark.parametrize("lang", LANGS)
def test_specialized_pages_in_every_language(k, lang):
    set_lang(lang)
    try:
        h = build_report_html(k, sections=["bcp", "sudarshana"])
        assert t("pdf.sp.bcp.title") in h and t("pdf.sp.sud.title") in h
    finally:
        set_lang("en")


def test_export_request_checks_sections():
    with pytest.raises(ValidationError):
        ExportRequest(kundali={}, sections=["bcp", "tarot"])
    assert ExportRequest(kundali={}, sections=["bcp"]).sections == ["bcp"]
    assert ExportRequest(kundali={}).sections is None


def test_bcp_lord_ruling_only_the_activated_house(k):
    from app.report import _bcp
    set_lang("en")
    b = dict(k["specialized"]["bcp"], lord="Sun", lord_house=10, lord_sign="Leo", lord_house_lordships=[])
    h = _bcp(b)
    assert "Sun, placed in the 10th house (Leo)" in h and "also lord of" not in h


def test_no_specialized_block_renders_no_pages(k):
    set_lang("en")
    h = build_report_html(dict(k, specialized=None), sections=["bcp", "sudarshana"])
    assert t("pdf.sp.bcp.title") not in h


def test_bnn_page(k):
    set_lang("en")
    h = build_report_html(k, sections=["bnn"])
    assert t("pdf.sp.bnn.title") in h and t("pdf.sp.bcp.title") not in h
    for key in ("pdf.sp.bnn.directions", "pdf.sp.bnn.karakas", "pdf.sp.bnn.exchanges", "pdf.sp.bnn.transits"):
        assert t(key) in h
    assert "Jupiter" in h and "2027" in h                    # karaka card and an upcoming ingress date
    assert t("pdf.sp.bnn.rel.via_retrograde") in h            # Mercury retrograde links Saturn


@pytest.mark.parametrize("lang", LANGS)
def test_bnn_page_in_every_language(k, lang):
    set_lang(lang)
    try:
        assert t("pdf.sp.bnn.title") in build_report_html(k, sections=["bnn"])
    finally:
        set_lang("en")


def test_bnn_page_marks_retrograde_returns_and_hides_empty_transits(k):
    from app.report import _bnn
    set_lang("en")
    h = _bnn(k["bnn"])
    row = h[h.index("25 Jan 2027"):][:300]                 # 24 Jan 20:01 UTC = 25 Jan in IST
    assert t("pdf.sp.bnn.retro") in row                     # Jupiter moving back into Cancer
    empty = dict(k["bnn"], transits={"current": [], "upcoming": []})
    assert t("pdf.sp.bnn.transits") not in _bnn(empty)


def test_kp_page(k):
    set_lang("en")
    h = build_report_html(k, sections=["kp"])
    assert t("pdf.sp.kp.title") in h and t("pdf.sp.bnn.title") not in h
    for key in ("pdf.sp.kp.cusps", "pdf.sp.kp.planets", "pdf.sp.kp.house_sig", "pdf.sp.kp.events", "pdf.sp.kp.tested_note", "pdf.sp.kp.ruling",
                "pdf.sp.kp.ev.marriage", "pdf.sp.kp.ev.health_issue", "pdf.sp.kp.v.not_promised",
                "pdf.sp.kp.v.promised"):
        assert t(key) in h
    assert "Scorpio" in h and "2027" in h                      # KP Lagna and a dasha window date
    hs = k["kp"]["house_significators"]
    assert len(hs) == 12 and h.count("<tr><td><strong>") >= 12  # one row per house


def test_kp_page_when_unavailable_or_missing(k):
    from app.report import _kp
    set_lang("en")
    assert t("pdf.sp.kp.unavailable") in _kp({"available": False, "reason": "latitude"})
    assert _kp(None) == ""
    assert t("pdf.sp.kp.title") not in build_report_html({**k, "kp": None}, sections=["kp"])


@pytest.mark.parametrize("lang", LANGS)
def test_kp_page_in_every_language(k, lang):
    set_lang(lang)
    try:
        assert t("pdf.sp.kp.title") in build_report_html(k, sections=["kp"])
    finally:
        set_lang("en")


def test_kp_page_shows_both_house_lists_and_the_consistency_note(k):
    from app.report import _kp
    set_lang("en")
    h = _kp(k["kp"])
    m = next(e for e in k["kp"]["events"] if e["id"] == "marriage")
    assert f'Mars ({", ".join(map(str, m["sub_lord_houses"]))}) → Ketu ({", ".join(map(str, m["star_lord_houses"]))})' in h
    # 06:51 denies marriage but promises children, so the note shows; without notes it does not.
    assert t("pdf.sp.kp.note.children_without_marriage") in h
    assert t("pdf.sp.kp.note.children_without_marriage") not in _kp(dict(k["kp"], notes=[]))
    assert "bogus" not in _kp(dict(k["kp"], notes=["bogus"]))
