"""
Vimshottari Dasha (120-year system) keyed on the Moon's nakshatra longitude.

Produces a full MahaDasha -> AntarDasha -> PratyantarDasha tree with absolute
dates, and marks the period active at a reference instant.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import constants as C

_YEAR_DAYS = C.SIDEREAL_YEAR_DAYS
_ORDER = C.VIMSHOTTARI_ORDER
_YEARS = C.VIMSHOTTARI_YEARS


def _add_years(dt: datetime, years: float) -> datetime:
    return dt + timedelta(days=years * _YEAR_DAYS)


def _sequence_from(lord: str) -> list[str]:
    i = _ORDER.index(lord)
    return _ORDER[i:] + _ORDER[:i]


def _dasha_origin(moon_longitude: float, birth_dt_utc: datetime):
    """Return (start_lord, balance_years, first_md_start) shared by all builders."""
    nak_span = C.ANGULAR["nak_span"]
    nak_index = int((moon_longitude % 360.0) // nak_span) % 27
    start_lord = C.nakshatra_lord(nak_index)

    pos_in_nak = (moon_longitude % 360.0) - nak_index * nak_span
    balance_years = (1.0 - pos_in_nak / nak_span) * _YEARS[start_lord]
    # The dasha running at birth began before birth; back-date its start.
    first_start = _add_years(birth_dt_utc, -(_YEARS[start_lord] - balance_years))
    return nak_index, start_lord, balance_years, first_start


def maha_antar_at(moon_longitude: float, birth_dt_utc: datetime, when: datetime) -> dict:
    """Lightweight: the Mahadasha and Antardasha lords active at `when`.

    Used by rectification to correlate event dates with dasha lords without
    building the full tree. Returns {"mahadasha": lord|None, "antardasha": lord|None}.
    """
    _, start_lord, _, first_start = _dasha_origin(moon_longitude, birth_dt_utc)
    cursor = first_start
    for md_lord in _sequence_from(start_lord):
        md_years = _YEARS[md_lord]
        md_end = _add_years(cursor, md_years)
        if cursor <= when < md_end:
            ad_cursor = cursor
            for ad_lord in _sequence_from(md_lord):
                ad_years = md_years * _YEARS[ad_lord] / C.VIMSHOTTARI_TOTAL
                ad_end = _add_years(ad_cursor, ad_years)
                if ad_cursor <= when < ad_end:
                    return {"mahadasha": md_lord, "antardasha": ad_lord}
                ad_cursor = ad_end
            return {"mahadasha": md_lord, "antardasha": None}
        cursor = md_end
    return {"mahadasha": None, "antardasha": None}


def compute_vimshottari(
    moon_longitude: float,
    birth_dt_utc: datetime,
    asof_utc: datetime | None = None,
    include_pratyantar: bool = True,
) -> dict:
    asof = asof_utc or datetime.now(timezone.utc).replace(tzinfo=None)

    nak_index, start_lord, balance_years, first_start = _dasha_origin(
        moon_longitude, birth_dt_utc
    )

    maha_list: list[dict] = []
    cursor = first_start
    lords = _sequence_from(start_lord)

    # One full cycle of 9 mahadashas covers 120 years -> a complete lifetime map.
    for md_lord in lords:
        md_years = _YEARS[md_lord]
        md_start = cursor
        md_end = _add_years(md_start, md_years)
        maha_list.append(_build_maha(md_lord, md_years, md_start, md_end, asof, include_pratyantar))
        cursor = md_end

    # Trim the portion of the first mahadasha that precedes birth from display
    # by flagging it; keep full node for proportionality integrity.
    active_path = _active_path(maha_list)

    return {
        "system": "Vimshottari",
        "moon_nakshatra": C.NAKSHATRAS[nak_index],
        "moon_nakshatra_index": nak_index,
        "start_lord": start_lord,
        "balance_years": round(balance_years, 4),
        "birth": birth_dt_utc.isoformat() + "Z",
        "asof": asof.isoformat() + "Z",
        "mahadashas": maha_list,
        "active": active_path,
    }


def _build_maha(lord, md_years, start, end, asof, include_pratyantar=True) -> dict:
    antars = _build_antars(lord, md_years, start, asof, include_pratyantar)
    return {
        "lord": lord,
        "level": "Mahadasha",
        "years": md_years,
        "start": start.isoformat() + "Z",
        "end": end.isoformat() + "Z",
        "active": start <= asof < end,
        "antardashas": antars,
    }


def _build_antars(md_lord, md_years, md_start, asof, include_pratyantar=True) -> list[dict]:
    out: list[dict] = []
    cursor = md_start
    for ad_lord in _sequence_from(md_lord):
        ad_years = md_years * _YEARS[ad_lord] / C.VIMSHOTTARI_TOTAL
        ad_start = cursor
        ad_end = _add_years(ad_start, ad_years)
        node = {
            "lord": ad_lord,
            "level": "Antardasha",
            "years": round(ad_years, 4),
            "start": ad_start.isoformat() + "Z",
            "end": ad_end.isoformat() + "Z",
            "active": ad_start <= asof < ad_end,
        }
        if include_pratyantar:
            node["pratyantardashas"] = _build_pratyantars(ad_lord, ad_years, ad_start, asof)
        out.append(node)
        cursor = ad_end
    return out


def _build_pratyantars(ad_lord, ad_years, ad_start, asof) -> list[dict]:
    out: list[dict] = []
    cursor = ad_start
    for pd_lord in _sequence_from(ad_lord):
        pd_years = ad_years * _YEARS[pd_lord] / C.VIMSHOTTARI_TOTAL
        pd_start = cursor
        pd_end = _add_years(pd_start, pd_years)
        out.append({
            "lord": pd_lord,
            "level": "Pratyantardasha",
            "years": round(pd_years, 5),
            "start": pd_start.isoformat() + "Z",
            "end": pd_end.isoformat() + "Z",
            "active": pd_start <= asof < pd_end,
        })
        cursor = pd_end
    return out


def _active_path(maha_list: list[dict]) -> dict:
    path = {"mahadasha": None, "antardasha": None, "pratyantardasha": None}
    for md in maha_list:
        if md["active"]:
            path["mahadasha"] = md["lord"]
            for ad in md["antardashas"]:
                if ad["active"]:
                    path["antardasha"] = ad["lord"]
                    for pd in ad.get("pratyantardashas", []):
                        if pd["active"]:
                            path["pratyantardasha"] = pd["lord"]
            break
    return path
