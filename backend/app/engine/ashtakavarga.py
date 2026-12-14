"""
Ashtakavarga per BPHS (Ashtakavarga chapters), whole-sign.

For each of the seven grahas (Sun..Saturn) a Bhinnashtakavarga (BAV) is
built: each of eight contributors (the seven grahas and the Lagna) donates a
bindu to the signs at fixed counts from itself. The BAV totals are fixed for
every chart (Sun 48, Moon 49, Mars 39, Mercury 54, Jupiter 56, Venus 52,
Saturn 39), and the Sarvashtakavarga (SAV) totals 337.

Also computed, on each BAV:
- Trikona Shodhana: in each trine group (fire, earth, air, water signs),
  the smallest of the three values is subtracted from all three.
- Ekadhipatya Shodhana, on the trikona-reduced values, for the five pairs of
  signs ruled by one planet. Only the seven grahas count as occupants.
  * Either sign at 0, or both signs occupied: no change.
  * One occupied: if it has more bindus, or the same, the unoccupied sign
    becomes 0. If it has fewer, the unoccupied sign is reduced to the
    occupied sign's value.
  * Neither occupied: equal values both become 0; otherwise both take the
    smaller value.
- Shodhya Pinda = Rasi Pinda (reduced bindus x sign multipliers)
  + Graha Pinda (reduced bindus in each graha's sign x graha multipliers).

Lagnashtakavarga: the Lagna's own BAV (BPHS 66.66-68, the "sthana" list),
49 bindus, with both reductions (BPHS 67.1 reduces "the ashtakavarga of the
planets together with the ascendant"). It has no Shodhya Pinda (BPHS gives no
Lagna multiplier) and is not part of the SAV, which is the seven grahas' 337.

Reduced Sarvashtakavarga: for each stage, the sum of the seven grahas'
reduced BAVs (BPHS 67 reduces each Ashtakavarga, not the combined chart).
"""

from __future__ import annotations

from . import constants as C
from .core import PlanetPosition

SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
CONTRIBUTORS = SEVEN + ["Lagna"]

# Houses (counted from the contributor, 1 = its own sign) receiving a bindu.
BAV_TABLE: dict[str, dict[str, tuple[int, ...]]] = {
    "Sun": {
        "Sun": (1, 2, 4, 7, 8, 9, 10, 11), "Moon": (3, 6, 10, 11),
        "Mars": (1, 2, 4, 7, 8, 9, 10, 11), "Mercury": (3, 5, 6, 9, 10, 11, 12),
        "Jupiter": (5, 6, 9, 11), "Venus": (6, 7, 12),
        "Saturn": (1, 2, 4, 7, 8, 9, 10, 11), "Lagna": (3, 4, 6, 10, 11, 12),
    },
    "Moon": {
        "Sun": (3, 6, 7, 8, 10, 11), "Moon": (1, 3, 6, 7, 10, 11),
        "Mars": (2, 3, 5, 6, 9, 10, 11), "Mercury": (1, 3, 4, 5, 7, 8, 10, 11),
        "Jupiter": (1, 4, 7, 8, 10, 11, 12), "Venus": (3, 4, 5, 7, 9, 10, 11),
        "Saturn": (3, 5, 6, 11), "Lagna": (3, 6, 10, 11),
    },
    "Mars": {
        "Sun": (3, 5, 6, 10, 11), "Moon": (3, 6, 11),
        "Mars": (1, 2, 4, 7, 8, 10, 11), "Mercury": (3, 5, 6, 11),
        "Jupiter": (6, 10, 11, 12), "Venus": (6, 8, 11, 12),
        "Saturn": (1, 4, 7, 8, 9, 10, 11), "Lagna": (1, 3, 6, 10, 11),
    },
    "Mercury": {
        "Sun": (5, 6, 9, 11, 12), "Moon": (2, 4, 6, 8, 10, 11),
        "Mars": (1, 2, 4, 7, 8, 9, 10, 11), "Mercury": (1, 3, 5, 6, 9, 10, 11, 12),
        "Jupiter": (6, 8, 11, 12), "Venus": (1, 2, 3, 4, 5, 8, 9, 11),
        "Saturn": (1, 2, 4, 7, 8, 9, 10, 11), "Lagna": (1, 2, 4, 6, 8, 10, 11),
    },
    "Jupiter": {
        "Sun": (1, 2, 3, 4, 7, 8, 9, 10, 11), "Moon": (2, 5, 7, 9, 11),
        "Mars": (1, 2, 4, 7, 8, 10, 11), "Mercury": (1, 2, 4, 5, 6, 9, 10, 11),
        "Jupiter": (1, 2, 3, 4, 7, 8, 10, 11), "Venus": (2, 5, 6, 9, 10, 11),
        "Saturn": (3, 5, 6, 12), "Lagna": (1, 2, 4, 5, 6, 7, 9, 10, 11),
    },
    "Venus": {
        "Sun": (8, 11, 12), "Moon": (1, 2, 3, 4, 5, 8, 9, 11, 12),
        "Mars": (3, 5, 6, 9, 11, 12), "Mercury": (3, 5, 6, 9, 11),
        "Jupiter": (5, 8, 9, 10, 11), "Venus": (1, 2, 3, 4, 5, 8, 9, 10, 11),
        "Saturn": (3, 4, 5, 8, 9, 10, 11), "Lagna": (1, 2, 3, 4, 5, 8, 9, 11),
    },
    "Saturn": {
        "Sun": (1, 2, 4, 7, 8, 10, 11), "Moon": (3, 6, 11),
        "Mars": (3, 5, 6, 10, 11, 12), "Mercury": (6, 8, 9, 10, 11, 12),
        "Jupiter": (5, 6, 11, 12), "Venus": (6, 11, 12),
        "Saturn": (3, 5, 6, 11), "Lagna": (1, 3, 4, 6, 10, 11),
    },
}

# The Lagna's own Ashtakavarga (BPHS 66.66-68); "all" in those verses includes the Lagna.
LAGNA_BAV_TABLE: dict[str, tuple[int, ...]] = {
    "Sun": (3, 4, 6, 10, 11, 12), "Moon": (3, 6, 10, 11, 12), "Mars": (1, 3, 6, 10, 11),
    "Mercury": (1, 2, 4, 6, 8, 10, 11), "Jupiter": (1, 2, 4, 5, 6, 7, 9, 10, 11),
    "Venus": (1, 2, 3, 4, 5, 8, 9), "Saturn": (1, 3, 4, 6, 10, 11), "Lagna": (3, 6, 10, 11),
}
LAGNA_BAV_TOTAL = 49

SYSTEM_META = {
    "lagna_bav_source": "BPHS 66.66-68 (sthana, the favourable places), counted from each contributor; "
                        "'all' in those verses includes the Lagna. Total 49.",
    "lagna_bav_reductions": "Trikona then Ekadhipatya Shodhana, as for the grahas (BPHS 67.1: the "
                            "ashtakavarga of the planets together with the ascendant). No Shodhya Pinda: "
                            "BPHS gives no multiplier for the Lagna.",
    "sav_scope": "The SAV is the sum of the seven grahas' BAVs (337); the Lagna's own BAV (49) is shown "
                 "separately and not added.",
    "sav_reduction_rule": "Reduced SAV = for each stage, the sum of the seven grahas' reduced BAVs "
                          "(BPHS 67 reduces each Ashtakavarga, not the combined chart).",
    "ekadhipatya_occupants": "Only the seven grahas count as occupants of a sign.",
}

BAV_TOTALS = {"Sun": 48, "Moon": 49, "Mars": 39, "Mercury": 54,
              "Jupiter": 56, "Venus": 52, "Saturn": 39}
SAV_TOTAL = 337

# Shodhya Pinda multipliers.
RASI_GUNAKARA = [7, 10, 8, 4, 10, 5, 7, 8, 9, 5, 11, 12]   # Aries..Pisces
GRAHA_GUNAKARA = {"Sun": 5, "Moon": 5, "Mars": 8, "Mercury": 5,
                  "Jupiter": 10, "Venus": 7, "Saturn": 5}

_TRINES = [(0, 4, 8), (1, 5, 9), (2, 6, 10), (3, 7, 11)]
_SAME_LORD = [(0, 7), (1, 6), (2, 5), (8, 11), (9, 10)]  # Mars, Venus, Mercury, Jupiter, Saturn


def trikona_shodhana(vals: list[int]) -> list[int]:
    out = list(vals)
    for group in _TRINES:
        m = min(out[s] for s in group)
        for s in group:
            out[s] -= m
    return out


def ekadhipatya_shodhana(vals: list[int], occupied: set[int]) -> list[int]:
    out = list(vals)
    for a, b in _SAME_LORD:
        va, vb = out[a], out[b]
        if va == 0 or vb == 0:
            continue
        oa, ob = a in occupied, b in occupied
        if oa and ob:
            continue
        if oa != ob:
            occ, emp = (a, b) if oa else (b, a)
            if out[occ] >= out[emp]:
                out[emp] = 0
            else:
                out[emp] = out[occ]
        else:
            if va == vb:
                out[a] = out[b] = 0
            else:
                out[a] = out[b] = min(va, vb)
    return out


def _build(table: dict[str, tuple[int, ...]], signs: dict[str, int]) -> tuple[list[int], dict[str, list[int]]]:
    by_sign = [0] * 12
    prastara = {c: [0] * 12 for c in CONTRIBUTORS}
    for c in CONTRIBUTORS:
        for h in table[c]:
            s = (signs[c] + h - 1) % 12
            by_sign[s] += 1
            prastara[c][s] = 1
    return by_sign, prastara


def compute_ashtakavarga(positions: dict[str, PlanetPosition], lagna_sign: int) -> dict:
    signs = {p: positions[p].sign_index for p in SEVEN}
    signs["Lagna"] = lagna_sign
    occupied = {signs[p] for p in SEVEN}
    to_house = lambda arr: [arr[(lagna_sign + h) % 12] for h in range(12)]

    bav: dict[str, dict] = {}
    sav = [0] * 12
    for p in SEVEN:
        by_sign, prastara = _build(BAV_TABLE[p], signs)
        sav = [x + y for x, y in zip(sav, by_sign)]

        tri = trikona_shodhana(by_sign)
        eka = ekadhipatya_shodhana(tri, occupied)
        rasi_pinda = sum(v * g for v, g in zip(eka, RASI_GUNAKARA))
        graha_pinda = sum(eka[signs[q]] * GRAHA_GUNAKARA[q] for q in SEVEN)

        bav[p] = {
            "by_sign": by_sign,
            "by_house": to_house(by_sign),
            "total": sum(by_sign),
            "bindus_in_own_sign": by_sign[signs[p]],
            "prastara": prastara,
            "trikona_shodhita": tri,
            "ekadhipatya_shodhita": eka,
            "ekadhipatya_by_house": to_house(eka),
            "rasi_pinda": rasi_pinda,
            "graha_pinda": graha_pinda,
            "shodhya_pinda": rasi_pinda + graha_pinda,
        }

    lb_sign, lb_prastara = _build(LAGNA_BAV_TABLE, signs)
    lb_tri = trikona_shodhana(lb_sign)
    lb_eka = ekadhipatya_shodhana(lb_tri, occupied)
    lagna_bav = {
        "by_sign": lb_sign,
        "by_house": to_house(lb_sign),
        "total": sum(lb_sign),
        "bindus_in_own_sign": lb_sign[lagna_sign],
        "prastara": lb_prastara,
        "trikona_shodhita": lb_tri,
        "ekadhipatya_shodhita": lb_eka,
        "ekadhipatya_by_house": to_house(lb_eka),
    }

    sav_house = to_house(sav)
    reduced = {}
    for stage, short in (("trikona_shodhita", "trikona"), ("ekadhipatya_shodhita", "ekadhipatya")):
        vals = [sum(bav[p][stage][i] for p in SEVEN) for i in range(12)]
        reduced[stage] = vals
        reduced[f"{short}_by_house"] = to_house(vals)
        reduced[f"{short}_total"] = sum(vals)
    return {
        "signs": list(C.SIGNS),
        "lagna_sign": lagna_sign,
        "bav": bav,
        "lagna_bav": lagna_bav,
        "sav": {"by_sign": sav, "by_house": sav_house, "total": sum(sav), **reduced},
        "system_meta": SYSTEM_META,
        "analysis": analyse(bav, sav_house, signs, lagna_sign),
    }


def sav_grade(n: int) -> str:
    return "favourable" if n >= 28 else "average" if n >= 25 else "weak"


def bav_grade(n: int) -> str:
    return "strong" if n >= 5 else "average" if n == 4 else "weak"


_PURUSHARTHA = {"Dharma (1, 5, 9)": (1, 5, 9), "Artha (2, 6, 10)": (2, 6, 10),
                "Kama (3, 7, 11)": (3, 7, 11), "Moksha (4, 8, 12)": (4, 8, 12)}


def analyse(bav: dict, sav_house: list[int], signs: dict, lagna_sign: int) -> dict:
    """Pre-judged reading aids (classical thresholds: SAV 28 is average-good,
    below 25 weak; a planet with 5+ BAV bindus in its own sign gives good
    results, 3 or fewer weak)."""
    houses = [{"house": h + 1, "sign": C.SIGNS[(lagna_sign + h) % 12], "sav": n,
               "grade": sav_grade(n)} for h, n in enumerate(sav_house)]
    ranked = sorted(houses, key=lambda r: (-r["sav"], r["house"]))
    sv = lambda h: sav_house[h - 1]
    planets = {}
    for p in SEVEN:
        house = (signs[p] - lagna_sign) % 12 + 1
        own = bav[p]["by_sign"][signs[p]]
        planets[p] = {"house": house, "bindus_in_own_sign": own, "grade": bav_grade(own),
                      "sav_of_house": sv(house)}
    return {
        "houses": houses,
        # Top / bottom three by SAV, ties at the cut-off included.
        "strongest_houses": [r["house"] for r in ranked if r["sav"] >= ranked[2]["sav"]],
        "weakest_houses": [r["house"] for r in ranked[::-1] if r["sav"] <= ranked[-3]["sav"]],
        "favourable_houses": [r["house"] for r in houses if r["grade"] == "favourable"],
        "weak_houses": [r["house"] for r in houses if r["grade"] == "weak"],
        "purushartha": {k: sum(sv(h) for h in v) for k, v in _PURUSHARTHA.items()},
        "checks": {
            "11th_exceeds_10th": sv(11) > sv(10),
            "10th_exceeds_12th": sv(10) > sv(12),
            "1st_exceeds_12th": sv(1) > sv(12),
            "kendra_total": sum(sv(h) for h in (1, 4, 7, 10)),
            "trikona_total": sum(sv(h) for h in (1, 5, 9)),
            "dusthana_total": sum(sv(h) for h in (6, 8, 12)),
        },
        "planets": planets,
    }
