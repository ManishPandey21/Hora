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


def compute_vimshottari(
    moon_longitude: float,
    birth_dt_utc: datetime,
    asof_utc: datetime | None = None,
) -> dict:
    asof = asof_utc or datetime.now(timezone.utc).replace(tzinfo=None)

    nak_span = C.ANGULAR["nak_span"]
    nak_index = int((moon_longitude % 360.0) // nak_span) % 27
    start_lord = C.nakshatra_lord(nak_index)

    pos_in_nak = (moon_longitude % 360.0) - nak_index * nak_span
    fraction_elapsed = pos_in_nak / nak_span
    balance_fraction = 1.0 - fraction_elapsed
    balance_years = balance_fraction * _YEARS[start_lord]

    # The dasha that was running at birth began before birth; back-date its
    # start so the balance aligns with the birth instant.
    first_start = _add_years(birth_dt_utc, -(_YEARS[start_lord] - balance_years))

    maha_list: list[dict] = []
    cursor = first_start
    lords = _sequence_from(start_lord)

    # One full cycle of 9 mahadashas covers 120 years -> a complete lifetime map.
    for md_lord in lords:
        md_years = _YEARS[md_lord]
        md_start = cursor
        md_end = _add_years(md_start, md_years)
        maha_list.append(_build_maha(md_lord, md_years, md_start, md_end, asof))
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


def _build_maha(lord, md_years, start, end, asof) -> dict:
    antars = _build_antars(lord, md_years, start, asof)
    return {
        "lord": lord,
        "level": "Mahadasha",
        "years": md_years,
        "start": start.isoformat() + "Z",
        "end": end.isoformat() + "Z",
        "active": start <= asof < end,
        "antardashas": antars,
    }


def _build_antars(md_lord, md_years, md_start, asof) -> list[dict]:
    out: list[dict] = []
    cursor = md_start
    for ad_lord in _sequence_from(md_lord):
        ad_years = md_years * _YEARS[ad_lord] / C.VIMSHOTTARI_TOTAL
        ad_start = cursor
        ad_end = _add_years(ad_start, ad_years)
        out.append({
            "lord": ad_lord,
            "level": "Antardasha",
            "years": round(ad_years, 4),
            "start": ad_start.isoformat() + "Z",
            "end": ad_end.isoformat() + "Z",
            "active": ad_start <= asof < ad_end,
            "pratyantardashas": _build_pratyantars(ad_lord, ad_years, ad_start, asof),
        })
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
                    for pd in ad["pratyantardashas"]:
                        if pd["active"]:
                            path["pratyantardasha"] = pd["lord"]
            break
    return path
