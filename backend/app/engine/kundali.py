"""
Orchestrator: assembles the complete Kundali JSON consumed by the frontend
and (verbatim, never recomputed) by the LLM prediction layer.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import constants as C
from . import specialized
from . import kp_engine
from . import birthzone
from . import bnn, core, dignity, vargas, dasha, yogini, ashtottari, chara, kalachakra, yogas, functional, aspects, shadbala, ashtakavarga, varshaphal, gochar, jaimini, yoga_assess


def build_kundali(*, timezone_name: str | None = None, **kw) -> dict:
    """Build the chart with every calendar date in the birth place's zone
    (see birthzone.py); ``meta.timezone`` names the zone used, or is None for
    the fixed ``tz_offset_hours``."""
    zone = birthzone.resolve(kw["tz_offset_hours"], timezone_name, kw["birth_dt_utc"])
    with birthzone.use(zone):
        out = _build_kundali(**kw)
    out["meta"]["timezone"] = zone.name
    return out


def _build_kundali(
    *,
    name: str,
    birth_dt_utc: datetime,
    lat: float,
    lon: float,
    tz_offset_hours: float,
    place_label: str,
    ayanamsa: str = "lahiri",
    node_type: str = "true",
    varga_list: list[str] | None = None,
    asof_utc: datetime | None = None,
    include_pratyantar: bool = True,
    include_transits: bool = True,
) -> dict:
    core.set_ayanamsa(ayanamsa)

    ut_hour = (
        birth_dt_utc.hour
        + birth_dt_utc.minute / 60.0
        + birth_dt_utc.second / 3600.0
    )
    jd = core.julian_day_ut(
        birth_dt_utc.year, birth_dt_utc.month, birth_dt_utc.day, ut_hour
    )

    positions = core.compute_planets(jd, node_type=node_type)
    ascendant = core.compute_ascendant(jd, lat, lon)
    core.assign_houses(positions, ascendant.sign_index)

    panchadha = dignity.panchadha_relations(positions)

    planets_json = []
    all_for_dignity = {"Ascendant": ascendant, **positions}
    for name_p in ["Ascendant"] + C.PLANETS:
        p = all_for_dignity[name_p]
        entry = {
            "name": name_p,
            "longitude": round(p.longitude, 6),
            "sign": p.sign,
            "sign_index": p.sign_index,
            "degree": round(p.deg_in_sign, 4),
            "dms": _to_dms(p.deg_in_sign),
            "nakshatra": p.nakshatra,
            "nakshatra_index": p.nak_index,
            "pada": p.nak_pada,
            "house": p.house,
            "retrograde": p.retrograde,
            "combust": p.combust,
            "speed": round(p.speed, 5),
        }
        if name_p != "Ascendant":
            dig = dignity.sign_dignity(name_p, p, panchadha)
            entry["dignity"] = dig
            d9 = vargas.d9_navamsa_sign(p.longitude)
            entry["d9_sign"] = C.SIGNS[d9]
            entry["d9_dignity"] = dignity.varga_sign_dignity(name_p, d9)
            entry["vargottama"] = d9 == p.sign_index
            entry["pushkara_navamsha"] = vargas.is_pushkara_navamsha(p.longitude)
        planets_json.append(entry)

    varga_charts = vargas.build_all_vargas(positions, ascendant, varga_list)

    vim = dasha.compute_vimshottari(
        positions["Moon"].longitude, birth_dt_utc, asof_utc,
        include_pratyantar=include_pratyantar,
    )

    detected_yogas = yogas.detect_all_yogas(positions, ascendant.sign_index)
    functional_nature = functional.classify(ascendant.sign_index)
    graha_drishti = aspects.compute_aspects(positions, ascendant.sign_index)
    mc = core.compute_mc(jd, lat, lon)
    shad = shadbala.compute_shadbala(
        jd, lat, lon, tz_offset_hours, positions, ascendant.longitude, mc, panchadha,
    )
    bhava = shadbala.compute_bhava_bala(positions, ascendant.longitude, mc, shad)
    av = ashtakavarga.compute_ashtakavarga(positions, ascendant.sign_index)
    as_of = asof_utc or datetime.now(timezone.utc).replace(tzinfo=None)
    varsha = varshaphal.compute_varshaphal(
        jd_birth=jd, birth_dt_utc=birth_dt_utc, natal_positions=positions,
        natal_lagna_sign=ascendant.sign_index, lat=lat, lon=lon, tz=tz_offset_hours,
        asof_utc=as_of, node_type=node_type,
    )
    transits = gochar.compute_gochar(
        natal_positions=positions, lagna_sign=ascendant.sign_index, ashtakavarga=av,
        birth_dt_utc=birth_dt_utc, asof_utc=as_of, node_type=node_type,
    ) if include_transits else None

    jm = jaimini.compute_jaimini(
        jd=jd, lat=lat, lon_geo=lon, tz=tz_offset_hours, positions=positions,
        ascendant=ascendant, birth_dt_utc=birth_dt_utc, asof_utc=as_of,
    )

    occ = {p: positions[p].sign_index for p in C.PLANETS}
    lons = {p: positions[p].longitude for p in C.PLANETS}
    more_dashas = {
        "yogini": yogini.compute_yogini(positions["Moon"].longitude, birth_dt_utc, as_of),
        "ashtottari": ashtottari.compute_ashtottari(
            positions["Moon"].longitude, birth_dt_utc, as_of, ascendant.sign_index, occ),
        "chara": chara.compute_chara(occ, lons, ascendant.sign_index, birth_dt_utc, as_of),
        "kalachakra": kalachakra.compute_kalachakra(positions["Moon"].longitude, birth_dt_utc, as_of),
    }

    # House lords (whole-sign): which planet lords each of the 12 bhavas.
    house_lords = []
    for h in range(1, 13):
        sign_i = (ascendant.sign_index + (h - 1)) % 12
        house_lords.append({
            "house": h,
            "sign": C.SIGNS[sign_i],
            "sign_index": sign_i,
            "lord": C.SIGN_LORD[sign_i],
        })

    out = {
        "meta": {
            "name": name,
            "place": place_label,
            "latitude": lat,
            "longitude": lon,
            "tz_offset_hours": tz_offset_hours,
            "birth_utc": birth_dt_utc.isoformat() + "Z",
            "julian_day_ut": jd,
            "ayanamsa": ayanamsa,
            "ayanamsa_value": round(core.ayanamsa_value(jd), 6),
            "node_type": node_type,
            "house_system": "whole-sign",
            "engine": "Swiss Ephemeris (pyswisseph, Moshier)",
            "as_of": birthzone.day(as_of),
        },
        "lagna": {
            "sign": ascendant.sign,
            "sign_index": ascendant.sign_index,
            "degree": round(ascendant.deg_in_sign, 4),
            "dms": _to_dms(ascendant.deg_in_sign),
            "nakshatra": ascendant.nakshatra,
            "pada": ascendant.nak_pada,
            "lord": C.SIGN_LORD[ascendant.sign_index],
            "d9_sign": C.SIGNS[vargas.d9_navamsa_sign(ascendant.longitude)],
            "pushkara_navamsha": vargas.is_pushkara_navamsha(ascendant.longitude),
        },
        "planets": planets_json,
        "house_lords": house_lords,
        "vargas": varga_charts,
        "panchadha": panchadha,
        "dasha": vim,
        "dashas": more_dashas,
        "yogas": detected_yogas,
        "functional": functional_nature,
        "aspects": graha_drishti,
        "shadbala": shad,
        "bhava_bala": bhava,
        "ashtakavarga": av,
        "varshaphal": varsha,
        "gochar": transits,
        "jaimini": jm,
    }
    out["yoga_assessment"] = yoga_assess.assess(out)
    out["bnn"] = bnn.compute_bnn(planets=planets_json,
                                 transits_now=transits["planets"] if transits else [],
                                 upcoming=transits["upcoming_ingresses"] if transits else [])
    out["specialized"] = specialized.compute_specialized(
        birth_local=birthzone.current().local(birth_dt_utc).date(),
        asof_local=birthzone.current().local(as_of).date(),
        lagna_sign=ascendant.sign_index, planets=planets_json, house_lords=house_lords,
        aspects=graha_drishti, sav_by_house=av["sav"]["by_house"] if av else None)
    out["kp"] = kp_engine.compute_kp(jd=jd, lat=lat, lon=lon, birth_dt_utc=birth_dt_utc,
                                     asof_utc=as_of, restore=ayanamsa, node_type=node_type)
    if varsha:
        varsha["year_timeline"] = varshaphal.year_timeline(
            varsha["mudda_dasha"], vim["mahadashas"], (transits or {}).get("upcoming_ingresses", []))
    return out


def _to_dms(deg: float) -> str:
    d = int(deg)
    m_full = (deg - d) * 60.0
    m = int(m_full)
    s = int(round((m_full - m) * 60.0))
    if s == 60:
        s = 0
        m += 1
    if m == 60:
        m = 0
        d += 1
    return f"{d:02d}°{m:02d}'{s:02d}\""
