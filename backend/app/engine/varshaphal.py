"""
Varshaphal (Tajika annual horoscope) for the year running on the "as of" date.

Varsha Pravesh: the instant the sidereal Sun returns to its natal sidereal
longitude (same ayanamsa as the birth chart), cast for the birth place.

Conventions (Tajika Neelakanthi as presented in B.V. Raman's *Varshaphal*):
  * Muntha     = natal Lagna sign + completed years (one sign per year).
  * Panchadhikaris (five office-bearers):
      Muntha lord, Janma Lagna lord, Varsha Lagna lord, Tri-Rashi Pati
      (by Varsha Lagna sign, day/night table), Dina-Ratri Pati (lord of the
      Sun's sign for a day Pravesh, of the Moon's sign for a night Pravesh).
  * Pancha-Vargiya Bala in the annual chart, Tajika friendship (Kesava:
    Sun/Moon/Mars/Jupiter mutually friendly, Mercury/Venus/Saturn mutually
    friendly, the two groups inimical):
      Kshetra 30/15/7.5, Uchcha (distance from debilitation / 180 x 20),
      Hadda 15/7.5/3.75 (Egyptian terms), Drekkana 10/5/2.5 (Parashari D3),
      Navamsha 5/2.5/1.25 (own / friend / enemy). Bala = total / 4 (max 20).
  * Varsheshwara (Year lord): the strongest Panchadhikari that aspects the
    Varsha Lagna by a Tajika aspect (1/3/4/5/7/9/10/11 signs); if none does,
    the strongest of them (flagged); ties go to the Dina-Ratri Pati.
  * Mudda Dasha: Vimshottari compressed into the annual year. First lord from
    (Janma Nakshatra number + completed years - 2) mod 9 (1 = Sun ... 0 = Venus);
    the first period carries the natal Vimshottari balance fraction.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import swisseph as swe

from . import constants as C
from . import core, dignity, vargas

SIDEREAL_YEAR = 365.256363
SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

# Tri-Rashi Pati by Varsha Lagna sign: (day lord, night lord).
TRI_RASHI = [
    ("Sun", "Jupiter"), ("Venus", "Moon"), ("Saturn", "Mercury"), ("Venus", "Mars"),
    ("Jupiter", "Sun"), ("Moon", "Venus"), ("Mercury", "Saturn"), ("Mars", "Venus"),
    ("Saturn", "Saturn"), ("Mars", "Mars"), ("Jupiter", "Jupiter"), ("Moon", "Moon"),
]

# Hadda (Egyptian terms): per sign, (lord, end degree).
HADDA = [
    [("Jupiter", 6), ("Venus", 12), ("Mercury", 20), ("Mars", 25), ("Saturn", 30)],
    [("Venus", 8), ("Mercury", 14), ("Jupiter", 22), ("Saturn", 27), ("Mars", 30)],
    [("Mercury", 6), ("Jupiter", 12), ("Venus", 17), ("Mars", 24), ("Saturn", 30)],
    [("Mars", 7), ("Venus", 13), ("Mercury", 19), ("Jupiter", 26), ("Saturn", 30)],
    [("Jupiter", 6), ("Venus", 11), ("Saturn", 18), ("Mercury", 24), ("Mars", 30)],
    [("Mercury", 7), ("Venus", 17), ("Jupiter", 21), ("Mars", 28), ("Saturn", 30)],
    [("Saturn", 6), ("Mercury", 14), ("Jupiter", 21), ("Venus", 28), ("Mars", 30)],
    [("Mars", 7), ("Venus", 11), ("Mercury", 19), ("Jupiter", 24), ("Saturn", 30)],
    [("Jupiter", 12), ("Venus", 17), ("Mercury", 21), ("Saturn", 26), ("Mars", 30)],
    [("Mercury", 7), ("Jupiter", 14), ("Venus", 22), ("Saturn", 26), ("Mars", 30)],
    [("Mercury", 7), ("Venus", 13), ("Jupiter", 20), ("Mars", 25), ("Saturn", 30)],
    [("Venus", 12), ("Jupiter", 16), ("Mercury", 19), ("Mars", 28), ("Saturn", 30)],
]

_GROUP_A = {"Sun", "Moon", "Mars", "Jupiter"}
_MUDDA_ORDER = ["Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury", "Ketu", "Venus"]
TAJIKA_ASPECTS = {1: "conjunction", 3: "friendly (sextile)", 11: "friendly (sextile)",
                  5: "friendly (trine)", 9: "friendly (trine)", 4: "inimical (square)",
                  10: "inimical (square)", 7: "inimical (opposition)"}
FAVOURABLE_MUNTHA_HOUSES = {1, 2, 3, 5, 9, 10, 11}


def tajika_relation(planet: str, other: str) -> str:
    if planet == other:
        return "own"
    return "friend" if (planet in _GROUP_A) == (other in _GROUP_A) else "enemy"


def hadda_lord(lon: float) -> str:
    s, d = int(lon // 30) % 12, lon % 30
    for lord, end in HADDA[s]:
        if d < end:
            return lord
    return HADDA[s][-1][0]


def _drekkana_sign(lon: float) -> int:
    s, d = int(lon // 30) % 12, lon % 30
    return (s + 4 * min(int(d // 10), 2)) % 12


def _sun_lon(jd: float) -> tuple[float, float]:
    r, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_MOSEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL)
    return r[0] % 360.0, r[3]


def solar_return(target_lon: float, jd_guess: float) -> float:
    jd = jd_guess
    for _ in range(30):
        lon, speed = _sun_lon(jd)
        diff = ((target_lon - lon + 180.0) % 360.0) - 180.0
        jd += diff / speed
        if abs(diff) < 1e-7:
            break
    return jd


def pancha_vargiya(planet: str, lon: float) -> dict:
    rel = lambda lord, full: {"own": full, "friend": full / 2, "enemy": full / 4}[tajika_relation(planet, lord)]
    sign = int(lon // 30) % 12
    ex_sign, ex_deg = C.EXALTATION[planet]
    deb = (ex_sign * 30 + ex_deg + 180.0) % 360.0
    dist = abs(((lon - deb + 180.0) % 360.0) - 180.0)
    parts = {
        "kshetra": rel(C.SIGN_LORD[sign], 30.0),
        "uchcha": dist / 180.0 * 20.0,
        "hadda": rel(hadda_lord(lon), 15.0),
        "drekkana": rel(C.SIGN_LORD[_drekkana_sign(lon)], 10.0),
        "navamsha": rel(C.SIGN_LORD[vargas.d9_navamsa_sign(lon)], 5.0),
    }
    total = sum(parts.values())
    bala = total / 4.0
    cls = ("Weak" if bala < 5 else "Ordinary" if bala < 10 else "Powerful" if bala < 15
           else "Very strong")
    return {**{k: round(v, 2) for k, v in parts.items()}, "total": round(total, 2),
            "bala": round(bala, 2), "class": cls, "hadda_lord": hadda_lord(lon)}


def _is_day(jd: float, lat: float, lon: float) -> bool:
    r, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_MOSEPH)
    alt = swe.azalt(jd, swe.ECL2HOR, (lon, lat, 0.0), 0.0, 10.0, (r[0], r[1], r[2]))
    return alt[1] > -0.8333


def _local(dt_utc: datetime, tz: float) -> str:
    return (dt_utc + timedelta(hours=tz)).strftime("%Y-%m-%d %H:%M:%S")


def _jd_to_dt(jd: float) -> datetime:
    y, m, d, h = swe.revjul(jd, swe.GREG_CAL)
    return datetime(y, m, d) + timedelta(hours=h)


def _mudda(nak_index: int, moon_lon: float, years: int, start: datetime, end: datetime) -> list[dict]:
    rem = (nak_index + 1 + years - 2) % 9
    first = _MUDDA_ORDER[(rem - 1) % 9]
    span = C.ANGULAR["nak_span"]
    frac = 1.0 - ((moon_lon % 360.0) - nak_index * span) / span
    i0 = _MUDDA_ORDER.index(first)
    seq = [(first, frac)] + [(_MUDDA_ORDER[(i0 + k) % 9], 1.0) for k in range(1, 9)]
    if frac < 1.0:
        seq.append((first, 1.0 - frac))
    year_days = (end - start).total_seconds() / 86400.0
    out, t = [], start
    for lord, f in seq:
        days = C.VIMSHOTTARI_YEARS[lord] * f / 120.0 * year_days
        nxt = t + timedelta(days=days)
        out.append({"lord": lord, "start": t.date().isoformat(), "end": nxt.date().isoformat(),
                    "days": round(days, 1)})
        t = nxt
    return out


def compute_varshaphal(*, jd_birth: float, birth_dt_utc: datetime, natal_positions: dict,
                       natal_lagna_sign: int, lat: float, lon: float, tz: float,
                       asof_utc: datetime, node_type: str = "true") -> dict:
    natal_sun = natal_positions["Sun"].longitude
    jd_asof = core.julian_day_ut(asof_utc.year, asof_utc.month, asof_utc.day,
                                 asof_utc.hour + asof_utc.minute / 60.0)
    years = max(0, int((jd_asof - jd_birth) / SIDEREAL_YEAR))
    jd_p = solar_return(natal_sun, jd_birth + years * SIDEREAL_YEAR)
    if jd_p > jd_asof and years > 0:
        years -= 1
        jd_p = solar_return(natal_sun, jd_birth + years * SIDEREAL_YEAR)
    jd_next = solar_return(natal_sun, jd_p + SIDEREAL_YEAR)
    if jd_next <= jd_asof:
        years += 1
        jd_p, jd_next = jd_next, solar_return(natal_sun, jd_next + SIDEREAL_YEAR)

    pos = core.compute_planets(jd_p, node_type=node_type)
    asc = core.compute_ascendant(jd_p, lat, lon)
    core.assign_houses(pos, asc.sign_index)
    panch = dignity.panchadha_relations(pos)
    day = _is_day(jd_p, lat, lon)

    planets = []
    for n in C.PLANETS:
        p = pos[n]
        planets.append({
            "name": n, "sign": p.sign, "sign_index": p.sign_index,
            "degree": round(p.deg_in_sign, 4), "house": p.house,
            "nakshatra": p.nakshatra, "pada": p.nak_pada,
            "retrograde": p.retrograde, "combust": p.combust,
            "dignity": dignity.sign_dignity(n, p, panch),
        })

    muntha_sign = (natal_lagna_sign + years) % 12
    muntha_house = (muntha_sign - asc.sign_index) % 12 + 1
    tri = TRI_RASHI[asc.sign_index][0 if day else 1]
    dina = C.SIGN_LORD[pos["Sun"].sign_index if day else pos["Moon"].sign_index]
    offices = {
        "Muntha lord": C.SIGN_LORD[muntha_sign],
        "Janma Lagna lord": C.SIGN_LORD[natal_lagna_sign],
        "Varsha Lagna lord": C.SIGN_LORD[asc.sign_index],
        "Tri-Rashi Pati": tri,
        "Dina-Ratri Pati": dina,
    }
    pvb = {n: pancha_vargiya(n, pos[n].longitude) for n in SEVEN}

    cands = []
    for planet in dict.fromkeys(offices.values()):
        h = pos[planet].house
        cands.append({
            "planet": planet,
            "offices": [o for o, pl in offices.items() if pl == planet],
            "house_in_varsha": h,
            "aspect_to_lagna": TAJIKA_ASPECTS.get(h),
            "pancha_vargiya_bala": pvb[planet]["bala"],
        })
    pool = [c for c in cands if c["aspect_to_lagna"]] or cands
    best = max(c["pancha_vargiya_bala"] for c in pool)
    tops = [c for c in pool if c["pancha_vargiya_bala"] == best]
    lord = next((c for c in tops if c["planet"] == dina), tops[0])["planet"]
    basis = ("strongest Panchadhikari (Pancha-Vargiya Bala) aspecting the Varsha Lagna"
             if any(c["aspect_to_lagna"] for c in cands) else
             "no Panchadhikari aspects the Varsha Lagna; strongest of them taken")

    moon = natal_positions["Moon"]
    start, end = _jd_to_dt(jd_p), _jd_to_dt(jd_next)
    mudda = _mudda(moon.nak_index, moon.longitude, years, start, end)
    asof_d = asof_utc.date().isoformat()
    for m in mudda:
        m["current"] = m["start"] <= asof_d < m["end"]

    return {
        "year_number": years + 1,
        "completed_years": years,
        "pravesh_utc": start.isoformat(timespec="seconds") + "Z",
        "pravesh_local": _local(start, tz),
        "next_pravesh_local": _local(end, tz),
        "weekday": (start + timedelta(hours=tz)).strftime("%A"),
        "day_birth": day,
        "place": "birth place",
        "varsha_lagna": {"sign": asc.sign, "sign_index": asc.sign_index,
                         "degree": round(asc.deg_in_sign, 4), "nakshatra": asc.nakshatra,
                         "lord": C.SIGN_LORD[asc.sign_index]},
        "planets": planets,
        "muntha": {"sign": C.SIGNS[muntha_sign], "sign_index": muntha_sign,
                   "house": muntha_house, "lord": C.SIGN_LORD[muntha_sign],
                   "lord_house": pos[C.SIGN_LORD[muntha_sign]].house,
                   "favourable_house": muntha_house in FAVOURABLE_MUNTHA_HOUSES},
        "panchadhikaris": offices,
        "candidates": cands,
        "varsheshwara": lord,
        "varsheshwara_basis": basis,
        "pancha_vargiya_bala": pvb,
        "mudda_dasha": mudda,
        "conventions": ("Tajika per Tajika Neelakanthi / B.V. Raman: solar return to the natal sidereal "
                        "Sun at the birth place; Kesava Tajika friendship; Egyptian Hadda; Mudda Dasha "
                        "with natal balance."),
    }


# ------------------------------------------------------------------ year timeline
_INGRESS_KEYS = ("planet", "date", "sign", "house_from_moon", "house_from_lagna",
                 "favourable_house", "bav_bindus", "sav")


def year_timeline(mudda: list[dict], mahadashas: list[dict], ingresses: list[dict]) -> list[dict]:
    """One entry per Mudda Dasha period with the natal Vimshottari spans
    (MD–AD–PD, clipped to the period) and slow-planet sign changes inside it
    (start <= date < end). All dates are YYYY-MM-DD strings from the engine."""
    pds = [(md["lord"], ad["lord"], pd["lord"], pd["start"][:10], pd["end"][:10])
           for md in mahadashas for ad in md.get("antardashas", [])
           for pd in ad.get("pratyantardashas", [])]
    out = []
    for m in mudda:
        s, e = m["start"], m["end"]
        natal = [{"mahadasha": a, "antardasha": b, "pratyantardasha": c,
                  "from": max(f, s), "to": min(t, e)}
                 for a, b, c, f, t in pds if f < e and t > s and max(f, s) < min(t, e)]
        ing = [{k: i[k] for k in _INGRESS_KEYS if k in i} for i in ingresses if s <= i["date"] < e]
        out.append({"lord": m["lord"], "start": s, "end": e, "current": bool(m.get("current", False)),
                    "natal": natal, "ingresses": ing})
    return out
