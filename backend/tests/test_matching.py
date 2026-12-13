"""Kundali matching: Ashtakoota (36 points) and the South Indian 10 Porutham."""
import csv
from pathlib import Path

import pytest

from app.engine import matching as M
from app.i18n import set_lang

RASI = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya",
        "Tula", "Vrischika", "Dhanu", "Makara", "Kumbha", "Meena"]
NAK = 360 / 27


def person(nak1: int, sign0: int | None = None, pada: int = 2) -> dict:
    """Moon in nakshatra ``nak1`` (1-based), placed mid-way through its part in ``sign0``."""
    lo, hi = (nak1 - 1) * NAK, nak1 * NAK
    if sign0 is not None:
        lo, hi = max(lo, sign0 * 30), min(hi, sign0 * 30 + 30)
        assert lo < hi, "nakshatra does not touch that sign"
    lon = (lo + hi) / 2
    return {"sign": int(lon // 30), "nak": nak1 - 1, "pada": pada, "lon": lon}


def _rows():
    p = Path(__file__).parent / "fixtures" / "guna_milan_reference.csv"
    with p.open() as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


KOOTAS = ["varna", "vashya", "tara", "yoni", "maitri", "gana", "bhakoot", "nadi"]


def test_all_729_pairs_match_reference_calculator():
    """Every koota for every nakshatra pair, against the recorded public calculator.

    Two known differences, both one-directional quirks of the reference that the
    standard tables (and the reference's own reverse cells) score 0:
    boy Cow / girl Tiger Yoni = 1, and girl Aquarius / boy Cancer Bhakoot = 7
    although it is a 6/8 pair (the other 71 bad sign pairs score 0 there too).
    """
    cow, tiger = {12, 26}, {14, 16}
    mismatches = []
    for r in _rows():
        gn, bn = int(r["girl_nak"]), int(r["boy_nak"])
        bride = person(gn, RASI.index(r["girl_rasi"]))
        groom = person(bn, RASI.index(r["boy_rasi"]))
        got = M.koota_points(bride, groom)
        for k in KOOTAS:
            want = float(r[k])
            if k == "yoni" and bn in cow and gn in tiger:
                want = 0.0
            if k == "bhakoot" and r["girl_rasi"] == "Kumbha" and r["boy_rasi"] == "Karka":
                want = 0.0
            if got[k] != want:
                mismatches.append((gn, bn, k, got[k], want))
    assert not mismatches, mismatches[:10]


def test_reference_totals():
    # Girl Rohini/Taurus + boy Anuradha/Scorpio = 29.5; Dhanishta/Capricorn + P.Phalguni/Leo = 5.5
    assert sum(M.koota_points(person(4), person(17)).values()) == 29.5
    assert sum(M.koota_points(person(23, 9), person(11)).values()) == 5.5


def test_vashya_splits_sagittarius_and_capricorn_at_15_degrees():
    assert M.vashya_group(8 * 30 + 10) == "Manava"
    assert M.vashya_group(8 * 30 + 20) == "Chatushpada"
    assert M.vashya_group(9 * 30 + 10) == "Chatushpada"
    assert M.vashya_group(9 * 30 + 20) == "Jalachara"


def test_same_sign_different_star_cancels_nadi_dosha():
    # Punarvasu / Ardra, both Gemini: Nadi 0 (both Adi), cancelled because the sign is shared.
    set_lang("en")
    a = M.ashtakoota(person(7, 2), person(6, 2))
    nadi = next(d for d in a["doshas"] if d["id"] == "nadi")
    assert nadi["present"] and nadi["cancelled"]
    assert a["total"] == 25  # raw score is not adjusted


def test_uncancelled_nadi_dosha_makes_the_verdict_low():
    set_lang("en")
    a = M.ashtakoota(person(23, 9), person(11))
    assert a["band"] == "low"


def test_band_follows_bhakoot():
    assert M.band(31, bhakoot_ok=True) == "excellent"
    assert M.band(30.5, bhakoot_ok=True) == "good"
    assert M.band(17, bhakoot_ok=True) == "average"
    assert M.band(16.5, bhakoot_ok=True) == "low"
    assert M.band(31, bhakoot_ok=False) == "good"
    assert M.band(25.5, bhakoot_ok=False) == "average"
    assert M.band(20.5, bhakoot_ok=False) == "low"


def _por(bride, groom):
    set_lang("en")
    return {i["id"]: i["result"] for i in M.porutham(bride, groom)["items"]}


def test_porutham_rajju_and_vedha():
    # Ashwini and Ashlesha share Pada rajju; Ashwini-Jyeshtha is a vedha pair.
    assert _por(person(1), person(9))["rajju"] == "no"
    assert _por(person(1), person(18))["vedha"] == "no"
    assert _por(person(1), person(2))["rajju"] == "match"
    assert _por(person(1), person(2))["vedha"] == "match"
    # Mrigashira-Chitra-Dhanishta triad is vedha; the same star is not.
    assert _por(person(5, 1), person(14, 5))["vedha"] == "no"
    assert _por(person(14, 5), person(14, 5))["vedha"] == "match"


def test_porutham_counts_from_girl_to_boy():
    # Girl Ashwini, boy Rohini: count 4 -> Mahendra yes, Stree Deergha no, Dina good.
    r = _por(person(1), person(4))
    assert r["mahendra"] == "match"
    assert r["stree_deergha"] == "no"
    assert r["dina"] == "match"
    # Swapped: count 25 -> Mahendra yes, Stree Deergha yes.
    s = _por(person(4), person(1))
    assert s["stree_deergha"] == "match"


def test_porutham_gana_is_directional():
    # Girl Rakshasa (Krittika) + boy Deva (Ashwini) fails; reversed is partial.
    assert _por(person(3, 0), person(1))["gana"] == "no"
    assert _por(person(1), person(3, 0))["gana"] == "partial"


def test_porutham_vasya_and_rasi():
    # Girl Aries, boy Leo: Leo is in Aries' vasya list; count 5 -> Rasi no.
    r = _por(person(1), person(10))
    assert r["vasya"] == "match"
    assert r["rasi"] == "no"
    # Girl Aries, boy Libra (count 7) -> Rasi match.
    assert _por(person(1), person(15))["rasi"] == "match"


def test_porutham_summary_counts_and_essentials():
    set_lang("en")
    p = M.porutham(person(1), person(9))  # Rajju fails
    assert p["total"] == 10
    assert not p["essential_ok"]
    assert p["matched"] == sum(1 for i in p["items"] if i["result"] in ("match", "partial"))


def test_mangal_verdict_mutual_cancellation():
    set_lang("en")
    yes = {"present": True, "dosha_cancelled": False, "cancel_reasons": [], "basis": "x"}
    no = {"present": False, "dosha_cancelled": False, "cancel_reasons": [], "basis": "y"}
    assert "Both" in M.mangal_verdict(yes, yes)
    assert "Neither" in M.mangal_verdict(no, no)
    assert "Only" in M.mangal_verdict(yes, no)


def _req(**kw):
    from app.models import KundaliRequest
    base = dict(name="A", year=1990, month=1, day=15, hour=10, minute=0, second=0,
                tz_offset_hours=5.5, latitude=23.18, longitude=75.78, place_label="Ujjain")
    base.update(kw)
    return KundaliRequest(**base)


@pytest.mark.parametrize("lang", ["en", "hi", "te", "ta", "kn"])
def test_compute_match_in_every_language(lang):
    set_lang(lang)
    r = M.compute_match(_req(name="Sita"), _req(name="Ram", year=1988, month=6, day=3))
    assert r["meta"]["lang"] == lang
    assert r["ashtakoota"]["max"] == 36
    assert len(r["ashtakoota"]["kootas"]) == 8
    assert len(r["porutham"]["items"]) == 10
    assert r["bride"]["name"] == "Sita" and r["groom"]["name"] == "Ram"
    assert len(r["seventh"]) == 2
    assert r["ashtakoota"]["total"] == sum(k["points"] for k in r["ashtakoota"]["kootas"])


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in ("name", "place", "id", "result", "band", "who", "lang"):
                yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)


@pytest.mark.parametrize("lang", ["hi", "te", "ta", "kn"])
def test_match_text_has_no_english_sentences(lang):
    import re
    run = re.compile(r"\b[A-Za-z]{2,}(?:[ ,]+[A-Za-z]{2,}){2,}\b")
    set_lang(lang)
    bad = []
    # Several pairs so every dosha / porutham branch shows up somewhere.
    for (y1, m1), (y2, m2) in [((1990, 1), (1988, 6)), ((1985, 3), (1983, 9)), ((1992, 7), (1992, 8))]:
        r = M.compute_match(_req(year=y1, month=m1), _req(year=y2, month=m2))
        bad += [s for s in _strings(r) if run.search(s)]
    assert not bad, bad[:5]


def test_match_endpoint_uses_requested_language():
    from app import main
    from app.models import MatchRequest
    r = main.match(MatchRequest(bride=_req(name="Sita"), groom=_req(name="Ram", year=1988), lang="ta"))
    assert r["meta"]["lang"] == "ta"
    assert r["ashtakoota"]["max"] == 36


def test_match_endpoint_rejects_unknown_language():
    from pydantic import ValidationError
    from app.models import MatchRequest
    with pytest.raises(ValidationError):
        MatchRequest(bride=_req(), groom=_req(), lang="xx")


@pytest.mark.parametrize("lang", ["en", "hi"])
def test_match_pdf_renders_with_native_names(lang):
    from app import main
    from app.models import MatchRequest, MatchExportRequest
    m = main.match(MatchRequest(bride=_req(name="सीता"), groom=_req(name="राम", year=1988), lang=lang))
    res = main.export_match_pdf(MatchExportRequest(match=m))
    assert res.status_code == 200
    assert res.body[:4] == b"%PDF"
    assert "filename*=UTF-8''" in res.headers["content-disposition"]


def test_match_report_html_has_every_section():
    from app import main, report_match
    from app.models import MatchRequest
    m = main.match(MatchRequest(bride=_req(name="A"), groom=_req(name="B", year=1988), lang="en"))
    set_lang("en")
    from html import escape
    page = report_match.build_match_html(m)
    for k in m["ashtakoota"]["kootas"]:
        assert escape(k["meaning"]) in page
    for p in m["porutham"]["items"]:
        assert escape(p["detail"]) in page
    assert escape(m["mangal"]["verdict"]) in page and escape(m["meta"]["rules_note"]) in page


VEDHA_PAIRS = {frozenset(p) for p in [(1, 18), (2, 17), (3, 16), (4, 15), (6, 22), (7, 21), (8, 20), (9, 19),
                                      (10, 27), (11, 26), (12, 25), (13, 24), (5, 14), (14, 23), (5, 23)]}


def test_vedha_flags_exactly_the_classical_pairs():
    set_lang("en")
    for a in range(1, 28):
        for b in range(1, 28):
            got = M._p_vedha(person(a), person(b))[0] == "no"
            assert got == (frozenset((a, b)) in VEDHA_PAIRS), (a, b)


def test_neighbouring_stars_are_not_vedha():
    # Jyeshtha-Mula and Ashwini-Revati sum to 37 / 28 but are not vedha pairs.
    assert _por(person(18), person(19))["vedha"] == "match"
    assert _por(person(1), person(27))["vedha"] == "match"


def test_same_star_is_not_judged_by_rajju():
    # Rohini with Rohini: Dina's same-star rule decides; Rajju does not veto it.
    set_lang("en")
    p = M.porutham(person(4), person(4))
    r = {i["id"]: i["result"] for i in p["items"]}
    assert r["dina"] == "match" and r["rajju"] == "match"
    assert p["essential_ok"]


def test_match_pdf_escapes_client_values():
    from app import main, report_match
    from app.models import MatchRequest
    set_lang("en")
    m = main.match(MatchRequest(bride=_req(), groom=_req(year=1988), lang="en"))
    evil = '"><img src="http://169.254.169.254/x">'
    m["ashtakoota"]["band"] = evil
    m["porutham"]["items"][0]["result"] = evil
    m["bride"]["pada"] = evil
    m["ashtakoota"]["kootas"][0]["max"] = evil
    m["porutham"]["matched"] = evil
    page = report_match.build_match_html(m)
    assert "<img" not in page


def test_pdf_renderer_refuses_network_fetches():
    from app import pdf
    fetcher = pdf.safe_fetcher()
    with pytest.raises(ValueError):
        fetcher.fetch("http://169.254.169.254/latest/meta-data")
    with pytest.raises(ValueError):
        fetcher.fetch("file:///etc/passwd")
    assert fetcher.fetch("data:text/plain,hi").read() == b"hi"


def test_malformed_match_export_is_a_client_error():
    from fastapi import HTTPException
    from app import main
    from app.models import MatchExportRequest
    with pytest.raises(HTTPException) as e:
        main.export_match_pdf(MatchExportRequest(match={}))
    assert e.value.status_code == 422


def test_download_header_strips_control_characters():
    from app import main
    h = main._pdf_disposition("A\r\nB_matching.pdf", "x.pdf")
    assert "\r" not in h and "\n" not in h
