"""
Shadbala (six-fold planetary strength) and Bhava Bala (house strength),
per BPHS ch. 27-28 as worked out in B.V. Raman's "Graha and Bhava Balas".
All values are in virupas (60 virupas = 1 rupa) unless stated otherwise.

Shadbala = Sthana + Dig + Kala + Chesta + Naisargika + Drik, for the seven
grahas Sun..Saturn (the nodes have no Shadbala).

Conventions, where texts and software differ (each choice is classical):
- Cardinal points are the true Ascendant and MC. Bhava madhyas are Sripati
  (Porphyry) trisections of the quadrants between them.
- Kendradi Bala uses whole-sign houses from the Lagna, matching the engine.
- Saptavargaja: D1, D2, D3, D7, D9, D12, D30. Moolatrikona (45) only in D1,
  own sign 30, else by compound (Panchadha) relation to the sign lord.
- Natural benefic/malefic status (Paksha and Drik Bala): Jupiter and Venus are
  benefics; Sun, Mars and Saturn are malefics. The Moon is benefic when waxing.
  Mercury is benefic unless it shares a sign with a malefic (Sun, Mars,
  Saturn, Rahu, Ketu, or a waning Moon).
- Sunrise and sunset use the Hindu rising (disc centre, no refraction).
  The weekday runs sunrise to sunrise, with equal one-hour horas.
- Abda and Masa lords come from the Ahargana counted from the Kali Yuga
  epoch (JDN 588466, a Friday), in 360- and 30-day units.
- Ayana Bala: (24 + d) x 1.25, using declination from the Sayana longitude.
  North counts for Sun, Mars, Jupiter and Venus; south counts for the Moon
  and Saturn; Mercury takes |d|. The Sun's value is doubled in Kala Bala.
- Chesta: Mars..Saturn by the Chesta-kendra (Seeghrochcha minus the mean of
  the mean and true longitudes). Mean planets use heliocentric longitudes,
  the mean Sun uses the standard series. Following BPHS, the Sun's Chesta
  is its (undoubled) Ayana Bala and the Moon's is its (undoubled) Paksha Bala.
- Drik: sphuta drishti curve, with special-aspect additions (Mars +15,
  Jupiter +30, Saturn +45 in their 4/8, 5/9, 3/10 ranges). Net = (benefic -
  malefic)/4. In Bhava Drishti Bala, Jupiter's and Mercury's aspects count in full.
- Ishta Phala = sqrt(Uchcha x Chesta); Kashta Phala = sqrt((60-U)(60-C)).
"""

from __future__ import annotations

import math
from datetime import datetime

import swisseph as swe

from . import constants as C
from . import dignity, vargas
from .core import PlanetPosition

SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

# Minimum Shadbala required (rupas), BPHS.
REQUIRED_RUPAS = {"Sun": 6.5, "Moon": 6.0, "Mars": 5.0, "Mercury": 7.0,
                  "Jupiter": 6.5, "Venus": 5.5, "Saturn": 5.0}

NAISARGIKA = {"Sun": 60 * 7 / 7, "Moon": 60 * 6 / 7, "Venus": 60 * 5 / 7,
              "Jupiter": 60 * 4 / 7, "Mercury": 60 * 3 / 7, "Mars": 60 * 2 / 7,
              "Saturn": 60 * 1 / 7}

# Disc diameters used to scale Yuddha Bala (Raman).
_DISC = {"Mars": 9.4, "Mercury": 6.6, "Jupiter": 190.4, "Venus": 16.6, "Saturn": 158.0}

_SAPTAVARGA_POINTS = {"Great Friend": 22.5, "Friend": 15.0, "Neutral": 7.5,
                      "Enemy": 3.75, "Great Enemy": 1.875}

_WEEKDAY_LORD = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]  # 0 = Sunday
_HORA_SEQ = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]
_KALI_EPOCH_JDN = 588466  # 18 Feb 3102 BCE (proleptic Julian), a Friday


# ------------------------------------------------------------------ helpers
def _arc(a: float, b: float) -> float:
    """Shortest angular distance 0..180."""
    d = abs((a - b) % 360.0)
    return 360.0 - d if d > 180.0 else d


def _r(x: float) -> float:
    return round(x, 2)


def _d3_sign(lon: float) -> int:
    si, deg = int(lon % 360 // 30), lon % 30
    return (si + 4 * min(int(deg * 3 // 30), 2)) % 12


def _d12_sign(lon: float) -> int:
    si, deg = int(lon % 360 // 30), lon % 30
    return (si + min(int(deg * 12 // 30), 11)) % 12


def _d30_sign(lon: float) -> int:
    si, deg = int(lon % 360 // 30), lon % 30
    if si % 2 == 0:  # odd sign: Mars 5, Saturn 5, Jupiter 8, Mercury 7, Venus 5
        for lim, s in ((5, 0), (10, 10), (18, 8), (25, 2), (30, 6)):
            if deg < lim:
                return s
    else:            # even sign: Venus 5, Mercury 7, Jupiter 8, Saturn 5, Mars 5
        for lim, s in ((5, 1), (12, 5), (20, 11), (25, 9), (30, 7)):
            if deg < lim:
                return s
    return si


_SAPTAVARGAS = (
    ("D1", lambda l: int(l % 360 // 30)),
    ("D2", vargas.d2_hora_sign),
    ("D3", _d3_sign),
    ("D7", vargas.d7_saptamsa_sign),
    ("D9", vargas.d9_navamsa_sign),
    ("D12", _d12_sign),
    ("D30", _d30_sign),
)


def natural_benefics(positions: dict[str, PlanetPosition]) -> set[str]:
    """Chart-specific natural benefics among the seven grahas."""
    elong = (positions["Moon"].longitude - positions["Sun"].longitude) % 360
    waxing = elong < 180.0
    ben = {"Jupiter", "Venus"}
    if waxing:
        ben.add("Moon")
    malefic_signs = {positions[p].sign_index for p in ("Sun", "Mars", "Saturn", "Rahu", "Ketu")}
    if not waxing:
        malefic_signs.add(positions["Moon"].sign_index)
    if positions["Mercury"].sign_index not in malefic_signs:
        ben.add("Mercury")
    return ben


def drishti_value(angle: float, aspecting: str) -> float:
    """Sphuta drishti (virupas) for a directed angle aspecting -> aspected."""
    a = angle % 360.0
    if a < 30:
        v = 0.0
    elif a < 60:
        v = (a - 30) / 2
    elif a < 90:
        v = (a - 60) + 15
    elif a < 120:
        v = (120 - a) / 2 + 30
    elif a < 150:
        v = 150 - a
    elif a < 180:
        v = 2 * (a - 150)
    elif a < 300:
        v = (300 - a) / 2
    else:
        v = 0.0
    if aspecting == "Mars" and (90 <= a < 120 or 210 <= a < 240):
        v += 15
    elif aspecting == "Jupiter" and (120 <= a < 150 or 240 <= a < 270):
        v += 30
    elif aspecting == "Saturn" and (60 <= a < 90 or 270 <= a < 300):
        v += 45
    return v


def sripati_bhava_madhya(asc: float, mc: float) -> list[float]:
    """Bhava madhyas 1..12 (index 0..11) by trisecting each quadrant."""
    ic, desc = (mc + 180) % 360, (asc + 180) % 360
    cards = [asc, ic, desc, mc]
    out = [0.0] * 12
    for q in range(4):
        start, end = cards[q], cards[(q + 1) % 4]
        span = (end - start) % 360
        for k in range(3):
            out[q * 3 + k] = (start + span * k / 3) % 360
    return out


# --------------------------------------------------------------- time data
def _sun_events(jd: float, lat: float, lon: float) -> dict:
    geo = (lon, lat, 0.0)
    flag = swe.BIT_HINDU_RISING

    def nxt(start: float, ev: int) -> float:
        _, t = swe.rise_trans(start, swe.SUN, ev | flag, geo, 0.0, 0.0, swe.FLG_MOSEPH)
        return t[0]

    rise = nxt(jd - 1.0, swe.CALC_RISE)
    if rise > jd:
        rise = nxt(jd - 2.0, swe.CALC_RISE)
    set_ = nxt(rise, swe.CALC_SET)
    next_rise = nxt(rise + 0.01, swe.CALC_RISE)
    return {"sunrise": rise, "sunset": set_, "next_sunrise": next_rise}


def _civil_day(jd_ut: float, tz: float) -> int:
    """Local civil day number (JDN) of an instant."""
    return int(math.floor(jd_ut + tz / 24.0 + 0.5))


def _weekday(jdn: int) -> int:
    return (jdn + 1) % 7  # 0 = Sunday


# ---------------------------------------------------------------- main API
def compute_shadbala(
    jd: float, lat: float, lon: float, tz: float,
    positions: dict[str, PlanetPosition], asc: float, mc: float,
    panchadha: dict[str, dict[str, str]],
) -> dict:
    lagna_sign = int(asc // 30)
    L = {p: positions[p].longitude for p in SEVEN}
    benefics = natural_benefics(positions)
    ayan = swe.get_ayanamsa_ut(jd)

    # ---- Sthana Bala
    uchcha, saptav, oja, kendra, drek = {}, {}, {}, {}, {}
    for p in SEVEN:
        lon_p = L[p]
        ex_sign, ex_deg = C.EXALTATION[p]
        uchcha[p] = _arc(lon_p, (ex_sign * 30 + ex_deg + 180) % 360) / 3

        tot = 0.0
        for vid, fn in _SAPTAVARGAS:
            s = fn(lon_p)
            if vid == "D1" and dignity._in_moolatrikona(p, s, lon_p % 30):
                tot += 45
            elif s in C.OWN_SIGNS.get(p, []):
                tot += 30
            else:
                rel = panchadha[p].get(C.SIGN_LORD[s], "Neutral")
                tot += _SAPTAVARGA_POINTS.get(rel, 7.5)
        saptav[p] = tot

        fem = p in ("Moon", "Venus")
        rasi_odd = int(lon_p // 30) % 2 == 0
        nav_odd = vargas.d9_navamsa_sign(lon_p) % 2 == 0
        oja[p] = (15 if rasi_odd != fem else 0) + (15 if nav_odd != fem else 0)

        h = ((int(lon_p // 30) - lagna_sign) % 12) + 1
        kendra[p] = 60 if h in (1, 4, 7, 10) else (30 if h in (2, 5, 8, 11) else 15)

        part = min(int((lon_p % 30) * 3 // 30), 2)
        want = 0 if p in ("Sun", "Mars", "Jupiter") else (2 if fem else 1)
        drek[p] = 15 if part == want else 0

    # ---- Dig Bala (distance from the powerless point / 3)
    ic, desc = (mc + 180) % 360, (asc + 180) % 360
    weak = {"Sun": ic, "Mars": ic, "Jupiter": desc, "Mercury": desc,
            "Moon": mc, "Venus": mc, "Saturn": asc}
    dig = {p: _arc(L[p], weak[p]) / 3 for p in SEVEN}

    # ---- Kala Bala
    ev = _sun_events(jd, lat, lon)
    lst = (swe.sidtime(jd) * 15 + lon) % 360
    ra_sun = swe.calc_ut(jd, swe.SUN, swe.FLG_MOSEPH | swe.FLG_EQUATORIAL)[0][0]
    ha = ((lst - ra_sun + 180) % 360) - 180          # 0 at noon, +-180 at midnight
    day_val = (180 - abs(ha)) / 3
    nathonnata = {p: (day_val if p in ("Sun", "Jupiter", "Venus")
                      else 60.0 if p == "Mercury" else 60 - day_val) for p in SEVEN}

    elong = (L["Moon"] - L["Sun"]) % 360
    pk = (360 - elong if elong > 180 else elong) / 3
    paksha_base = {p: (pk if p in benefics else 60 - pk) for p in SEVEN}
    paksha_base["Moon"] = pk  # the Moon's measure is always its brightness
    paksha = dict(paksha_base)
    paksha["Moon"] = 2 * pk

    is_day = ev["sunrise"] <= jd < ev["sunset"]
    if is_day:
        third = (ev["sunset"] - ev["sunrise"]) / 3
        idx = min(int((jd - ev["sunrise"]) // third), 2)
        tri_lord = ["Mercury", "Sun", "Saturn"][idx]
    else:
        third = (ev["next_sunrise"] - ev["sunset"]) / 3
        idx = min(int((jd - ev["sunset"]) // third), 2)
        tri_lord = ["Moon", "Venus", "Mars"][idx]
    tribhaga = {p: (60.0 if p in (tri_lord, "Jupiter") else 0.0) for p in SEVEN}

    vedic_day = _civil_day(ev["sunrise"], tz)
    vara_lord = _WEEKDAY_LORD[_weekday(vedic_day)]
    hours = int((jd - ev["sunrise"]) * 24)
    hora_lord = _HORA_SEQ[(_HORA_SEQ.index(vara_lord) + hours) % 7]
    ahargana = vedic_day - _KALI_EPOCH_JDN
    abda_lord = _WEEKDAY_LORD[_weekday(_KALI_EPOCH_JDN + (ahargana // 360) * 360)]
    masa_lord = _WEEKDAY_LORD[_weekday(_KALI_EPOCH_JDN + (ahargana // 30) * 30)]
    abda = {p: 15.0 if p == abda_lord else 0.0 for p in SEVEN}
    masa = {p: 30.0 if p == masa_lord else 0.0 for p in SEVEN}
    vara = {p: 45.0 if p == vara_lord else 0.0 for p in SEVEN}
    hora = {p: 60.0 if p == hora_lord else 0.0 for p in SEVEN}

    eps = swe.calc_ut(jd, swe.ECL_NUT)[0][0]
    ayana_base = {}
    for p in SEVEN:
        trop = (L[p] + ayan) % 360
        dec = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(trop))))
        if p in ("Moon", "Saturn"):
            dec = -dec
        elif p == "Mercury":
            dec = abs(dec)
        ayana_base[p] = (24 + dec) * 1.25
    ayana = dict(ayana_base)
    ayana["Sun"] = 2 * ayana_base["Sun"]

    # ---- Chesta Bala
    T = (jd - 2451545.0) / 36525.0
    mean_sun = (280.46646 + 36000.76983 * T + 0.0003032 * T * T - ayan) % 360
    chesta = {"Sun": ayana_base["Sun"], "Moon": paksha_base["Moon"]}
    for p, body in (("Mars", swe.MARS), ("Mercury", swe.MERCURY), ("Jupiter", swe.JUPITER),
                    ("Venus", swe.VENUS), ("Saturn", swe.SATURN)):
        helio = swe.calc_ut(jd, body, swe.FLG_MOSEPH | swe.FLG_HELCTR | swe.FLG_SIDEREAL)[0][0]
        if p in ("Mercury", "Venus"):
            madhya, seeghra = mean_sun, helio
        else:
            madhya, seeghra = helio, mean_sun
        mid = (madhya + (((L[p] - madhya + 540) % 360) - 180) / 2) % 360
        chesta[p] = _arc(seeghra, mid) / 3

    # ---- Drik Bala
    drik = {}
    for x in SEVEN:
        s = 0.0
        for y in SEVEN:
            if y == x:
                continue
            v = drishti_value(L[x] - L[y], y)
            s += v if y in benefics else -v
        drik[x] = s / 4

    sthana = {p: uchcha[p] + saptav[p] + oja[p] + kendra[p] + drek[p] for p in SEVEN}

    # ---- Yuddha (planetary war): Mars..Saturn within 1 degree
    yuddha = {p: 0.0 for p in SEVEN}
    wars = []
    fighters = ["Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    for i, a in enumerate(fighters):
        for b in fighters[i + 1:]:
            if _arc(L[a], L[b]) < 1.0:
                pre = {q: sthana[q] + dig[q] + nathonnata[q] + paksha[q] + tribhaga[q] + hora[q]
                       for q in (a, b)}
                win, lose = (a, b) if pre[a] >= pre[b] else (b, a)
                amt = abs(pre[a] - pre[b]) / abs(_DISC[a] - _DISC[b])
                yuddha[win] += amt
                yuddha[lose] -= amt
                wars.append({"planets": [a, b], "winner": win, "yuddha_bala": _r(amt)})

    kala = {p: nathonnata[p] + paksha[p] + tribhaga[p] + abda[p] + masa[p] + vara[p]
            + hora[p] + ayana[p] + yuddha[p] for p in SEVEN}

    planets = {}
    for p in SEVEN:
        total = sthana[p] + dig[p] + kala[p] + chesta[p] + NAISARGIKA[p] + drik[p]
        rupas = total / 60
        u, c = uchcha[p], min(max(chesta[p], 0.0), 60.0)
        planets[p] = {
            "sthana": _r(sthana[p]),
            "sthana_detail": {"uchcha": _r(uchcha[p]), "saptavargaja": _r(saptav[p]),
                              "ojayugma": _r(oja[p]), "kendradi": _r(kendra[p]),
                              "drekkana": _r(drek[p])},
            "dig": _r(dig[p]),
            "kala": _r(kala[p]),
            "kala_detail": {"nathonnata": _r(nathonnata[p]), "paksha": _r(paksha[p]),
                            "tribhaga": _r(tribhaga[p]), "abda": abda[p], "masa": masa[p],
                            "vara": vara[p], "hora": hora[p], "ayana": _r(ayana[p]),
                            "yuddha": _r(yuddha[p])},
            "chesta": _r(chesta[p]),
            "naisargika": _r(NAISARGIKA[p]),
            "drik": _r(drik[p]),
            "total_virupas": _r(total),
            "rupas": _r(rupas),
            "required_rupas": REQUIRED_RUPAS[p],
            "strength_pct": _r(rupas / REQUIRED_RUPAS[p] * 100),
            "ishta_phala": _r(math.sqrt(u * c)),
            "kashta_phala": _r(math.sqrt((60 - u) * (60 - c))),
        }
    ranked = sorted(SEVEN, key=lambda p: planets[p]["strength_pct"], reverse=True)
    for i, p in enumerate(ranked, 1):
        planets[p]["rank"] = i

    return {
        "planets": planets,
        "context": {
            "birth_by_day": is_day,
            "sunrise_jd": round(ev["sunrise"], 6),
            "sunset_jd": round(ev["sunset"], 6),
            "vara_lord": vara_lord, "hora_lord": hora_lord,
            "abda_lord": abda_lord, "masa_lord": masa_lord,
            "tribhaga_lord": tri_lord,
            "natural_benefics": sorted(benefics),
            "planetary_wars": wars,
        },
    }


# ------------------------------------------------------------- Bhava Bala
_NARA = {2, 5, 6, 10}         # Gemini, Virgo, Libra, Aquarius (+ Sag 0-15)
_JALA = {3, 11}               # Cancer, Pisces (+ Cap 15-30)
_KEETA = {7}                  # Scorpio
# remaining (Aries, Taurus, Leo, Sag 15-30, Cap 0-15) are Chatushpada


def _bhava_sign_class(lon: float) -> str:
    si, deg = int(lon % 360 // 30), lon % 30
    if si in _NARA or (si == 8 and deg < 15):
        return "Nara"
    if si in _JALA or (si == 9 and deg >= 15):
        return "Jalachara"
    if si in _KEETA:
        return "Keeta"
    return "Chatushpada"


def compute_bhava_bala(
    positions: dict[str, PlanetPosition], asc: float, mc: float, shadbala: dict,
) -> dict:
    madhya = sripati_bhava_madhya(asc, mc)
    ic, desc = (mc + 180) % 360, (asc + 180) % 360
    # weak point per class: strong in 1st / 4th / 7th / 10th respectively
    weak = {"Nara": desc, "Jalachara": mc, "Keeta": asc, "Chatushpada": ic}
    benefics = natural_benefics(positions)
    lagna_sign = int(asc // 30)

    rows = []
    for h in range(12):
        bm = madhya[h]
        cls = _bhava_sign_class(bm)
        dig_b = _arc(bm, weak[cls]) / 3
        drishti = 0.0
        for y in SEVEN:
            v = drishti_value(bm - positions[y].longitude, y)
            if y not in ("Jupiter", "Mercury"):
                v /= 4
            drishti += v if y in benefics else -v
        lord = C.SIGN_LORD[(lagna_sign + h) % 12]   # whole-sign lord of the house
        lord_b = shadbala["planets"][lord]["total_virupas"]
        total = lord_b + dig_b + drishti
        rows.append({
            "house": h + 1,
            "madhya": round(bm, 4),
            "madhya_sign": C.SIGNS[int(bm // 30)],
            "sign_class": cls,
            "lord": lord,
            "lord_bala": _r(lord_b),
            "dig_bala": _r(dig_b),
            "drishti_bala": _r(drishti),
            "total_virupas": _r(total),
            "rupas": _r(total / 60),
        })
    ranked = sorted(rows, key=lambda r: r["total_virupas"], reverse=True)
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    return {"houses": rows, "bhava_madhya_method": "Sripati (Porphyry)"}
