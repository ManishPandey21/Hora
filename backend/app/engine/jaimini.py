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
from . import aspects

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


def _exalted(planet: str, sign: int) -> bool:
    ex = C.EXALTATION.get(planet)
    return ex is not None and ex[0] == sign


def _debilitated(planet: str, sign: int) -> bool:
    ex = C.EXALTATION.get(planet)
    return ex is not None and (ex[0] + 6) % 12 == sign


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
        return sum(1 for h in {"Jupiter", "Mercury", disp}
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
        lambda s: sum(1 for h in {"Jupiter", "Mercury", lord(s)} if _influences(h, s, occ)),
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
