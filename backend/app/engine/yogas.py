"""
Programmatic detection of major Parashara yogas and doshas.

Each detector returns a dict (or None) with: name, present, strength
(0-1 rough), basis (classical rationale), and the planets/houses involved.
Only genuine, well-defined classical combinations are asserted; borderline
or school-dependent cases are described rather than over-claimed.
"""

from __future__ import annotations

from .core import PlanetPosition
from . import constants as C

_KENDRA = {1, 4, 7, 10}
_TRIKONA = {1, 5, 9}

def _ord(n: int) -> str:
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"



def _house_from(ref_sign: int, sign: int) -> int:
    return ((sign - ref_sign) % 12) + 1


def _planets_in_house(positions, lagna_sign, house, exclude=()) -> list[str]:
    return [
        n for n, p in positions.items()
        if n not in exclude and (((p.sign_index - lagna_sign) % 12) + 1) == house
    ]


def _dignity_own_or_exalted(name: str, p: PlanetPosition) -> bool:
    si = p.sign_index
    if name in C.OWN_SIGNS and si in C.OWN_SIGNS[name]:
        return True
    ex = C.EXALTATION.get(name)
    return ex is not None and ex[0] == si


def detect_gajakesari(positions, lagna_sign) -> dict | None:
    moon = positions["Moon"]
    jup = positions["Jupiter"]
    dist = _house_from(moon.sign_index, jup.sign_index)
    if dist in _KENDRA:
        return {
            "name": "Gajakesari Yoga",
            "present": True,
            "strength": 0.7,
            "planets": ["Jupiter", "Moon"],
            "basis": f"Jupiter is in a kendra ({_ord(dist)}) from the Moon, forming "
                     "Gajakesari — classically giving intelligence, repute and "
                     "lasting fortune (BPHS, Nabhasa/lunar yogas).",
        }
    return None


def detect_budhaditya(positions, lagna_sign) -> dict | None:
    sun = positions["Sun"]
    mer = positions["Mercury"]
    if sun.sign_index == mer.sign_index:
        combust = mer.combust
        return {
            "name": "Budha-Aditya Yoga",
            "present": True,
            "strength": 0.4 if combust else 0.65,
            "planets": ["Sun", "Mercury"],
            "house": ((sun.sign_index - lagna_sign) % 12) + 1,
            "basis": "Sun and Mercury conjoin, forming Budha-Aditya — intelligence, "
                     "analytical skill and administrative capacity."
                     + (" Mercury is combust, which tempers the result." if combust else ""),
        }
    return None


_MAHAPURUSHA = {
    "Mars": "Ruchaka", "Mercury": "Bhadra", "Jupiter": "Hamsa",
    "Venus": "Malavya", "Saturn": "Shasha",
}


def detect_mahapurusha(positions, lagna_sign) -> list[dict]:
    out = []
    for planet, yoga_name in _MAHAPURUSHA.items():
        p = positions[planet]
        house = ((p.sign_index - lagna_sign) % 12) + 1
        if house in _KENDRA and _dignity_own_or_exalted(planet, p):
            out.append({
                "name": f"{yoga_name} Yoga (Pancha Mahapurusha)",
                "present": True,
                "strength": 0.85,
                "planets": [planet],
                "house": house,
                "basis": f"{planet} is in its own/exaltation sign and in a kendra "
                         f"({_ord(house)}) from Lagna, forming {yoga_name} — a "
                         "Pancha Mahapurusha yoga conferring marked, lasting eminence.",
            })
    return out


def detect_raj_yoga(positions, lagna_sign) -> list[dict]:
    """Kendra-lord and trikona-lord in conjunction or mutual exchange."""
    kendra_signs = {(lagna_sign + (h - 1)) % 12 for h in _KENDRA}
    trikona_signs = {(lagna_sign + (h - 1)) % 12 for h in _TRIKONA}
    kendra_lords = {C.SIGN_LORD[s] for s in kendra_signs}
    trikona_lords = {C.SIGN_LORD[s] for s in trikona_signs}

    out = []
    seen = set()
    for kl in kendra_lords:
        for tl in trikona_lords:
            if kl == tl:
                continue
            pair = tuple(sorted((kl, tl)))
            if pair in seen:
                continue
            kp, tp = positions.get(kl), positions.get(tl)
            if not kp or not tp:
                continue
            conj = kp.sign_index == tp.sign_index
            # exchange (parivartana): each sits in a sign owned by the other
            exch = (kp.sign_index in C.OWN_SIGNS.get(tl, [])
                    and tp.sign_index in C.OWN_SIGNS.get(kl, []))
            if conj or exch:
                seen.add(pair)
                kind = "conjunction" if conj else "sign exchange (Parivartana)"
                out.append({
                    "name": "Raja Yoga",
                    "present": True,
                    "strength": 0.8 if exch else 0.7,
                    "planets": [kl, tl],
                    "basis": f"A kendra lord ({kl}) and a trikona lord ({tl}) relate by "
                             f"{kind} — the classical signature of Raja Yoga (power, "
                             "status, authority) per BPHS.",
                })
    return out


def detect_dhana_yoga(positions, lagna_sign) -> list[dict]:
    """Association among lords of wealth houses 2, 5, 9, 11."""
    wealth_houses = [2, 5, 9, 11]
    wealth_signs = {h: (lagna_sign + (h - 1)) % 12 for h in wealth_houses}
    wealth_lords = {h: C.SIGN_LORD[s] for h, s in wealth_signs.items()}

    # group lords by the sign they occupy -> conjunctions
    out = []
    by_sign: dict[int, list[tuple[int, str]]] = {}
    for h, lord in wealth_lords.items():
        p = positions.get(lord)
        if p:
            by_sign.setdefault(p.sign_index, []).append((h, lord))
    for sign_i, members in by_sign.items():
        lords = {m[1] for m in members}
        if len(lords) >= 2:
            houses = sorted({m[0] for m in members})
            out.append({
                "name": "Dhana Yoga",
                "present": True,
                "strength": 0.6,
                "planets": sorted(lords),
                "basis": f"Lords of wealth houses {houses} conjoin in {C.SIGNS[sign_i]} — "
                         "a Dhana Yoga indicating accumulation of wealth (BPHS).",
            })
    return out


def detect_kemadruma(positions, lagna_sign) -> dict | None:
    """No planet (excl. Sun, nodes) in 2nd/12th from Moon and none conjunct Moon.

    When formed, Kemadruma Bhanga is checked: a planet other than the Sun and the
    nodes in a kendra from the Moon or from the Lagna, or Jupiter aspecting the
    Moon, cancels it.
    """
    moon = positions["Moon"]
    excl = {"Moon", "Sun", "Rahu", "Ketu"}
    second = (moon.sign_index + 1) % 12
    twelfth = (moon.sign_index - 1) % 12
    conj_or_adj = {moon.sign_index, second, twelfth}
    for n, p in positions.items():
        if n in excl:
            continue
        if p.sign_index in conj_or_adj:
            return None  # yoga broken
    reasons = []
    for n, p in positions.items():
        if n in excl:
            continue
        from_moon = _house_from(moon.sign_index, p.sign_index)
        from_lagna = _house_from(lagna_sign, p.sign_index)
        if from_moon in _KENDRA:
            reasons.append(f"{n} in the {_ord(from_moon)} from the Moon")
        elif from_lagna in _KENDRA:
            reasons.append(f"{n} in the {_ord(from_lagna)} from the Lagna")
    jup = positions["Jupiter"].sign_index
    if any((jup + off - 1) % 12 == moon.sign_index for off in (5, 7, 9)):
        reasons.append("Jupiter aspects the Moon")
    return {
        "name": "Kemadruma Yoga",
        "present": True,
        "dosha_cancelled": bool(reasons),
        "cancel_reasons": reasons,
        "strength": 0.2 if reasons else 0.5,
        "planets": ["Moon"],
        "basis": "No planet flanks or joins the Moon (2nd/12th/conjunct empty) — "
                 "Kemadruma, which classically indicates struggle and isolation"
                 + (", but it is cancelled (Kemadruma Bhanga): " + "; ".join(reasons) + "."
                    if reasons else "; no cancelling kendra placement or Jupiter aspect is present."),
    }


def detect_mangal_dosha(positions, lagna_sign) -> dict:
    """Mars in houses 1,2,4,7,8,12 from Lagna (primary) and from Moon."""
    mars = positions["Mars"]
    dosha_houses = {1, 2, 4, 7, 8, 12}
    from_lagna = ((mars.sign_index - lagna_sign) % 12) + 1
    from_moon = _house_from(positions["Moon"].sign_index, mars.sign_index)
    lagna_hit = from_lagna in dosha_houses
    moon_hit = from_moon in dosha_houses
    present = lagna_hit or moon_hit
    refs = []
    if lagna_hit:
        refs.append(f"{_ord(from_lagna)} from Lagna")
    if moon_hit:
        refs.append(f"{_ord(from_moon)} from Moon")
    cancel = []
    if present:
        if mars.sign_index in C.OWN_SIGNS["Mars"]:
            cancel.append("Mars is in its own sign")
        elif mars.sign_index == C.EXALTATION["Mars"][0]:
            cancel.append("Mars is exalted")
        jup = positions["Jupiter"].sign_index
        if jup == mars.sign_index:
            cancel.append("Jupiter joins Mars")
        elif any((jup + off - 1) % 12 == mars.sign_index for off in (5, 7, 9)):
            cancel.append("Jupiter aspects Mars")
    return {
        "name": "Mangal Dosha (Kuja Dosha)",
        "present": present,
        "dosha_cancelled": bool(cancel),
        "cancel_reasons": cancel,
        "cancel_rule_note": "Cancellation rules are later popular rules, not listed in BPHS.",
        "lagna_and_moon": lagna_hit and moon_hit,
        "strength": 0.6 if (lagna_hit and moon_hit) else (0.4 if present else 0.0),
        "planets": ["Mars"],
        "basis": (("Mars occupies " + " and ".join(refs) +
                   " — a Manglik placement relevant to marriage timing and "
                   "compatibility; many classical cancellations apply.")
                  if present else
                  "Mars does not occupy the Manglik houses from Lagna or Moon."),
    }


_DUSTHANA = {6, 8, 12}
_VIPAREETA = {6: "Harsha", 8: "Sarala", 12: "Vimala"}


def detect_vipareeta(positions, lagna_sign) -> list[dict]:
    """Lord of a dusthana (6/8/12) placed in a dusthana: Vipareeta Raja Yoga."""
    out = []
    for h, sub in _VIPAREETA.items():
        lord = C.SIGN_LORD[(lagna_sign + h - 1) % 12]
        p = positions.get(lord)
        if not p:
            continue
        placed = ((p.sign_index - lagna_sign) % 12) + 1
        if placed in _DUSTHANA:
            out.append({
                "name": f"{sub} Vipareeta Raja Yoga",
                "present": True,
                "strength": 0.6,
                "planets": [lord],
                "house": placed,
                "basis": f"{_ord(h)} lord {lord} sits in the {_ord(placed)} house "
                         "(a dusthana) — Vipareeta Raja Yoga: adversity turning to "
                         "gain, rise after setbacks (BPHS).",
            })
    return out


def detect_neecha_bhanga(positions, lagna_sign) -> list[dict]:
    """Cancellation of debilitation (Neecha Bhanga).

    Classical conditions checked (any one suffices): the lord of the
    debilitation sign, or the lord of the planet's exaltation sign, occupies
    a kendra from the Lagna or from the Moon.
    """
    out = []
    moon_sign = positions["Moon"].sign_index
    for name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        p = positions[name]
        ex = C.EXALTATION.get(name)
        if ex is None or p.sign_index != (ex[0] + 6) % 12:
            continue  # not debilitated
        reasons = []
        for role, lord in (("debilitation-sign lord", C.SIGN_LORD[p.sign_index]),
                           ("exaltation-sign lord", C.SIGN_LORD[ex[0]])):
            lp = positions.get(lord)
            if not lp:
                continue
            from_l = _house_from(lagna_sign, lp.sign_index)
            from_m = _house_from(moon_sign, lp.sign_index)
            if from_l in _KENDRA:
                reasons.append(f"{role} {lord} in the {_ord(from_l)} from Lagna")
            elif from_m in _KENDRA:
                reasons.append(f"{role} {lord} in the {_ord(from_m)} from the Moon")
        out.append({
            "name": f"Neecha Bhanga ({name})" if reasons else f"Debilitation ({name})",
            "present": True,
            "cancelled": bool(reasons),
            "strength": 0.65 if reasons else 0.3,
            "planets": [name],
            "basis": (f"{name} is debilitated in {C.SIGNS[p.sign_index]}, but the "
                      "debilitation is cancelled: " + "; ".join(reasons) +
                      ". Neecha Bhanga can produce a rise after early struggle.")
                     if reasons else
                     (f"{name} is debilitated in {C.SIGNS[p.sign_index]} with no "
                      "classical Neecha Bhanga condition met from Lagna or Moon."),
        })
    return out


def detect_grahan_dosha(positions, lagna_sign) -> list[dict]:
    """Sun or Moon sharing a sign with Rahu or Ketu (eclipse combination)."""
    out = []
    for lum in ("Sun", "Moon"):
        for node in ("Rahu", "Ketu"):
            if positions[lum].sign_index == positions[node].sign_index:
                house = ((positions[lum].sign_index - lagna_sign) % 12) + 1
                out.append({
                    "name": f"Grahan Dosha ({lum}-{node})",
                    "present": True,
                    "strength": 0.5,
                    "planets": [lum, node],
                    "house": house,
                    "basis": f"{lum} conjoins {node} in the {_ord(house)} house — "
                             "an eclipse (Grahan) combination afflicting the "
                             + ("soul, father and vitality." if lum == "Sun"
                                else "mind, mother and emotional steadiness."),
                })
    return out


def detect_pitru_dosha(positions, lagna_sign) -> dict | None:
    """Popular (post-Parashari) rule: Sun with a node, or a node in the 9th."""
    reasons = []
    sun = positions["Sun"]
    for node in ("Rahu", "Ketu"):
        if positions[node].sign_index == sun.sign_index:
            reasons.append(f"Sun conjoins {node}")
        if ((positions[node].sign_index - lagna_sign) % 12) + 1 == 9:
            reasons.append(f"{node} occupies the 9th house (pitru bhava)")
    if not reasons:
        return None
    return {
        "name": "Pitru Dosha",
        "present": True,
        "strength": 0.45,
        "planets": ["Sun", "Rahu", "Ketu"],
        "basis": "; ".join(reasons) + " — Pitru Dosha per popular later tradition "
                 "(not stated in BPHS itself): ancestral karma affecting the "
                 "father, lineage and fortune.",
    }


def detect_all_yogas(positions, lagna_sign) -> list[dict]:
    results: list[dict] = []

    for fn in (detect_gajakesari, detect_budhaditya, detect_kemadruma):
        r = fn(positions, lagna_sign)
        if r:
            results.append(r)

    results.extend(detect_mahapurusha(positions, lagna_sign))
    results.extend(detect_raj_yoga(positions, lagna_sign))
    results.extend(detect_dhana_yoga(positions, lagna_sign))
    results.extend(detect_vipareeta(positions, lagna_sign))
    results.extend(detect_neecha_bhanga(positions, lagna_sign))
    results.extend(detect_grahan_dosha(positions, lagna_sign))
    pitru = detect_pitru_dosha(positions, lagna_sign)
    if pitru:
        results.append(pitru)

    # Mangal dosha always reported (present True/False) so the UI can state it.
    results.append(detect_mangal_dosha(positions, lagna_sign))

    return results
