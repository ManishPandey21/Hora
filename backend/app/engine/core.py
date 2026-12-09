"""
Core astronomical layer: sidereal longitudes, ascendant, nakshatra/pada,
retrogression and combustion. Everything downstream consumes `PlanetPosition`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import swisseph as swe

from . import constants as C

# Moshier ephemeris: no external data files required, arc-second accuracy
# across the historically relevant range. Add SPEED to obtain daily motion
# (used for retrograde detection).
_BASE_FLAGS = swe.FLG_MOSEPH | swe.FLG_SPEED

# Swiss body ids for the 7 grahas. Nodes handled separately.
_SWE_BODY = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mars": swe.MARS,
    "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER,
    "Venus": swe.VENUS,
    "Saturn": swe.SATURN,
}


@dataclass
class PlanetPosition:
    name: str
    longitude: float          # sidereal (nirayana) ecliptic longitude 0-360
    speed: float              # degrees/day in longitude
    sign_index: int           # 0..11
    deg_in_sign: float        # 0..30
    nak_index: int            # 0..26
    nak_pada: int             # 1..4
    retrograde: bool
    combust: bool = False
    house: Optional[int] = None  # 1..12 (whole-sign), set once Lagna known

    @property
    def sign(self) -> str:
        return C.SIGNS[self.sign_index]

    @property
    def nakshatra(self) -> str:
        return C.NAKSHATRAS[self.nak_index]


def set_ayanamsa(mode_key: str) -> None:
    sidm_name = C.AYANAMSA_MODES.get(mode_key, "SIDM_LAHIRI")
    swe.set_sid_mode(getattr(swe, sidm_name), 0, 0)


def ayanamsa_value(jd_ut: float) -> float:
    return swe.get_ayanamsa_ut(jd_ut)


def julian_day_ut(year: int, month: int, day: int, ut_hour: float) -> float:
    """UT hour is the decimal hour already corrected to Universal Time."""
    return swe.julday(year, month, day, ut_hour, swe.GREG_CAL)


def _decompose(longitude: float) -> tuple[int, float, int, int]:
    longitude %= 360.0
    sign_index = int(longitude // 30.0)
    deg_in_sign = longitude - sign_index * 30.0
    nak_span = C.ANGULAR["nak_span"]
    pada_span = C.ANGULAR["pada_span"]
    nak_index = int(longitude // nak_span) % 27
    pos_in_nak = longitude - nak_index * nak_span
    pada = int(pos_in_nak // pada_span) + 1
    pada = min(max(pada, 1), 4)
    return sign_index, deg_in_sign, nak_index, pada


def _calc_body(jd_ut: float, body_id: int) -> tuple[float, float]:
    flags = _BASE_FLAGS | swe.FLG_SIDEREAL
    res, _ = swe.calc_ut(jd_ut, body_id, flags)
    lon, _lat, _dist, lon_speed = res[0], res[1], res[2], res[3]
    return lon % 360.0, lon_speed


def compute_planets(jd_ut: float, node_type: str = "true") -> dict[str, PlanetPosition]:
    """node_type: 'true' (True Node) or 'mean' (Mean Node)."""
    positions: dict[str, PlanetPosition] = {}

    for name, body_id in _SWE_BODY.items():
        lon, speed = _calc_body(jd_ut, body_id)
        si, d, ni, pada = _decompose(lon)
        positions[name] = PlanetPosition(
            name=name, longitude=lon, speed=speed,
            sign_index=si, deg_in_sign=d, nak_index=ni, nak_pada=pada,
            retrograde=speed < 0,
        )

    # Lunar nodes. Rahu = ascending node; Ketu exactly opposite.
    node_id = swe.TRUE_NODE if node_type == "true" else swe.MEAN_NODE
    rahu_lon, rahu_speed = _calc_body(jd_ut, node_id)
    ketu_lon = (rahu_lon + 180.0) % 360.0

    for name, lon in (("Rahu", rahu_lon), ("Ketu", ketu_lon)):
        si, d, ni, pada = _decompose(lon)
        positions[name] = PlanetPosition(
            name=name, longitude=lon, speed=rahu_speed,
            sign_index=si, deg_in_sign=d, nak_index=ni, nak_pada=pada,
            retrograde=True,  # nodes are conventionally retrograde
        )

    _mark_combustion(positions)
    return positions


def compute_ascendant(jd_ut: float, lat: float, lon: float) -> PlanetPosition:
    """Sidereal ascendant (Lagna) via whole-sign reference.

    Swiss Ephemeris houses_ex with the SIDEREAL flag returns the sidereal
    ascendant directly in ascmc[0].
    """
    cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, b"W", swe.FLG_SIDEREAL)
    asc = ascmc[0] % 360.0
    si, d, ni, pada = _decompose(asc)
    return PlanetPosition(
        name="Ascendant", longitude=asc, speed=0.0,
        sign_index=si, deg_in_sign=d, nak_index=ni, nak_pada=pada,
        retrograde=False, house=1,
    )


def assign_houses(positions: dict[str, PlanetPosition], lagna_sign: int) -> None:
    """Whole-sign houses: house = sign distance from Lagna sign + 1."""
    for p in positions.values():
        p.house = ((p.sign_index - lagna_sign) % 12) + 1


def _ang_sep(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def _mark_combustion(positions: dict[str, PlanetPosition]) -> None:
    sun = positions.get("Sun")
    if sun is None:
        return
    for name, p in positions.items():
        if name == "Sun" or name in ("Rahu", "Ketu"):
            continue
        orb = C.COMBUSTION_ORB.get(name)
        if orb is None:
            continue
        if p.retrograde and name in C.COMBUSTION_ORB_RETRO:
            orb = C.COMBUSTION_ORB_RETRO[name]
        if _ang_sep(p.longitude, sun.longitude) <= orb:
            p.combust = True


def compute_mc(jd_ut: float, lat: float, lon: float) -> float:
    """Sidereal Midheaven (MC) longitude, 0..360."""
    _, ascmc = swe.houses_ex(jd_ut, lat, lon, b"W", swe.FLG_SIDEREAL)
    return ascmc[1] % 360.0
