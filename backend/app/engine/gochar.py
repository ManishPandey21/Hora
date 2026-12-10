"""
Gochar (transit) analysis on the "as of" date, judged with Ashtakavarga.

Classical rules (Phaladeepika ch. 26, which systematises the BPHS
Ashtakavarga transit chapters):
  * Transits are counted from the natal Moon sign (Chandra Lagna); the house
    from the natal Lagna is given as well.
  * Favourable houses from the Moon:
      Sun 3 6 10 11 | Moon 1 3 6 7 10 11 | Mars 3 6 11 | Mercury 2 4 6 8 10 11
      Jupiter 2 5 7 9 11 | Venus 1 2 3 4 5 8 9 11 12 | Saturn, Rahu, Ketu 3 6 11
  * Vedha (obstruction): a favourable transit is cancelled while another
    planet transits its paired vedha house; the reverse (vipareeta vedha)
    cancels the harm of an unfavourable transit. No vedha between Sun and
    Saturn, or Moon and Mercury.
  * Ashtakavarga: the transiting planet's own natal BAV bindus in the sign it
    occupies (4+ helpful, 5+ strong, 3 or fewer weak), the sign's SAV (28+
    favourable, below 25 weak), and the Kakshya: each sign has eight 3°45'
    parts ruled in turn by Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon and
    the Lagna; a transit gives results while its Kakshya lord contributed a
    bindu in the planet's Prastara.
  * Saturn: Sade Sati (12th, 1st, 2nd from the Moon), Kantaka/Ardhashtama
    (4th) and Ashtama (8th) Shani windows over the lifetime.
  * Double transit (modern, after K.N. Rao): houses from the Lagna that
    Jupiter and Saturn both occupy or aspect (Jupiter 5/7/9, Saturn 3/7/10).
"""

from __future__ import annotations

from datetime import datetime, timedelta

import swisseph as swe

from . import constants as C
from . import core

SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

FAVOURABLE = {
    "Sun": {3, 6, 10, 11},
    "Moon": {1, 3, 6, 7, 10, 11},
    "Mars": {3, 6, 11},
    "Mercury": {2, 4, 6, 8, 10, 11},
    "Jupiter": {2, 5, 7, 9, 11},
    "Venus": {1, 2, 3, 4, 5, 8, 9, 11, 12},
    "Saturn": {3, 6, 11},
    "Rahu": {3, 6, 11},
    "Ketu": {3, 6, 11},
}

# favourable house -> its vedha house (both counted from the natal Moon)
VEDHA = {
    "Sun": {3: 9, 6: 12, 10: 4, 11: 5},
    "Moon": {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    "Mars": {3: 12, 6: 9, 11: 5},
    "Mercury": {2: 5, 4: 3, 6: 9, 8: 1, 10: 8, 11: 12},
    "Jupiter": {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    "Venus": {1: 8, 2: 7, 3: 1, 4: 10, 5: 9, 8: 5, 9: 11, 11: 6, 12: 3},
    "Saturn": {3: 12, 6: 9, 11: 5},
    "Rahu": {3: 12, 6: 9, 11: 5},
    "Ketu": {3: 12, 6: 9, 11: 5},
}
NO_VEDHA = {frozenset({"Sun", "Saturn"}), frozenset({"Moon", "Mercury"})}

KAKSHYA_LORDS = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon", "Lagna"]

_SLOW = ["Jupiter", "Saturn", "Rahu", "Ketu"]
_DRISHTI = {"Jupiter": (1, 5, 7, 9), "Saturn": (1, 3, 7, 10)}


def _house(sign: int, ref: int) -> int:
    return (sign - ref) % 12 + 1


def _jd(dt: datetime) -> float:
    return core.julian_day_ut(dt.year, dt.month, dt.day,
                              dt.hour + dt.minute / 60.0 + dt.second / 3600.0)


def _dt(jd: float) -> datetime:
    y, m, d, h = swe.revjul(jd, swe.GREG_CAL)
    return datetime(y, m, d) + timedelta(hours=h)


def _lon(jd: float, planet: str, node_type: str) -> float:
    if planet in ("Rahu", "Ketu"):
        body = swe.TRUE_NODE if node_type == "true" else swe.MEAN_NODE
        r, _ = swe.calc_ut(jd, body, swe.FLG_MOSEPH | swe.FLG_SIDEREAL)
        lon = r[0] if planet == "Rahu" else r[0] + 180.0
    else:
        body = getattr(swe, planet.upper())
        r, _ = swe.calc_ut(jd, body, swe.FLG_MOSEPH | swe.FLG_SIDEREAL)
        lon = r[0]
    return lon % 360.0


def _sign(jd: float, planet: str, node_type: str) -> int:
    return int(_lon(jd, planet, node_type) // 30) % 12


def ingresses(planet: str, jd0: float, jd1: float, node_type: str = "true",
              step: float = 1.0) -> list[tuple[float, int]]:
    """Sign changes of `planet` in (jd0, jd1]: [(jd, new_sign)], refined by bisection."""
    out, prev_jd, prev = [], jd0, _sign(jd0, planet, node_type)
    jd = jd0
    while jd < jd1:
        jd = min(jd + step, jd1)
        s = _sign(jd, planet, node_type)
        if s != prev:
            lo, hi = prev_jd, jd
            for _ in range(24):
                mid = (lo + hi) / 2
                if _sign(mid, planet, node_type) == prev:
                    lo = mid
                else:
                    hi = mid
            out.append((hi, s))
            prev = s
        prev_jd = jd
    return out


def _windows(signs: set[int], events: list[tuple[float, int]], start_sign: int,
             jd0: float, jd1: float, merge_days: float) -> list[tuple[float, float]]:
    """Intervals in [jd0, jd1] when Saturn is in any of `signs`, from a precomputed
    ingress list (`start_sign` is Saturn's sign at the list's start); retrograde
    exits shorter than `merge_days` are merged."""
    cur, spans, start = start_sign, [], None
    for jd, s in events:
        if jd > jd0:
            break
        cur = s
    if cur in signs:
        start = jd0
    for jd, s in events:
        if jd <= jd0:
            continue
        if jd >= jd1:
            break
        now = s in signs
        if now and start is None:
            start = jd
        elif not now and start is not None:
            spans.append([start, jd])
            start = None
    if start is not None:
        spans.append([start, jd1])
    merged: list[list[float]] = []
    for a, b in spans:
        if merged and a - merged[-1][1] < merge_days:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    return [(a, b) for a, b in merged]


def _span_json(a: float, b: float, jd_now: float, jd0: float, jd1: float) -> dict:
    return {"from": _dt(a).date().isoformat() if a > jd0 else None,
            "to": _dt(b).date().isoformat() if b < jd1 else None,
            "current": a <= jd_now < b}


def _bav_grade(n: int) -> str:
    return "strong" if n >= 5 else "average" if n == 4 else "weak"


def _verdict(classical: str, bindus: int | None) -> str:
    if bindus is None:  # nodes: no Bhinnashtakavarga
        return {"favourable": "good", "unfavourable": "difficult"}.get(classical, "mixed")
    if classical == "favourable":
        return "good" if bindus >= 4 else "mildly good"
    if classical == "unfavourable":
        return "mitigated" if bindus >= 5 else "difficult" if bindus <= 3 else "mixed"
    return "mixed"  # obstructed / relieved


def compute_gochar(*, natal_positions: dict, lagna_sign: int, ashtakavarga: dict,
                   birth_dt_utc: datetime, asof_utc: datetime, node_type: str = "true",
                   horizon_years: float = 3.0, life_years: int = 100) -> dict:
    moon_sign = natal_positions["Moon"].sign_index
    jd_now = _jd(asof_utc)
    pos = core.compute_planets(jd_now, node_type=node_type)
    sav = ashtakavarga["sav"]["by_sign"]
    bav = ashtakavarga["bav"]

    from_moon = {n: _house(pos[n].sign_index, moon_sign) for n in C.PLANETS}
    occupied: dict[int, list[str]] = {}
    for n, h in from_moon.items():
        occupied.setdefault(h, []).append(n)

    def blockers(planet: str, house: int | None) -> list[str]:
        if house is None:
            return []
        return [q for q in occupied.get(house, [])
                if q != planet and frozenset({planet, q}) not in NO_VEDHA]

    planets = []
    for n in C.PLANETS:
        p = pos[n]
        h = from_moon[n]
        fav = h in FAVOURABLE[n]
        if fav:
            by = blockers(n, VEDHA[n].get(h))
            classical = "obstructed (vedha)" if by else "favourable"
        else:
            rev = {v: k for k, v in VEDHA[n].items()}.get(h)
            by = blockers(n, rev)
            classical = "relieved (vipareeta vedha)" if by else "unfavourable"
        entry = {
            "planet": n, "sign": p.sign, "sign_index": p.sign_index,
            "degree": round(p.deg_in_sign, 2), "nakshatra": p.nakshatra, "pada": p.nak_pada,
            "retrograde": p.retrograde,
            "house_from_moon": h, "house_from_lagna": _house(p.sign_index, lagna_sign),
            "favourable_house": fav, "vedha_by": by, "classical": classical,
            "sav": sav[p.sign_index],
        }
        if n in bav:
            b = bav[n]["by_sign"][p.sign_index]
            k = min(int(p.deg_in_sign // 3.75), 7)
            klord = KAKSHYA_LORDS[k]
            entry.update({
                "bav_bindus": b, "bav_grade": _bav_grade(b),
                "kakshya": k + 1, "kakshya_lord": klord,
                "kakshya_bindu": bool(bav[n]["prastara"][klord][p.sign_index]),
            })
        else:
            entry.update({"bav_bindus": None, "bav_grade": None})
        entry["verdict"] = _verdict(classical.split(" ")[0], entry["bav_bindus"])
        planets.append(entry)

    # Upcoming sign changes of the slow grahas.
    jd_end = jd_now + horizon_years * 365.25
    upcoming = []
    found = {n: ingresses(n, jd_now, jd_end, node_type, step=2.0 if n == "Rahu" else 4.0)
             for n in ("Jupiter", "Saturn", "Rahu")}
    found["Ketu"] = [(jd, (s + 6) % 12) for jd, s in found["Rahu"]]
    for n in _SLOW:
        for jd, s in found[n]:
            row = {"planet": n, "date": _dt(jd).date().isoformat(), "sign": C.SIGNS[s],
                   "house_from_moon": _house(s, moon_sign),
                   "house_from_lagna": _house(s, lagna_sign),
                   "favourable_house": _house(s, moon_sign) in FAVOURABLE[n], "sav": sav[s]}
            if n in bav:
                row["bav_bindus"] = bav[n]["by_sign"][s]
            upcoming.append(row)
    upcoming.sort(key=lambda r: r["date"])

    # Saturn windows across the lifetime.
    jd_b = _jd(birth_dt_utc)
    jd_life = jd_b + life_years * 365.25
    sade_signs = {(moon_sign - 1) % 12, moon_sign, (moon_sign + 1) % 12}
    sat_events = ingresses("Saturn", jd_b, jd_life, node_type, step=6.0)
    sat0 = _sign(jd_b, "Saturn", node_type)
    win = lambda signs, a, b: _windows(signs, sat_events, sat0, a, b, merge_days=400)
    sade = []
    for a, b in win(sade_signs, jd_b, jd_life):
        w = _span_json(a, b, jd_now, jd_b, jd_life)
        phases = []
        for name, s in (("Rising (12th from Moon)", (moon_sign - 1) % 12),
                        ("Peak (over the Moon)", moon_sign),
                        ("Setting (2nd from Moon)", (moon_sign + 1) % 12)):
            ps = win({s}, a, b)
            if ps:
                phases.append({"phase": name, "from": _dt(max(ps[0][0], a)).date().isoformat(),
                               "to": _dt(min(ps[-1][1], b)).date().isoformat(),
                               "current": ps[0][0] <= jd_now < ps[-1][1]})
        w["phases"] = phases
        sade.append(w)
    kantaka = [_span_json(a, b, jd_now, jd_b, jd_life)
               for a, b in win({(moon_sign + 3) % 12}, jd_b, jd_life)]
    ashtama = [_span_json(a, b, jd_now, jd_b, jd_life)
               for a, b in win({(moon_sign + 7) % 12}, jd_b, jd_life)]

    sat_h = from_moon["Saturn"]
    saturn_status = ("Sade Sati" if sat_h in (12, 1, 2) else "Kantaka (Ardhashtama) Shani"
                     if sat_h == 4 else "Ashtama Shani" if sat_h == 8 else "none")

    # Double transit (from the Lagna).
    def touched(planet: str) -> set[int]:
        s = pos[planet].sign_index
        return {_house((s + d - 1) % 12, lagna_sign) for d in _DRISHTI[planet]}
    double = sorted(touched("Jupiter") & touched("Saturn"))

    asof = asof_utc.date().isoformat()
    return {
        "as_of": asof,
        "reference": {"moon_sign": C.SIGNS[moon_sign], "lagna_sign": C.SIGNS[lagna_sign]},
        "planets": planets,
        "saturn": {
            "status": saturn_status,
            "house_from_moon": sat_h,
            "sade_sati": sade,
            "kantaka_shani": kantaka,
            "ashtama_shani": ashtama,
        },
        "double_transit_houses": double,
        "upcoming_ingresses": upcoming,
        "conventions": ("Gochar from the natal Moon with Vedha (Phaladeepika ch. 26) and Ashtakavarga "
                        "(own BAV bindus, SAV, Kakshya); double transit after K.N. Rao (modern)."),
    }
