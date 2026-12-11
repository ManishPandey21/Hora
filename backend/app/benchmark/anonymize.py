"""Strict anti-leakage anonymiser for the blind prediction protocol.

The prediction LLM must never see anything that could reveal the subject's
identity: no name, no place, no latitude/longitude, and crucially NO calendar
dates or years (a frontier model can recognise a famous birth date and reverse-
engineer the person). Vimshottari dashas are therefore expressed purely as
AGE RANGES relative to birth.

`assert_no_leak` is a hard gate: it scans the serialised blind payload for any
4-digit year and for forbidden identity tokens, and raises if any are present.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

SIDEREAL_YEAR_DAYS = 365.2425


# --------------------------- date / age helpers ---------------------------- #
def _to_dt(x: Any) -> datetime:
    """Accept a datetime or an ISO string (date or datetime) and return a datetime."""
    if isinstance(x, datetime):
        return x
    s = str(x).replace("Z", "")
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return datetime.strptime(s[:10], "%Y-%m-%d")


def relative_age(target: Any, birth_dt: datetime) -> float:
    """Age in years (float) at `target` relative to `birth_dt`."""
    days = (_to_dt(target) - birth_dt).total_seconds() / 86400.0
    return round(days / SIDEREAL_YEAR_DAYS, 2)


def dashas_to_age_ranges(
    mahadashas: list[dict], birth_dt: datetime, max_age: float = 95.0
) -> list[dict]:
    """Convert MD->AD dasha periods into antardasha-level AGE ranges.

    Returns a list of {age_start, age_end, mahadasha, antardasha, label}, ordered
    in time, covering ages 0..max_age. No calendar dates survive.
    """
    out: list[dict] = []
    for md in mahadashas:
        antars = md.get("antardashas") or []
        if not antars:
            a0 = relative_age(md["start"], birth_dt)
            a1 = relative_age(md["end"], birth_dt)
            if a1 >= 0 and a0 <= max_age:
                out.append(_range(a0, a1, md["lord"], md["lord"], max_age))
            continue
        for ad in antars:
            a0 = relative_age(ad["start"], birth_dt)
            a1 = relative_age(ad["end"], birth_dt)
            if a1 < 0 or a0 > max_age:
                continue
            out.append(_range(a0, a1, md["lord"], ad["lord"], max_age))
    out.sort(key=lambda r: r["age_start"])
    return out


def _range(a0: float, a1: float, md: str, ad: str, max_age: float) -> dict:
    a0c = round(max(0.0, a0), 2)
    a1c = round(min(max_age, a1), 2)
    return {
        "age_start": a0c,
        "age_end": a1c,
        "mahadasha": md,
        "antardasha": ad,
        "label": f"Age {a0c:.1f}–{a1c:.1f}: {md} Mahadasha / {ad} Antardasha",
    }


# ----------------------------- blind payload ------------------------------- #
def _varga_block(k: dict, code: str) -> dict | None:
    v = (k.get("vargas") or {}).get(code)
    if not v:
        return None
    return {
        "lagna_sign": v.get("lagna_sign_name"),
        "planets": {name: p.get("sign") for name, p in (v.get("planets") or {}).items()},
    }


def build_blind_payload(kundali: dict, birth_dt: datetime, blind_id: str) -> dict:
    """Build the anonymised chart payload handed to the prediction LLM.

    Includes only non-identifying, pre-computed astrology: planetary positions,
    dignities, functional natures, yogas, D1/D9/D10/D7, and dashas as age ranges.
    Excludes name, place, lat/lon, birth date and every calendar year.
    """
    lagna = kundali["lagna"]
    planets = [
        {
            "planet": p["name"],
            "sign": p["sign"],
            "degree": p.get("dms"),
            "house": p["house"],
            "nakshatra": p.get("nakshatra"),
            "pada": p.get("pada"),
            "retrograde": p.get("retrograde", False),
            "combust": p.get("combust", False),
            "dignity": (p.get("dignity") or {}).get("status"),
        }
        for p in kundali["planets"]
        if p["name"] != "Ascendant"
    ]
    functional = {
        name: {
            "nature": f["nature"],
            "is_yogakaraka": f["is_yogakaraka"],
            "is_maraka": f["is_maraka"],
            "owns_houses": f["owned_houses"],
        }
        for name, f in (kundali.get("functional") or {}).items()
    }
    vargas = {}
    for code in ("D1", "D9", "D10", "D7"):
        block = _varga_block(kundali, code)
        if block:
            vargas[code] = block

    return {
        "blind_id": blind_id,
        "ayanamsa": kundali["meta"]["ayanamsa"],
        "houses": "whole-sign",
        "lagna": {
            "sign": lagna["sign"],
            "degree": lagna.get("dms"),
            "nakshatra": lagna.get("nakshatra"),
            "pada": lagna.get("pada"),
            "lord": lagna.get("lord"),
        },
        "moon_nakshatra": kundali["dasha"].get("moon_nakshatra"),
        "planets": planets,
        "house_lords": [
            {"house": h["house"], "sign": h["sign"], "lord": h["lord"]}
            for h in kundali.get("house_lords", [])
        ],
        "functional_nature": functional,
        "yogas": [
            {"name": y["name"], "planets": y.get("planets", []), "basis": y.get("basis", "")}
            for y in kundali.get("yogas", [])
            if y.get("present", True) and not y.get("dosha_cancelled")
        ],
        "vargas": vargas,
        "dasha_age_ranges": dashas_to_age_ranges(kundali["dasha"]["mahadashas"], birth_dt),
    }


# ------------------------------ leak gate ---------------------------------- #
_YEAR_RE = re.compile(r"\b(1[5-9]\d{2}|20\d{2})\b")


def leak_terms(name: str, place: str) -> list[str]:
    """Identity tokens (length >= 3) derived from the subject's name and place."""
    toks = re.split(r"[\s,().]+", f"{name} {place}".lower())
    return sorted({t for t in toks if len(t) >= 3})


def find_leaks(payload: dict, forbidden: list[str]) -> list[str]:
    """Return a list of leak findings (empty = clean)."""
    blob = json.dumps(payload, default=str).lower()
    findings: list[str] = []
    years = sorted(set(_YEAR_RE.findall(blob)))
    if years:
        findings.append(f"calendar year(s) present: {', '.join(years)}")
    for term in forbidden:
        if term in blob:
            findings.append(f"identity token present: '{term}'")
    return findings


def assert_no_leak(payload: dict, name: str = "", place: str = "") -> None:
    """Hard gate: raise if the blind payload leaks dates or identity tokens."""
    findings = find_leaks(payload, leak_terms(name, place) if (name or place) else [])
    if findings:
        raise AssertionError("Blind payload leaks identity/date info: " + "; ".join(findings))
