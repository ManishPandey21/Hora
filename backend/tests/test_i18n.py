import json
import threading
from pathlib import Path

import pytest

from app import i18n
from app.i18n import LANGS, set_lang, get_lang, t, term, term_label, yoga_term

GLOSS = Path(i18n.__file__).parent / "glossary"


@pytest.fixture(autouse=True)
def _reset_lang():
    set_lang("en")
    yield
    set_lang("en")


def test_term_and_label():
    set_lang("hi")
    assert term("planet", "Jupiter") == "गुरु"
    assert term_label("planet", "Jupiter") == "गुरु (Jupiter)"
    assert term("planet", "Pluto") == "Pluto"
    set_lang("en")
    assert term("planet", "Jupiter") == "Jupiter" and term_label("planet", "Jupiter") == "Jupiter"


def test_yoga_names_with_parts():
    set_lang("te")
    assert yoga_term("Gajakesari Yoga") == "గజకేసరి యోగం"
    assert yoga_term("Neecha Bhanga (Moon)") == "నీచభంగం (చంద్రుడు)"
    assert yoga_term("Hamsa Yoga (Pancha Mahapurusha)") == "హంస యోగం (పంచ మహాపురుష)"
    assert yoga_term("Vimala Vipareeta Raja Yoga") == "విమల విపరీత రాజయోగం"
    assert yoga_term("Grahan Dosha (Sun-Rahu)") == "గ్రహణ దోషం (సూర్యుడు-రాహువు)"
    assert yoga_term("Unknown Yoga") == "Unknown Yoga"


def test_glossaries_share_categories_and_keys():
    ref = json.loads((GLOSS / "hi.json").read_text())
    for lang in LANGS[1:]:
        g = json.loads((GLOSS / f"{lang}.json").read_text())
        assert {c: sorted(v) for c, v in g.items()} == {c: sorted(v) for c, v in ref.items()}, lang
        assert all(isinstance(x, str) and x for v in g.values() for x in v.values())


def test_t_falls_back_to_english(monkeypatch):
    monkeypatch.setitem(i18n._MESSAGES, "en", {"x.greet": "Hello {name}"})
    monkeypatch.setitem(i18n._MESSAGES, "hi", {})
    set_lang("hi")
    assert t("x.greet", name="A") == "Hello A"
    with pytest.raises(KeyError):
        t("x.missing")


def test_language_is_context_local():
    set_lang("ta")
    seen = []
    th = threading.Thread(target=lambda: seen.append(get_lang()))
    th.start(); th.join()
    assert seen == ["en"] and get_lang() == "ta"


def test_unknown_language_is_rejected():
    with pytest.raises(ValueError):
        set_lang("fr")


def _req(lang="en"):
    from app.models import KundaliRequest
    return KundaliRequest(name="x", year=1979, month=11, day=21, hour=6, minute=51, tz_offset_hours=5.5,
                          latitude=18.67, longitude=81.19, place_label="p", lang=lang,
                          asof="2026-12-12T00:00:00Z")


def test_api_echoes_lang_and_localizes_sentences():
    from app.main import compute_kundali
    en = compute_kundali(_req("en"))
    hi = compute_kundali(_req("hi"))
    assert en["meta"]["lang"] == "en" and hi["meta"]["lang"] == "hi"
    # identifiers stay English, sentences change
    assert [y["name"] for y in hi["yogas"]] == [y["name"] for y in en["yogas"]]
    assert hi["planets"][1]["sign"] == en["planets"][1]["sign"]
    rj = lambda k: [y["basis"] for y in k["yogas"] if y["name"] == "Raja Yoga"]
    assert all(b.startswith("A kendra lord") for b in rj(en))
    assert any("गुरु" in b or "चंद्र" in b for b in rj(hi))


def test_request_rejects_unknown_lang():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        _req("fr")


def test_report_renders_in_every_language_with_bracketed_terms():
    import json
    from datetime import datetime
    from app.engine.kundali import build_kundali
    from app import report
    from app.i18n import LANGS, set_lang
    expect = {"hi": "गुरु (Jupiter)", "te": "(Jupiter)", "ta": "(Jupiter)", "kn": "(Jupiter)"}
    for lang in LANGS:
        set_lang(lang)
        k = build_kundali(name="x", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.67, lon=81.19,
                          tz_offset_hours=5.5, place_label="p", asof_utc=datetime(2026, 12, 12))
        k = json.loads(json.dumps(k, default=str))
        h = report.build_report_html(k, chart_style="south", rectified=True)
        assert "Planetary Positions" in h if lang == "en" else expect[lang] in h


_PH = __import__("re").compile(r"\{(\w*)\}")
_ASCII_RUN = __import__("re").compile(r"\b[A-Za-z]{2,}(?:[ ,]+[A-Za-z]{2,}){2,}\b")


def _catalogue(lang):
    import json
    from pathlib import Path
    return json.loads((Path(i18n.__file__).parent / "messages" / f"{lang}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("lang", ["hi", "te", "ta", "kn"])
def test_catalogue_keys_and_placeholders_match_english(lang):
    en, other = _catalogue("en"), _catalogue(lang)
    assert set(other) == set(en)
    for key, msg in en.items():
        assert sorted(_PH.findall(other[key])) == sorted(_PH.findall(msg)), key


def _full_chart(lang):
    """The chart as /api/kundali returns it (predictions and remedies attached)."""
    import json
    from datetime import datetime
    from app.engine import predictions as prediction_engine, remedies as remedies_engine
    from app.engine.kundali import build_kundali
    i18n.set_lang(lang)
    k = build_kundali(name="x", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.67, lon=81.19,
                      tz_offset_hours=5.5, place_label="p", asof_utc=datetime(2026, 12, 12))
    k["predictions"] = prediction_engine.build_rule_based(k)
    k["remedies"] = remedies_engine.build_remedies(k)
    return json.loads(json.dumps(k, default=str))


def _display_texts(k):
    out = []
    for y in k["yogas"]:
        out += [y.get("basis") or ""] + list(y.get("reasons") or []) + list(y.get("cancel_reasons") or [])
        out.append(y.get("cancel_rule_note") or "")
    p = k["predictions"]
    out.append(p.get("summary") or "")
    for area, lines in p["areas"].items():
        out += [area] + lines
    r = k["remedies"]
    out += r.get("notes", [])
    for m in r["mantras"]:
        out += [m["reason"], m["when"], m["deity"]]
    for d in r["daana"]:
        out += [d["reason"], d["items"], d["day"]]
    out += [k["gochar"]["conventions"], k["varshaphal"]["conventions"], k["varshaphal"]["varsheshwara_basis"]]
    j = k["jaimini"]
    out += [j["note"], j["yogada"]["rule"], j["narayana_dasa"].get("system", "")]
    out += [c["signifies"] for c in j["chara_karakas"]]
    out += [r_["basis"] for r_ in j["yogada"]["wealth_HL"] + j["yogada"]["power_GL"]]
    return [s for s in out if s]


@pytest.mark.parametrize("lang", ["hi", "te", "ta", "kn"])
def test_engine_sentences_have_no_english_runs(lang):
    k = _full_chart(lang)
    bad = [s for s in _display_texts(k) if _ASCII_RUN.search(s)]
    assert not bad, bad[:5]


@pytest.mark.parametrize("lang", ["hi", "te", "ta", "kn"])
def test_pdf_has_no_english_headings(lang):
    import re
    from app import report
    k = _full_chart(lang)
    h = report.build_report_html(k, rectified=True)
    heads = re.findall(r"<(?:h[1-4]|th)[^>]*>(.*?)</(?:h[1-4]|th)>", h)
    bad = [x for x in heads if _ASCII_RUN.search(re.sub(r"<[^>]+>", " ", x))]
    assert not bad, bad[:5]


@pytest.mark.parametrize("lang", ["hi", "te", "ta", "kn"])
def test_glossaries_match_frontend(lang):
    import json
    from pathlib import Path
    back = Path(i18n.__file__).parent / "glossary" / f"{lang}.json"
    front = Path(__file__).resolve().parents[2] / "frontend" / "src" / "i18n" / "glossary" / f"{lang}.json"
    assert json.loads(front.read_text(encoding="utf-8")) == json.loads(back.read_text(encoding="utf-8"))


def test_pdf_export_accepts_native_script_name(monkeypatch):
    from app import main
    monkeypatch.setattr(main.pdf_render, "render_pdf", lambda html_str: b"%PDF-1.4 stub")
    k = _full_chart("hi")
    k["meta"]["name"] = "राम कुमार"
    k["meta"]["lang"] = "hi"
    res = main.export_pdf(main.ExportRequest(kundali=k))
    assert res.status_code == 200
    cd = res.headers["content-disposition"]
    assert "filename*=UTF-8''" in cd and cd.isascii()


@pytest.mark.parametrize("lang", ["hi", "te", "ta", "kn"])
def test_varga_names_are_in_the_glossary(lang):
    from app.engine.vargas import VARGA_NAMES
    i18n.set_lang(lang)
    assert all(term("varga", n) != n for n in VARGA_NAMES.values())
