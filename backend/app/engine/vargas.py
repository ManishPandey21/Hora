"""
Divisional charts (Vargas) by classical BPHS formulas.

A varga maps a sidereal longitude to a resulting sign (0..11). We build a full
chart per varga by mapping every planet and the Lagna, then re-deriving
whole-sign houses from the varga-Lagna.
"""

from __future__ import annotations

from .core import PlanetPosition
from . import constants as C

_DEG = 30.0


def _deg_in_sign(longitude: float) -> tuple[int, float]:
    longitude %= 360.0
    si = int(longitude // _DEG)
    return si, longitude - si * _DEG


def d1_sign(longitude: float) -> int:
    """Rashi chart: the sign itself."""
    return _deg_in_sign(longitude)[0]


def d2_hora_sign(longitude: float) -> int:
    """Parashari Hora (D2). Two 15deg halves.

    Odd signs:  0-15 -> Leo (Sun's hora),  15-30 -> Cancer (Moon's hora).
    Even signs: 0-15 -> Cancer,            15-30 -> Leo.
    (Sign indices: Leo = 4, Cancer = 3; odd/even by 1-based sign number.)
    """
    si, deg = _deg_in_sign(longitude)
    is_odd = (si % 2) == 0  # Aries(0) is the 1st sign => odd
    first_half = deg < 15.0
    if is_odd:
        return 4 if first_half else 3  # Leo / Cancer
    else:
        return 3 if first_half else 4  # Cancer / Leo


def d4_chaturthamsa_sign(longitude: float) -> int:
    """Chaturthamsha (D4). 4 parts of 7deg30'.

    The parts fall in the sign itself, then the 4th, 7th and 10th from it
    (the kendras from the Rashi). Governs fixed assets, property and home.
    """
    si, deg = _deg_in_sign(longitude)
    part = int(deg // 7.5)  # 0..3
    return (si + 3 * part) % 12


def d9_navamsa_sign(longitude: float) -> int:
    """Navamsha (D9). 9 parts of 3deg20'.

    Starting sign by element of the Rashi:
      Fire  -> Aries(0),  Earth -> Capricorn(9),
      Air   -> Libra(6),  Water -> Cancer(3).
    """
    si, deg = _deg_in_sign(longitude)
    part = min(int(deg * 9.0 // 30.0), 8)  # 0..8 (exact at boundaries)
    element = C.SIGN_ELEMENT[si]
    start = {"Fire": 0, "Earth": 9, "Air": 6, "Water": 3}[element]
    return (start + part) % 12


# Pushkara Navamsha: the two auspicious navamshas in each sign, by element,
# as navamsha indices 0..8 (each 3deg20'). They fall in benefic signs
# (Libra/Sagittarius, Pisces/Taurus, Taurus/Pisces, Cancer/Virgo).
#   Fire  20deg00'-23deg20', 26deg40'-30deg00'  -> parts 6, 8
#   Earth 06deg40'-10deg00', 13deg20'-16deg40'  -> parts 2, 4
#   Air   16deg40'-20deg00', 23deg20'-26deg40'  -> parts 5, 7
#   Water 00deg00'-03deg20', 06deg40'-10deg00'  -> parts 0, 2
PUSHKARA_NAVAMSHA_PARTS = {
    "Fire": (6, 8),
    "Earth": (2, 4),
    "Air": (5, 7),
    "Water": (0, 2),
}


def is_pushkara_navamsha(longitude: float) -> bool:
    """True if the longitude falls in one of its sign's two Pushkara Navamshas."""
    si, deg = _deg_in_sign(longitude)
    part = min(int(deg * 9.0 // 30.0), 8)
    return part in PUSHKARA_NAVAMSHA_PARTS[C.SIGN_ELEMENT[si]]


def d7_saptamsa_sign(longitude: float) -> int:
    """Saptamsha (D7). 7 parts of 4deg17'8.57".

    Odd signs start from the same sign; even signs start from the 7th sign
    from it. Governs progeny/children.
    """
    si, deg = _deg_in_sign(longitude)
    part = min(int(deg * 7.0 // 30.0), 6)  # 0..6 (exact at boundaries)
    is_odd = (si % 2) == 0
    start = si if is_odd else (si + 6) % 12  # 7th sign = +6 (0-based)
    return (start + part) % 12


def d10_dashamsa_sign(longitude: float) -> int:
    """Dashamsha (D10). 10 parts of 3deg.

    Odd signs start from the same sign; even signs start from the 9th from it.
    """
    si, deg = _deg_in_sign(longitude)
    part = int(deg // 3.0)  # 0..9
    is_odd = (si % 2) == 0
    start = si if is_odd else (si + 8) % 12  # 9th sign = +8 (0-based)
    return (start + part) % 12


def d24_chaturvimsamsa_sign(longitude: float) -> int:
    """Chaturvimshamsha / Siddhamsha (D24). 24 parts of 1deg15'.

    Odd signs count from Leo, even signs from Cancer. Governs learning,
    education and intellectual attainment.
    """
    si, deg = _deg_in_sign(longitude)
    part = int(deg // 1.25)  # 0..23
    is_odd = (si % 2) == 0
    start = 4 if is_odd else 3  # Leo / Cancer
    return (start + part) % 12


VARGA_FUNCS = {
    "D1": d1_sign,
    "D2": d2_hora_sign,
    "D4": d4_chaturthamsa_sign,
    "D7": d7_saptamsa_sign,
    "D9": d9_navamsa_sign,
    "D10": d10_dashamsa_sign,
    "D24": d24_chaturvimsamsa_sign,
}
VARGA_NAMES = {
    "D1": "Rashi",
    "D2": "Hora",
    "D4": "Chaturthamsha",
    "D7": "Saptamsha",
    "D9": "Navamsha",
    "D10": "Dashamsha",
    "D24": "Chaturvimshamsha",
}

ALL_VARGAS = list(VARGA_FUNCS)


def build_varga_chart(
    varga: str,
    positions: dict[str, PlanetPosition],
    ascendant: PlanetPosition,
) -> dict:
    """Return {lagna_sign, planets:{name:{sign_index, sign, house}}} for a varga."""
    fn = VARGA_FUNCS[varga]
    lagna_sign = fn(ascendant.longitude)

    planets_out: dict[str, dict] = {}
    for name, p in positions.items():
        vsign = fn(p.longitude)
        house = ((vsign - lagna_sign) % 12) + 1
        planets_out[name] = {
            "sign_index": vsign,
            "sign": C.SIGNS[vsign],
            "house": house,
            "retrograde": p.retrograde,
        }

    return {
        "varga": varga,
        "name": VARGA_NAMES[varga],
        "lagna_sign": lagna_sign,
        "lagna_sign_name": C.SIGNS[lagna_sign],
        "planets": planets_out,
    }


def build_all_vargas(
    positions: dict[str, PlanetPosition],
    ascendant: PlanetPosition,
    vargas: list[str] | None = None,
) -> dict[str, dict]:
    vargas = vargas or ALL_VARGAS
    return {v: build_varga_chart(v, positions, ascendant) for v in vargas}
