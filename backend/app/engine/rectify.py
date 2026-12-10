"""
Birth-time rectification by life-event correlation.

Pure-Python / pyswisseph only: sweeps the birth time across the uncertainty
window, groups the sweep into distinct slots where a boundary-sensitive feature
(D1 Lagna, D7, D9, D10, or the Dasha/Antardasha lords active on the event dates)
shifts, builds a candidate chart per slot, and scores each candidate against the
dated events using classical BPHS significators.

The LLM (frontend) later refines the ranking and writes the justification; it
never recomputes any of this.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from . import core, vargas, dasha, constants as C
from . import kundali as kundali_engine

# Event -> classical significators: karaka planets, relevant houses, key varga.
EVENT_RULES: dict[str, dict] = {
    "Marriage":          {"karakas": ["Venus"],                     "houses": [7, 2], "varga": "D9"},
    "Job Change":        {"karakas": ["Saturn", "Mercury", "Sun"],  "houses": [10, 6], "varga": "D10"},
    "Promotion":         {"karakas": ["Sun", "Jupiter"],            "houses": [10, 11], "varga": "D10"},
    "Birth of Child":    {"karakas": ["Jupiter"],                   "houses": [5], "varga": "D7"},
    "Property Purchase": {"karakas": ["Mars", "Saturn", "Venus"],   "houses": [4], "varga": "D1"},
    "Relocation":        {"karakas": ["Moon", "Rahu"],              "houses": [4, 12, 3], "varga": "D1"},
    "Custom":            {"karakas": [],                            "houses": [], "varga": "D1"},
}


def _hms(dt: datetime) -> str:
    return dt.strftime("%H:%M:%S")


def _house_lord(lagna_sign: int, house: int) -> str:
    return C.SIGN_LORD[(lagna_sign + (house - 1)) % 12]


def _signature(local_dt, tz_offset, lat, lon, ayanamsa, node_type, events):
    """Boundary-sensitive signature of one candidate time."""
    utc = local_dt - timedelta(hours=tz_offset)
    core.set_ayanamsa(ayanamsa)
    ut_hour = utc.hour + utc.minute / 60.0 + utc.second / 3600.0
    jd = core.julian_day_ut(utc.year, utc.month, utc.day, ut_hour)
    asc = core.compute_ascendant(jd, lat, lon)
    moon = core.compute_planets(jd, node_type=node_type)["Moon"]

    d1 = asc.sign_index
    d9 = vargas.d9_navamsa_sign(asc.longitude)
    d10 = vargas.d10_dashamsa_sign(asc.longitude)
    d7 = vargas.d7_saptamsa_sign(asc.longitude)

    md_ad = tuple(
        (lambda r: (r["mahadasha"], r["antardasha"]))(
            dasha.maha_antar_at(moon.longitude, utc, ev.date_utc_noon())
        )
        for ev in events
    )
    return (d1, d9, d10, d7, md_ad), (d1, d9, d10, d7), moon.longitude


def _score_candidate(kundali: dict, events, birth_utc: datetime) -> tuple[float, list[dict]]:
    lagna_sign = kundali["lagna"]["sign_index"]
    moon_long = next(p["longitude"] for p in kundali["planets"] if p["name"] == "Moon")

    total = 0.0
    fits: list[dict] = []
    for ev in events:
        rule = EVENT_RULES.get(ev.type, EVENT_RULES["Custom"])
        relevant = set(rule["karakas"])
        for h in rule["houses"]:
            relevant.add(_house_lord(lagna_sign, h))

        at = dasha.maha_antar_at(moon_long, birth_utc, ev.date_utc_noon())
        md, ad = at["mahadasha"], at["antardasha"]
        matched: list[str] = []
        points = 0.0
        if relevant:
            if ad in relevant:
                points += 2.0
                matched.append(f"{ad} Antardasha lord is a significator")
            if md in relevant:
                points += 1.0
                matched.append(f"{md} Mahadasha lord is a significator")
        else:
            # Custom event: no house rule -> neutral, slight credit for any match later.
            matched.append("custom event (no classical rule applied)")
        total += points
        fits.append({
            "type": ev.type, "date": ev.date,
            "mahadasha": md, "antardasha": ad,
            "significators": sorted(relevant),
            "matched": matched, "points": points,
        })
    return total, fits


def rectify(
    *, name, base_local: datetime, tz_offset_hours, lat, lon, place_label,
    ayanamsa, node_type, window_minutes, step_minutes, events, max_candidates,
) -> dict:
    # 1) Sweep and group into contiguous slots by signature.
    slots: list[dict] = []
    prev_sig = object()
    t = -window_minutes
    while t <= window_minutes:
        local_dt = base_local + timedelta(minutes=t)
        sig, varga_sig, _moon = _signature(
            local_dt, tz_offset_hours, lat, lon, ayanamsa, node_type, events
        )
        if sig != prev_sig:
            slots.append({"start": local_dt, "end": local_dt, "sig": sig, "varga_sig": varga_sig})
            prev_sig = sig
        else:
            slots[-1]["end"] = local_dt
        t += step_minutes

    # 2) Build + score a candidate per slot (representative = midpoint).
    candidates: list[dict] = []
    for slot in slots:
        rep_local = slot["start"] + (slot["end"] - slot["start"]) / 2
        rep_utc = rep_local - timedelta(hours=tz_offset_hours)
        k = kundali_engine.build_kundali(
            name=name, birth_dt_utc=rep_utc, lat=lat, lon=lon,
            tz_offset_hours=tz_offset_hours, place_label=place_label,
            ayanamsa=ayanamsa, node_type=node_type,
            varga_list=["D1", "D2", "D7", "D9", "D10"],
            include_pratyantar=False,
            include_transits=False,
        )
        score, fits = _score_candidate(k, events, rep_utc)
        d1, d9, d10, d7 = slot["varga_sig"]
        slot_minutes = int((slot["end"] - slot["start"]).total_seconds() / 60) + step_minutes
        candidates.append({
            "rep_local": _hms(rep_local),
            "hour": rep_local.hour, "minute": rep_local.minute, "second": rep_local.second,
            "start_local": _hms(slot["start"]), "end_local": _hms(slot["end"]),
            "slot_minutes": slot_minutes,
            "lagna_sign": d1, "lagna_sign_name": C.SIGNS[d1],
            "d9_lagna": C.SIGNS[d9], "d10_lagna": C.SIGNS[d10], "d7_lagna": C.SIGNS[d7],
            "score": round(score, 2),
            "events_fit": fits,
            "kundali": k,
        })

    # 3) Rank by score (desc), keep the strongest candidates.
    candidates.sort(key=lambda c: (-c["score"], c["rep_local"]))
    max_score = max((c["score"] for c in candidates), default=0.0)
    for c in candidates:
        c["match_pct"] = round(100 * c["score"] / max_score) if max_score > 0 else 0
    trimmed = candidates[:max_candidates]

    return {
        "base_local_time": _hms(base_local),
        "window_minutes": window_minutes,
        "step_minutes": step_minutes,
        "events": [{"type": e.type, "date": e.date} for e in events],
        "total_slots": len(slots),
        "candidates": trimmed,
        "best_index": 0 if trimmed else None,
        "method": "pyswisseph time-sweep + BPHS dasha/varga event correlation",
    }
