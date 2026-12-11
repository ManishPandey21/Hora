"""
Jaimini tools, following P.V.R. Narasimha Rao, "Vedic Astrology: An Integrated
Approach" (section numbers cited per function):

  * Rasi drishti (10.3), stronger co-lord of Sc/Aq (15.5.1), stronger rasi (15.5.2)
  * Chara karakas, 8-karaka scheme with Rahu (8.2), Karakamsa (7.3.6)
  * Arudha padas AL, A4, A10, UL in D1/D4/D9/D10 (9.2)
  * Hora, Ghati and Sree Lagna (5.3, 5.4, 5.7) and Yogada planets (13.2)

Everything here is pure counting on positions the engine already has, except
one sunrise search and one Sun position for HL/GL.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Callable

import swisseph as swe

from . import constants as C
from . import aspects, core, vargas

KARAKAS = [
    ("Atma Karaka", "AK", "self"), ("Amatya Karaka", "AmK", "advisors, career"),
    ("Bhratri Karaka", "BK", "siblings"), ("Matri Karaka", "MK", "mother"),
    ("Pitri Karaka", "PiK", "father"), ("Putra Karaka", "PK", "children, followers"),
    ("Jnaati Karaka", "GK", "rivals, cousins"), ("Dara Karaka", "DK", "spouse"),
]
KARAKA_PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu"]
CO_LORDS = {7: ("Mars", "Ketu"), 10: ("Saturn", "Rahu")}
_MODALITY_RANK = {"Movable": 0, "Fixed": 1, "Dual": 2}
_NAK = 360.0 / 27


# --------------------------------------------------------------- primitives
def rasi_aspects(sign: int) -> list[int]:
    """Signs aspected by `sign` (10.3): movable<->fixed except the adjacent one,
    dual<->dual."""
    mod = sign % 3
    if mod == 2:
        return [s for s in range(12) if s % 3 == 2 and s != sign]
    other = 1 if mod == 0 else 0
    adjacent = (sign + 1) % 12 if mod == 0 else (sign - 1) % 12
    return [s for s in range(12) if s % 3 == other and s != adjacent]


def odd_footed(sign: int) -> bool:
    """Ar, Ta, Ge, Li, Sc, Sg are odd-footed (18.2.1)."""
    return sign % 6 < 3


def advancement(planet: str, lon: float) -> float:
    """Degrees travelled in the sign; Rahu and Ketu count from the sign's end."""
    d = lon % 30.0
    return 30.0 - d if planet in ("Rahu", "Ketu") else d


# Exaltation signs per the book's Table 6. The nodes differ from the Parashari
# constants used elsewhere in the engine: Rahu Gemini, Ketu Sagittarius.
_EXALT_SIGN = {p: v[0] for p, v in C.EXALTATION.items()} | {"Rahu": 2, "Ketu": 8}


def _exalted(planet: str, sign: int) -> bool:
    return _EXALT_SIGN.get(planet) == sign


def _debilitated(planet: str, sign: int) -> bool:
    ex = _EXALT_SIGN.get(planet)
    return ex is not None and (ex + 6) % 12 == sign


def _influences(planet: str, sign: int, occ: dict[str, int]) -> bool:
    """Occupies or rasi-aspects `sign`."""
    s = occ[planet]
    return s == sign or sign in rasi_aspects(s)


def stronger_lord(sign: int, occ: dict[str, int], lon: dict[str, float],
                  tie: Callable[[str], float] | None = None) -> str:
    """Lord of `sign`; for Sc/Aq the stronger co-lord (15.5.1).

    `tie` decides step 5: Narayana Dasa passes the dasa length each lord would
    give; the default (arudhas) is advancement in sign.
    """
    if sign not in CO_LORDS:
        return C.SIGN_LORD[sign]
    a, b = CO_LORDS[sign]
    a_in, b_in = occ[a] == sign, occ[b] == sign
    if a_in != b_in:                       # basic rule: the one outside the sign
        return b if a_in else a

    def company(p):
        return sum(1 for o, s in occ.items() if o != p and s == occ[p])

    def helpers(p):
        disp = C.SIGN_LORD[occ[p]]
        # A list, not a set: the book counts Mercury twice when he is also the
        # dispositor (15.5.1 rule 2 example).
        return sum(1 for h in ("Jupiter", "Mercury", disp)
                   if h != p and _influences(h, occ[p], occ))

    rules = [
        company,
        helpers,
        lambda p: 1 if _exalted(p, occ[p]) else 0,
        lambda p: _MODALITY_RANK[C.SIGN_MODALITY[occ[p]]],
        tie or (lambda p: advancement(p, lon.get(p, occ[p] * 30.0))),
    ]
    for rule in rules:
        ra, rb = rule(a), rule(b)
        if ra != rb:
            return a if ra > rb else b
    return a


def stronger_rasi(x: int, y: int, occ: dict[str, int], lon: dict[str, float]) -> int:
    """The stronger of two signs for rasi dasas (15.5.2)."""

    def lord(s):
        return stronger_lord(s, occ, lon)

    rules = [
        lambda s: sum(1 for p in occ if occ[p] == s),
        lambda s: sum(1 for h in ("Jupiter", "Mercury", lord(s)) if _influences(h, s, occ)),
        lambda s: 1 if any(_exalted(p, s) for p in occ if occ[p] == s) else 0,
        lambda s: 1 if occ[lord(s)] % 2 != s % 2 else 0,
        lambda s: _MODALITY_RANK[C.SIGN_MODALITY[s]],
        lambda s: advancement(lord(s), lon.get(lord(s), 0.0)),
    ]
    for rule in rules:
        rx, ry = rule(x), rule(y)
        if rx != ry:
            return x if rx > ry else y
    return x


def chara_karakas(lon: dict[str, float]) -> list[dict]:
    """Eight chara karakas, highest advancement first (8.2)."""
    ranked = sorted(KARAKA_PLANETS, key=lambda p: advancement(p, lon[p]), reverse=True)
    return [
        {"karaka": KARAKAS[i][0], "symbol": KARAKAS[i][1], "signifies": KARAKAS[i][2],
         "planet": p, "advancement": round(advancement(p, lon[p]), 4)}
        for i, p in enumerate(ranked)
    ]


def arudha(house_sign: int, lord_sign: int) -> int:
    """Arudha pada sign (9.2): count house->lord, the same again; if that lands
    in the 1st or 7th from the house, take the 10th from it."""
    count = (lord_sign - house_sign) % 12
    r = (lord_sign + count) % 12
    if (r - house_sign) % 12 in (0, 6):
        r = (r + 9) % 12
    return r


def special_lagnas(sun_at_rise: float, minutes_since_rise: float,
                   lagna_lon: float, moon_lon: float) -> dict:
    """HL (30 deg/hour), GL (30 deg/24 min) from Sun at sunrise; SL from the
    Moon's traversed fraction of its nakshatra (5.3, 5.4, 5.7)."""
    frac = (moon_lon % _NAK) / _NAK
    return {
        "hl": (sun_at_rise + minutes_since_rise / 2.0) % 360.0,
        "gl": (sun_at_rise + minutes_since_rise * 5.0 / 4.0) % 360.0,
        "sl": (lagna_lon + 360.0 * frac) % 360.0,
    }


# ------------------------------------------------------------ chart assembly
_ARUDHA_HOUSES = {"AL": 1, "A4": 4, "A10": 10, "UL": 12}
_ARUDHA_MEANING = {"AL": "status, how one is seen", "A4": "home, vehicles, comforts",
                   "A10": "career image, rise in work", "UL": "marriage, spouse"}


def _owns(planet: str, sign: int) -> bool:
    return C.SIGN_LORD[sign] == planet or planet in CO_LORDS.get(sign, ())


def _influence(planet: str, sign: int, occ: dict[str, int]) -> list[str]:
    """How a planet influences a sign: owns, occupies, graha or rasi aspect."""
    ps = occ[planet]
    how = []
    if _owns(planet, sign):
        how.append("owns")
    if ps == sign:
        how.append("occupies")
    if any((ps + off - 1) % 12 == sign for off in aspects.aspect_offsets(planet) if off != 1):
        how.append("graha drishti")
    if sign in rasi_aspects(ps):
        how.append("rasi drishti")
    return how


def _last_sunrise(jd: float, lat: float, lon: float) -> float:
    """Sunrise at the upper limb with refraction (5.5 (3)), at or before `jd`."""
    geo = (lon, lat, 0.0)

    def nxt(start):
        _, t = swe.rise_trans(start, swe.SUN, swe.CALC_RISE, geo, 0.0, 0.0, swe.FLG_MOSEPH)
        return t[0]

    rise = nxt(jd - 1.0)
    while rise > jd:
        rise = nxt(rise - 1.5)
    return rise


def _point(lon: float, lagna_sign: int) -> dict:
    s = int(lon // 30) % 12
    return {"sign": C.SIGNS[s], "sign_index": s, "degree": round(lon % 30.0, 4),
            "house": (s - lagna_sign) % 12 + 1}


def compute_jaimini(*, jd: float, lat: float, lon_geo: float, tz: float, positions: dict,
                    ascendant, birth_dt_utc, asof_utc) -> dict:
    from . import narayana          # narayana imports this module's primitives

    lon = {p: positions[p].longitude for p in C.PLANETS}
    occ = {p: positions[p].sign_index for p in C.PLANETS}
    lagna = ascendant.sign_index

    karakas = chara_karakas(lon)
    ak = karakas[0]["planet"]
    d9 = {p: vargas.d9_navamsa_sign(lon[p]) for p in C.PLANETS}
    kmsa = d9[ak]
    karakamsa = {
        "atmakaraka": ak, "sign": C.SIGNS[kmsa],
        "house_in_d9": (kmsa - vargas.d9_navamsa_sign(ascendant.longitude)) % 12 + 1,
        "d9_occupants": [p for p in C.PLANETS if d9[p] == kmsa],
        "twelfth_from_karakamsa": C.SIGNS[(kmsa + 11) % 12],
        "twelfth_occupants": [p for p in C.PLANETS if d9[p] == (kmsa + 11) % 12],
    }

    arudhas: dict[str, dict] = {}
    for chart in ("D1", "D4", "D9", "D10"):
        fn = vargas.VARGA_FUNCS[chart]
        vl = fn(ascendant.longitude)
        vocc = {p: fn(lon[p]) for p in C.PLANETS}
        out = {}
        for key, h in _ARUDHA_HOUSES.items():
            hs = (vl + h - 1) % 12
            lord = stronger_lord(hs, vocc, lon)
            a = arudha(hs, vocc[lord])
            row = {"sign": C.SIGNS[a], "sign_index": a, "house": (a - vl) % 12 + 1,
                   "lord_used": lord, "signifies": _ARUDHA_MEANING[key]}
            if chart == "D1":
                row["occupants"] = [p for p in C.PLANETS if occ[p] == a]
            out[key] = row
        arudhas[chart] = out
    al = arudhas["D1"]["AL"]["sign_index"]
    arudhas["D1"]["AL"]["houses_from_al"] = {
        "11th (gains)": [p for p in C.PLANETS if occ[p] == (al + 10) % 12],
        "12th (losses, expenses)": [p for p in C.PLANETS if occ[p] == (al + 11) % 12],
    }

    rise = _last_sunrise(jd, lat, lon_geo)
    sun_rise, _ = core._calc_body(rise, swe.SUN)
    minutes = (jd - rise) * 1440.0
    sp = special_lagnas(sun_rise, minutes, ascendant.longitude, lon["Moon"])
    rise_dt = birth_dt_utc + timedelta(days=rise - jd)
    specials = {
        "sunrise_local": (rise_dt + timedelta(hours=tz)).replace(microsecond=0).isoformat(),
        "sun_at_sunrise": round(sun_rise, 4),
        "minutes_from_sunrise": round(minutes, 2),
        "HL": {**_point(sp["hl"], lagna), "signifies": "wealth"},
        "GL": {**_point(sp["gl"], lagna), "signifies": "power, authority, fame"},
        "SL": {**_point(sp["sl"], lagna), "signifies": "prosperity, Lakshmi"},
    }

    def yogadas(ref: str) -> list[dict]:
        rs = specials[ref]["sign_index"]
        rows = []
        for p in C.PLANETS:
            a, b = _influence(p, rs, occ), _influence(p, lagna, occ)
            if a and b:
                rows.append({"planet": p, "basis": f"{ref}: {', '.join(a)}; Lagna: {', '.join(b)}"})
        return rows

    yogada = {
        "rule": "Owns, occupies or aspects (graha or rasi drishti) both the special lagna "
                "and the Lagna (13.2); brings good luck in that area whatever its "
                "functional nature.",
        "wealth_HL": yogadas("HL"),
        "power_GL": yogadas("GL"),
    }
    for ref, key in (("HL", "wealth_HL"), ("GL", "power_GL")):
        if specials[ref]["sign_index"] == lagna:
            yogada[f"{key}_note"] = (f"{ref} falls in the Lagna sign, so every planet that "
                                     "influences the Lagna qualifies; the list is broad by rule.")

    refs = {"AL": al, "A10": arudhas["D1"]["A10"]["sign_index"],
            "UL": arudhas["D1"]["UL"]["sign_index"],
            "GL": specials["GL"]["sign_index"], "HL": specials["HL"]["sign_index"]}
    nd = narayana.compute_narayana(occ, lon, lagna, birth_dt_utc, asof_utc, refs)

    return {
        "note": "Jaimini tools per P.V.R. Narasimha Rao, Vedic Astrology: An Integrated "
                "Approach. 8 chara karakas (Rahu counted from the sign end); arudhas with "
                "the 1st/7th exception; sunrise at the upper limb. Narayana Dasa flags: "
                "a dasa or antardasha sign holding or rasi-aspecting A10 favours career, "
                "UL marriage, GL power and promotion, HL wealth, AL status (18.4).",
        "chara_karakas": karakas,
        "karakamsa": karakamsa,
        "arudha_padas": arudhas,
        "special_lagnas": specials,
        "yogada": yogada,
        "narayana_dasa": nd,
    }
