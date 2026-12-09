"""
Planetary dignity per BPHS.

Two independent things are computed:
  * sign-dignity: Exalted / Debilitated / Moolatrikona / Own / (friend-enemy
    of the dispositor), with exact deep-exaltation degree carried through.
  * panchadha (five-fold) relationship: Great Friend .. Great Enemy, from
    natural + temporal relationship, used for the finer "in friend's sign"
    judgement and strength scoring.
"""

from __future__ import annotations

from .core import PlanetPosition
from . import constants as C

# Relationship label ranks (for the compound / panchadha scheme)
GREAT_FRIEND = "Great Friend"
FRIEND = "Friend"
NEUTRAL = "Neutral"
ENEMY = "Enemy"
GREAT_ENEMY = "Great Enemy"


def natural_relation(planet: str, other: str) -> str:
    if planet == other:
        return "own"
    table = C.NATURAL_RELATION.get(planet, {})
    return table.get(other, "neutral")


def temporal_relation(planet_house_dist: int) -> str:
    """Temporary friendship: 2,3,4,10,11,12 from a planet = friend;
    1,5,6,7,8,9 = enemy.  planet_house_dist is 1..12 counted from the planet."""
    if planet_house_dist in (2, 3, 4, 10, 11, 12):
        return "friend"
    return "enemy"


def _compound(natural: str, temporal: str) -> str:
    score = 0
    score += {"friend": 1, "neutral": 0, "enemy": -1}.get(natural, 0)
    score += {"friend": 1, "enemy": -1}.get(temporal, 0)
    return {
        2: GREAT_FRIEND,
        1: FRIEND,
        0: NEUTRAL,
        -1: ENEMY,
        -2: GREAT_ENEMY,
    }[score]


def panchadha_relations(positions: dict[str, PlanetPosition]) -> dict[str, dict[str, str]]:
    """Five-fold relationship of each dignity-planet toward every other."""
    out: dict[str, dict[str, str]] = {}
    for p_name in C.DIGNITY_PLANETS:
        p = positions.get(p_name)
        if p is None:
            continue
        out[p_name] = {}
        for o_name in C.DIGNITY_PLANETS:
            if o_name == p_name:
                continue
            o = positions.get(o_name)
            if o is None:
                continue
            nat = natural_relation(p_name, o_name)
            dist = ((o.sign_index - p.sign_index) % 12) + 1
            temp = temporal_relation(dist)
            out[p_name][o_name] = _compound(nat, temp)
    return out


def _is_exalted(planet: str, sign_index: int) -> bool:
    ex = C.EXALTATION.get(planet)
    return ex is not None and ex[0] == sign_index


def _is_debilitated(planet: str, sign_index: int) -> bool:
    ex = C.EXALTATION.get(planet)
    if ex is None:
        return False
    return (ex[0] + 6) % 12 == sign_index


def _in_moolatrikona(planet: str, sign_index: int, deg: float) -> bool:
    mt = C.MOOLATRIKONA.get(planet)
    if mt is None:
        return False
    s, lo, hi = mt
    return sign_index == s and lo <= deg < hi


def sign_dignity(
    planet: str,
    position: PlanetPosition,
    panchadha: dict[str, dict[str, str]] | None = None,
) -> dict:
    """Return a dict describing the dignity of `planet` in its sign.

    Keys: status (one of the dignity labels), lord (sign dispositor),
    relation_to_lord (natural label), is_exalted/is_debilitated flags.
    """
    si = position.sign_index
    deg = position.deg_in_sign
    lord = C.SIGN_LORD[si]

    status: str
    if _is_exalted(planet, si):
        status = "Exalted"
    elif _is_debilitated(planet, si):
        status = "Debilitated"
    elif _in_moolatrikona(planet, si, deg):
        status = "Moolatrikona"
    elif planet in C.OWN_SIGNS and si in C.OWN_SIGNS[planet]:
        status = "Own Sign"
    else:
        # In another planet's sign: classify by (compound) relationship to lord.
        if planet == lord:
            status = "Own Sign"
        elif panchadha and planet in panchadha and lord in panchadha[planet]:
            rel = panchadha[planet][lord]
            status = {
                GREAT_FRIEND: "Great Friend's Sign",
                FRIEND: "Friend's Sign",
                NEUTRAL: "Neutral's Sign",
                ENEMY: "Enemy's Sign",
                GREAT_ENEMY: "Great Enemy's Sign",
            }[rel]
        else:
            nat = natural_relation(planet, lord)
            status = {
                "friend": "Friend's Sign",
                "neutral": "Neutral's Sign",
                "enemy": "Enemy's Sign",
            }.get(nat, "Neutral's Sign")

    return {
        "status": status,
        "lord": lord,
        "relation_to_lord": natural_relation(planet, lord) if planet != lord else "own",
        "is_exalted": status == "Exalted",
        "is_debilitated": status == "Debilitated",
    }


def varga_sign_dignity(planet: str, sign_index: int) -> str:
    """Dignity of a planet in a divisional-chart sign (sign-only, no degree).

    Used for the D9 strength check (dignity shift D1 -> D9). Relationship to
    the sign lord uses the natural (Naisargika) table, since temporal
    friendship is a D1 concept.
    """
    if _is_exalted(planet, sign_index):
        return "Exalted"
    if _is_debilitated(planet, sign_index):
        return "Debilitated"
    if planet in C.OWN_SIGNS and sign_index in C.OWN_SIGNS[planet]:
        return "Own Sign"
    if planet in ("Rahu", "Ketu"):
        return "Neutral's Sign"
    lord = C.SIGN_LORD[sign_index]
    rel = natural_relation(planet, lord)
    return {"friend": "Friend's Sign", "enemy": "Enemy's Sign"}.get(rel, "Neutral's Sign")
