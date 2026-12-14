"""
Prashna (horary): the chart of the moment a question is asked, at the place of
the person asking. No birth data is involved.

Adds to the D1/D9 charts:
- the Arudha Lagna of the Prashna Lagna (Jaimini 9.2 rule, as in jaimini.arudha);
- the Panchang limbs, hora and choghadiya running at the moment (the Vedic day
  runs from sunrise, so a question before sunrise belongs to the previous day);
- the Moon's Tajika aspects with the seven grahas, by degree, within the mean of
  the two deeptamshas: Ithasala (applying: the gap to exactness is closing at
  the current speeds) or Isharafa (separating);
- the time the Moon next changes sign.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from . import constants as C
from . import panchang as P
from .jaimini import arudha
from .kundali import build_kundali

DEEPTAMSHA = {"Sun": 15, "Moon": 12, "Mars": 8, "Mercury": 7, "Jupiter": 9, "Venus": 7, "Saturn": 9}
ASPECTS = {0: "conjunction", 60: "sextile", 90: "square", 120: "trine", 180: "opposition"}

SYSTEM_META = {
    "chart": "D1 and D9 at the moment and place of the question (whole-sign houses).",
    "arudha_lagna": "Count from the Lagna to its lord, the same count again; if that is the 1st or 7th "
                    "from the Lagna, take the 10th from it.",
    "moon_aspects": "Tajika aspects 0, 60, 90, 120, 180 degrees by longitude; allowed orb = mean of the two "
                    "deeptamshas (Sun 15, Moon 12, Mars 8, Mercury 7, Jupiter 9, Venus 7, Saturn 9). "
                    "Ithasala = applying (gap to exact closing at current speeds), Isharafa = separating. "
                    "Measured by full longitude, not by sign-to-sign count, so near a sign boundary it can "
                    "differ from the sign-based Neelakanthi reading. hours_to_exact = time to the exact "
                    "aspect at current speeds (applying aspects only).",
    "panchang": "Limbs, hora and choghadiya running at the moment; the Vedic day starts at sunrise.",
}


def moon_aspects(moon: dict, others: list[dict]) -> list[dict]:
    out = []
    for p in others:
        if p["name"] not in DEEPTAMSHA or p["name"] == "Moon":
            continue
        d = (p["longitude"] - moon["longitude"]) % 360.0          # how far the planet is ahead
        allowed = (DEEPTAMSHA["Moon"] + DEEPTAMSHA[p["name"]]) / 2
        best = None
        for angle in (0, 60, 90, 120, 180, 240, 270, 300, 360):
            off = d - angle
            if abs(off) <= allowed and (best is None or abs(off) < abs(best[1])):
                best = (angle, off)
        if best is None:
            continue
        angle, off = best
        rate = p["speed"] - moon["speed"]                         # d/dt of d
        state = "ithasala" if off * rate < 0 else "isharafa"
        base = {360: 0, 240: 120, 270: 90, 300: 60}.get(angle, angle)
        # Time to the exact aspect at the current speeds (applying aspects only), so no
        # reader has to work it out from the orb.
        hours = round(abs(off) / abs(rate) * 24, 1) if state == "ithasala" and rate else None
        out.append({"planet": p["name"], "aspect": ASPECTS[base], "angle": base,
                    "orb": round(abs(off), 2), "allowed_orb": allowed, "state": state,
                    "hours_to_exact": hours})
    return sorted(out, key=lambda a: a["orb"])


def _at(rows: list[dict], moment: str) -> dict:
    return next((r for r in rows if r["end"] > moment), rows[-1])


def _span(rows: list[dict], moment: str) -> dict | None:
    return next((r for r in rows if r["start"] <= moment < r["end"]), None)


def compute_prashna(*, at_utc: datetime, lat: float, lon: float, tz: float, ayanamsa: str = "lahiri") -> dict:
    k = build_kundali(name="", birth_dt_utc=at_utc, lat=lat, lon=lon, tz_offset_hours=tz, place_label="",
                      ayanamsa=ayanamsa, varga_list=["D1", "D9"], asof_utc=at_utc, include_pratyantar=False)
    local = at_utc + timedelta(hours=tz)
    moment = local.replace(microsecond=0).isoformat()

    day = local.date()
    pc = P.compute_panchang(day, lat, lon, tz, ayanamsa)
    if moment < pc["sunrise"]:
        pc = P.compute_panchang(day - timedelta(days=1), lat, lon, tz, ayanamsa)
    chog = _span(pc["choghadiya"]["day"] + pc["choghadiya"]["night"], moment)
    hora = _span(pc["hora"], moment)

    planets = [p for p in k["planets"] if p["name"] != "Ascendant"]
    by = {p["name"]: p for p in planets}
    lagna = dict(k["lagna"])
    al = arudha(lagna["sign_index"], by[lagna["lord"]]["sign_index"])

    moon = by["Moon"]
    jd = k["meta"]["julian_day_ut"]
    nxt_idx, nxt_jd = P._next_boundary(P.moon_sid, 30.0, jd)
    nxt_at = P._Clock(tz).iso(nxt_jd)

    d9 = k["vargas"]["D9"]
    return {
        "moment_utc": at_utc.replace(microsecond=0).isoformat() + "Z",
        "moment_local": moment,
        "latitude": lat, "longitude": lon, "tz_offset_hours": tz, "ayanamsa": ayanamsa,
        "lagna": lagna,
        "planets": planets,
        "house_lords": k["house_lords"],
        "aspects": k["aspects"],
        "vargas": {"D1": k["vargas"]["D1"], "D9": d9},
        "navamsa": {"lagna_sign_index": d9["lagna_sign"],
                    "planets": [{"name": n, **v} for n, v in d9["planets"].items()]},
        "arudha_lagna": {"sign": C.SIGNS[al], "sign_index": al,
                         "house": (al - lagna["sign_index"]) % 12 + 1},
        "moon": {"sign": moon["sign"], "sign_index": moon["sign_index"], "house": moon["house"],
                 "nakshatra": moon["nakshatra"], "longitude": moon["longitude"], "speed": moon["speed"],
                 "aspects": moon_aspects(moon, planets),
                 "next_sign_change": {"at": nxt_at, "sign": C.SIGNS[(nxt_idx + 1) % 12],
                                      "sign_index": (nxt_idx + 1) % 12}},
        "panchang": {
            "date": pc["date"], "weekday": pc["weekday"], "sunrise": pc["sunrise"], "sunset": pc["sunset"],
            "tithi": _at(pc["tithi"], moment), "nakshatra": _at(pc["nakshatra"], moment),
            "yoga": _at(pc["yoga"], moment), "karana": _at(pc["karana"], moment),
            "hora_lord": hora["lord"] if hora else None,
            "choghadiya": chog,
        },
        "system_meta": SYSTEM_META,
        "meta": {"engine": k["meta"]["engine"]},
    }
