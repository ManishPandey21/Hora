"""Kundali matching: North Indian Ashtakoota (36 points) and South Indian 10 Porutham.

These rules come from the muhurta tradition (Muhurta Chintamani and later
compilations), not from BPHS. Where published tables differ, the mainstream
version is used:

* Ashtakoota tables reproduce ProKerala's public Guna Milan calculator on all
  27x27 nakshatra pairs (tests/fixtures/guna_milan_reference.csv), except two
  one-directional quirks of that calculator where the standard tables are kept:
  Yoni groom Cow / bride Tiger (0, as the reverse cell) and Bhakoot bride Aquarius /
  groom Cancer (a 6/8 pair, so 0).
  Matrices are indexed [groom][bride] ("boy" rows, "girl" columns).
* Verdict bands follow Drik Panchang (they depend on Bhakoot).
* The score is never adjusted by dosha cancellations; they are reported beside it.
* 10 Porutham follows the classical Tamil textbook rules; counts run from the
  bride's star (or sign) to the groom's, inclusive. When both share one star,
  Rajju and Vedha are not applied; Dina's same-star rule decides instead.

Persons are dicts: {"sign": 0-11, "nak": 0-26, "pada": 1-4, "lon": sidereal Moon}.
"""
from __future__ import annotations

from datetime import datetime

from . import constants as C
from . import core, dignity, yogas
from ..i18n import get_lang, month, ordinal, t, term, term_label

# --------------------------------------------------------------------------- #
# Tables
# --------------------------------------------------------------------------- #
# Varna by Moon sign: water signs Brahmin (4), fire Kshatriya (3), earth Vaishya (2), air Shudra (1).
VARNAS = ["Shudra", "Vaishya", "Kshatriya", "Brahmin"]  # rank 1..4


def varna_rank(sign: int) -> int:
    return {0: 3, 1: 2, 2: 1, 3: 4}[sign % 4]


VASHYA_GROUPS = ["Chatushpada", "Manava", "Jalachara", "Vanachara", "Keeta"]
# [groom][bride]
VASHYA_POINTS = [
    [2, 1, 1, 0, 1],
    [1, 2, 0.5, 0, 0],
    [1, 0.5, 2, 1, 1],
    [0, 0, 1, 2, 0],
    [1, 1, 1, 0, 2],
]


def vashya_group(lon: float) -> str:
    s, d = int(lon // 30) % 12, lon % 30
    if s in (0, 1):
        return "Chatushpada"
    if s == 8:
        return "Manava" if d < 15 else "Chatushpada"
    if s == 9:
        return "Chatushpada" if d < 15 else "Jalachara"
    if s in (2, 5, 6, 10):
        return "Manava"
    if s in (3, 11):
        return "Jalachara"
    return "Vanachara" if s == 4 else "Keeta"


TARAS = ["Janma", "Sampat", "Vipat", "Kshema", "Pratyari", "Sadhaka", "Vadha", "Mitra", "Parama Mitra"]

ANIMALS = ["Horse", "Elephant", "Sheep", "Serpent", "Dog", "Cat", "Rat", "Cow",
           "Buffalo", "Tiger", "Deer", "Monkey", "Mongoose", "Lion"]
_A = {a: i for i, a in enumerate(ANIMALS)}
NAK_YONI = [_A[a] for a in (
    "Horse", "Elephant", "Sheep", "Serpent", "Serpent", "Dog", "Cat", "Sheep", "Cat",
    "Rat", "Rat", "Cow", "Buffalo", "Tiger", "Buffalo", "Tiger", "Deer", "Deer",
    "Dog", "Monkey", "Mongoose", "Monkey", "Lion", "Horse", "Lion", "Cow", "Elephant")]
# Symmetric; sworn enemies (0): Horse-Buffalo, Elephant-Lion, Sheep-Monkey,
# Serpent-Mongoose, Dog-Deer, Cat-Rat, Cow-Tiger.
YONI_POINTS = [
    [4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 3, 3, 2, 1],
    [2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0],
    [2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1],
    [3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2],
    [2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1],
    [2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 3, 3, 2, 1],
    [2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2],
    [1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 2, 1],
    [0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1],
    [1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 1],
    [3, 2, 2, 2, 0, 3, 2, 3, 2, 1, 4, 2, 2, 1],
    [3, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 3, 2],
    [2, 2, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2],
    [1, 0, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2, 4],
]

GANAS = ["Deva", "Manushya", "Rakshasa"]
_DEVA = {1, 5, 7, 8, 13, 15, 17, 22, 27}
_MANUSHYA = {2, 4, 6, 11, 12, 20, 21, 25, 26}
NAK_GANA = [0 if n in _DEVA else 1 if n in _MANUSHYA else 2 for n in range(1, 28)]
GANA_POINTS = [[6, 6, 0], [5, 6, 0], [1, 0, 6]]  # [groom][bride]

NADIS = ["Adi", "Madhya", "Antya"]
_ADI = {1, 6, 7, 12, 13, 18, 19, 24, 25}
_MADHYA = {2, 5, 8, 11, 14, 17, 20, 23, 26}
NAK_NADI = [0 if n in _ADI else 1 if n in _MADHYA else 2 for n in range(1, 28)]

RAJJUS = ["Pada", "Kati", "Nabhi", "Kantha", "Siro"]
_RAJJU_SETS = [
    {1, 9, 10, 18, 19, 27},
    {2, 8, 11, 17, 20, 26},
    {3, 7, 12, 16, 21, 25},
    {4, 6, 13, 15, 22, 24},
    {5, 14, 23},
]
NAK_RAJJU = [next(i for i, s in enumerate(_RAJJU_SETS) if n in s) for n in range(1, 28)]

# Bride's sign -> signs that are vasya to it (0-based).
VASYA = {0: {4, 7}, 1: {3, 6}, 2: {5}, 3: {7, 8}, 4: {6}, 5: {2, 11},
         6: {5, 9}, 7: {3}, 8: {11}, 9: {0, 10}, 10: {0}, 11: {9}}

# Dina porutham, same star for both: best for these, acceptable for those (1-based).
_DINA_SAME_GOOD = {4, 6, 10, 13, 16, 21, 22, 27}
_DINA_SAME_OK = {1, 3, 5, 7, 8, 12, 14, 20}
_DINA_GOOD_COUNTS = {2, 4, 6, 8, 9, 11, 13, 15, 18, 20, 24, 26}


def _rel(a: str, b: str) -> str:
    """How planet ``a`` regards ``b`` (natural relationship)."""
    return "same" if a == b else C.NATURAL_RELATION[a][b]


def _count(a: int, b: int, n: int) -> int:
    """Inclusive count from a to b (same = 1)."""
    return (b - a) % n + 1


# --------------------------------------------------------------------------- #
# Ashtakoota
# --------------------------------------------------------------------------- #
def maitri_points(lord_b: str, lord_g: str) -> float:
    if lord_b == lord_g:
        return 5
    pair = sorted([_rel(lord_b, lord_g), _rel(lord_g, lord_b)])
    return {
        ("friend", "friend"): 5, ("friend", "neutral"): 4, ("neutral", "neutral"): 3,
        ("enemy", "friend"): 1, ("enemy", "neutral"): 0.5, ("enemy", "enemy"): 0,
    }[tuple(pair)]


def _tara_ok(c: int) -> bool:
    return ((c - 1) % 9 + 1) not in (3, 5, 7)


def koota_points(b: dict, g: dict) -> dict[str, float]:
    """Points per koota for bride ``b`` and groom ``g``."""
    lb, lg = C.SIGN_LORD[b["sign"]], C.SIGN_LORD[g["sign"]]
    vb, vg = VASHYA_GROUPS.index(vashya_group(b["lon"])), VASHYA_GROUPS.index(vashya_group(g["lon"]))
    n = _count(b["sign"], g["sign"], 12)
    return {
        "varna": 1.0 if varna_rank(g["sign"]) >= varna_rank(b["sign"]) else 0.0,
        "vashya": float(VASHYA_POINTS[vg][vb]),
        "tara": 1.5 * _tara_ok(_count(b["nak"], g["nak"], 27)) + 1.5 * _tara_ok(_count(g["nak"], b["nak"], 27)),
        "yoni": float(YONI_POINTS[NAK_YONI[g["nak"]]][NAK_YONI[b["nak"]]]),
        "maitri": float(maitri_points(lb, lg)),
        "gana": float(GANA_POINTS[NAK_GANA[g["nak"]]][NAK_GANA[b["nak"]]]),
        "bhakoot": 0.0 if n in (2, 12, 5, 9, 6, 8) else 7.0,
        "nadi": 0.0 if NAK_NADI[b["nak"]] == NAK_NADI[g["nak"]] else 8.0,
    }


def band(total: float, bhakoot_ok: bool) -> str:
    """Drik Panchang classification of the 36-point total."""
    if bhakoot_ok:
        return "excellent" if total >= 31 else "good" if total >= 21 else "average" if total >= 17 else "low"
    return "good" if total >= 26 else "average" if total >= 21 else "low"


KOOTA_MAX = {"varna": 1, "vashya": 2, "tara": 3, "yoni": 4, "maitri": 5, "gana": 6, "bhakoot": 7, "nadi": 8}
KOOTA_NAME = {"varna": "Varna", "vashya": "Vashya", "tara": "Tara", "yoni": "Yoni",
              "maitri": "Graha Maitri", "gana": "Gana", "bhakoot": "Bhakoot", "nadi": "Nadi"}


def _m(x: str) -> str:
    return term_label("match", x)


def _values(p: dict, other: dict) -> dict[str, str]:
    """What each koota looks at, for one person (``other`` gives the Tara count)."""
    c = _count(other["nak"], p["nak"], 27)
    return {
        "varna": _m(VARNAS[varna_rank(p["sign"]) - 1]),
        "vashya": _m(vashya_group(p["lon"])),
        "tara": f'{_m(TARAS[(c - 1) % 9])} ({c})',
        "yoni": _m(ANIMALS[NAK_YONI[p["nak"]]]),
        "maitri": term_label("planet", C.SIGN_LORD[p["sign"]]),
        "gana": _m(GANAS[NAK_GANA[p["nak"]]]),
        "bhakoot": term_label("sign", C.SIGNS[p["sign"]]),
        "nadi": _m(NADIS[NAK_NADI[p["nak"]]]),
    }


def _doshas(b: dict, g: dict, pts: dict) -> list[dict]:
    lb, lg = C.SIGN_LORD[b["sign"]], C.SIGN_LORD[g["sign"]]
    friends = lb == lg or (_rel(lb, lg) == "friend" and _rel(lg, lb) == "friend")
    out = []

    nadi_present = pts["nadi"] == 0
    cancel = []
    if nadi_present:
        if b["sign"] == g["sign"] and b["nak"] != g["nak"]:
            cancel.append(t("match.nadi.cancel.same_sign"))
        if b["nak"] == g["nak"] and b["sign"] != g["sign"]:
            cancel.append(t("match.nadi.cancel.same_star"))
        if b["sign"] != g["sign"] and lb == lg:
            cancel.append(t("match.nadi.cancel.same_lord"))
    out.append(_dosha("nadi", "Nadi Dosha", nadi_present, cancel,
                      t("match.nadi.present", nadi=_m(NADIS[NAK_NADI[b["nak"]]])), t("match.nadi.absent")))

    bhakoot_present = pts["bhakoot"] == 0
    cancel = []
    if bhakoot_present:
        if lb == lg:
            cancel.append(t("match.bhakoot.cancel.same_lord", lord=term_label("planet", lb)))
        elif friends:
            cancel.append(t("match.bhakoot.cancel.friends"))
    n = _count(b["sign"], g["sign"], 12)
    out.append(_dosha("bhakoot", "Bhakoot Dosha", bhakoot_present, cancel,
                      t("match.bhakoot.present", a=n, b=_count(g["sign"], b["sign"], 12)),
                      t("match.bhakoot.absent")))

    gana_present = pts["gana"] <= 1
    cancel = [t("match.gana.cancel.maitri")] if gana_present and pts["maitri"] == 5 else []
    out.append(_dosha("gana", "Gana Dosha", gana_present, cancel,
                      t("match.gana.present"), t("match.gana.absent")))
    return out


def _dosha(ident, name, present, cancel, present_txt, absent_txt) -> dict:
    if not present:
        detail = absent_txt
    elif cancel:
        detail = present_txt + " " + t("match.cancelled_by", reasons=t("common.and").join(cancel))
    else:
        detail = present_txt + " " + t("match.not_cancelled")
    return {"id": ident, "name": _m(name), "present": present, "cancelled": bool(present and cancel), "detail": detail}


def ashtakoota(b: dict, g: dict) -> dict:
    pts = koota_points(b, g)
    vb, vg = _values(b, g), _values(g, b)
    total = sum(pts.values())
    doshas = _doshas(b, g, pts)
    bd = band(total, pts["bhakoot"] == 7)
    nadi = doshas[0]
    if nadi["present"] and not nadi["cancelled"]:
        bd, verdict = "low", t("match.verdict.nadi")
    else:
        verdict = t(f"match.verdict.{bd}")
        if nadi["present"]:
            verdict += " " + t("match.verdict.nadi_cancelled")
    kootas = [{
        "id": k, "name": _m(KOOTA_NAME[k]), "bride": vb[k], "groom": vg[k],
        "points": pts[k], "max": KOOTA_MAX[k], "meaning": t(f"match.koota.{k}"),
    } for k in KOOTA_MAX]
    return {"total": total, "max": 36, "band": bd, "band_label": t(f"match.band.{bd}"),
            "verdict": verdict, "kootas": kootas, "doshas": doshas}


# --------------------------------------------------------------------------- #
# 10 Porutham
# --------------------------------------------------------------------------- #
def _p_dina(b, g):
    c = _count(b["nak"], g["nak"], 27)
    if c == 1:
        n = b["nak"] + 1
        r = "match" if n in _DINA_SAME_GOOD else "partial" if n in _DINA_SAME_OK else "no"
        return r, t("match.p.dina.same")
    if c == 27:
        return ("match" if b["sign"] == g["sign"] else "no"), t("match.p.dina.count", n=c)
    return ("match" if c in _DINA_GOOD_COUNTS else "no"), t("match.p.dina.count", n=c)


def _p_gana(b, g):
    gb, gg = NAK_GANA[b["nak"]], NAK_GANA[g["nak"]]
    txt = t("match.p.gana", bride=_m(GANAS[gb]), groom=_m(GANAS[gg]))
    if gb == gg:
        return "match", txt
    if gb == 2:  # bride Rakshasa, groom not
        return "no", txt
    return "partial", txt  # Deva/Manushya either way, or groom Rakshasa


def _p_mahendra(b, g):
    c = _count(b["nak"], g["nak"], 27)
    return ("match" if c in (4, 7, 10, 13, 16, 19, 22, 25) else "no"), t("match.p.count", n=c)


def _p_stree(b, g):
    c = _count(b["nak"], g["nak"], 27)
    return ("match" if c > 13 else "partial" if c > 7 else "no"), t("match.p.count", n=c)


def _p_yoni(b, g):
    ab, ag = NAK_YONI[b["nak"]], NAK_YONI[g["nak"]]
    p = YONI_POINTS[ag][ab]
    txt = t("match.p.yoni", bride=_m(ANIMALS[ab]), groom=_m(ANIMALS[ag]))
    return ("match" if p >= 2 else "partial" if p == 1 else "no"), txt


def _p_rasi(b, g):
    n = _count(b["sign"], g["sign"], 12)
    lb, lg = C.SIGN_LORD[b["sign"]], C.SIGN_LORD[g["sign"]]
    txt = t("match.p.rasi", n=n)
    if n in (1, 7, 9, 10, 11):
        return "match", txt
    if n in (3, 4, 5):
        return "no", txt
    friendly = lb == lg or (_rel(lb, lg) == "friend" and _rel(lg, lb) == "friend")
    return ("partial" if friendly else "no"), txt


def _p_lords(b, g):
    lb, lg = C.SIGN_LORD[b["sign"]], C.SIGN_LORD[g["sign"]]
    txt = t("match.p.lords", bride=term_label("planet", lb), groom=term_label("planet", lg))
    if lb == lg:
        return "match", txt
    rels = {_rel(lb, lg), _rel(lg, lb)}
    if "enemy" not in rels:
        return "match", txt
    return ("partial" if "friend" in rels else "no"), txt


def _p_vasya(b, g):
    ok = g["sign"] in VASYA[b["sign"]] or b["sign"] in VASYA[g["sign"]]
    return ("match" if ok else "no"), t("match.p.vasya", bride=term_label("sign", C.SIGNS[b["sign"]]),
                                         groom=term_label("sign", C.SIGNS[g["sign"]]))


def _p_rajju(b, g):
    rb, rg = NAK_RAJJU[b["nak"]], NAK_RAJJU[g["nak"]]
    if b["nak"] == g["nak"]:
        return "match", t("match.p.same_star")
    if rb == rg:
        return "no", t("match.p.rajju.same", rajju=_m(RAJJUS[rb]), effect=t(f"match.rajju.{RAJJUS[rb].lower()}"))
    return "match", t("match.p.rajju.diff", bride=_m(RAJJUS[rb]), groom=_m(RAJJUS[rg]))


# Mutually obstructing stars (1-based), including the Mrigashira-Chitra-Dhanishta triad.
VEDHA_PAIRS = {frozenset(p) for p in [
    (1, 18), (2, 17), (3, 16), (4, 15), (6, 22), (7, 21), (8, 20), (9, 19),
    (10, 27), (11, 26), (12, 25), (13, 24), (5, 14), (14, 23), (5, 23)]}


def _p_vedha(b, g):
    if b["nak"] == g["nak"]:
        return "match", t("match.p.same_star")
    if frozenset((b["nak"] + 1, g["nak"] + 1)) in VEDHA_PAIRS:
        return "no", t("match.p.vedha.yes")
    return "match", t("match.p.vedha.no")


PORUTHAMS = [
    ("dina", "Dina", _p_dina, False), ("gana", "Gana", _p_gana, False),
    ("mahendra", "Mahendra", _p_mahendra, False), ("stree_deergha", "Stree Deergha", _p_stree, False),
    ("yoni", "Yoni", _p_yoni, False), ("rasi", "Rasi", _p_rasi, False),
    ("rasyadhipati", "Rasyadhipati", _p_lords, False), ("vasya", "Vasya", _p_vasya, False),
    ("rajju", "Rajju", _p_rajju, True), ("vedha", "Vedha", _p_vedha, True),
]


def porutham(b: dict, g: dict) -> dict:
    items = []
    for ident, name, fn, essential in PORUTHAMS:
        r, detail = fn(b, g)
        items.append({"id": ident, "name": _m(name), "result": r, "result_label": t(f"match.result.{r}"),
                      "essential": essential, "detail": detail})
    matched = sum(1 for i in items if i["result"] in ("match", "partial"))
    partial = sum(1 for i in items if i["result"] == "partial")
    essential_ok = all(i["result"] != "no" for i in items if i["essential"])
    if not essential_ok:
        verdict = t("match.p.verdict.essential")
    elif matched >= 8:
        verdict = t("match.p.verdict.excellent")
    elif matched >= 6:
        verdict = t("match.p.verdict.good")
    else:
        verdict = t("match.p.verdict.low")
    return {"matched": matched, "partial": partial, "total": 10, "essential_ok": essential_ok,
            "verdict": verdict, "items": items}


# --------------------------------------------------------------------------- #
# Additional checks and the full match
# --------------------------------------------------------------------------- #
def mangal_verdict(mb: dict, mg: dict) -> str:
    if mb["present"] and mg["present"]:
        return t("match.mangal.both")
    if not mb["present"] and not mg["present"]:
        return t("match.mangal.neither")
    who_key, m = ("match.bride_word", mb) if mb["present"] else ("match.groom_word", mg)
    if m["dosha_cancelled"]:
        return t("match.mangal.one_cancelled", who=t(who_key))
    return t("match.mangal.one", who=t(who_key))


def _mangal_summary(m: dict) -> dict:
    basis = m["basis"]
    if m["present"] and m["cancel_reasons"]:
        basis += " " + t("match.cancelled_by", reasons=t("common.and").join(m["cancel_reasons"]))
    return {"present": m["present"], "cancelled": m["dosha_cancelled"], "basis": basis}


def _place(pos, name: str, panch) -> tuple[str, str, str]:
    p = pos[name]
    dig = dignity.sign_dignity(name, p, panch)["status"]
    return term_label("sign", p.sign), ordinal(p.house), term("dignity", dig)


def _seventh(pos, asc) -> list[str]:
    panch = dignity.panchadha_relations(pos)
    sign7 = (asc.sign_index + 6) % 12
    lord = C.SIGN_LORD[sign7]
    ls, lh, ld = _place(pos, lord, panch)
    lines = [t("match.7th.lord", sign=term_label("sign", C.SIGNS[sign7]), lord=term_label("planet", lord),
               lsign=ls, house=lh, dignity=ld)]
    occupants = [term_label("planet", n) for n in C.PLANETS if pos[n].house == 7]
    lines.append(t("match.7th.occupants", planets=", ".join(occupants)) if occupants else t("match.7th.empty"))
    vs, vh, vd = _place(pos, "Venus", panch)
    lines.append(t("match.7th.venus", sign=vs, house=vh, dignity=vd))
    return lines


def _chart(req):
    core.set_ayanamsa(req.ayanamsa)
    dt = req.birth_datetime_utc()
    jd = core.julian_day_ut(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60 + dt.second / 3600)
    pos = core.compute_planets(jd, node_type=req.node_type)
    asc = core.compute_ascendant(jd, req.latitude, req.longitude)
    core.assign_houses(pos, asc.sign_index)
    return pos, asc


def _moon(pos) -> dict:
    m = pos["Moon"]
    return {"sign": m.sign_index, "nak": m.nak_index, "pada": m.nak_pada, "lon": m.longitude}


def _summary(req, moon: dict, asc) -> dict:
    local = datetime(req.year, req.month, req.day, req.hour, req.minute, req.second)
    return {
        "name": req.name,
        "place": req.place_label,
        "birth_local": f"{local.day} {month(local.month)} {local.year}, {local:%H:%M}",
        "moon_sign": term_label("sign", C.SIGNS[moon["sign"]]),
        "nakshatra": term_label("nakshatra", C.NAKSHATRAS[moon["nak"]]),
        "pada": moon["pada"],
        "lagna": term_label("sign", asc.sign),
    }


def compute_match(bride_req, groom_req) -> dict:
    pos_b, asc_b = _chart(bride_req)
    pos_g, asc_g = _chart(groom_req)
    b, g = _moon(pos_b), _moon(pos_g)
    mb = yogas.detect_mangal_dosha(pos_b, asc_b.sign_index)
    mg = yogas.detect_mangal_dosha(pos_g, asc_g.sign_index)
    return {
        "meta": {"lang": get_lang(), "rules_note": t("match.rules_note")},
        "bride": _summary(bride_req, b, asc_b),
        "groom": _summary(groom_req, g, asc_g),
        "ashtakoota": ashtakoota(b, g),
        "porutham": porutham(b, g),
        "mangal": {"bride": _mangal_summary(mb), "groom": _mangal_summary(mg), "verdict": mangal_verdict(mb, mg)},
        "seventh": [{"who": "bride", "lines": _seventh(pos_b, asc_b)},
                    {"who": "groom", "lines": _seventh(pos_g, asc_g)}],
    }
