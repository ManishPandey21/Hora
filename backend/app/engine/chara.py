"""
Chara Dasha in the K.N. Rao tradition ("Predicting through Jaimini's Chara Dasha").

  * Dasha signs run from the Lagna sign, one sign at a time — forward when the
    9th from the Lagna is odd-footed (Ar, Ta, Ge, Li, Sc, Sg), backward otherwise.
  * Years: count from the dasha sign to its lord — forward for an odd-footed
    sign, backward for an even-footed one — and subtract one; 12 when the lord
    occupies the sign; +1 when the lord is exalted, −1 when debilitated.
    Scorpio and Aquarius use the stronger co-lord (Mars/Ketu, Saturn/Rahu),
    decided by P.V.R. Narasimha Rao's rules (the Narayana Dasa helpers, incl.
    his node exaltation table), not K.N. Rao's own list; the UI and PDF say so.
  * Second cycle: 12 minus the first-cycle years. A sign with 0 years in a cycle
    (lord debilitated in the next sign; or 12 in the first cycle) is skipped.
  * Antardashas: 12 equal parts, beginning with the sign after the dasha sign
    in that sign's own direction and ending with the dasha sign itself.

Dasas start at birth (no balance), as in the K.N. Rao method.
"""

from __future__ import annotations

from datetime import datetime

from . import constants as C
from .jaimini import odd_footed
from .narayana import dasa_years
from .period_tree import build


def compute_chara(occ: dict[str, int], lon: dict[str, float], lagna_sign: int,
                  birth_dt_utc: datetime, asof_utc: datetime) -> dict:
    d = 1 if odd_footed((lagna_sign + 8) % 12) else -1
    order = [(lagna_sign + d * i) % 12 for i in range(12)]
    first = {s: dasa_years(s, occ, lon) for s in order}
    plan, cycles = [], []
    for cycle in (1, 2):
        for s in order:
            years = first[s] if cycle == 1 else 12 - first[s]
            if years <= 0:          # a 0-year dasha is skipped (no time passes in it)
                continue
            step = 1 if odd_footed(s) else -1
            antars = [(C.SIGNS[(s + step * k) % 12], years / 12.0) for k in range(1, 13)]
            plan.append((C.SIGNS[s], years, antars))
            cycles.append(cycle)
    mds, active = build(plan, birth_dt_utc, asof_utc)
    for i, md in enumerate(mds):
        md["cycle"] = cycles[i]
        md["house_from_lagna"] = (C.SIGNS.index(md["lord"]) - lagna_sign) % 12 + 1
    return {
        "system": "Chara",
        "kind": "sign",
        "start_lord": C.SIGNS[lagna_sign],
        "direction": "forward" if d == 1 else "backward",
        "mahadashas": mds,
        "active": active,
    }
