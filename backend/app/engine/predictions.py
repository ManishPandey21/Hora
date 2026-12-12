"""
Rule-based Parashara prediction layer.

Maps computed placements, dignities, yogas and the active dasha to classical
BPHS significations, organised by life area. This layer is deterministic and
always available; the LLM layer (frontend) synthesises *on top of* this JSON
and never recomputes any astronomy.
"""

from __future__ import annotations

from . import constants as C
from ..i18n import t, term, ordinal, yoga_term, planet as P, sign as S



def _theme(h: int) -> str:
    return t(f"house.theme.{h}")


def _karaka(n: str, fallback_key: str) -> str:
    try:
        return t(f"planet.karaka.{n}")
    except KeyError:
        return t(fallback_key)


_ord = ordinal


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
        t("pred.lagna", sign=S(lagna['sign']), dms=lagna['dms'], nak=term("nakshatra", lagna['nakshatra']),
          pada=lagna['pada'], lord=P(lagna['lord']))
    )
    lagnesh = lagna["lord"]
    lp = _find(planets, lagnesh)
    if lp:
        pers.append(
            t("pred.lagna_lord", lord=P(lagnesh), house=_ord(lp['house']), sign=S(lp['sign']),
              dignity=_dignity_phrase(lp), theme=_theme(lp['house']))
        )
    first = _planets_in_house(planets, 1)
    if first:
        pers.append(
            t("pred.first_one" if len(first) == 1 else "pred.first_many", planets=_join(first))
        )
    areas[t("pred.area.personality")] = pers

    # --- Career / 10th -------------------------------------------------------
    career = []
    tenth_lord = _lord_of_house(house_lords, 10)
    tl = _find(planets, tenth_lord)
    if tl:
        career.append(
            t("pred.tenth_lord", lord=P(tenth_lord), house=_ord(tl['house']), sign=S(tl['sign']),
              dignity=_dignity_phrase(tl), theme=_theme(tl['house']))
        )
    tenth = _planets_in_house(planets, 10)
    if tenth:
        career.append(
            t("pred.tenth_occ", planets=_join(tenth), karakas=_karakas(tenth))
        )
    else:
        career.append(t("pred.tenth_empty"))
    areas[t("pred.area.career")] = career

    # --- Wealth / 2nd & 11th -------------------------------------------------
    wealth = []
    for h in (2, 11):
        lord = _lord_of_house(house_lords, h)
        lp2 = _find(planets, lord)
        if lp2:
            wealth.append(
                t("pred.house_lord", h=_ord(h), lord=P(lord), house=_ord(lp2['house']),
                  sign=S(lp2['sign']), dignity=_dignity_phrase(lp2))
            )
        occ = _planets_in_house(planets, h)
        if occ:
            wealth.append(t("pred.house_occ", planets=_join(occ), h=_ord(h), theme=_theme(h)))
    jup = _find(planets, "Jupiter")
    if jup:
        wealth.append(t("pred.jupiter", house=_ord(jup['house']), sign=S(jup['sign']),
                        dignity=_dignity_phrase(jup)))
    areas[t("pred.area.wealth")] = wealth

    # --- Relationships / 7th & D9 -------------------------------------------
    rel = []
    seventh_lord = _lord_of_house(house_lords, 7)
    sl = _find(planets, seventh_lord)
    if sl:
        rel.append(
            t("pred.seventh_lord", lord=P(seventh_lord), house=_ord(sl['house']), sign=S(sl['sign']),
              dignity=_dignity_phrase(sl))
        )
    seventh = _planets_in_house(planets, 7)
    if seventh:
        rel.append(t("pred.seventh_occ", planets=_join(seventh), karakas=_karakas(seventh)))
    ven = _find(planets, "Venus")
    if ven:
        rel.append(t("pred.venus", house=_ord(ven['house']), sign=S(ven['sign']),
                     dignity=_dignity_phrase(ven)))
    mangal = next((y for y in k["yogas"] if y["name"].startswith("Mangal")), None)
    if mangal and mangal["present"] and not mangal.get("dosha_cancelled"):
        rel.append(t("pred.note") + mangal["basis"])
    areas[t("pred.area.relationships")] = rel

    # --- Current Dasha effects ----------------------------------------------
    dasha_lines = []
    act = k["dasha"]["active"]
    md, ad, pd = act["mahadasha"], act["antardasha"], act["pratyantardasha"]
    if md:
        mdp = _find(planets, md)
        where = (t("pred.where", house=_ord(mdp['house']), sign=S(mdp['sign']), dignity=_dignity_phrase(mdp))
                 if mdp else "")
        dasha_lines.append(
            t("pred.md", md=P(md), where=where, karaka=_karaka(md, "pred.its_significations"))
        )
    if ad:
        dasha_lines.append(
            t("pred.ad", ad=P(ad), karaka=_karaka(ad, "pred.its_themes"))
        )
    if pd:
        dasha_lines.append(t("pred.pd", pd=P(pd)))
    areas[t("pred.area.dasha")] = dasha_lines

    return {
        "layer": "rule-based",
        "areas": areas,
        "summary": _summary(k),
    }


def _summary(k: dict) -> str:
    present = [yoga_term(y["name"]) for y in k["yogas"] if y.get("present") and not y.get("dosha_cancelled")]
    yoga_txt = t("pred.sum.yogas", yogas=", ".join(present)) if present else ""
    act = k["dasha"]["active"]
    dasha_txt = (t("pred.sum.md", md=P(act['mahadasha']))
                 + (t("pred.sum.ad", ad=P(act['antardasha'])) if act.get("antardasha") else "")
                 + t("pred.sum.end")) if act.get("mahadasha") else ""
    return t("pred.sum.lagna", sign=S(k['lagna']['sign']), lord=P(k['lagna']['lord'])) + yoga_txt + dasha_txt


def _dignity_phrase(p: dict) -> str:
    d = p.get("dignity", {})
    status = d.get("status", "")
    extra = []
    if p.get("retrograde"):
        extra.append(t("pred.retrograde"))
    if p.get("combust"):
        extra.append(t("pred.combust"))
    s = term("dignity", status) if status else status
    if extra:
        s += ", " + t("common.amp").join(extra)
    return s or t("pred.neutral")


def _karakas(names: list[str]) -> str:
    return "; ".join(f"{P(n)}: {_karaka(n, 'common.empty')}" for n in names)


def _join(items: list[str]) -> str:
    items = [P(i) for i in items]
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + t("common.and") + items[-1]
