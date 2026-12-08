"""
Functional benefic / malefic / yogakaraka / maraka classification per Lagna.

This is a deterministic, lordship-based classification (BPHS/Parashari),
computed in Python. The Remedies layer consumes it so that gemstones are
recommended only for functional benefics and explicitly discouraged for
functional malefics.
"""

from __future__ import annotations

from . import constants as C

# Natural nature used for the Kendradhipati rule.
NATURAL_BENEFICS = {"Jupiter", "Venus", "Mercury", "Moon"}
NATURAL_MALEFICS = {"Sun", "Mars", "Saturn"}

KENDRA = {4, 7, 10}       # 1 handled separately (always benefic as Lagna lord)
TRIKONA = {5, 9}
MARAKA_HOUSES = {2, 7}
TRISHADAYA = {3, 6, 11}   # functional malefic houses


def _owned_houses(planet: str, lagna_sign: int) -> list[int]:
    signs = C.OWN_SIGNS.get(planet, [])
    return sorted(((s - lagna_sign) % 12) + 1 for s in signs)


def classify(lagna_sign: int) -> dict[str, dict]:
    """Return {planet: {nature, is_maraka, is_yogakaraka, owned_houses,
    natural, reason}} for the seven grahas."""
    out: dict[str, dict] = {}
    for planet in C.DIGNITY_PLANETS:
        owned = _owned_houses(planet, lagna_sign)
        owned_set = set(owned)
        natural = "benefic" if planet in NATURAL_BENEFICS else "malefic"

        is_yogakaraka = bool(owned_set & KENDRA and owned_set & TRIKONA)
        is_maraka = bool(owned_set & MARAKA_HOUSES)

        if is_yogakaraka:
            nature = "Yogakaraka"
        else:
            score = 0
            for h in owned:
                if h in (1, 5, 9):
                    score += 2
                elif h in KENDRA:
                    # Kendradhipati: natural benefics lose benefic status,
                    # natural malefics shed their malefic nature.
                    score += -1 if natural == "benefic" else +1
                elif h in TRISHADAYA:
                    score -= 2
                elif h == 8:
                    score -= 1
                # 2, 12 -> neutral (0)
            # Lagna lord (owns house 1) leans benefic even if mixed.
            if 1 in owned_set and score <= 0:
                score += 1
            nature = "Benefic" if score > 0 else "Malefic" if score < 0 else "Neutral"

        out[planet] = {
            "planet": planet,
            "nature": nature,
            "is_yogakaraka": is_yogakaraka,
            "is_maraka": is_maraka,
            "owned_houses": owned,
            "natural": natural,
            "reason": _reason(planet, owned, nature, is_yogakaraka, is_maraka),
        }
    return out


def _reason(planet, owned, nature, yk, maraka) -> str:
    hs = ", ".join(f"{h}" for h in owned) or "none"
    parts = [f"{planet} lords house(s) {hs} from Lagna"]
    if yk:
        parts.append("owning both a kendra and a trikona, making it a Yogakaraka (a powerful functional benefic)")
    elif nature == "Benefic":
        parts.append("rendering it a functional benefic")
    elif nature == "Malefic":
        parts.append("rendering it a functional malefic")
    else:
        parts.append("rendering it functionally neutral")
    if maraka:
        parts.append("it also owns a maraka house (2nd/7th), so it can act as a death-inflicting (Maraka) significator")
    return "; ".join(parts) + "."


def nature_of(lagna_sign: int, planet: str) -> str:
    c = classify(lagna_sign)
    return c.get(planet, {}).get("nature", "Neutral")
