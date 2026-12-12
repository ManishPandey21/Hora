"""
Narayana Dasa (rasi chart), following P.V.R. Narasimha Rao, "Vedic Astrology:
An Integrated Approach", chapter 18.

  * Seed: the stronger of Lagna and the 7th (15.5.2).
  * Order: movable signs run regularly, fixed signs every 6th, dual signs by
    trines (1-5-9 from the 1st, 10th, 7th, 4th). Forward when the 9th from the
    seed is odd-footed. Saturn in the seed -> regular and forward; Ketu in the
    seed -> direction reversed (18.2.1, Table 40).
  * Years: count from the dasa sign to its lord (forward for odd-footed signs,
    backward otherwise) minus one, +1 if the lord is exalted, -1 if
    debilitated; a flat 12 when the lord is in the sign. Second cycle = 12 - first (18.2.2).
  * Antardashas: 12 equal parts, starting from the sign holding the lord of the
    stronger of the dasa sign and its 7th; forward from an odd sign, backward
    from an even one; Saturn in that seed -> forward, Ketu -> reversed (18.3).
  * Flags (18.4): whether a dasa sign holds or rasi-aspects AL, A10, UL, GL, HL
    (status, career, marriage, power/promotion, wealth).

Years are sidereal years, as for Vimshottari.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from . import constants as C
from .jaimini import (_debilitated, _exalted, odd_footed, rasi_aspects,
                      stronger_lord, stronger_rasi)
from ..i18n import t

_YEAR_DAYS = C.SIDEREAL_YEAR_DAYS


def progression(seed: int, occ: dict[str, int]) -> list[int]:
    """The 12 dasa signs in order from `seed` (Table 40)."""
    if occ.get("Saturn") == seed:
        return [(seed + i) % 12 for i in range(12)]
    d = 1 if odd_footed((seed + 8) % 12) else -1
    if occ.get("Ketu") == seed:
        d = -d
    mod = seed % 3
    if mod == 0:                                  # movable: 1st, 2nd, 3rd ...
        steps = list(range(12))
    elif mod == 1:                                # fixed: every 6th
        steps = [5 * i for i in range(12)]
    else:                                         # dual: trines of 1st, 10th, 7th, 4th
        steps = [start + k for start in (0, 9, 6, 3) for k in (0, 4, 8)]
    return [(seed + d * s) % 12 for s in steps]


def _years_with(sign: int, lord: str, occ: dict[str, int]) -> int:
    ls = occ[lord]
    count = ((ls - sign) % 12 if odd_footed(sign) else (sign - ls) % 12) + 1
    if count == 1:          # lord in the sign: a flat 12 (Ex 68, Virgo with exalted Mercury)
        return 12
    years = count - 1
    if _exalted(lord, ls):
        years += 1
    elif _debilitated(lord, ls):
        years -= 1
    return max(years, 0)


def dasa_years(sign: int, occ: dict[str, int], lon: dict[str, float]) -> int:
    """First-cycle length of a sign's dasa (18.2.2); Sc/Aq use the stronger
    co-lord, ties going to the lord giving the longer dasa (15.5.1 step 5a)."""
    lord = stronger_lord(sign, occ, lon, tie=lambda p: _years_with(sign, p, occ))
    return _years_with(sign, lord, occ)


def antar_sequence(dasa_sign: int, occ: dict[str, int], lon: dict[str, float]) -> list[int]:
    seed = stronger_rasi(dasa_sign, (dasa_sign + 6) % 12, occ, lon)
    start = occ[stronger_lord(seed, occ, lon)]
    d = 1 if start % 2 == 0 else -1               # index 0 (Aries) is an odd sign
    if occ.get("Saturn") == seed:
        d = 1
    elif occ.get("Ketu") == seed:
        d = -d
    return [(start + d * i) % 12 for i in range(12)]


def _flags(sign: int, refs: dict[str, int]) -> list[str]:
    out = []
    for name, s in refs.items():
        if s == sign:
            out.append(f"{name} in sign")
        elif s in rasi_aspects(sign):
            out.append(f"{name} aspected")
    return out


def _iso(dt: datetime) -> str:
    return dt.isoformat() + "Z"


def compute_narayana(occ: dict[str, int], lon: dict[str, float], lagna_sign: int,
                     birth_dt_utc: datetime, asof_utc: datetime,
                     refs: dict[str, int]) -> dict:
    seed = stronger_rasi(lagna_sign, (lagna_sign + 6) % 12, occ, lon)
    order = progression(seed, occ)
    first = {s: dasa_years(s, occ, lon) for s in order}

    periods: list[dict] = []
    current = None
    cursor = birth_dt_utc
    for cycle in (1, 2):
        for s in order:
            years = first[s] if cycle == 1 else 12 - first[s]
            end = cursor + timedelta(days=years * _YEAR_DAYS)
            is_cur = cursor <= asof_utc < end
            antars, a_cur = [], None
            step = years / 12.0
            a_start = cursor
            for a in antar_sequence(s, occ, lon):
                a_end = a_start + timedelta(days=step * _YEAR_DAYS)
                a_is = is_cur and a_start <= asof_utc < a_end
                antars.append({"sign": C.SIGNS[a], "start": _iso(a_start), "end": _iso(a_end),
                               "flags": _flags(a, refs), "is_current": a_is})
                if a_is:
                    a_cur = C.SIGNS[a]
                a_start = a_end
            periods.append({
                "sign": C.SIGNS[s], "house_from_lagna": (s - lagna_sign) % 12 + 1,
                "years": years, "cycle": cycle, "start": _iso(cursor), "end": _iso(end),
                "flags": _flags(s, refs), "is_current": is_cur, "antardashas": antars,
            })
            if is_cur:
                current = {"dasa": C.SIGNS[s], "antardasha": a_cur,
                           "dasa_start": _iso(cursor), "dasa_end": _iso(end)}
            cursor = end

    d = 1 if odd_footed((seed + 8) % 12) else -1
    if occ.get("Ketu") == seed:
        d = -d
    return {
        "system": t("narayana.system"),
        "seed": C.SIGNS[seed],
        "seed_is": "lagna" if seed == lagna_sign else "7th house",
        "direction": "forward" if occ.get("Saturn") == seed or d == 1 else "backward",
        "periods": periods,
        "current": current,
    }
