"""Bhrigu Nandi Nadi (BNN).

Nadi reads the chart by signs, not houses: the Lagna is not used. Planets are grouped
into the four directional trines counted from Aries, and each planet is linked to the
planets in the same sign, in its trines (5th/9th), in the 2nd (ahead of it), the 12th
(behind it) and the 7th (opposite). A retrograde planet also acts from the sign before
it. Life areas are read from the natural (Nadi) karakas and what they link with.
Jupiter and Saturn in transit activate natal planets in the same sign, in trine and in
the 7th.
"""
from __future__ import annotations

from . import constants as C

DIRECTIONS = {"East": [0, 4, 8], "South": [1, 5, 9], "West": [2, 6, 10], "North": [3, 7, 11]}

GRAHAS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
NODES = {"Rahu", "Ketu"}

# Nadi karakas used for the reading, in the order life areas are presented.
KARAKAS = [
    ("Jupiter", "native"),
    ("Saturn", "career"),
    ("Venus", "spouse"),
    ("Mars", "husband, brothers and property"),
    ("Mercury", "education and business"),
]

_BY_OFFSET = {0: "conjunction", 4: "trine", 8: "trine", 1: "2nd", 11: "12th", 6: "7th"}
_PRIORITY = {"conjunction": 0, "trine": 1, "2nd": 2, "12th": 2, "7th": 3}
_TRANSIT = {"conjunction", "trine", "7th"}

SYSTEM_META = {
    "directions": "Directional trines counted from Aries (signs, not houses): East = Aries, Leo, "
                  "Sagittarius; South = Taurus, Virgo, Capricorn; West = Gemini, Libra, Aquarius; "
                  "North = Cancer, Scorpio, Pisces. The Lagna is not used.",
    "links": "A planet links with planets in the same sign (conjunction), the 5th/9th sign (trine), "
             "the 2nd sign (ahead), the 12th sign (behind) and the 7th sign (opposite), counted from "
             "its own sign. In the same sign the higher degree is ahead. A retrograde planet (not "
             "Rahu/Ketu) also acts from the sign before it (via_retrograde).",
    "karakas": "Nadi karakas: Jupiter = the native, Saturn = career, Venus = spouse (wife), "
               "Mars = husband, brothers and property, Mercury = education and business.",
    "transits": "Transiting Jupiter and Saturn activate natal planets in the same sign, in trine "
                "and in the 7th from the transit sign, by sign only: the retrograde rule is not applied "
                "to transits. An upcoming row marked retrograde is a planet moving back into the "
                "previous sign, not a new forward ingress.",
}


def relation(a: int, b: int) -> str | None:
    """How the sign `b` stands from sign `a`, or None if not a Nadi link."""
    return _BY_OFFSET.get((b - a) % 12)


def _signs(p: dict) -> list[tuple[int, bool]]:
    """(sign, via_retrograde) positions a planet acts from."""
    out = [(p["sign_index"], False)]
    if p.get("retrograde") and p["name"] not in NODES:
        out.append(((p["sign_index"] - 1) % 12, True))
    return out


def links_of(p: dict, others: list[dict]) -> list[dict]:
    """Nadi links of planet `p` with each other planet, strongest relation first."""
    out = []
    for q in others:
        if q["name"] == p["name"]:
            continue
        best = None
        for sa, ra in _signs(p):
            for sb, rb in _signs(q):
                rel = relation(sa, sb)
                if rel is None:
                    continue
                # A direct link always beats one found only through retrogression.
                cand = (ra or rb, _PRIORITY[rel], rel)
                if best is None or cand[:2] < best[:2]:
                    best = cand
        if best is None:
            continue
        link = {"planet": q["name"], "relation": best[2], "via_retrograde": best[0]}
        if best[2] == "conjunction" and not best[0] and q["degree"] != p["degree"]:
            link["position"] = "ahead" if q["degree"] > p["degree"] else "behind"
        out.append(link)
    return sorted(out, key=lambda x: _PRIORITY[x["relation"]])       # stable: natal order within a rank


def exchanges(planets: list[dict]) -> list[dict]:
    """Sign exchanges (parivartana) between two planets."""
    where = {p["name"]: p["sign_index"] for p in planets}
    out = []
    names = [n for n in where if n not in NODES]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if C.SIGN_LORD[where[a]] == b and C.SIGN_LORD[where[b]] == a:
                out.append({"planets": [a, b], "signs": [C.SIGNS[where[a]], C.SIGNS[where[b]]]})
    return out


def activations(transit_sign: int, natal: list[dict]) -> list[dict]:
    """Natal planets a transit in `transit_sign` activates (same sign, trine, 7th)."""
    out = []
    for p in natal:
        rel = relation(transit_sign, p["sign_index"])
        if rel in _TRANSIT:
            out.append({"planet": p["name"], "relation": rel})
    return out


def compute_bnn(*, planets: list[dict], transits_now: list[dict], upcoming: list[dict]) -> dict:
    """`planets`: natal D1 planets (name, sign_index, degree, retrograde); `transits_now`:
    the Gochar planets (planet, sign_index, retrograde); `upcoming`: Gochar ingress rows
    (planet, date, sign)."""
    natal = [p for p in planets if p["name"] in GRAHAS]
    natal.sort(key=lambda p: GRAHAS.index(p["name"]))
    info = {}
    for p in natal:
        direction = next(d for d, signs in DIRECTIONS.items() if p["sign_index"] in signs)
        info[p["name"]] = {
            "planet": p["name"], "sign": C.SIGNS[p["sign_index"]], "sign_index": p["sign_index"],
            "degree": round(p["degree"], 2), "retrograde": bool(p.get("retrograde")),
            "direction": direction, "links": links_of(p, natal),
        }
    directions = [{
        "direction": d,
        "signs": [C.SIGNS[s] for s in signs],
        "planets": [{"planet": p["name"], "sign": C.SIGNS[p["sign_index"]], "degree": round(p["degree"], 2)}
                    for p in sorted((p for p in natal if p["sign_index"] in signs),
                                    key=lambda p: (signs.index(p["sign_index"]), p["degree"]))],
    } for d, signs in DIRECTIONS.items()]
    karakas = [dict(info[n], signifies=what) for n, what in KARAKAS if n in info]

    current = []
    for t in transits_now:
        if t["planet"] in ("Jupiter", "Saturn"):
            current.append({"planet": t["planet"], "sign": C.SIGNS[t["sign_index"]],
                            "retrograde": bool(t.get("retrograde")),
                            "activates": activations(t["sign_index"], natal)})
    last = {t["planet"]: t["sign_index"] for t in transits_now}
    coming = []
    for u in upcoming:
        if u["planet"] not in ("Jupiter", "Saturn"):
            continue
        sign = C.SIGNS.index(u["sign"])
        prev = last.get(u["planet"])
        coming.append({"planet": u["planet"], "date": u["date"], "sign": u["sign"],
                       "retrograde": prev is not None and sign == (prev - 1) % 12,
                       "activates": activations(sign, natal)})
        last[u["planet"]] = sign

    return {
        "directions": directions,
        "planets": list(info.values()),
        "karakas": karakas,
        "exchanges": exchanges(natal),
        "transits": {"current": current, "upcoming": coming},
        "system_meta": SYSTEM_META,
    }
