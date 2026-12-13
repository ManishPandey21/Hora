"""
Ashtottari Dasha (108-year cycle), BPHS ch. 47.

  * Lords and years, in order: Sun 6, Moon 15, Mars 8, Mercury 17, Saturn 10,
    Jupiter 19, Rahu 12, Venus 21.
  * Nakshatra groups counted from Ardra: Sun (Ardra–Ashlesha), Moon
    (Magha–U.Phalguni), Mars (Hasta–Vishakha), Mercury (Anuradha–Mula), Saturn
    (P.Ashadha, U.Ashadha, Abhijit, Shravana), Jupiter (Dhanishta–P.Bhadrapada),
    Rahu (U.Bhadrapada–Bharani), Venus (Krittika–Mrigashira). Abhijit
    (276°40′–280°53′20″) lies inside the Saturn group's arc, so each group is one
    continuous arc of whole 13°20′ nakshatras: 4, 3, 4, 3, 3, 3, 4, 3.
  * Balance: the unelapsed part of the lord's group arc ÷ the group arc × years
    (the arc method; Abhijit's own boundaries do not change it).
  * Antardashas from the Mahadasha lord in order; MD years × AD years / 108.
  * Applicability (reported, not enforced): Rahu in a kendra or trikona from
    the Lagna lord, but not in the Lagna (BPHS 47.1–2).
"""

from __future__ import annotations

from datetime import datetime

from . import constants as C
from .period_tree import add_years, build

ORDER = ["Sun", "Moon", "Mars", "Mercury", "Saturn", "Jupiter", "Rahu", "Venus"]
YEARS = dict(zip(ORDER, [6, 15, 8, 17, 10, 19, 12, 21]))
TOTAL = 108
LIFE_YEARS = 120
_GROUP_SIZE = [4, 3, 4, 3, 3, 3, 4, 3]     # in 13°20′ nakshatras from Ardra; sums to 27
_NAK = 360.0 / 27


def _group_arcs() -> list[tuple[str, float, float]]:
    """(lord, start°, width°) for each group, from Ardra."""
    arcs, start = [], 5 * _NAK                  # Ardra
    for lord, n in zip(ORDER, _GROUP_SIZE):
        width = n * _NAK
        arcs.append((lord, start % 360.0, width))
        start += width
    return arcs


def _from(lord: str) -> list[str]:
    i = ORDER.index(lord)
    return ORDER[i:] + ORDER[:i]


def _applicability(lagna_sign: int, occ: dict[str, int]) -> dict:
    lord = C.SIGN_LORD[lagna_sign]
    h = (occ["Rahu"] - occ[lord]) % 12 + 1
    in_lagna = occ["Rahu"] == lagna_sign
    return {"rahu_house_from_lagna_lord": h, "rahu_in_lagna": in_lagna,
            "met": h in (1, 4, 7, 10, 5, 9) and not in_lagna}


def compute_ashtottari(moon_longitude: float, birth_dt_utc: datetime, asof_utc: datetime,
                       lagna_sign: int, occ: dict[str, int]) -> dict:
    lon = moon_longitude % 360.0
    for lord, start, width in _group_arcs():
        done = (lon - start) % 360.0
        if done < width:
            break
    balance = (1.0 - done / width) * YEARS[lord]
    first_start = add_years(birth_dt_utc, -(YEARS[lord] - balance))

    plan, covered, seq, i = [], -(YEARS[lord] - balance), _from(lord), 0
    while covered < LIFE_YEARS:
        md = seq[i % 8]
        plan.append((md, YEARS[md], [(ad, YEARS[md] * YEARS[ad] / TOTAL) for ad in _from(md)]))
        covered += YEARS[md]
        i += 1
    mds, active = build(plan, first_start, asof_utc)
    return {
        "system": "Ashtottari",
        "kind": "planet",
        "start_lord": lord,
        "balance_years": round(balance, 4),
        "applicability": _applicability(lagna_sign, occ),
        "mahadashas": mds,
        "active": active,
    }
