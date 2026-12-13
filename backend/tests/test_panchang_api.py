"""API layer for Panchang and Muhurta. Endpoints are called directly (as in
test_matching) and request validation is checked through the models, which is
what makes FastAPI answer 422."""
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app import main
from app.i18n import LANGS, set_lang, t, term
from app.models import MuhurtaRequest, PanchangExportRequest, PanchangRequest

BASE = {"latitude": 28.6139, "longitude": 77.2090, "tz_offset_hours": 5.5, "place_label": "New Delhi"}


def _panchang(**kw):
    return main.panchang(PanchangRequest(**{**BASE, "date": "2026-03-03", **kw}))


def test_panchang_endpoint():
    p = _panchang(lang="hi")
    assert p["tithi"][0]["name"] == "Purnima" and p["meta"] == {"lang": "hi", "place": "New Delhi"}


@pytest.mark.parametrize("body", [
    {"date": "2026-02-30"}, {"date": "03/03/2026"}, {"date": "2026-03-03", "lang": "fr"},
    {"date": "2026-03-03", "latitude": 95}, {"date": "2026-03-03", "tz_offset_hours": 20},
    {"date": "2026-03-03", "ayanamsa": "nope"},
])
def test_panchang_rejects_bad_input(body):
    with pytest.raises(ValidationError):
        PanchangRequest(**{**BASE, **body})


def test_muhurta_endpoint_personalised_without_personal_data():
    m = main.muhurta(MuhurtaRequest(**BASE, activity="vehicle", start_date="2027-02-01", days=10,
                                    natal_nakshatra_index=17, natal_moon_sign_index=7, lang="en"))
    assert m["personalised"] and m["windows"] and m["meta"]["lang"] == "en"
    assert set(MuhurtaRequest.model_fields) & {"name", "birth_date", "year", "month", "day"} == set()


@pytest.mark.parametrize("body", [
    {"activity": "party"}, {"days": 91}, {"days": 0}, {"direction": "up"},
    {"natal_nakshatra_index": 27, "natal_moon_sign_index": 1}, {"natal_nakshatra_index": 3},
    {"start_date": "2027-13-01"},
])
def test_muhurta_rejects_bad_input(body):
    base = {**BASE, "activity": "travel", "start_date": "2027-02-01", "days": 5}
    with pytest.raises(ValidationError):
        MuhurtaRequest(**{**base, **body})


@pytest.mark.parametrize("lang", LANGS)
def test_panchang_pdf_in_every_language(lang, monkeypatch):
    seen = {}
    monkeypatch.setattr(main.pdf_render, "render_pdf", lambda h: seen.setdefault("html", h) and b"%PDF-1.4 stub")
    p = _panchang(lang=lang)
    r = main.export_panchang_pdf(PanchangExportRequest(panchang=p))
    assert r.status_code == 200 and r.body.startswith(b"%PDF")
    assert "filename*=UTF-8''" in r.headers["content-disposition"]
    set_lang(lang)
    try:
        h = seen["html"]
        assert t("pdf.pc.title") in h and term("tithi", "Purnima") in h and term("choghadiya", "Amrit") in h
        if lang != "en":  # every Panchang term the PDF shows has a native name
            for cat, ident in [("tithi", "Purnima"), ("paksha", "Shukla"), ("karana", "Bava"),
                               ("choghadiya", "Amrit"), ("lunar_month", "Phalguna"), ("panchang_yoga", "Sukarma")]:
                assert term(cat, ident) != ident
    finally:
        set_lang("en")


def test_panchang_pdf_renders_real_pdf():
    r = main.export_panchang_pdf(PanchangExportRequest(panchang=_panchang(lang="en")))
    assert r.body[:4] == b"%PDF" and len(r.body) > 5000


def test_panchang_pdf_escapes_and_rejects_malformed(monkeypatch):
    seen = {}
    monkeypatch.setattr(main.pdf_render, "render_pdf", lambda h: seen.setdefault("html", h) and b"%PDF")
    p = _panchang()
    p["meta"]["place"] = "<script>x</script>"
    p["tithi"][0]["name"] = "<b>x</b>"
    assert main.export_panchang_pdf(PanchangExportRequest(panchang=p)).status_code == 200
    assert "<script>" not in seen["html"] and "<b>x</b>" not in seen["html"]
    with pytest.raises(HTTPException) as e:
        main.export_panchang_pdf(PanchangExportRequest(panchang={"x": 1}))
    assert e.value.status_code == 422


@pytest.mark.parametrize("body", [{"date": "9999-12-31"}, {"date": "1500-01-01"}, {"date": "2026-06-21", "latitude": 65.9}])
def test_panchang_rejects_out_of_range(body):
    with pytest.raises(ValidationError):
        PanchangRequest(**{**BASE, **body})


def test_panchang_highest_latitude_works_and_engine_errors_are_422(monkeypatch):
    assert main.panchang(PanchangRequest(**{**BASE, "date": "2026-06-21", "latitude": 65.0, "longitude": 25.0, "tz_offset_hours": 3}))["sunrise"]
    def polar(*a, **k):
        raise ValueError("the sun does not rise and set here on this date (polar day or night)")
    monkeypatch.setattr(main.panchang_engine, "compute_panchang", polar)
    with pytest.raises(HTTPException) as e:
        main.panchang(PanchangRequest(**{**BASE, "date": "2026-06-21"}))
    assert e.value.status_code == 422


def test_muhurta_passes_timezone_to_engine(monkeypatch):
    seen = {}
    monkeypatch.setattr(main.muhurta_engine, "find_muhurta", lambda *a, **k: seen.update(k) or {"windows": []})
    main.muhurta(MuhurtaRequest(**BASE, activity="travel", start_date="2027-03-20", days=5, timezone="Europe/London"))
    assert seen["tz_name"] == "Europe/London"


def test_muhurta_direction_only_for_travel_and_timezone_checked():
    base = {**BASE, "start_date": "2027-02-01", "days": 5}
    with pytest.raises(ValidationError):
        MuhurtaRequest(**base, activity="marriage", direction="east")
    with pytest.raises(ValidationError):
        MuhurtaRequest(**base, activity="travel", timezone="Mars/Olympus")
    assert MuhurtaRequest(**base, activity="travel", timezone="Asia/Kolkata").timezone == "Asia/Kolkata"
    with pytest.raises(ValidationError):
        MuhurtaRequest(**{**base, "start_date": "2399-12-20", "days": 30}, activity="travel")
