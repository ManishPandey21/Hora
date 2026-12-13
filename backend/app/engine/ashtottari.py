"""
Ashtottari Dasha (108-year cycle), BPHS ch. 47, as computed by Jagannatha Hora.

  * Lords and years, in order: Sun 6, Moon 15, Mars 8, Mercury 17, Saturn 10,
    Jupiter 19, Rahu 12, Venus 21.
  * Nakshatra groups counted from Ardra, with Abhijit as the 28th nakshatra:
    Sun (Ardra–Ashlesha), Moon (Magha–U.Phalguni), Mars (Hasta–Vishakha),
    Mercury (Anuradha–Mula), Saturn (P.Ashadha, U.Ashadha, Abhijit, Shravana),
    Jupiter (Dhanishta–P.Bhadrapada), Rahu (U.Bhadrapada–Bharani), Venus
    (Krittika–Mrigashira).
  * Abhijit = the 4th pada of Uttara Ashadha + the first 1/15 of Shravana,
    276°40′00″–280°53′20″; Uttara Ashadha and Shravana keep the rest of their spans.
  * Each lord's years are shared equally among its nakshatras. Balance = the
    unelapsed fraction of the Moon's (possibly shortened) nakshatra × that share,
    plus one share for each later nakshatra of the group.
  * Antardashas from the Mahadasha lord in order; MD years × AD years / 108.
  * Applicability (reported, not enforced): Rahu in a kendra or trikona from
    the Lagna lord, but not in the Lagna (BPHS 47.1–2) → ``applicable``.
"""

from __future__ import annotations

from datetime import datetime

from . import constants as C
from .period_tree import add_years, build
from ..i18n import ordinal, t

ORDER = ["Sun", "Moon", "Mars", "Mercury", "Saturn", "Jupiter", "Rahu", "Venus"]
YEARS = dict(zip(ORDER, [6, 15, 8, 17, 10, 19, 12, 21]))
TOTAL = 108
LIFE_YEARS = 120
_GROUP_SIZE = [4, 3, 4, 3, 3, 3, 4, 3]     # whole 13°20′ nakshatras from Ardra; sums to 27
_NAK = 360.0 / 27
ABHIJIT = (276 + 40 / 60, 280 + 53 / 60 + 20 / 3600)


def _segments() -> list[tuple[str, list[tuple[float, float]]]]:
    """(lord, [(start°, end°) per nakshatra]) for each group, from Ardra.
    Saturn's U.Ashadha and Shravana are shortened around Abhijit."""
    out, nak = [], 5
    for lord, n in zip(ORDER, _GROUP_SIZE):
        segs = [((nak + i) * _NAK % 360.0, (nak + i + 1) * _NAK % 360.0 or 360.0) for i in range(n)]
        if lord == "Saturn":                 # P.Ashadha, U.Ashadha, Shravana -> + Abhijit
            pa, ua, sh = segs
            segs = [pa, (ua[0], ABHIJIT[0]), ABHIJIT, (ABHIJIT[1], sh[1])]
        out.append((lord, segs))
        nak += n
    return out


SYSTEM_META = {
    "name": "Ashtottari",
    "cycle_years": TOTAL,
    "source": "BPHS ch. 47; balance and Abhijit as in Jagannatha Hora",
    "abhijit_span": {"from": "276°40′00″", "to": "280°53′20″",
                     "definition": "4th pada of Uttara Ashadha + first 1/15 of Shravana"},
    "balance_rule": "each lord's years shared equally among its nakshatras (Abhijit counted); "
                    "unelapsed part of the Moon's nakshatra x share + later nakshatras of the group",
    "antardasha_rule": "from the Mahadasha lord in order; MD years x AD years / 108",
    "applicability_rule": "Rahu in a kendra or trikona from the Lagna lord, not in the Lagna (BPHS 47)",
}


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
    for lord, segs in _segments():
        idx = next((i for i, (a0, a1) in enumerate(segs) if a0 <= lon < a1), None)
        if idx is not None:
            break
    share = YEARS[lord] / len(segs)
    a0, a1 = segs[idx]
    balance = (1.0 - (lon - a0) / (a1 - a0)) * share + (len(segs) - idx - 1) * share
    first_start = add_years(birth_dt_utc, -(YEARS[lord] - balance))

    plan, covered, seq, i = [], -(YEARS[lord] - balance), _from(lord), 0
    while covered < LIFE_YEARS:
        md = seq[i % 8]
        plan.append((md, YEARS[md], [(ad, YEARS[md] * YEARS[ad] / TOTAL) for ad in _from(md)]))
        covered += YEARS[md]
        i += 1
    mds, active = build(plan, first_start, asof_utc)
    ap = _applicability(lagna_sign, occ)
    return {
        "system": "Ashtottari",
        "kind": "planet",
        "start_lord": lord,
        "balance_years": round(balance, 4),
        "system_meta": SYSTEM_META,
        "applicability": ap,
        "applicable": ap["met"],
        "applicable_reason": (t("pdf.dashas.ashtottari.met", house=ordinal(ap["rahu_house_from_lagna_lord"]))
                              if ap["met"] else t("pdf.dashas.ashtottari.unmet")),
        "mahadashas": mds,
        "active": active,
    }
