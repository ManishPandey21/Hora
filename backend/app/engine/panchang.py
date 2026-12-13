"""
Panchang for a civil date and place: the day runs from local sunrise to the next sunrise.

  * Tithi = (Moon − Sun) / 12° (ayanamsa cancels); Shukla 1–15, Krishna 16–30
    (15 = Purnima, 30 = Amavasya).
  * Karana = half-tithi: Kimstughna, then Bava…Vishti ×8, then Shakuni,
    Chatushpada, Naga.
  * Nakshatra = sidereal Moon / 13°20′ (pada / 3°20′); Yoga = (sidereal Sun +
    Moon) / 13°20′.
  * Vara = weekday at sunrise. Sunrise/sunset: upper limb with refraction.
  * Lunar month (amanta): named from the Sun's sidereal sign at the new moon that
    begins it (Sun in Pisces → Chaitra); adhika when the Sun keeps that sign at the
    next new moon too. Purnimanta = the next month name during Krishna paksha.
  * Vikram Samvat changes at Chaitra Shukla Pratipada; Shaka = Vikram − 135.
  * Rahu Kaal / Yamaganda / Gulika: daytime ÷ 8, the weekday's part (Sun..Sat:
    8,2,7,5,6,4,3 / 5,4,3,2,1,7,6 / 7,6,5,4,3,2,1). Abhijit: the 8th of 15 day
    muhurtas, not on Wednesday. Durmuhurta: Sun d14; Mon d9,d12; Tue d4,n7;
    Wed d8; Thu d6,d12; Fri d4,d9; Sat d1,d2 (d = day muhurta, n = night).
  * Choghadiya: daytime and night ÷ 8 each, from the weekday's starting
    choghadiya; Horas: weekday lord at sunrise, Chaldean order, day and night
    halves ÷ 12 each.

All times are local (the given UTC offset), ISO "YYYY-MM-DDTHH:MM:SS".
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

import swisseph as swe

from . import constants as C
from . import core

NAKSHATRAS = C.NAKSHATRAS
TITHIS = ["Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", "Saptami",
          "Ashtami", "Navami", "Dashami", "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi"]
YOGAS = ["Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma",
         "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra",
         "Siddhi", "Vyatipata", "Variyan", "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha",
         "Shukla", "Brahma", "Indra", "Vaidhriti"]
MOVABLE_KARANAS = ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti"]
MONTHS = ["Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada", "Ashwin",
          "Kartika", "Margashirsha", "Pausha", "Magha", "Phalguna"]
WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
WEEKDAY_LORD = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
HORA_ORDER = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]

RAHU_PART = [8, 2, 7, 5, 6, 4, 3]
YAMA_PART = [5, 4, 3, 2, 1, 7, 6]
GULIKA_PART = [7, 6, 5, 4, 3, 2, 1]
DURMUHURTA = [[("d", 14)], [("d", 9), ("d", 12)], [("d", 4), ("n", 7)], [("d", 8)],
              [("d", 6), ("d", 12)], [("d", 4), ("d", 9)], [("d", 1), ("d", 2)]]

CHOG_DAY = ["Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog"]
CHOG_DAY_START = ["Udveg", "Amrit", "Rog", "Labh", "Shubh", "Char", "Kaal"]
CHOG_NIGHT = ["Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh", "Udveg"]
CHOG_NIGHT_START = ["Shubh", "Char", "Kaal", "Udveg", "Amrit", "Rog", "Labh"]
CHOG_QUALITY = {"Amrit": "good", "Shubh": "good", "Labh": "good", "Char": "neutral",
                "Udveg": "bad", "Kaal": "bad", "Rog": "bad"}

_NAK = 360.0 / 27
_FLAGS = swe.FLG_MOSEPH | swe.FLG_SPEED


# ------------------------------------------------------------------ angles
def _trop(jd: float, body: int) -> float:
    return swe.calc_ut(jd, body, _FLAGS)[0][0]


def _sid(jd: float, body: int) -> float:
    return swe.calc_ut(jd, body, _FLAGS | swe.FLG_SIDEREAL)[0][0]


def elongation(jd: float) -> float:
    return (_trop(jd, swe.MOON) - _trop(jd, swe.SUN)) % 360.0


def moon_sid(jd: float) -> float:
    return _sid(jd, swe.MOON) % 360.0


def sun_sid(jd: float) -> float:
    return _sid(jd, swe.SUN) % 360.0


def yoga_angle(jd: float) -> float:
    return (sun_sid(jd) + moon_sid(jd)) % 360.0


def _crossing(fn, target: float, t0: float, step: float = 0.25, limit: float = 40.0) -> float:
    """First time after t0 at which the increasing angle fn reaches `target` (mod 360)."""
    def w(t):
        return (fn(t) - target + 180.0) % 360.0 - 180.0
    lo, wlo = t0, w(t0)
    t = t0
    while t < t0 + limit:
        t += step
        wt = w(t)
        if wlo < 0 <= wt and wt - wlo < 90:
            hi = t
            for _ in range(50):
                mid = (lo + hi) / 2
                if w(mid) < 0:
                    lo = mid
                else:
                    hi = mid
            return hi
        lo, wlo = t, wt
    raise RuntimeError("no crossing found")


def _next_boundary(fn, width: float, jd: float) -> tuple[int, float]:
    """(index at jd, time the index changes)."""
    v = fn(jd)
    idx = int(v // width)
    return idx, _crossing(fn, ((idx + 1) * width) % 360.0, jd)


def _segments(fn, width: float, start: float, end: float) -> list[tuple[int, float]]:
    """[(index, end_jd)] from `start` until a segment ends at or after `end`."""
    out, t = [], start
    while True:
        idx, nxt = _next_boundary(fn, width, t)
        out.append((idx, nxt))
        if nxt >= end:
            return out
        t = nxt + 1e-7


# ------------------------------------------------------------------ names
def tithi_info(index0: int) -> dict:
    n = index0 + 1                                     # 1..30
    paksha = "Shukla" if n <= 15 else "Krishna"
    k = (n - 1) % 15
    name = "Purnima" if n == 15 else "Amavasya" if n == 30 else TITHIS[k]
    return {"index": n, "name": name, "paksha": paksha}


def karana_name(k: int) -> str:
    if k == 0:
        return "Kimstughna"
    if k <= 56:
        return MOVABLE_KARANAS[(k - 1) % 7]
    return ["Shakuni", "Chatushpada", "Naga"][k - 57]


# ------------------------------------------------------------------ time
class _Clock:
    def __init__(self, tz: float):
        self.tz = tz

    def local(self, jd: float) -> datetime:
        y, m, d, h = swe.revjul(jd + self.tz / 24.0, swe.GREG_CAL)
        return datetime(y, m, d) + timedelta(hours=h)

    def iso(self, jd: float) -> str:
        dt = self.local(jd)
        return (dt + timedelta(microseconds=500_000)).replace(microsecond=0).isoformat()


def _rise_set(jd: float, body: int, flag: int, lat: float, lon: float) -> float | None:
    res, t = swe.rise_trans(jd, body, flag, (lon, lat, 0.0), 0.0, 0.0, swe.FLG_MOSEPH)
    return t[0] if res == 0 else None


def day_frame(d: date, lat: float, lon: float, tz: float) -> dict:
    """Sunrise, sunset and next sunrise (UT JD) for the local civil date `d`."""
    midnight = core.julian_day_ut(d.year, d.month, d.day, 0.0) - tz / 24.0
    rise = _rise_set(midnight, swe.SUN, swe.CALC_RISE, lat, lon)
    sset = _rise_set(rise, swe.SUN, swe.CALC_SET, lat, lon) if rise else None
    nrise = _rise_set(sset, swe.SUN, swe.CALC_RISE, lat, lon) if sset else None
    if not (rise and sset and nrise) or nrise - midnight > 3.0:
        raise ValueError("the sun does not rise and set here on this date (polar day or night)")
    return {"midnight": midnight, "sunrise": rise, "sunset": sset, "next_sunrise": nrise}


def weekday_index(d: date) -> int:
    return (d.weekday() + 1) % 7                       # Sunday = 0


def _parts(start: float, end: float, n: int) -> list[tuple[float, float]]:
    step = (end - start) / n
    return [(start + i * step, start + (i + 1) * step if i < n - 1 else end) for i in range(n)]


# ------------------------------------------------------------------ month
def lunar_month(jd: float, gregorian_year: int, gregorian_month: int) -> dict:
    e = elongation(jd)
    prev_nm = _crossing(elongation, 0.0, jd - e / 10.0 - 3.0)
    if prev_nm > jd:                                   # guard: crossing found after jd
        prev_nm = _crossing(elongation, 0.0, jd - 35.0)
    next_nm = _crossing(elongation, 0.0, prev_nm + 1.0)
    s1 = int(sun_sid(prev_nm) // 30)
    s2 = int(sun_sid(next_nm) // 30)
    m = (s1 + 1) % 12
    krishna = e >= 180.0
    # The Vikram year turns at Chaitra; months from Shravana on that fall in
    # January to April still belong to the previous year.
    vikram = gregorian_year + (56 if (m >= 4 and gregorian_month <= 4) else 57)
    return {
        "amanta": MONTHS[m],
        "purnimanta": MONTHS[(m + 1) % 12] if krishna else MONTHS[m],
        "adhika": s1 == s2,
        "_index": m,
        "_vikram": vikram,
    }


# ------------------------------------------------------------------ main
def compute_panchang(d: date, lat: float, lon: float, tz: float, ayanamsa: str = "lahiri") -> dict:
    core.set_ayanamsa(ayanamsa)
    clk = _Clock(tz)
    f = day_frame(d, lat, lon, tz)
    rise, sset, nrise = f["sunrise"], f["sunset"], f["next_sunrise"]
    wd = weekday_index(d)

    tithi = [dict(tithi_info(i), end=clk.iso(e)) for i, e in _segments(elongation, 12.0, rise, nrise)]
    karana = [{"name": karana_name(i), "end": clk.iso(e)} for i, e in _segments(elongation, 6.0, rise, nrise)]
    nak = []
    for i, e in _segments(moon_sid, _NAK, rise, nrise):
        nak.append({"index": i + 1, "name": NAKSHATRAS[i], "end": clk.iso(e)})
    nak[0]["pada"] = int((moon_sid(rise) % _NAK) // (_NAK / 4)) + 1
    yoga = [{"index": i + 1, "name": YOGAS[i], "end": clk.iso(e)} for i, e in _segments(yoga_angle, _NAK, rise, nrise)]
    moon_sign = [{"sign": C.SIGNS[i], "end": clk.iso(e)} for i, e in _segments(moon_sid, 30.0, rise, nrise)]

    mr = _rise_set(f["midnight"], swe.MOON, swe.CALC_RISE, lat, lon)
    ms = _rise_set(f["midnight"], swe.MOON, swe.CALC_SET, lat, lon)
    end_of_date = f["midnight"] + 1.0

    lm = lunar_month(rise, d.year, d.month)

    day_parts = _parts(rise, sset, 8)
    night_parts = _parts(sset, nrise, 8)
    span = lambda a, b: {"start": clk.iso(a), "end": clk.iso(b)}   # noqa: E731
    day_m = _parts(rise, sset, 15)
    night_m = _parts(sset, nrise, 15)
    durm = [span(*(day_m if k == "d" else night_m)[n - 1]) for k, n in DURMUHURTA[wd]]

    def chog(parts, order, first):
        i0 = order.index(first)
        return [dict(name=order[(i0 + j) % 7], quality=CHOG_QUALITY[order[(i0 + j) % 7]], **span(a, b))
                for j, (a, b) in enumerate(parts)]

    h0 = HORA_ORDER.index(WEEKDAY_LORD[wd])
    hora_parts = _parts(rise, sset, 12) + _parts(sset, nrise, 12)
    hora = [dict(lord=HORA_ORDER[(h0 + j) % 7], **span(a, b)) for j, (a, b) in enumerate(hora_parts)]

    return {
        "date": d.isoformat(),
        "latitude": lat, "longitude": lon, "tz_offset_hours": tz, "ayanamsa": ayanamsa,
        "weekday": WEEKDAYS[wd],
        "weekday_lord": WEEKDAY_LORD[wd],
        "sunrise": clk.iso(rise), "sunset": clk.iso(sset), "next_sunrise": clk.iso(nrise),
        "moonrise": clk.iso(mr) if mr and mr < end_of_date else None,
        "moonset": clk.iso(ms) if ms and ms < end_of_date else None,
        "tithi": tithi, "karana": karana, "nakshatra": nak, "yoga": yoga,
        "sun_sign": C.SIGNS[int(sun_sid(rise) // 30)],
        "moon_sign": moon_sign,
        "lunar_month": {k: v for k, v in lm.items() if not k.startswith("_")},
        "samvat": {"vikram": lm["_vikram"], "shaka": lm["_vikram"] - 135},
        "periods": {
            "rahu_kaal": span(*day_parts[RAHU_PART[wd] - 1]),
            "yamaganda": span(*day_parts[YAMA_PART[wd] - 1]),
            "gulika": span(*day_parts[GULIKA_PART[wd] - 1]),
            "abhijit": None if wd == 3 else span(*day_m[7]),
            "durmuhurta": durm,
        },
        "choghadiya": {
            "day": chog(day_parts, CHOG_DAY, CHOG_DAY_START[wd]),
            "night": chog(night_parts, CHOG_NIGHT, CHOG_NIGHT_START[wd]),
        },
        "hora": hora,
    }
