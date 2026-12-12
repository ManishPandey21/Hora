"""
BPHS remedies (Upayas): reference data + a deterministic rule-based builder.

Gemstones are recommended ONLY for functional benefics and explicitly cautioned
against for functional malefics / marakas. Mantra and daana recommendations are
driven by affliction (debility, combustion, enemy sign, dusthana placement).

The LLM layer (frontend) synthesises prose from this structure; it never
recomputes the classification.
"""

from __future__ import annotations

from . import functional
from ..i18n import t, planet as P, sign as S

# Per-planet classical remedy reference (text in the message catalogue).
_REMEDY_FIELDS = ('deity', 'beej_mantra', 'when', 'gemstone', 'metal', 'finger', 'day', 'daana')


def remedy_data(planet: str) -> dict:
    return {f: t(f"remedy.{planet}.{f}") for f in _REMEDY_FIELDS}


_AFFLICTED_DIGNITY = {"Debilitated", "Enemy's Sign", "Great Enemy's Sign"}
_DUSTHANA = {6, 8, 12}


def _planet_map(kundali: dict) -> dict[str, dict]:
    return {p["name"]: p for p in kundali["planets"] if p["name"] != "Ascendant"}


def _is_afflicted(p: dict) -> list[str]:
    reasons = []
    dig = (p.get("dignity") or {}).get("status", "")
    if dig in _AFFLICTED_DIGNITY:
        reasons.append(t("rem.afflict." + dig.lower().replace("'s sign", "").replace(" ", "_")))
    if p.get("combust"):
        reasons.append(t("pred.combust"))
    if p.get("house") in _DUSTHANA:
        reasons.append(t("rem.afflict.dusthana", house=p['house']))
    return reasons


def build_remedies(kundali: dict) -> dict:
    lagna_sign = kundali["lagna"]["sign_index"]
    lagna_lord = kundali["lagna"]["lord"]
    func = functional.classify(lagna_sign)
    pmap = _planet_map(kundali)

    mantras: list[dict] = []
    daana: list[dict] = []
    gem_recommended: list[dict] = []
    gem_cautions: list[dict] = []
    notes: list[str] = []

    for planet in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        fn = func[planet]
        p = pmap.get(planet, {})
        afflictions = _is_afflicted(p)
        data = remedy_data(planet)
        benefic = fn["nature"] in ("Benefic", "Yogakaraka")

        # --- Mantras ---
        if afflictions and benefic:
            mantras.append({
                "planet": planet, "deity": data["deity"],
                "beej_mantra": data["beej_mantra"], "when": data["when"],
                "purpose": "strengthen",
                "reason": t("rem.mantra.strengthen", planet=P(planet), nature=t(f"rem.nature.{fn['nature']}"),
                            sign=S(kundali['lagna']['sign']), afflictions=", ".join(afflictions)),
            })
        elif afflictions and fn["nature"] == "Malefic":
            mantras.append({
                "planet": planet, "deity": data["deity"],
                "beej_mantra": data["beej_mantra"], "when": data["when"],
                "purpose": "pacify",
                "reason": t("rem.mantra.pacify", planet=P(planet), afflictions=", ".join(afflictions)),
            })

        # --- Daana (charity) --- for malefics and afflicted dusthana placements
        if fn["nature"] == "Malefic" or (p.get("house") in _DUSTHANA):
            daana.append({
                "planet": planet, "items": data["daana"], "day": data["day"],
                "reason": t("rem.daana", planet=P(planet), nature=t(f"rem.nature.{fn['nature']}"),
                            placement=(t("rem.daana.placement", house=p['house'])
                                       if p.get("house") in _DUSTHANA else "")),
            })

        # --- Gemstones ---
        if benefic:
            priority = fn["is_yogakaraka"] or planet == lagna_lord or (set(fn["owned_houses"]) & {5, 9})
            gem_recommended.append({
                "planet": planet, "stone": data["gemstone"], "metal": data["metal"],
                "finger": data["finger"], "day": data["day"],
                "priority": bool(priority),
                "reason": (t("rem.gem.yk") if fn["is_yogakaraka"] else
                           t("rem.gem.benefic", planet=P(planet),
                             lagna_lord=t("rem.gem.lagna_lord") if planet == lagna_lord else "")),
            })
        else:
            gem_cautions.append({
                "planet": planet, "stone": data["gemstone"],
                "reason": t("rem.gem.caution", planet=P(planet), nature=t(f"rem.nature.{fn['nature']}"),
                            maraka=t("rem.gem.maraka") if fn["is_maraka"] else "",
                            sign=S(kundali['lagna']['sign'])),
            })

    # Sort recommended gems: priority first.
    gem_recommended.sort(key=lambda g: (not g["priority"], g["planet"]))

    notes.append(t("rem.note.gems"))
    notes.append(t("rem.note.optional"))

    return {
        "layer": "rule-based",
        "lagna": kundali["lagna"]["sign"],
        "lagna_lord": lagna_lord,
        "functional": func,
        "mantras": mantras,
        "daana": daana,
        "gemstones": {"recommended": gem_recommended, "cautions": gem_cautions},
        "notes": notes,
    }
