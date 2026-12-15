"""
Kalachakra Dasha, BPHS (R. Santhanam's translation, the Kalachakra Dasha chapter).

  * Years of the signs, from their lords: Sun 5, Moon 21, Mars 7, Mercury 9,
    Jupiter 10, Venus 16, Saturn 4 — so Aries 7, Taurus 16, Gemini 9, Cancer 21,
    Leo 5, Virgo 9, Libra 16, Scorpio 7, Sagittarius 10, Capricorn 4, Aquarius 4,
    Pisces 10.
  * Savya nakshatras: Ashwini, Bharani, Krittika and every nakshatra a multiple of
    six after them (Punarvasu–Ashlesha, Hasta–Swati, Mula–U.Ashadha,
    P.Bhadrapada–Revati). Apasavya: Rohini, Mrigashira, Ardra and their
    repeats (Magha–U.Phalguni, Vishakha–Jyeshtha, Shravana–Shatabhisha).
  * Each pada has nine dasha signs. The Krittika group repeats the Ashwini group
    and the Ardra group repeats the Rohini group; the apasavya tables are the
    savya ones read backwards (Rohini = Bharani reversed, Mrigashira = Ashwini
    reversed). Paramayus: 100, 85, 83, 86 years for savya padas 1–4, and
    86, 83, 85, 100 for apasavya padas 1–4.
  * Deha and Jeeva: in savya padas the first sign is Deha and the last Jeeva; in
    apasavya padas the last sign is Deha and the first Jeeva (Rohini 1st pada:
    Cancer Deha, Sagittarius Jeeva).
  * Balance at birth: the elapsed fraction of the Moon's pada × its paramayus is
    the time already gone; it is used up through the pada's signs in order, and
    the sign it ends in is the first dasha, with the rest of its years as balance.
  * After the birth pada's signs, the dashas continue with the next pada of the
    zodiac (the pada the Moon moves into next), and so on until 120 years.
  * Antardashas: the nine signs of the Mahadasha's own pada, starting from the
    Mahadasha sign; length = MD years × AD sign years / paramayus of that pada.
  * Gatis (BPHS): Manduka (frog's leap) Virgo→Cancer, Leo→Gemini and their
    reverses; Markati (monkey's step back) Leo→Cancer; Simhavalokana (lion's
    glance) Pisces→Scorpio, Sagittarius→Aries and their reverses. BPHS gives
    these for their effects only; they do not change the period lengths here.
"""

from __future__ import annotations

from datetime import datetime

from . import constants as C
from .period_tree import add_years, build

LIFE_YEARS = 120
_PADA = 360.0 / 108

SIGN_YEARS = [7, 16, 9, 21, 5, 9, 16, 7, 10, 4, 4, 10]     # Aries .. Pisces

Ar, Ta, Ge, Cn, Le, Vi, Li, Sc, Sg, Cp, Aq, Pi = range(12)
_SAVYA_ASHWINI = [
    [Ar, Ta, Ge, Cn, Le, Vi, Li, Sc, Sg],
    [Cp, Aq, Pi, Sc, Li, Vi, Cn, Le, Ge],
    [Ta, Ar, Pi, Aq, Cp, Sg, Ar, Ta, Ge],
    [Cn, Le, Vi, Li, Sc, Sg, Cp, Aq, Pi],
]
_SAVYA_BHARANI = [
    [Sc, Li, Vi, Cn, Le, Ge, Ta, Ar, Pi],
    [Aq, Cp, Sg, Ar, Ta, Ge, Cn, Le, Vi],
    [Li, Sc, Sg, Cp, Aq, Pi, Sc, Li, Vi],
    [Cn, Le, Ge, Ta, Ar, Pi, Aq, Cp, Sg],
]
_APASAVYA_ROHINI = [_SAVYA_BHARANI[3 - q][::-1] for q in range(4)]
_APASAVYA_MRIGASHIRA = [_SAVYA_ASHWINI[3 - q][::-1] for q in range(4)]
# nakshatra index mod 6 -> (group, table)
_TABLES = [("savya", _SAVYA_ASHWINI), ("savya", _SAVYA_BHARANI), ("savya", _SAVYA_ASHWINI),
           ("apasavya", _APASAVYA_ROHINI), ("apasavya", _APASAVYA_MRIGASHIRA),
           ("apasavya", _APASAVYA_ROHINI)]

_GATI = {
    (Vi, Cn): "Manduka", (Le, Ge): "Manduka", (Cn, Vi): "Manduka", (Ge, Le): "Manduka",
    (Le, Cn): "Markati",
    (Pi, Sc): "Simhavalokana", (Sg, Ar): "Simhavalokana",
    (Sc, Pi): "Simhavalokana", (Ar, Sg): "Simhavalokana",
}

SYSTEM_META = {
    "name": "Kalachakra",
    "source": "BPHS (R. Santhanam), Kalachakra Dasha chapter",
    "sign_years": dict(zip(C.SIGNS, SIGN_YEARS)),
    "groups_rule": "savya: Ashwini, Bharani, Krittika and their repeats every 6 nakshatras; "
                   "apasavya: Rohini, Mrigashira, Ardra and their repeats. Krittika repeats Ashwini, "
                   "Ardra repeats Rohini",
    "deha_jeeva_rule": "savya: first sign Deha, last Jeeva; apasavya: last sign Deha, first Jeeva",
    "balance_rule": "elapsed fraction of the Moon's pada x paramayus, used up through the pada's "
                    "signs in order; the sign it ends in starts the dashas with the rest of its years",
    "continuation_rule": "after the birth pada, the next pada of the zodiac, and so on",
    "antardasha_rule": "the nine signs of the Mahadasha's pada from the Mahadasha sign; "
                       "MD years x AD years / paramayus",
    "gati_rule": "Manduka: Vi-Cn, Le-Ge (either way); Markati: Le to Cn; Simhavalokana: Pi-Sc, "
                 "Sg-Ar (either way). Marked for their effects; lengths unchanged",
}


def _pada(p: int) -> tuple[int, int, str, list[int]]:
    """Absolute pada 0..107 -> (nakshatra 0..26, pada 1..4, group, nine sign indices)."""
    p %= 108
    nak, q = divmod(p, 4)
    group, table = _TABLES[nak % 6]
    return nak, q + 1, group, table[q]


def _describe(p: int) -> dict:
    nak, q, group, signs = _pada(p)
    deha, jeeva = (signs[0], signs[-1]) if group == "savya" else (signs[-1], signs[0])
    return {
        "nakshatra": C.NAKSHATRAS[nak], "pada": q, "group": group,
        "signs": [C.SIGNS[s] for s in signs],
        "paramayus": sum(SIGN_YEARS[s] for s in signs),
        "deha": C.SIGNS[deha], "jeeva": C.SIGNS[jeeva],
    }


def pada_info(moon_longitude: float) -> dict:
    """The Kalachakra table of the pada holding this longitude."""
    return _describe(int((moon_longitude % 360.0) // _PADA))


def compute_kalachakra(moon_longitude: float, birth_dt_utc: datetime, asof_utc: datetime) -> dict:
    lon = moon_longitude % 360.0
    p0 = int(lon // _PADA)
    info = _describe(p0)
    signs = _pada(p0)[3]
    elapsed = (lon - p0 * _PADA) / _PADA * info["paramayus"]
    i = 0
    while i < 8 and elapsed >= SIGN_YEARS[signs[i]]:
        elapsed -= SIGN_YEARS[signs[i]]
        i += 1
    first = signs[i]
    balance = SIGN_YEARS[first] - elapsed

    plan, meta = [], []
    covered, p, prev = -elapsed, p0, None
    while covered < LIFE_YEARS:
        nak, q, _, seq = _pada(p)
        total = sum(SIGN_YEARS[s] for s in seq)
        for j in range(i, 9):
            s = seq[j]
            order = seq[j:] + seq[:j]
            antars = [(C.SIGNS[a], SIGN_YEARS[s] * SIGN_YEARS[a] / total) for a in order]
            plan.append((C.SIGNS[s], SIGN_YEARS[s], antars))
            meta.append({"nakshatra": C.NAKSHATRAS[nak], "pada": q,
                         "gati": _GATI.get((prev, s)) if prev is not None else None})
            prev = s
            covered += SIGN_YEARS[s]
        p, i = p + 1, 0
    mds, active = build(plan, add_years(birth_dt_utc, -elapsed), asof_utc)
    for md, m in zip(mds, meta):
        md.update(m)
    return {
        "system": "Kalachakra",
        "kind": "sign",
        "moon_nakshatra": info["nakshatra"],
        "moon_pada": info["pada"],
        "group": info["group"],
        "paramayus": info["paramayus"],
        "deha": info["deha"],
        "jeeva": info["jeeva"],
        "start_lord": C.SIGNS[first],
        "balance_years": round(balance, 4),
        "system_meta": SYSTEM_META,
        "mahadashas": mds,
        "active": active,
    }
