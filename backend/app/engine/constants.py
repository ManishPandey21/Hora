"""
Classical reference tables for the Parashara (BPHS) system.

All sign indices are 0-based: 0 = Aries ... 11 = Pisces.
Planet keys are the canonical strings used throughout the engine and API.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Signs (Rashi)
# ---------------------------------------------------------------------------
SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
SIGNS_SA = [  # Sanskrit names
    "Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya",
    "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena",
]
# Element per sign: Fire, Earth, Air, Water repeating
SIGN_ELEMENT = ["Fire", "Earth", "Air", "Water"] * 3
# Modality: Movable (Chara), Fixed (Sthira), Dual (Dwiswabhava)
SIGN_MODALITY = ["Movable", "Fixed", "Dual"] * 4

# ---------------------------------------------------------------------------
# Planets
# ---------------------------------------------------------------------------
# Order used for display; nodes are computed, not from a Swiss body directly.
PLANETS = [
    "Sun", "Moon", "Mars", "Mercury", "Jupiter",
    "Venus", "Saturn", "Rahu", "Ketu",
]
# "Grahas" that can own signs / participate in dignity (the 7 + nodes optionally)
DIGNITY_PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

# Sign lordship: sign index -> owning planet
SIGN_LORD = {
    0: "Mars",      # Aries
    1: "Venus",     # Taurus
    2: "Mercury",   # Gemini
    3: "Moon",      # Cancer
    4: "Sun",       # Leo
    5: "Mercury",   # Virgo
    6: "Venus",     # Libra
    7: "Mars",      # Scorpio
    8: "Jupiter",   # Sagittarius
    9: "Saturn",    # Capricorn
    10: "Saturn",   # Aquarius
    11: "Jupiter",  # Pisces
}

# Signs owned by each planet (for own-sign / swakshetra detection)
OWN_SIGNS = {
    "Sun": [4],
    "Moon": [3],
    "Mars": [0, 7],
    "Mercury": [2, 5],
    "Jupiter": [8, 11],
    "Venus": [1, 6],
    "Saturn": [9, 10],
}

# ---------------------------------------------------------------------------
# Exaltation / Debilitation (deep exaltation degree within the sign)
# Debilitation is the exact opposite sign and the same degree.
# ---------------------------------------------------------------------------
EXALTATION = {
    "Sun": (0, 10.0),      # Aries 10
    "Moon": (1, 3.0),      # Taurus 3
    "Mars": (9, 28.0),     # Capricorn 28
    "Mercury": (5, 15.0),  # Virgo 15
    "Jupiter": (3, 5.0),   # Cancer 5
    "Venus": (11, 27.0),   # Pisces 27
    "Saturn": (6, 20.0),   # Libra 20
    # Nodes: tradition-dependent. Common (Parashari) choice used here.
    "Rahu": (1, 20.0),     # Taurus (per common usage)
    "Ketu": (7, 20.0),     # Scorpio
}

# Moolatrikona sign and its degree span [start, end) within the sign.
MOOLATRIKONA = {
    "Sun": (4, 0.0, 20.0),      # Leo 0-20
    "Moon": (1, 4.0, 30.0),     # Taurus 4-30 (exaltation portion 0-3)
    "Mars": (0, 0.0, 12.0),     # Aries 0-12
    "Mercury": (5, 16.0, 20.0), # Virgo 16-20 (0-15 exaltation, 20-30 own)
    "Jupiter": (8, 0.0, 10.0),  # Sagittarius 0-10
    "Venus": (6, 0.0, 15.0),    # Libra 0-15
    "Saturn": (10, 0.0, 20.0),  # Aquarius 0-20
}

# ---------------------------------------------------------------------------
# Natural (Naisargika) friendship table.
# relation value per (planet, other): "friend" | "neutral" | "enemy"
# Source: BPHS natural relationship table.
# ---------------------------------------------------------------------------
_F, _N, _E = "friend", "neutral", "enemy"
NATURAL_RELATION = {
    "Sun":     {"Moon": _F, "Mars": _F, "Mercury": _N, "Jupiter": _F, "Venus": _E, "Saturn": _E},
    "Moon":    {"Sun": _F, "Mars": _N, "Mercury": _F, "Jupiter": _N, "Venus": _N, "Saturn": _N},
    "Mars":    {"Sun": _F, "Moon": _F, "Mercury": _E, "Jupiter": _F, "Venus": _N, "Saturn": _N},
    "Mercury": {"Sun": _F, "Moon": _E, "Mars": _N, "Jupiter": _N, "Venus": _F, "Saturn": _N},
    "Jupiter": {"Sun": _F, "Moon": _F, "Mars": _F, "Mercury": _E, "Venus": _E, "Saturn": _N},
    "Venus":   {"Sun": _E, "Moon": _E, "Mars": _N, "Mercury": _F, "Jupiter": _N, "Saturn": _F},
    "Saturn":  {"Sun": _E, "Moon": _E, "Mars": _E, "Mercury": _F, "Jupiter": _N, "Venus": _F},
    # Nodes commonly treated like Saturn (Rahu) and Mars (Ketu) for relations.
    "Rahu":    {"Sun": _E, "Moon": _E, "Mars": _E, "Mercury": _F, "Jupiter": _N, "Venus": _F, "Saturn": _F},
    "Ketu":    {"Sun": _F, "Moon": _F, "Mercury": _E, "Jupiter": _F, "Venus": _N, "Saturn": _N, "Mars": _F},
}

# ---------------------------------------------------------------------------
# Nakshatras (27). Each spans 13deg20' = 800'. Pada = 3deg20' = 200'.
# Vimshottari lord cycles Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury.
# ---------------------------------------------------------------------------
NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]
VIMSHOTTARI_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
VIMSHOTTARI_YEARS = {
    "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
    "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17,
}
VIMSHOTTARI_TOTAL = 120  # years

# Nakshatra lord by nakshatra index (0..26)
def nakshatra_lord(nak_index: int) -> str:
    return VIMSHOTTARI_ORDER[nak_index % 9]

# ---------------------------------------------------------------------------
# Combustion orbs (degrees from Sun). Retrograde orbs differ for Mercury/Venus.
# ---------------------------------------------------------------------------
COMBUSTION_ORB = {
    "Moon": 12.0,
    "Mars": 17.0,
    "Mercury": 14.0,
    "Jupiter": 11.0,
    "Venus": 10.0,
    "Saturn": 15.0,
}
COMBUSTION_ORB_RETRO = {
    "Mercury": 12.0,
    "Venus": 8.0,
}

# Degrees of a year used for Vimshottari date arithmetic.
# Traditional "savana" year is 360 days; most modern software uses the solar year.
SIDEREAL_YEAR_DAYS = 365.2425

ANGULAR = {
    "deg_per_sign": 30.0,
    "nak_span": 13.0 + 20.0 / 60.0,      # 13.3333...
    "pada_span": 3.0 + 20.0 / 60.0,      # 3.3333...
}

# Kendra (angular) and Trikona (trine) house sets from Lagna
KENDRA_HOUSES = {1, 4, 7, 10}
TRIKONA_HOUSES = {1, 5, 9}
DUSTHANA_HOUSES = {6, 8, 12}

# Ayanamsa options exposed via the API -> Swiss Ephemeris sidmode id
AYANAMSA_MODES = {
    "lahiri": "SIDM_LAHIRI",
    "lahiri_chitrapaksha": "SIDM_LAHIRI",
    "raman": "SIDM_RAMAN",
    "krishnamurti": "SIDM_KRISHNAMURTI",
    "fagan_bradley": "SIDM_FAGAN_BRADLEY",
    "yukteshwar": "SIDM_YUKTESHWAR",
    "true_chitra": "SIDM_TRUE_CITRA",
}
