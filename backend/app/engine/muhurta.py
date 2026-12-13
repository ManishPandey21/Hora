"""
Muhurta finder: ranked windows for an activity over a date range (≤ 90 days).

Simplified from Muhurta Chintamani; the UI asks users to confirm with a priest.

Hard rules (a window must meet all):
  * the activity's favoured nakshatra and tithi (tithi counted within the paksha);
  * not a Rikta tithi (4, 9, 14), not Amavasya, not Vishti karana,
    not Vyatipata or Vaidhriti yoga;
  * not on the activity's avoided weekdays;
  * outside Rahu Kaal, Yamaganda, Gulika and Durmuhurta;
  * marriage and griha pravesh: not in Kharmas (Sun in Sagittarius or Pisces) and
    not while Jupiter or Venus is combust;
  * travel with a direction: not against Disha Shool (east: Mon, Sat; west: Sun,
    Fri; north: Tue, Wed; south: Thu);
  * daytime-only activities: between sunrise and sunset;
  * with a natal Moon: Tara Bala not Vipat, Pratyari or Naidhana; Chandra Bala
    not the 4th, 8th or 12th from the natal Moon sign.
Soft factors (score, one point each): Shukla paksha, a favoured weekday, no
other inauspicious yoga (Vishkambha, Atiganda, Shula, Ganda, Vyaghata, Vajra,
Parigha), overlap with Abhijit, ≥ 30 min overlap with an Amrit/Shubh/Labh
choghadiya, good Tara Bala (not Janma), good Chandra Bala (1, 3, 6, 7, 10, 11).
Windows shorter than 30 minutes are dropped.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from . import constants as C
from . import core, panchang as P

NAKS = C.NAKSHATRAS
SIGNS = C.SIGNS
MAX_DAYS = 90
MIN_MINUTES = 30

_GOOD_WD = ["Monday", "Wednesday", "Thursday", "Friday"]
ACTIVITIES: dict[str, dict] = {
    "marriage": dict(
        nakshatras=["Rohini", "Mrigashira", "Magha", "Uttara Phalguni", "Hasta", "Swati", "Anuradha",
                    "Mula", "Uttara Ashadha", "Uttara Bhadrapada", "Revati"],
        tithis=[2, 3, 5, 7, 10, 11, 13, 15], good_weekdays=_GOOD_WD,
        bad_weekdays=["Tuesday", "Saturday"], kharmas=True, combust=True, daytime=False),
    "griha_pravesh": dict(
        nakshatras=["Rohini", "Mrigashira", "Uttara Phalguni", "Chitra", "Anuradha", "Uttara Ashadha",
                    "Dhanishta", "Shatabhisha", "Uttara Bhadrapada", "Revati"],
        tithis=[2, 3, 5, 6, 7, 10, 11, 12, 13, 15], good_weekdays=_GOOD_WD,
        bad_weekdays=["Tuesday", "Saturday"], kharmas=True, combust=True, daytime=True),
    "vehicle": dict(
        nakshatras=["Ashwini", "Mrigashira", "Punarvasu", "Pushya", "Hasta", "Chitra", "Swati",
                    "Anuradha", "Shravana", "Dhanishta", "Shatabhisha", "Revati"],
        tithis=[1, 2, 3, 5, 6, 7, 10, 11, 12, 13, 15], good_weekdays=_GOOD_WD,
        bad_weekdays=["Tuesday"], kharmas=False, combust=False, daytime=True),
    "business": dict(
        nakshatras=["Ashwini", "Rohini", "Pushya", "Uttara Phalguni", "Hasta", "Chitra", "Anuradha",
                    "Uttara Ashadha", "Shravana", "Uttara Bhadrapada", "Revati"],
        tithis=[2, 3, 5, 7, 10, 11, 13, 15], good_weekdays=_GOOD_WD,
        bad_weekdays=["Tuesday", "Saturday"], kharmas=False, combust=False, daytime=True),
    "travel": dict(
        nakshatras=["Ashwini", "Mrigashira", "Punarvasu", "Pushya", "Hasta", "Anuradha", "Shravana",
                    "Dhanishta", "Revati"],
        tithis=[2, 3, 5, 7, 10, 11, 13], good_weekdays=_GOOD_WD,
        bad_weekdays=[], kharmas=False, combust=False, daytime=False),
    "naming": dict(
        nakshatras=["Ashwini", "Rohini", "Mrigashira", "Punarvasu", "Pushya", "Uttara Phalguni", "Hasta",
                    "Chitra", "Swati", "Anuradha", "Uttara Ashadha", "Shravana", "Dhanishta",
                    "Shatabhisha", "Uttara Bhadrapada", "Revati"],
        tithis=[1, 2, 3, 5, 7, 10, 11, 13, 15], good_weekdays=_GOOD_WD,
        bad_weekdays=["Tuesday", "Saturday"], kharmas=False, combust=False, daytime=True),
}
DISHA_SHOOL = {"east": ["Monday", "Saturday"], "west": ["Sunday", "Friday"],
               "north": ["Tuesday", "Wednesday"], "south": ["Thursday"]}
RIKTA = {4, 9, 14}
HARD_BAD_YOGAS = {"Vyatipata", "Vaidhriti"}
SOFT_BAD_YOGAS = {"Vishkambha", "Atiganda", "Shula", "Ganda", "Vyaghata", "Vajra", "Parigha"}
TARAS = ["Janma", "Sampat", "Vipat", "Kshema", "Pratyari", "Sadhana", "Naidhana", "Mitra", "Parama Mitra"]
BAD_TARAS = {3, 5, 7}
GOOD_CHANDRA = {1, 3, 6, 7, 10, 11}
BAD_CHANDRA = {4, 8, 12}


def tara(natal_nak: int, day_nak: int) -> tuple[int, str]:
    count = (day_nak - natal_nak) % 27 + 1
    n = (count - 1) % 9 + 1
    return n, TARAS[n - 1]


def chandra_house(natal_sign: int, day_sign: int) -> int:
    return (day_sign - natal_sign) % 12 + 1


def _combust(jd: float, planet: str) -> bool:
    pos = core.compute_planets(jd)
    return bool(pos[planet].combust)


def _overlap(a0, a1, b0, b1) -> float:
    return max(0.0, (min(a1, b1) - max(a0, b0)).total_seconds())


def _subtract(segs, cut0, cut1):
    out = []
    for s0, s1 in segs:
        if cut1 <= s0 or cut0 >= s1:
            out.append((s0, s1))
            continue
        if s0 < cut0:
            out.append((s0, cut0))
        if cut1 < s1:
            out.append((cut1, s1))
    return out


def _day(d: date, rules: dict, lat, lon, tz, natal, direction,
         ayanamsa: str = "lahiri") -> tuple[list[dict], list[str]]:
    p = P.compute_panchang(d, lat, lon, tz, ayanamsa=ayanamsa)
    T = datetime.fromisoformat
    rise, sset, nrise = T(p["sunrise"]), T(p["sunset"]), T(p["next_sunrise"])
    wd = p["weekday"]
    blocked = []
    f = P.day_frame(d, lat, lon, tz)
    if rules["kharmas"] and int(P.sun_sid(f["sunrise"]) // 30) in (8, 11):
        blocked.append("kharmas")
    if rules["combust"]:
        for pl in ("Jupiter", "Venus"):
            if _combust(f["sunrise"], pl):
                blocked.append(f"{pl.lower()}_combust")
    if wd in rules["bad_weekdays"]:
        blocked.append("weekday")
    if direction and wd in DISHA_SHOOL.get(direction, []):
        blocked.append("disha_shool")
    if blocked:
        return [], blocked

    # Breakpoints where any limb changes.
    end = sset if rules["daytime"] else nrise
    cuts = {rise, end}
    for key in ("tithi", "nakshatra", "yoga", "karana", "moon_sign"):
        for row in p[key]:
            t = T(row["end"])
            if rise < t < end:
                cuts.add(t)
    pts = sorted(cuts)

    def at(key, t):
        for row in p[key]:
            if t < T(row["end"]):
                return row
        return p[key][-1]

    bad_periods = [p["periods"][k] for k in ("rahu_kaal", "yamaganda", "gulika")] + p["periods"]["durmuhurta"]
    good_chog = [(T(c["start"]), T(c["end"])) for c in p["choghadiya"]["day"] + p["choghadiya"]["night"]
                 if c["quality"] == "good"]
    abh = p["periods"]["abhijit"]

    out = []
    for a, b in zip(pts, pts[1:]):
        mid = a + (b - a) / 2
        ti, nk, yo, ka, ms = (at(k, mid) for k in ("tithi", "nakshatra", "yoga", "karana", "moon_sign"))
        tnum = (ti["index"] - 1) % 15 + 1
        checks = [
            dict(rule="nakshatra", ok=nk["name"] in rules["nakshatras"], hard=True),
            dict(rule="tithi", ok=tnum in rules["tithis"] and ti["index"] != 30, hard=True),
            dict(rule="no_rikta", ok=tnum not in RIKTA, hard=True),
            dict(rule="no_amavasya", ok=ti["index"] != 30, hard=True),
            dict(rule="no_vishti", ok=ka["name"] != "Vishti", hard=True),
            dict(rule="no_bad_yoga", ok=yo["name"] not in HARD_BAD_YOGAS, hard=True),
            dict(rule="yoga_ok", ok=yo["name"] not in SOFT_BAD_YOGAS, hard=False),
            dict(rule="shukla_paksha", ok=ti["paksha"] == "Shukla", hard=False),
            dict(rule="good_weekday", ok=wd in rules["good_weekdays"], hard=False),
        ]
        if natal:
            tn, tname = tara(natal["nakshatra_index"], NAKS.index(nk["name"]))
            ch = chandra_house(natal["moon_sign_index"], SIGNS.index(ms["sign"]))
            checks += [
                dict(rule="tara_bala", ok=tn not in BAD_TARAS, hard=True, value=tname),
                dict(rule="tara_good", ok=tn not in BAD_TARAS and tn != 1, hard=False, value=tname),
                dict(rule="chandra_bala", ok=ch not in BAD_CHANDRA, hard=True, value=ch),
                dict(rule="chandra_good", ok=ch in GOOD_CHANDRA, hard=False, value=ch),
            ]
        if not all(c["ok"] for c in checks if c["hard"]):
            continue
        segs = [(a, b)]
        for bp in bad_periods:
            segs = _subtract(segs, T(bp["start"]), T(bp["end"]))
        for s0, s1 in segs:
            if (s1 - s0) < timedelta(minutes=MIN_MINUTES):
                continue
            extra = [
                dict(rule="abhijit", ok=bool(abh) and _overlap(s0, s1, T(abh["start"]), T(abh["end"])) > 0, hard=False),
                dict(rule="good_choghadiya",
                     ok=any(_overlap(s0, s1, c0, c1) >= MIN_MINUTES * 60 for c0, c1 in good_chog), hard=False),
                dict(rule="no_inauspicious_period", ok=True, hard=True),
            ]
            if direction:
                extra.append(dict(rule="disha_shool", ok=True, hard=True, value=direction))
            if rules["kharmas"]:
                extra.append(dict(rule="no_kharmas", ok=True, hard=True))
            if rules["combust"]:
                extra.append(dict(rule="no_combust", ok=True, hard=True))
            cs = checks + extra
            out.append({
                "date": d.isoformat(), "weekday": wd,
                "start": s0.isoformat(), "end": s1.isoformat(),
                "tithi": ti["index"], "tithi_name": ti["name"], "paksha": ti["paksha"],
                "nakshatra": nk["name"], "yoga": yo["name"], "karana": ka["name"], "moon_sign": ms["sign"],
                "score": sum(1 for c in cs if not c["hard"] and c["ok"]),
                "checks": cs,
            })
    return out, []


def find_muhurta(activity: str, start: date, days: int, lat: float, lon: float, tz: float,
                 natal: dict | None = None, direction: str | None = None,
                 ayanamsa: str = "lahiri", limit: int = 40) -> dict:
    if activity not in ACTIVITIES:
        raise ValueError(f"unknown activity: {activity}")
    if not 1 <= days <= MAX_DAYS:
        raise ValueError(f"days must be 1..{MAX_DAYS}")
    if direction is not None and direction not in DISHA_SHOOL:
        raise ValueError("direction must be east, west, north or south")
    core.set_ayanamsa(ayanamsa)
    rules = ACTIVITIES[activity]
    windows, blocked = [], []
    for i in range(days):
        d = start + timedelta(days=i)
        w, reasons = _day(d, rules, lat, lon, tz, natal, direction, ayanamsa)
        windows += w
        if reasons:
            blocked.append({"date": d.isoformat(), "reasons": reasons})
    windows.sort(key=lambda x: (-x["score"], x["start"]))
    soft_max = 5 + (2 if natal else 0)
    return {
        "activity": activity,
        "start": start.isoformat(), "days": days, "direction": direction,
        "personalised": bool(natal),
        "max_score": soft_max,
        "windows": windows[:limit],
        "total_windows": len(windows),
        "blocked_days": blocked,
        "rules": {
            "activity": activity,
            "source": "Simplified from Muhurta Chintamani; confirm with a priest or astrologer",
            "nakshatras": rules["nakshatras"], "tithis": rules["tithis"],
            "good_weekdays": rules["good_weekdays"], "bad_weekdays": rules["bad_weekdays"],
            "daytime_only": rules["daytime"],
            "hard": ["favoured nakshatra and tithi", "no Rikta tithi, Amavasya, Vishti, Vyatipata, Vaidhriti",
                     "outside Rahu Kaal, Yamaganda, Gulika, Durmuhurta"]
                    + (["no Kharmas", "Jupiter and Venus not combust"] if rules["kharmas"] else [])
                    + (["Tara Bala and Chandra Bala not adverse"] if natal else []),
            "soft": ["Shukla paksha", "favoured weekday", "no other inauspicious yoga", "Abhijit",
                     "Amrit/Shubh/Labh choghadiya"] + (["good Tara Bala", "good Chandra Bala"] if natal else []),
        },
    }
