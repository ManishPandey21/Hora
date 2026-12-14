"""
Year-based specialized systems: Bhrigu Chakra Paddhati and Sudarshana Chakra.

Age is the running year of life: running year n = completed years + 1, and the
1st year belongs to the 1st house. A year runs from birthday to birthday by the
local civil birth date (a 29 February birthday turns on 28 February in other
years).

- BCP: running year n activates house ((n - 1) mod 12) + 1 from the Lagna.
- Sudarshana Chakra (BPHS): in year n the nth sign from each of the Lagna, the
  Moon and the Sun is active. The year is split into 12 equal parts; part k
  activates the (n + k - 1)th sign from each reference.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from . import constants as C

SYSTEM_META = {
    "age": "Running year of life: running year = completed years + 1; the 1st year belongs to the 1st "
           "house. Years run from birthday to birthday by the local civil date (29 Feb births turn on "
           "28 Feb in common years).",
    "bcp": "Bhrigu Chakra Paddhati: running year n activates house ((n - 1) mod 12) + 1 from the Lagna.",
    "sudarshana": "Sudarshana Chakra (BPHS): in year n the nth sign from the Lagna, the Moon and the Sun "
                  "is active; the year is split into 12 equal months, month k activating the "
                  "(n + k - 1)th sign from each.",
}

GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")


def _birthday(birth: date, year: int) -> date:
    try:
        return birth.replace(year=year)
    except ValueError:                        # 29 February in a common year
        return date(year, 2, 28)


def running_year(birth: date, asof: date) -> dict:
    completed = asof.year - birth.year
    if asof < _birthday(birth, asof.year):
        completed -= 1
    completed = max(completed, 0)
    start = _birthday(birth, birth.year + completed)
    end = _birthday(birth, birth.year + completed + 1)
    return {"completed_years": completed, "running_year": completed + 1,
            "start": start.isoformat(), "end": end.isoformat()}


def bcp_house(n: int) -> int:
    return (n - 1) % 12 + 1


def bcp(*, year: dict, birth: date, lagna_sign: int, planets: list[dict], house_lords: list[dict],
        aspects: dict, sav_by_house: list[int] | None, upcoming: int = 12) -> dict:
    n = year["running_year"]
    h = bcp_house(n)
    sign_index = (lagna_sign + h - 1) % 12
    lord = C.SIGN_LORD[sign_index]
    lord_p = next((p for p in planets if p["name"] == lord), None)
    rows = []
    for i in range(upcoming):
        y = n + i
        rows.append({"running_year": y, "house": bcp_house(y),
                     "sign": C.SIGNS[(lagna_sign + bcp_house(y) - 1) % 12],
                     "start": _birthday(birth, birth.year + y - 1).isoformat(),
                     "end": _birthday(birth, birth.year + y).isoformat()})
    return {
        "running_year": n,
        "completed_years": year["completed_years"],
        "year_start": year["start"],
        "year_end": year["end"],
        "house": h,
        "sign": C.SIGNS[sign_index],
        "sign_index": sign_index,
        "occupants": [p["name"] for p in planets if p["name"] in GRAHAS and p["house"] == h],
        "lord": lord,
        "lord_house": lord_p["house"] if lord_p else None,
        "lord_sign": lord_p["sign"] if lord_p else None,
        # The other houses the lord rules (the activated house itself left out).
        "lord_house_lordships": [r["house"] for r in house_lords if r["lord"] == lord and r["house"] != h],
        "aspected_by": sorted(p for p, a in aspects.get("by_planet", {}).items()
                              if h in a.get("aspects_houses", [])),
        "sav": sav_by_house[h - 1] if sav_by_house else None,
        "upcoming": rows,
    }


def sudarshana(*, lagna_sign: int, moon_sign: int, sun_sign: int, year: dict,
               planets: list[dict], asof: date) -> dict:
    n = year["running_year"]
    bases = {"Lagna": lagna_sign, "Moon": moon_sign, "Sun": sun_sign}
    occ: dict[int, list[str]] = {}
    for p in planets:
        if p["name"] in GRAHAS:
            occ.setdefault(p["sign_index"], []).append(p["name"])
    rings = []
    for ring, base in bases.items():
        s = (base + n - 1) % 12
        rings.append({"ring": ring, "base_sign": C.SIGNS[base], "base_sign_index": base,
                      "sign": C.SIGNS[s], "sign_index": s, "lord": C.SIGN_LORD[s],
                      "house_from_lagna": (s - lagna_sign) % 12 + 1, "occupants": occ.get(s, [])})
    by_sign: dict[int, list[str]] = {}
    for r in rings:
        by_sign.setdefault(r["sign_index"], []).append(r["ring"])
    confluence = [{"sign": C.SIGNS[s], "sign_index": s, "rings": names}
                  for s, names in sorted(by_sign.items()) if len(names) > 1]

    # Twelve equal months across the year; the boundaries are reported as dates.
    t0 = datetime.fromisoformat(year["start"])
    t1 = datetime.fromisoformat(year["end"])
    step = (t1 - t0) / 12
    months = []
    for k in range(12):
        a = t0 + step * k
        b = t1 if k == 11 else t0 + step * (k + 1)
        months.append({
            "month": k + 1,
            "start": a.date().isoformat(), "end": b.date().isoformat(),
            "signs": {ring: C.SIGNS[(base + n - 1 + k) % 12] for ring, base in bases.items()},
            "current": a.date() <= asof < b.date(),
        })
    return {"running_year": n, "year_start": year["start"], "year_end": year["end"],
            "house_from_each": bcp_house(n), "rings": rings, "confluence": confluence, "months": months}


def compute_specialized(*, birth_local: date, asof_local: date, lagna_sign: int, planets: list[dict],
                        house_lords: list[dict], aspects: dict, sav_by_house: list[int] | None) -> dict | None:
    if asof_local < birth_local:
        return None                                  # no year of life has begun yet
    year = running_year(birth_local, asof_local)
    sign_of = {p["name"]: p["sign_index"] for p in planets}
    return {
        "bcp": bcp(year=year, birth=birth_local, lagna_sign=lagna_sign, planets=planets,
                   house_lords=house_lords, aspects=aspects, sav_by_house=sav_by_house),
        "sudarshana": sudarshana(lagna_sign=lagna_sign, moon_sign=sign_of["Moon"], sun_sign=sign_of["Sun"],
                                 year=year, planets=planets, asof=asof_local),
        "system_meta": SYSTEM_META,
    }
