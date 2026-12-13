"""Shared date arithmetic for the two-level dasha systems (Yogini, Ashtottari, Chara)."""

from __future__ import annotations

from datetime import datetime, timedelta

from . import constants as C


def add_years(dt: datetime, years: float) -> datetime:
    return dt + timedelta(days=years * C.SIDEREAL_YEAR_DAYS)


def iso(dt: datetime) -> str:
    return dt.isoformat() + "Z"


def build(plan: list[tuple[str, float, list[tuple[str, float]]]], start: datetime, asof: datetime,
          extra=lambda lord: {}) -> tuple[list[dict], dict]:
    """Dated Mahadasha/Antardasha nodes from (md_lord, md_years, [(ad_lord, ad_years)]).

    Returns (mahadashas, active) where active = {"mahadasha", "antardasha"}.
    """
    mds: list[dict] = []
    active = {"mahadasha": None, "antardasha": None}
    cursor = start
    for md_lord, md_years, antars in plan:
        md_end = add_years(cursor, md_years)
        md_active = cursor <= asof < md_end
        ads, a_cur = [], cursor
        for ad_lord, ad_years in antars:
            a_end = add_years(a_cur, ad_years)
            a_active = md_active and a_cur <= asof < a_end
            ads.append({"lord": ad_lord, **extra(ad_lord), "level": "Antardasha", "years": round(ad_years, 4),
                        "start": iso(a_cur), "end": iso(a_end), "active": a_active})
            if a_active:
                active["antardasha"] = ad_lord
            a_cur = a_end
        if ads:                       # keep the edges exact despite float sums
            ads[-1]["end"] = iso(md_end)
        mds.append({"lord": md_lord, **extra(md_lord), "level": "Mahadasha", "years": round(md_years, 4),
                    "start": iso(cursor), "end": iso(md_end), "active": md_active,
                    "antardashas": ads})
        if md_active:
            active["mahadasha"] = md_lord
        cursor = md_end
    return mds, active
