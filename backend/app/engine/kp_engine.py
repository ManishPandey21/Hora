"""
Krishnamurti Paddhati (KP): KP ayanamsa, Placidus cusps, sign/star/sub lords, four-level
significators, event promise from the cusp sub-lord, dasha windows and Ruling Planets.

Everything is computed here; the AI only explains the result. The ayanamsa is a global Swiss
Ephemeris setting (per thread in pyswisseph), so every entry point switches to KP and restores
the caller's mode in a `finally`.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import swisseph as swe

from . import birthzone
from . import constants as C
from . import core, dasha

MAX_LATITUDE = 66.0          # Placidus cusps are undefined near the poles
WINDOW_YEARS = 20
MAX_WINDOWS = 6
NODES = ("Rahu", "Ketu")
GRAHAS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
_SPAN = C.ANGULAR["nak_span"]
_ORDER = C.VIMSHOTTARI_ORDER
_WEEKDAY_LORD = ["Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun"]  # Monday = 0

EVENTS = [
    {"id": "marriage", "cusp": 7, "group": [2, 7, 11], "negating": [1, 6, 10]},
    {"id": "job", "cusp": 10, "group": [2, 6, 10, 11], "negating": [1, 5, 9]},
    {"id": "property", "cusp": 4, "group": [4, 11, 12], "negating": [3, 10]},
    {"id": "children", "cusp": 5, "group": [2, 5, 11], "negating": [1, 4, 10]},
    {"id": "foreign_travel", "cusp": 12, "group": [3, 9, 12], "negating": [2, 8, 11]},
    {"id": "health_issue", "cusp": 1, "group": [6, 8, 12], "negating": [1, 5, 11]},
]

SYSTEM_META = {
    "ayanamsa": "Krishnamurti (KP) ayanamsa; house cusps by Placidus.",
    "houses": "A planet is in the bhava from its cusp up to the next cusp. A house is owned by "
              "the lord of its cusp sign. Rahu and Ketu act for the lord of the sign they occupy and for "
              "every planet in the same sign (its bhava and the houses it owns).",
    "significators": "Significators of a house, strongest first: A planets in the star of an "
                     "occupant, B occupants, C planets in the star of the owner, D the owner.",
    "promise": "An event is judged from the sub-lord of its cusp: the houses that sub-lord occupies "
               "or owns, together with the houses its star lord occupies or owns. 'promised' = some "
               "event houses and no negating houses; 'mixed' = both (indicated, with obstacles or "
               "delays); 'not_promised' = otherwise.",
    "notes": "'children_without_marriage': children are indicated while marriage is not promised. "
             "Each event is judged from its own cusp, but children normally follow marriage, so "
             "this pair is inconsistent; a KP astrologer would recheck the birth time.",
    "timing": "Windows are Vimshottari Mahadasha-Antardasha periods (from the KP Moon) in the next "
              "20 years where the Mahadasha lord signifies an event house at any level and the "
              "Antardasha lord is a strong significator (level A or B), or any significator when the "
              "event has no strong one (windows_basis 'any'); given only for promised or "
              "mixed events. 'ruling' lists window lords that are also current Ruling Planets.",
    "ruling_planets": "Ruling Planets at the moment given: day lord (the day starts at local "
                      "sunrise), Ascendant and Moon sign, star and sub lords; Rahu or Ketu is "
                      "added when it occupies a sign ruled by one of them.",
}


# --- sub-lords ----------------------------------------------------------------------

def _sequence_from(lord: str) -> list[str]:
    i = _ORDER.index(lord)
    return _ORDER[i:] + _ORDER[:i]


def sub_edges(nak_index: int) -> list[tuple[str, float, float]]:
    """(sub lord, start, end) offsets in degrees inside a nakshatra, in Vimshottari order."""
    out, acc = [], 0.0
    for lord in _sequence_from(C.nakshatra_lord(nak_index)):
        w = _SPAN * C.VIMSHOTTARI_YEARS[lord] / C.VIMSHOTTARI_TOTAL
        out.append((lord, acc, acc + w))
        acc += w
    return out


def chain(lon: float) -> dict:
    lon %= 360.0
    if lon >= 360.0:          # a tiny negative value wraps to exactly 360.0 in floating point
        lon = 0.0
    nak = int(lon // _SPAN) % 27
    pos = lon - nak * _SPAN
    edges = sub_edges(nak)
    sub = next((l for l, _a, b in edges if pos < b), edges[-1][0])
    return {"sign_lord": C.SIGN_LORD[int(lon // 30.0)], "star_lord": C.nakshatra_lord(nak), "sub_lord": sub}


# --- houses and significators ---------------------------------------------------------

def bhava_of(lon: float, cusps: list[float]) -> int:
    lon %= 360.0
    for i in range(12):
        a, b = cusps[i], cusps[(i + 1) % 12]
        if (lon - a) % 360.0 < (b - a) % 360.0:
            return i + 1
    return 12


def _lord_of(planet: str, cusp_signs: list[int]) -> set[int]:
    return {h + 1 for h, s in enumerate(cusp_signs) if C.SIGN_LORD[s] == planet}


def _owned(planet: str, planets: dict, cusp_signs: list[int]) -> list[int]:
    """Houses a planet owns. Rahu and Ketu own no sign: they act for the lord of their sign and
    for every planet in the same sign (that planet's bhava and the houses it owns)."""
    if planet not in NODES:
        return sorted(_lord_of(planet, cusp_signs))
    node = planets.get(planet)
    if node is None:
        return []
    out = _lord_of(node["sign_lord"], cusp_signs) if node["sign_lord"] not in NODES else set()
    sign = int(node["longitude"] // 30.0)
    for name, p in planets.items():
        if name not in NODES and int(p["longitude"] // 30.0) == sign:
            out |= {p["house"]} | _lord_of(name, cusp_signs)
    return sorted(out)


def significations(planets: dict, cusp_signs: list[int]) -> dict:
    """{planet: {"A": star lord's bhava, "B": own bhava, "C": star lord's houses, "D": own houses}}."""
    out = {}
    for name, p in planets.items():
        star = p["star_lord"]
        out[name] = {
            "A": [planets[star]["house"]] if star in planets else [],
            "B": [p["house"]],
            "C": _owned(star, planets, cusp_signs),
            "D": _owned(name, planets, cusp_signs),
        }
    return out


def house_significators(sig: dict) -> list[dict]:
    return [{"house": h, **{lv: [p for p, s in sig.items() if h in s[lv]] for lv in "ABCD"}}
            for h in range(1, 13)]


def consistency_notes(verdicts: dict) -> list[str]:
    """Cross-checks between events that KP judges independently, one cusp each."""
    notes = []
    if verdicts.get("marriage") == "not_promised" and verdicts.get("children") not in (None, "not_promised"):
        notes.append("children_without_marriage")
    return notes


def verdict(houses: list[int], event: dict) -> str:
    good = any(h in event["group"] for h in houses)
    bad = any(h in event["negating"] for h in houses)
    if good and not bad:
        return "promised"
    return "mixed" if good else "not_promised"


# --- Ruling Planets --------------------------------------------------------------------

def _jd(dt: datetime) -> float:
    return core.julian_day_ut(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60 + dt.second / 3600)


def _day_lord(jd: float, lat: float, lon: float) -> str:
    """Weekday lord of the day that began at the last local sunrise."""
    geo = (lon, lat, 0.0)
    start = jd - 1.2
    rise = None
    for _ in range(3):
        res, t = swe.rise_trans(start, swe.SUN, swe.CALC_RISE, geo, 0.0, 0.0, swe.FLG_MOSEPH)
        if res != 0 or t[0] > jd:
            break
        rise, start = t[0], t[0] + 0.01
    ref = rise if rise is not None else jd           # polar fallback: local mean weekday
    return _WEEKDAY_LORD[int(ref + 0.5 + lon / 360.0) % 7]


def _ruling(jd: float, lat: float, lon: float, positions: dict) -> dict:
    _, ascmc = swe.houses_ex(jd, lat, lon, b"P", swe.FLG_SIDEREAL)
    asc = chain(ascmc[0])
    moon = chain(positions["Moon"].longitude)
    day = _day_lord(jd, lat, lon)
    core_set = [day, asc["sign_lord"], asc["star_lord"], asc["sub_lord"],
                moon["sign_lord"], moon["star_lord"], moon["sub_lord"]]
    nodes = [n for n in NODES if C.SIGN_LORD[positions[n].sign_index] in core_set]
    planets = list(dict.fromkeys(core_set + nodes))
    return {"day_lord": day, "asc": asc, "moon": moon, "nodes": nodes, "planets": planets}


def ruling_planets(at_utc: datetime, lat: float, lon: float, *, restore: str, node_type: str = "true") -> dict:
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI, 0, 0)
    try:
        jd = _jd(at_utc)
        rp = _ruling(jd, lat, lon, core.compute_planets(jd, node_type=node_type))
    finally:
        core.set_ayanamsa(restore)
    return {"at": at_utc.replace(microsecond=0).isoformat() + "Z", **rp}


# --- whole chart -------------------------------------------------------------------------

def _windows(vim: dict, sigs: list[str], strong: list[str], rp: list[str], asof: datetime,
             birth: datetime) -> list[dict]:
    start = max(asof, birth)                         # never a virtual period before birth
    lo = start.isoformat()
    hi = (start + timedelta(days=WINDOW_YEARS * C.SIDEREAL_YEAR_DAYS)).isoformat()
    out = []
    for md in vim["mahadashas"]:
        for ad in md["antardashas"]:
            if ad["end"] <= lo or ad["start"] >= hi:
                continue
            if md["lord"] in sigs and ad["lord"] in strong:
                out.append({"mahadasha": md["lord"], "antardasha": ad["lord"],
                            "start": birthzone.day(ad["start"]), "end": birthzone.day(ad["end"]),
                            "ruling": [l for l in dict.fromkeys([md["lord"], ad["lord"]]) if l in rp]})
                if len(out) == MAX_WINDOWS:
                    return out
    return out


def compute_kp(*, jd: float, lat: float, lon: float, birth_dt_utc: datetime, asof_utc: datetime,
               restore: str, node_type: str = "true") -> dict:
    """The KP block of the chart. A failure here must not take down the rest of the chart."""
    if abs(lat) > MAX_LATITUDE:
        return {"available": False, "reason": "latitude"}
    try:
        return _compute(jd=jd, lat=lat, lon=lon, birth_dt_utc=birth_dt_utc, asof_utc=asof_utc,
                        restore=restore, node_type=node_type)
    except Exception:  # noqa: BLE001
        core.set_ayanamsa(restore)
        return {"available": False, "reason": "error"}


def _compute(*, jd: float, lat: float, lon: float, birth_dt_utc: datetime, asof_utc: datetime,
             restore: str, node_type: str) -> dict:
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI, 0, 0)
    try:
        positions = core.compute_planets(jd, node_type=node_type)
        cusps_raw, _ = swe.houses_ex(jd, lat, lon, b"P", swe.FLG_SIDEREAL)
        cusp_lons = [c % 360.0 for c in cusps_raw[:12]]
        ayan = core.ayanamsa_value(jd)
        rp = _ruling(_jd(asof_utc), lat, lon, core.compute_planets(_jd(asof_utc), node_type=node_type))
    finally:
        core.set_ayanamsa(restore)

    cusp_signs = [int(c // 30.0) for c in cusp_lons]
    cusps = [{"house": i + 1, "longitude": round(c, 4), "sign": C.SIGNS[cusp_signs[i]],
              "degree": round(c - cusp_signs[i] * 30.0, 4), **chain(c)} for i, c in enumerate(cusp_lons)]
    planets = {}
    for name in GRAHAS:
        p = positions[name]
        planets[name] = {"planet": name, "longitude": round(p.longitude, 4), "sign": p.sign,
                         "degree": round(p.deg_in_sign, 4), "retrograde": p.retrograde,
                         "house": bhava_of(p.longitude, cusp_lons), **chain(p.longitude)}
    sig = significations(planets, cusp_signs)
    for name in GRAHAS:
        planets[name]["signifies"] = sig[name]

    vim = dasha.compute_vimshottari(positions["Moon"].longitude, birth_dt_utc, asof_utc, include_pratyantar=False)
    events = []
    for ev in EVENTS:
        sub = cusps[ev["cusp"] - 1]["sub_lord"]
        star = planets[sub]["star_lord"]
        own = lambda n: sorted(set(sig[n]["B"] + sig[n]["D"]))
        houses = sorted(set(own(sub)) | set(own(star)))
        v = verdict(houses, ev)
        sigs = [p for p in GRAHAS if any(h in ev["group"] for lv in "ABCD" for h in sig[p][lv])]
        strong = [p for p in GRAHAS if any(h in ev["group"] for lv in "AB" for h in sig[p][lv])]
        basis = "strong" if strong else "any"
        events.append({**ev, "sub_lord": sub, "sub_lord_star_lord": star,
                       "sub_lord_houses": own(sub), "star_lord_houses": own(star), "houses": houses,
                       "verdict": v, "significators": sigs, "strong_significators": strong,
                       "windows_basis": basis,
                       "windows": _windows(vim, sigs, strong or sigs, rp["planets"], asof_utc, birth_dt_utc)
                       if v != "not_promised" else []})

    return {
        "available": True,
        "ayanamsa_value": round(ayan, 6),
        "cusps": cusps,
        "planets": [planets[n] for n in GRAHAS],
        "house_significators": house_significators(sig),
        "events": events,
        "notes": consistency_notes({e["id"]: e["verdict"] for e in events}),
        "ruling_planets": {"at": asof_utc.replace(microsecond=0).isoformat() + "Z", **rp},
        "dasha_now": vim["active"],
        "system_meta": SYSTEM_META,
    }
