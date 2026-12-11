"""
Rule-based Parashara prediction layer.

Maps computed placements, dignities, yogas and the active dasha to classical
BPHS significations, organised by life area. This layer is deterministic and
always available; the LLM layer (frontend) synthesises *on top of* this JSON
and never recomputes any astronomy.
"""

from __future__ import annotations

from . import constants as C

# Compact significations used to phrase rule-based lines.
HOUSE_THEMES = {
    1: "self, body, vitality and overall disposition",
    2: "wealth, speech, family and sustenance",
    3: "courage, siblings, effort and communication",
    4: "home, mother, comfort and inner contentment",
    5: "intelligence, children, creativity and past merit",
    6: "health, service, debts, competition and adversaries",
    7: "marriage, partnership and public dealings",
    8: "longevity, transformation, inheritance and the hidden",
    9: "fortune, dharma, teachers and higher learning",
    10: "career, status, authority and public action",
    11: "gains, aspirations, networks and elder siblings",
    12: "loss, expenditure, foreign lands, liberation and sleep",
}

PLANET_KARAKA = {
    "Sun": "soul, father, authority and vitality",
    "Moon": "mind, mother, emotions and the public",
    "Mars": "energy, courage, siblings, property and conflict",
    "Mercury": "intellect, speech, commerce and analysis",
    "Jupiter": "wisdom, children, wealth, fortune and guidance",
    "Venus": "love, marriage, art, comfort and refinement",
    "Saturn": "discipline, labour, longevity, delay and endurance",
    "Rahu": "ambition, obsession, foreign and unconventional gains",
    "Ketu": "detachment, spirituality, loss and moksha",
}


def _ord(n: int) -> str:
    """Ordinal: 1->1st, 2->2nd, 3->3rd, 11->11th, 12->12th ..."""
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _find(planets, name):
    for p in planets:
        if p["name"] == name:
            return p
    return None


def _planets_in_house(planets, house):
    return [p["name"] for p in planets
            if p["name"] != "Ascendant" and p.get("house") == house]


def _lord_of_house(house_lords, house):
    for hl in house_lords:
        if hl["house"] == house:
            return hl["lord"]
    return None


def build_rule_based(k: dict) -> dict:
    planets = k["planets"]
    house_lords = k["house_lords"]
    lagna = k["lagna"]
    areas: dict[str, list[str]] = {}

    # --- Personality / Lagna -------------------------------------------------
    pers = []
    pers.append(
        f"The Lagna is {lagna['sign']} at {lagna['dms']} "
        f"({lagna['nakshatra']} pada {lagna['pada']}), lorded by {lagna['lord']}. "
        f"This colours the native's temperament and physical constitution."
    )
    lagnesh = lagna["lord"]
    lp = _find(planets, lagnesh)
    if lp:
        pers.append(
            f"The Lagna lord {lagnesh} sits in the {_ord(lp['house'])} house in {lp['sign']} "
            f"({_dignity_phrase(lp)}), directing the native's drive toward "
            f"{HOUSE_THEMES[lp['house']]}."
        )
    first = _planets_in_house(planets, 1)
    if first:
        pers.append(
            f"{_join(first)} occup{'ies' if len(first)==1 else 'y'} the 1st house, "
            "strongly imprinting the personality and appearance."
        )
    areas["Personality (Lagna)"] = pers

    # --- Career / 10th -------------------------------------------------------
    career = []
    tenth_lord = _lord_of_house(house_lords, 10)
    tl = _find(planets, tenth_lord)
    if tl:
        career.append(
            f"The 10th lord {tenth_lord} is in the {_ord(tl['house'])} house in {tl['sign']} "
            f"({_dignity_phrase(tl)}), shaping profession through "
            f"{HOUSE_THEMES[tl['house']]}."
        )
    tenth = _planets_in_house(planets, 10)
    if tenth:
        career.append(
            f"{_join(tenth)} in the 10th house act directly on career and public standing, "
            f"lending the themes of {_karakas(tenth)}."
        )
    else:
        career.append("No planet tenants the 10th house; career is read chiefly through "
                       "its lord and the karaka Saturn/Sun.")
    areas["Career (10th House)"] = career

    # --- Wealth / 2nd & 11th -------------------------------------------------
    wealth = []
    for h in (2, 11):
        lord = _lord_of_house(house_lords, h)
        lp2 = _find(planets, lord)
        if lp2:
            wealth.append(
                f"The {_ord(h)} lord {lord} is in the {_ord(lp2['house'])} house in {lp2['sign']} "
                f"({_dignity_phrase(lp2)})."
            )
        occ = _planets_in_house(planets, h)
        if occ:
            wealth.append(f"{_join(occ)} occupy the {_ord(h)} house ({HOUSE_THEMES[h]}).")
    jup = _find(planets, "Jupiter")
    if jup:
        wealth.append(f"Jupiter, karaka of wealth, is in the {_ord(jup['house'])} house in "
                      f"{jup['sign']} ({_dignity_phrase(jup)}).")
    areas["Wealth (2nd & 11th)"] = wealth

    # --- Relationships / 7th & D9 -------------------------------------------
    rel = []
    seventh_lord = _lord_of_house(house_lords, 7)
    sl = _find(planets, seventh_lord)
    if sl:
        rel.append(
            f"The 7th lord {seventh_lord} is in the {_ord(sl['house'])} house in {sl['sign']} "
            f"({_dignity_phrase(sl)}), describing the partner and partnership."
        )
    seventh = _planets_in_house(planets, 7)
    if seventh:
        rel.append(f"{_join(seventh)} in the 7th house strongly influence marriage "
                   f"({_karakas(seventh)}).")
    ven = _find(planets, "Venus")
    if ven:
        rel.append(f"Venus, karaka of marriage, is in the {_ord(ven['house'])} house in "
                   f"{ven['sign']} ({_dignity_phrase(ven)}); the Navamsha (D9) refines "
                   "all marriage judgements and should be read alongside.")
    mangal = next((y for y in k["yogas"] if y["name"].startswith("Mangal")), None)
    if mangal and mangal["present"] and not mangal.get("dosha_cancelled"):
        rel.append("Note: " + mangal["basis"])
    areas["Relationships (7th & D9)"] = rel

    # --- Current Dasha effects ----------------------------------------------
    dasha_lines = []
    act = k["dasha"]["active"]
    md, ad, pd = act["mahadasha"], act["antardasha"], act["pratyantardasha"]
    if md:
        mdp = _find(planets, md)
        where = f"in the {_ord(mdp['house'])} house in {mdp['sign']} ({_dignity_phrase(mdp)})" if mdp else ""
        dasha_lines.append(
            f"The native currently runs the {md} Mahadasha. {md} {where} governs "
            f"{PLANET_KARAKA.get(md,'its significations')}, so its house and dignity set "
            "the dominant life theme of this period."
        )
    if ad:
        dasha_lines.append(
            f"Within it runs the {ad} Antardasha, modulating the Mahadasha toward "
            f"{PLANET_KARAKA.get(ad,'its themes')}."
        )
    if pd:
        dasha_lines.append(f"The finer {pd} Pratyantardasha is active now.")
    areas["Current Dasha Effects"] = dasha_lines

    return {
        "layer": "rule-based",
        "areas": areas,
        "summary": _summary(k),
    }


def _summary(k: dict) -> str:
    present = [y["name"] for y in k["yogas"] if y.get("present") and not y.get("dosha_cancelled")]
    yoga_txt = ("Notable combinations: " + ", ".join(present) + ". ") if present else ""
    act = k["dasha"]["active"]
    dasha_txt = (f"Active period: {act['mahadasha']} Mahadasha"
                 + (f" / {act['antardasha']} Antardasha" if act.get("antardasha") else "")
                 + ". ") if act.get("mahadasha") else ""
    return (f"Lagna {k['lagna']['sign']} ({k['lagna']['lord']} lord). " + yoga_txt + dasha_txt)


def _dignity_phrase(p: dict) -> str:
    d = p.get("dignity", {})
    status = d.get("status", "")
    extra = []
    if p.get("retrograde"):
        extra.append("retrograde")
    if p.get("combust"):
        extra.append("combust")
    s = status
    if extra:
        s += ", " + " & ".join(extra)
    return s or "neutral"


def _karakas(names: list[str]) -> str:
    return "; ".join(f"{n}: {PLANET_KARAKA.get(n,'')}" for n in names)


def _join(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]
