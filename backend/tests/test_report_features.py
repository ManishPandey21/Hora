"""Engine data and rendering added for the Detailed Parashara Hora report."""

from datetime import datetime

from app import report
from app.engine import vargas, yogas
from app.engine.aspects import compute_aspects
from app.engine.kundali import build_kundali


def _k():
    # 21 Nov 1979 06:51 IST, Bacheli — Scorpio Lagna (rectified sample chart).
    return build_kundali(name="t", birth_dt_utc=datetime(1979, 11, 21, 1, 21),
                         lat=18.671384, lon=81.193991, tz_offset_hours=5.5,
                         place_label="p", asof_utc=datetime(2026, 1, 1))


def test_d4_kendra_progression():
    # Aries (0): parts 0..3 -> Aries, Cancer, Libra, Capricorn.
    assert [vargas.d4_chaturthamsa_sign(d) for d in (1, 8, 16, 23)] == [0, 3, 6, 9]


def test_d24_start_signs():
    assert vargas.d24_chaturvimsamsa_sign(0.5) == 4      # odd sign Aries -> Leo
    assert vargas.d24_chaturvimsamsa_sign(30.5) == 3     # even sign Taurus -> Cancer
    assert vargas.d24_chaturvimsamsa_sign(1.3) == 5      # 2nd part from Leo -> Virgo


def test_planet_d9_fields_and_asof():
    k = _k()
    jup = next(p for p in k["planets"] if p["name"] == "Jupiter")
    assert jup["d9_sign"] == "Leo" and jup["vargottama"] is True
    venus = next(p for p in k["planets"] if p["name"] == "Venus")
    assert venus["d9_sign"] == "Pisces" and venus["d9_dignity"] == "Exalted"
    assert k["meta"]["as_of"] == "2026-01-01"


def test_parashari_special_aspects():
    k = _k()
    sat = k["aspects"]["by_planet"]["Saturn"]   # Saturn in Virgo, 11th
    assert sat["aspects_houses"] == [1, 5, 8]    # 3rd, 7th, 10th from itself
    mars = k["aspects"]["by_planet"]["Mars"]     # Mars in Leo, 10th
    assert mars["aspects_houses"] == [1, 4, 5]   # 4th, 7th, 8th from itself
    # Nodes: 5th/7th/9th (Jagannatha Hora / modern Parashari practice).
    assert k["aspects"]["by_planet"]["Rahu"]["aspects_houses"] == [2, 4, 6]   # Leo, 10th
    assert k["aspects"]["by_planet"]["Ketu"]["aspects_houses"] == [8, 10, 12]  # Aquarius, 4th
    assert "Saturn" in k["aspects"]["by_house"]["1"]
    conj = {c["house"]: set(c["planets"]) for c in k["aspects"]["conjunctions"]}
    assert conj[10] == {"Mars", "Jupiter", "Rahu"}


def test_neecha_bhanga_detected():
    names = {y["name"] for y in _k()["yogas"] if y["present"]}
    assert "Neecha Bhanga (Moon)" in names


def test_vipareeta_and_grahan():
    # Build a synthetic chart where the 6th lord sits in the 8th and the Sun
    # conjoins Rahu, reusing real PlanetPosition objects.
    from app.engine import core
    jd = core.julian_day_ut(1979, 11, 21, 1.35)
    pos = core.compute_planets(jd)
    # Aries lagna (0): 6th = Virgo (Mercury). Put Mercury in Scorpio (8th).
    pos["Mercury"].sign_index = 7
    pos["Rahu"].sign_index = pos["Sun"].sign_index
    vip = yogas.detect_vipareeta(pos, 0)
    assert any(y["name"].startswith("Harsha") for y in vip)
    gr = yogas.detect_grahan_dosha(pos, 0)
    assert any(y["name"] == "Grahan Dosha (Sun-Rahu)" for y in gr)


def test_compute_aspects_shape():
    k = _k()
    assert set(k["aspects"]["by_house"]) == {str(h) for h in range(1, 13)}


def test_md_renders_tables_lists_italics():
    md = ("## Planetary Positions\n"
          "| Planet | Sign |\n|---|---|\n| Sun | Scorpio |\n| Moon | Scorpio |\n\n"
          "1. first\n2. second\n\n*10th Lord Sun in the 1st*\n\n---")
    html = report._md(md)
    assert '<table class="data md">' in html
    assert "<th>Planet</th>" in html and "<td>Scorpio</td>" in html
    assert "<ol><li>first</li><li>second</li></ol>" in html
    assert "<em>10th Lord Sun in the 1st</em>" in html
    assert "<hr/>" in html and "|" not in html


def test_pdf_skips_separate_remedies_when_report_present():
    k = _k()
    with_report = report.build_report_html(k, predictions_markdown="## 1. X\nbody",
                                           remedies_markdown="## Remedies\nzzz-unique")
    assert "Detailed Parashara Hora Horoscope Report" in with_report
    assert "zzz-unique" not in with_report


def test_pushkara_navamsha_element_table():
    P = vargas.is_pushkara_navamsha
    # Fire (Aries): 20deg00'-23deg20', 26deg40'-30deg00'
    assert P(20.0) and P(23.3) and not P(19.99) and not P(23.34) and P(27.0) and P(29.99)
    assert not P(25.0)
    # Earth (Taurus = 30..60): 6deg40'-10deg, 13deg20'-16deg40'
    assert P(30 + 7) and P(30 + 14) and not P(30 + 11) and not P(30 + 17)
    # Air (Gemini = 60..90): 16deg40'-20deg, 23deg20'-26deg40'
    assert P(60 + 17) and P(60 + 24) and not P(60 + 21) and not P(60 + 27)
    # Water (Cancer = 90..120): 0deg-3deg20', 6deg40'-10deg
    assert P(90 + 1) and P(90 + 8) and not P(90 + 4) and not P(90 + 12)
    # Same element, different sign (Sagittarius = Fire, 240..270)
    assert P(240 + 21) and not P(240 + 1)


def test_pushkara_flag_in_kundali():
    k = _k()
    assert all("pushkara_navamsha" in p for p in k["planets"] if p["name"] != "Ascendant")
    assert "pushkara_navamsha" in k["lagna"] and "d9_sign" in k["lagna"]


def test_md_nested_bullets_indented():
    html = report._md("- **Parent:**\n  - child one\n  - child two\n- next")
    assert '<li class="nested">child one</li>' in html
    assert "<li><strong>Parent:</strong></li>" in html and "<li>next</li>" in html


def test_pdf_jaimini_section():
    k = _k()
    html_out = report.build_report_html(k)
    assert "Jaimini" in html_out
    for text in ("Chara Karakas", "Arudha Padas", "Special Lagnas", "Narayana Dasa", "Yogada"):
        assert text in html_out
    j = report._jaimini(k)
    assert j.count("<tr") >= 8 + 4 + 3 + 24 + 12          # karakas, arudhas, lagnas, dashas, antardashas
    assert "Atma Karaka" in j and "(now)" in j
    assert report._jaimini({}) == ""


def test_pdf_yogas_grouped_by_assessment():
    k = _k()
    y = report._yogas(k)
    a = k["yoga_assessment"]
    if a["yogas"]["active_now"]:
        assert "Active Now (" in y and "Active now</strong> — running" in y
    assert "Doshas to Note" in y
    if not a["doshas"]["to_note"]:
        assert "No major uncancelled doshas detected" in y
    assert "Strength: <strong>" in y and "/100)" in y
    # fallback for charts without an assessment
    k2 = dict(k); k2.pop("yoga_assessment")
    assert "Yogas &amp; Doshas" in report._yogas(k2)


def test_pdf_yogas_shows_cancelled_doshas():
    k = _k()
    k = dict(k)
    k["yoga_assessment"] = {**k["yoga_assessment"], "doshas": {"to_note": [], "cancelled": [{
        "name": "Kemadruma Yoga", "planets": ["Moon"], "badges": {}, "basis": "b", "active": False,
        "season": None, "score": 0, "band": None, "cancel_reasons": ["Jupiter aspects the Moon"]}]}}
    y = report._yogas(k)
    assert "Cancelled / Neutralized (1)" in y and "Cancelled by: Jupiter aspects the Moon" in y


def test_pdf_varshaphal_synthesis_section():
    k = _k()
    html_out = report.build_report_html(k, varshaphal_markdown="## Year at a Glance\n\nA steady year.")
    assert "Varshaphal — AI Synthesis" in html_out and "A steady year." in html_out
    # placed right after the Varshaphal data pages, before Gochar
    assert html_out.index("Varshaphal — AI Synthesis") < html_out.index("<h2>Gochar")
    assert "Varshaphal — AI Synthesis" not in report.build_report_html(k)
