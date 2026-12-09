"""
Parashari planetary aspects (Graha Drishti) and conjunctions, whole-sign.

Every graha aspects the 7th sign from itself with full sight. BPHS gives three
planets additional full aspects:
  Mars    -> 4th and 8th
  Jupiter -> 5th and 9th
  Saturn  -> 3rd and 10th
Rahu and Ketu are given the 5th, 7th and 9th (Jupiter-like) aspects, matching
Jagannatha Hora and modern Parashari practice. (Their special aspects are
school-dependent; some authorities give the nodes the 7th only.)

Pre-computed so the interpretation layer never derives aspects itself.
"""

from __future__ import annotations

from .core import PlanetPosition
from . import constants as C

SPECIAL_ASPECTS: dict[str, tuple[int, ...]] = {
    "Mars": (4, 7, 8),
    "Jupiter": (5, 7, 9),
    "Saturn": (3, 7, 10),
    "Rahu": (5, 7, 9),
    "Ketu": (5, 7, 9),
}


def aspect_offsets(planet: str) -> tuple[int, ...]:
    """House offsets (counted inclusively, 1 = own sign) a planet aspects."""
    return SPECIAL_ASPECTS.get(planet, (7,))


def compute_aspects(
    positions: dict[str, PlanetPosition], lagna_sign: int
) -> dict:
    """Return {by_planet, by_house, conjunctions}.

    by_planet: planet -> {aspects_houses:[house numbers from Lagna],
                          aspects_planets:[planets in those signs]}
    by_house:  "1".."12" -> [planets casting full aspect on that house]
    conjunctions: list of {sign, house, planets} for signs holding 2+ grahas.
    """
    by_planet: dict[str, dict] = {}
    by_house: dict[str, list[str]] = {str(h): [] for h in range(1, 13)}

    for name in C.PLANETS:
        p = positions[name]
        houses: list[int] = []
        targets: list[str] = []
        for off in aspect_offsets(name):
            tgt_sign = (p.sign_index + off - 1) % 12
            house = ((tgt_sign - lagna_sign) % 12) + 1
            houses.append(house)
            by_house[str(house)].append(name)
            targets.extend(
                o for o in C.PLANETS
                if o != name and positions[o].sign_index == tgt_sign
            )
        by_planet[name] = {
            "aspects_houses": houses,
            "aspects_planets": targets,
        }

    by_sign: dict[int, list[str]] = {}
    for name in C.PLANETS:
        by_sign.setdefault(positions[name].sign_index, []).append(name)
    conjunctions = [
        {
            "sign": C.SIGNS[si],
            "house": ((si - lagna_sign) % 12) + 1,
            "planets": members,
        }
        for si, members in sorted(by_sign.items())
        if len(members) >= 2
    ]

    return {
        "by_planet": by_planet,
        "by_house": by_house,
        "conjunctions": conjunctions,
    }
