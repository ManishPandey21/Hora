"""
Yogini Dasha (36-year cycle).

Eight yoginis, each with a planet and a length in years: Mangala (Moon) 1,
Pingala (Sun) 2, Dhanya (Jupiter) 3, Bhramari (Mars) 4, Bhadrika (Mercury) 5,
Ulka (Saturn) 6, Siddha (Venus) 7, Sankata (Rahu) 8.

  * Start: (Janma nakshatra number + 3) mod 8, a remainder of 0 meaning
    Sankata — Ardra, Chitra and Shravana begin with Mangala.
  * Balance: the unelapsed fraction of the Moon's nakshatra × the yogini's years.
  * Antardashas begin with the Mahadasha yogini and run in order;
    length = MD years × AD years / 36.
  * The 36-year cycle repeats until 120 years of life are covered.
"""

from __future__ import annotations

from datetime import datetime

from . import constants as C
from .period_tree import add_years, build

ORDER = ["Mangala", "Pingala", "Dhanya", "Bhramari", "Bhadrika", "Ulka", "Siddha", "Sankata"]
PLANET = dict(zip(ORDER, ["Moon", "Sun", "Jupiter", "Mars", "Mercury", "Saturn", "Venus", "Rahu"]))
YEARS = dict(zip(ORDER, range(1, 9)))
TOTAL = 36
LIFE_YEARS = 120


def _from(name: str) -> list[str]:
    i = ORDER.index(name)
    return ORDER[i:] + ORDER[:i]


def compute_yogini(moon_longitude: float, birth_dt_utc: datetime, asof_utc: datetime) -> dict:
    span = 360.0 / 27
    lon = moon_longitude % 360.0
    nak = int(lon // span) % 27
    start = ORDER[((nak + 1 + 3) % 8) - 1]      # remainder 0 -> index -1 -> Sankata
    balance = (1.0 - (lon - nak * span) / span) * YEARS[start]
    first_start = add_years(birth_dt_utc, -(YEARS[start] - balance))

    plan, covered, seq = [], -(YEARS[start] - balance), _from(start)
    i = 0
    while covered < LIFE_YEARS:
        md = seq[i % 8]
        plan.append((md, YEARS[md], [(ad, YEARS[md] * YEARS[ad] / TOTAL) for ad in _from(md)]))
        covered += YEARS[md]
        i += 1
    mds, active = build(plan, first_start, asof_utc, extra=lambda y: {"planet": PLANET[y]})
    return {
        "system": "Yogini",
        "kind": "yogini",
        "moon_nakshatra": C.NAKSHATRAS[nak],
        "start_lord": start,
        "balance_years": round(balance, 4),
        "mahadashas": mds,
        "active": active,
    }
