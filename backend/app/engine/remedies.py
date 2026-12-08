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

# Per-planet classical remedy reference.
REMEDY_DATA: dict[str, dict] = {
    "Sun": {
        "deity": "Surya / Lord Rama",
        "beej_mantra": "Om Hraam Hreem Hraum Sah Suryaya Namah",
        "when": "Sunday at sunrise, facing east (108 times)",
        "gemstone": "Ruby (Manikya)", "metal": "Gold or copper",
        "finger": "Ring finger", "day": "Sunday morning",
        "daana": "wheat, jaggery, copper, red sandalwood",
    },
    "Moon": {
        "deity": "Chandra / Parvati (Gauri)",
        "beej_mantra": "Om Shraam Shreem Shraum Sah Chandraya Namah",
        "when": "Monday evening (108 times)",
        "gemstone": "Natural Pearl (Moti)", "metal": "Silver",
        "finger": "Little finger", "day": "Monday evening",
        "daana": "rice, milk, white cloth, silver",
    },
    "Mars": {
        "deity": "Mangala / Hanuman / Kartikeya",
        "beej_mantra": "Om Kraam Kreem Kraum Sah Bhaumaya Namah",
        "when": "Tuesday at sunrise (108 times)",
        "gemstone": "Red Coral (Moonga)", "metal": "Gold or copper",
        "finger": "Ring finger", "day": "Tuesday morning",
        "daana": "red lentils (masoor), jaggery, red cloth, copper",
    },
    "Mercury": {
        "deity": "Budha / Vishnu",
        "beej_mantra": "Om Braam Breem Braum Sah Budhaya Namah",
        "when": "Wednesday at sunrise (108 times)",
        "gemstone": "Emerald (Panna)", "metal": "Gold",
        "finger": "Little finger", "day": "Wednesday morning",
        "daana": "green gram (moong), green cloth, bronze",
    },
    "Jupiter": {
        "deity": "Brihaspati / Vishnu (Dakshinamurti)",
        "beej_mantra": "Om Graam Greem Graum Sah Gurave Namah",
        "when": "Thursday at sunrise (108 times)",
        "gemstone": "Yellow Sapphire (Pukhraj)", "metal": "Gold",
        "finger": "Index finger", "day": "Thursday morning",
        "daana": "turmeric, chana dal, gold, yellow cloth, books",
    },
    "Venus": {
        "deity": "Shukra / Lakshmi",
        "beej_mantra": "Om Draam Dreem Draum Sah Shukraya Namah",
        "when": "Friday at sunrise (108 times)",
        "gemstone": "Diamond (Heera) or White Sapphire", "metal": "Silver or platinum",
        "finger": "Middle or ring finger", "day": "Friday morning",
        "daana": "white cloth, sugar, curd, perfume, silver",
    },
    "Saturn": {
        "deity": "Shani / Hanuman / Bhairava",
        "beej_mantra": "Om Praam Preem Praum Sah Shanaischaraya Namah",
        "when": "Saturday at sunset (108 times)",
        "gemstone": "Blue Sapphire (Neelam)", "metal": "Iron or silver",
        "finger": "Middle finger", "day": "Saturday evening",
        "daana": "black sesame (til), iron, mustard oil, black cloth, urad dal",
    },
    "Rahu": {
        "deity": "Rahu / Durga",
        "beej_mantra": "Om Bhraam Bhreem Bhraum Sah Rahave Namah",
        "when": "Saturday at night (108 times)",
        "gemstone": "Hessonite (Gomed)", "metal": "Silver or ashtadhatu",
        "finger": "Middle finger", "day": "Saturday",
        "daana": "black/blue items, coconut, mustard, blanket",
    },
    "Ketu": {
        "deity": "Ketu / Ganesha",
        "beej_mantra": "Om Sraam Sreem Sraum Sah Ketave Namah",
        "when": "Tuesday at night (108 times)",
        "gemstone": "Cat's Eye (Lehsunia)", "metal": "Silver or ashtadhatu",
        "finger": "Middle finger", "day": "Tuesday/Thursday",
        "daana": "multi-coloured blanket, sesame, coconut, dog feeding",
    },
}

_AFFLICTED_DIGNITY = {"Debilitated", "Enemy's Sign", "Great Enemy's Sign"}
_DUSTHANA = {6, 8, 12}


def _planet_map(kundali: dict) -> dict[str, dict]:
    return {p["name"]: p for p in kundali["planets"] if p["name"] != "Ascendant"}


def _is_afflicted(p: dict) -> list[str]:
    reasons = []
    dig = (p.get("dignity") or {}).get("status", "")
    if dig in _AFFLICTED_DIGNITY:
        reasons.append(dig.lower())
    if p.get("combust"):
        reasons.append("combust")
    if p.get("house") in _DUSTHANA:
        reasons.append(f"placed in the {p['house']}th (dusthana) house")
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
        data = REMEDY_DATA[planet]
        benefic = fn["nature"] in ("Benefic", "Yogakaraka")

        # --- Mantras ---
        if afflictions and benefic:
            mantras.append({
                "planet": planet, "deity": data["deity"],
                "beej_mantra": data["beej_mantra"], "when": data["when"],
                "purpose": "strengthen",
                "reason": f"{planet} is a functional {fn['nature'].lower()} for {kundali['lagna']['sign']} "
                          f"Lagna but is weak ({', '.join(afflictions)}); chanting strengthens it.",
            })
        elif afflictions and fn["nature"] == "Malefic":
            mantras.append({
                "planet": planet, "deity": data["deity"],
                "beej_mantra": data["beej_mantra"], "when": data["when"],
                "purpose": "pacify",
                "reason": f"{planet} is a functional malefic and is afflicted ({', '.join(afflictions)}); "
                          "its mantra is chanted to pacify, not empower.",
            })

        # --- Daana (charity) --- for malefics and afflicted dusthana placements
        if fn["nature"] == "Malefic" or (p.get("house") in _DUSTHANA):
            daana.append({
                "planet": planet, "items": data["daana"], "day": data["day"],
                "reason": f"Donating {planet}'s significations helps reduce the difficulty "
                          f"it signifies ({fn['nature'].lower()}"
                          + (f", {p['house']}th-house placement" if p.get("house") in _DUSTHANA else "")
                          + ").",
            })

        # --- Gemstones ---
        if benefic:
            priority = fn["is_yogakaraka"] or planet == lagna_lord or (set(fn["owned_houses"]) & {5, 9})
            gem_recommended.append({
                "planet": planet, "stone": data["gemstone"], "metal": data["metal"],
                "finger": data["finger"], "day": data["day"],
                "priority": bool(priority),
                "reason": ("Yogakaraka — the single most beneficial stone for this Lagna."
                           if fn["is_yogakaraka"] else
                           f"{planet} is a functional benefic"
                           + (" and the Lagna lord" if planet == lagna_lord else "")
                           + "; its gem supports vitality and the houses it rules."),
            })
        else:
            gem_cautions.append({
                "planet": planet, "stone": data["gemstone"],
                "reason": f"{planet} is a functional {fn['nature'].lower()}"
                          + (" and a maraka" if fn["is_maraka"] else "")
                          + f" for {kundali['lagna']['sign']} Lagna — wearing its gemstone is "
                          "classically discouraged as it can amplify malefic results.",
            })

    # Sort recommended gems: priority first.
    gem_recommended.sort(key=lambda g: (not g["priority"], g["planet"]))

    notes.append(
        "Gemstones should be assessed with a qualified astrologer before wearing; "
        "a stone is energised (abhimantrit) and worn on its planetary day/hora."
    )
    notes.append(
        "Remedies are traditional and optional, intended to harmonise, not to guarantee outcomes."
    )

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
