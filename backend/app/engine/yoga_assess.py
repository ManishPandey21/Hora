"""
Yoga assessment: every detected yoga or dosha becomes a live object with a
formation status, a deterministic 0-100 strength and its Dasha season.

Timing is the switch, strength the volume: a yoga whose planet runs the current
Mahadasha, Antardasha or Pratyantardasha is "active now" at whatever strength it
has. Doshas are kept apart from yogas; a cancelled dosha stays "cancelled" even
while its planet's period runs.

Strength per planet (max 80): Shadbala min(pct, 150)/150 x 30, D1 dignity (20),
D9 dignity (15), own Ashtakavarga bindus /8 x 15, combustion -10. A yoga blends
its planets as 0.6 x mean + 0.4 x weakest; conjunction yogas add up to 20 for
closeness (6 deg or less = 20, falling to 0 at 30 deg), the others are rescaled to
100. Bands: Full >= 67, Half 34-66, Quarter <= 33 (Parashara's full, half and
quarter results).
"""

from __future__ import annotations

from . import constants as C

DOSHA_PREFIXES = ("Kemadruma", "Mangal", "Grahan", "Pitru", "Debilitation")

_D1_POINTS = {
    "Exalted": 20, "Moolatrikona": 18, "Own Sign": 17, "Great Friend's Sign": 14,
    "Friend's Sign": 12, "Neutral's Sign": 10, "Enemy's Sign": 7,
    "Great Enemy's Sign": 5, "Debilitated": 2,
}
_D9_WEAK = {"Enemy's Sign": "an enemy sign", "Great Enemy's Sign": "a great enemy's sign",
            "Debilitated": "debilitation"}
_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _ord(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


# ------------------------------------------------------------------ scoring
def score_planet(p: dict, shadbala_pct: float, own_bindus: int, bhanga: bool) -> float:
    d1 = p["dignity"]["status"]
    d1_pts = 10 if (d1 == "Debilitated" and bhanga) else _D1_POINTS.get(d1, 10)
    s = (min(max(shadbala_pct, 0.0), 150.0) / 150.0 * 30.0
         + d1_pts
         + _D1_POINTS.get(p.get("d9_dignity", ""), 10) * 0.75
         + own_bindus / 8.0 * 15.0)
    if p.get("combust") and p["name"] != "Sun":
        s -= 10
    return max(0.0, min(80.0, s))


def closeness_points(orb: float) -> float:
    if orb <= 6:
        return 20.0
    return max(0.0, 20.0 * (30.0 - orb) / 24.0)


def band(score: float) -> str:
    return "Full" if score >= 67 else "Half" if score >= 34 else "Quarter"


def baadhaka(lagna_sign: int) -> str:
    """BPHS: 11th lord for a movable Lagna, 9th for fixed, 7th for dual."""
    house = {0: 11, 1: 9, 2: 7}[lagna_sign % 3]
    return C.SIGN_LORD[(lagna_sign + house - 1) % 12]


# ------------------------------------------------------------------ seasons
def _label_date(iso: str) -> str:
    return f"{_MONTHS[int(iso[5:7]) - 1]} {iso[:4]}"


def next_season(planets: list[str], mahadashas: list[dict], asof: str) -> dict | None:
    """The next MD-AD where both lords belong to the yoga; otherwise the next
    period of any one of its planets."""
    ps = set(planets)
    fallback = None
    for md in mahadashas:
        for ad in md["antardashas"]:
            if ad["end"][:10] <= asof:
                continue
            row = {"md": md["lord"], "ad": ad["lord"], "from": ad["start"][:10], "to": ad["end"][:10]}
            if len(ps) > 1 and md["lord"] in ps and ad["lord"] in ps and md["lord"] != ad["lord"]:
                return {**row, "pair": True,
                        "label": f"{md['lord']}–{ad['lord']}: {_label_date(ad['start'])}"}
            if fallback is None and (md["lord"] in ps or ad["lord"] in ps):
                fallback = {**row, "pair": False,
                            "label": f"{md['lord']}–{ad['lord']}: {_label_date(ad['start'])}"}
    return fallback


# ------------------------------------------------------------------ assess
def _is_dosha(name: str) -> bool:
    return name.startswith(DOSHA_PREFIXES)


def _dosha_intensity(y: dict, lon: dict[str, float]) -> float:
    n = y["name"]
    if n.startswith("Grahan"):
        a, b = y["planets"]
        orb = abs((lon[a] - lon[b] + 180) % 360 - 180)
        return 80 if orb <= 6 else 50 if orb <= 12 else 25
    if n.startswith("Mangal"):
        return 75 if y.get("lagna_and_moon") else 50
    if n.startswith("Kemadruma"):
        return 80
    if n.startswith("Pitru"):
        return 50 if len(y["basis"].split(" — ")[0].split("; ")) >= 2 else 25
    return 50                                   # uncancelled debilitation


def assess(k: dict) -> dict:
    lagna = k["lagna"]["sign_index"]
    pj = {p["name"]: p for p in k["planets"] if p["name"] != "Ascendant"}
    lon = {n: p["longitude"] for n, p in pj.items()}
    shad = k["shadbala"]["planets"]
    bav = k["ashtakavarga"]["analysis"]["planets"]
    func = k["functional"]
    act = k["dasha"]["active"]
    asof = k["meta"]["as_of"]
    mds = k["dasha"]["mahadashas"]
    bhanga = {y["planets"][0] for y in k["yogas"] if y["name"].startswith("Neecha Bhanga")}
    bdk = baadhaka(lagna)
    waning = (lon["Moon"] - lon["Sun"]) % 360 > 180

    def pscore(n: str) -> float | None:
        if n not in shad:
            return None
        return score_planet(pj[n], shad[n]["strength_pct"], bav[n]["bindus_in_own_sign"], n in bhanga)

    def badges(n: str) -> list[str]:
        if n in func:
            f = func[n]
            out = ["Yogakaraka" if f["is_yogakaraka"] else f"Functional {f['nature']}"]
            if f["is_maraka"]:
                out.append("Maraka")
            if n == bdk:
                out.append("Baadhaka")
            return out
        disp = C.SIGN_LORD[pj[n]["sign_index"]]
        return [f"Judged by dispositor {disp} (Functional {func[disp]['nature']})"]

    def reasons(y: dict) -> list[str]:
        out = []
        for n in y["planets"]:
            p = pj[n]
            if p.get("combust") and n != "Sun":
                out.append(f"{n} is combust")
            if p.get("dignity", {}).get("status") == "Debilitated":
                out.append(f"{n} is debilitated" + (" (Neecha Bhanga applies)" if n in bhanga else ""))
            if p.get("d9_dignity") in _D9_WEAK:
                out.append(f"{n} is in {_D9_WEAK[p['d9_dignity']]} in D-9")
            if n in shad and shad[n]["strength_pct"] < 100:
                out.append(f"{n} Shadbala is {shad[n]['strength_pct']:.0f}% of required")
            if n in bav and bav[n]["bindus_in_own_sign"] <= 3:
                out.append(f"{n} has {bav[n]['bindus_in_own_sign']} own bindus")
            if n == "Moon" and waning:
                out.append("Moon is waning")
            if p["house"] in (6, 8, 12) and "Vipareeta" not in y["name"]:
                out.append(f"{n} is in the {_ord(p['house'])} house")
        orb = _orb(y["planets"])
        if orb is not None and orb > 12:
            out.append(f"the conjunction is {orb:.0f}° wide")
        return out

    def _orb(ps: list[str]) -> float | None:
        if len(ps) < 2 or len({pj[n]["sign_index"] for n in ps}) != 1:
            return None
        ls = [lon[n] for n in ps]
        return max(ls) - min(ls)

    def yoga_score(ps: list[str]) -> float:
        scores = [s for s in (pscore(n) for n in ps) if s is not None]
        if not scores:
            return 0.0
        blend = 0.6 * sum(scores) / len(scores) + 0.4 * min(scores)
        orb = _orb(ps)
        return blend + closeness_points(orb) if orb is not None else blend * 100.0 / 80.0

    running = {"Mahadasha": act.get("mahadasha"), "Antardasha": act.get("antardasha"),
               "Pratyantardasha": act.get("pratyantardasha")}

    yogas_out = {"active_now": [], "strong_awaiting": [], "softened_awaiting": []}
    doshas_out = {"to_note": [], "cancelled": []}
    for y in k["yogas"]:
        if not y.get("present"):
            continue
        levels = [f"{lvl} ({lord})" for lvl, lord in running.items() if lord in y["planets"]]
        item = {
            "name": y["name"], "planets": y["planets"], "basis": y["basis"],
            "badges": {n: badges(n) for n in y["planets"]},
            "active": bool(levels), "active_levels": levels,
            "season": next_season(y["planets"], mds, asof),
        }
        if y.get("house"):
            item["house"] = y["house"]
        if _is_dosha(y["name"]):
            item["kind"] = "dosha"
            if y.get("dosha_cancelled"):
                item.update(cancel_reasons=y.get("cancel_reasons", []), score=0, band=None)
                if y.get("cancel_rule_note"):
                    item["cancel_rule_note"] = y["cancel_rule_note"]
                doshas_out["cancelled"].append(item)
                continue
            s = _dosha_intensity(y, lon)
            item.update(score=round(s), band=band(s))
            doshas_out["to_note"].append(item)
            continue
        s = yoga_score(y["planets"])
        item.update(kind="yoga", score=round(s), band=band(s), reasons=reasons(y))
        bucket = ("active_now" if levels else
                  "strong_awaiting" if item["band"] == "Full" else "softened_awaiting")
        yogas_out[bucket].append(item)

    def by_season(i: dict) -> str:
        return i["season"]["from"] if i["season"] else "9999"

    yogas_out["active_now"].sort(key=lambda i: -i["score"])
    yogas_out["strong_awaiting"].sort(key=by_season)
    yogas_out["softened_awaiting"].sort(key=by_season)
    doshas_out["to_note"].sort(key=lambda i: (not i["active"], by_season(i)))

    return {
        "rules": ("Timing is the switch, strength the volume: a yoga is active now when one of "
                  "its planets is the running Mahadasha, Antardasha or Pratyantardasha lord. "
                  "Strength 0-100 from Shadbala, D1 and D9 dignity, own Ashtakavarga bindus, "
                  "combustion and conjunction closeness; Full >= 67, Half 34-66, Quarter <= 33. "
                  "Season: the next Mahadasha-Antardasha where both lords belong to the yoga, "
                  "else the next period of any of its planets."),
        "current_dasha": running,
        "baadhaka": bdk,
        "yogas": yogas_out,
        "doshas": doshas_out,
    }
