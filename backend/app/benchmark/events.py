"""Event benchmark: do the engine's timing and promise rules beat chance on real lives?

Input: one or more JSON files in the people format (see ``tests/famous_events.json``):
birth data with a Rodden rating, dated life events and "never happened" facts.

``validate`` merges the files, rejects records that cannot be trusted (low rating,
rectified time, an offset that disagrees with the named time zone, two different
birth times for one person) and drops events that contradict each other.
``run`` then scores each rule. A rule's "fit" is the share of real events that fall
in a period the rule favours; its "chance" is the share of all the person's adult
life that the rule favours. A rule with predictive value has fit well above
chance; ``z`` measures the gap in standard errors (|z| < 2 is noise).
"""

from __future__ import annotations

import json
import math
import os
import random
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from ..engine import constants as C
from ..engine import core, dasha, gochar, kp_engine, rectify
from ..engine.kundali import build_kundali

_HERE = os.path.dirname(__file__)
DEFAULT_DATASET = os.path.normpath(os.path.join(_HERE, "..", "..", "tests", "famous_events.json"))

GOOD_RATINGS = ("AA", "A")
BAD_SOURCES = ("rectified", "biography")
NEVER_MIN_AGE = 50                     # "never" facts count only for the deceased or people this old
KP_EVENT = {"marriage": "marriage", "child_birth": "children", "job_start": "job", "job_change": "job",
            "promotion": "job", "property_purchase": "property", "foreign_move": "foreign_travel",
            "first_foreign_trip": "foreign_travel", "major_illness": "health_issue", "surgery": "health_issue",
            "accident": "health_issue"}
NEVER_EVENT = {"never_married": "marriage", "no_children": "children", "never_lived_abroad": "foreign_travel"}
NEVER_CONTRADICTED_BY = {"never_married": "marriage", "no_children": "child_birth",
                         "never_lived_abroad": "foreign_move"}
RECTIFY_RULE = {"marriage": "Marriage", "child_birth": "Birth of Child", "job_start": "Job Change",
                "job_change": "Job Change", "promotion": "Promotion", "property_purchase": "Property Purchase",
                "foreign_move": "Relocation"}
DOUBLE_TRANSIT_HOUSE = {"marriage": 7, "child_birth": 5, "job_start": 10, "job_change": 10, "promotion": 10}
CAREER = {"job_start", "job_change", "promotion"}
GOOD_YOGAS = ("Raja", "Dhana", "Mahapurusha", "Gajakesari", "Budha-Aditya")


# --- loading and validation ---------------------------------------------------------------

def load(paths: list[str]) -> list[dict]:
    out = []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            out.extend(json.load(f)["people"])
    return out


def _key(name: str) -> str:
    return re.sub(r"[^a-z]", "", name.lower())


def _zone_offset(b: dict) -> float | None:
    if not b.get("timezone"):
        return None
    local = datetime.fromisoformat(f"{b['date']}T{b['time'][:5]}")
    return ZoneInfo(b["timezone"]).utcoffset(local).total_seconds() / 3600


def _birth_sig(b: dict) -> tuple:
    return b["date"], b["time"][:5], round(float(b["tz_offset_hours"]), 2)


def validate(records: list[dict], *, today: date | None = None) -> tuple[list[dict], list[str]]:
    """Merge records per person and keep only data that can test a rule. Returns (people, log)."""
    today = today or date.today()
    log: list[str] = []
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        groups[_key(r["name"])].append(r)
    people = []
    for recs in groups.values():
        name, b = recs[0]["name"], recs[0]["birth"]
        if len({_birth_sig(r["birth"]) for r in recs}) > 1:
            log.append(f"EXCLUDED {name}: birth data differs between records "
                       + " | ".join(f"{r['birth']['time']} tz {r['birth']['tz_offset_hours']}" for r in recs))
            continue
        if b.get("rodden") not in GOOD_RATINGS or b.get("time_source") in BAD_SOURCES:
            log.append(f"EXCLUDED {name}: rating {b.get('rodden')} / time source {b.get('time_source')}")
            continue
        bad_zone = next(((r["birth"], off) for r in recs if (off := _zone_offset(r["birth"])) is not None
                         and abs(off - float(r["birth"]["tz_offset_hours"])) > 0.01), None)
        if bad_zone:
            zb, off = bad_zone
            log.append(f"EXCLUDED {name}: offset {zb['tz_offset_hours']:+g} but {zb['timezone']} "
                       f"was {off:+g} on {zb['date']} {zb['time']}")
            continue
        events = {}
        for r in recs:
            for e in r["events"]:
                if e["type"] == "child_birth" and "adopt" in e.get("note", "").lower():
                    log.append(f"DROPPED {name}: '{e['note']}' (adoption is not a birth)")
                    continue
                events[(e["type"], e["date"])] = e
        for (t1, d1) in sorted(events):
            for (t2, d2) in sorted(events):
                if t1 == t2 and d1 < d2 and (date.fromisoformat(d2) - date.fromisoformat(d1)).days <= 31:
                    log.append(f"CONFLICT {name} {t1}: {d1} vs {d2}, both dropped")
                    events.pop((t1, d1), None), events.pop((t2, d2), None)
        evs = sorted(events.values(), key=lambda e: e["date"])
        types = {e["type"] for e in evs}
        died = "death" in types
        age = today.year - int(b["date"][:4])
        never = set()
        for r in recs:
            never |= set(r.get("never", []))
        for n in sorted(never):
            if NEVER_CONTRADICTED_BY.get(n) in types:
                log.append(f"DROPPED {name} '{n}': contradicts a dated event")
                never.discard(n)
            elif not died and age < NEVER_MIN_AGE:
                log.append(f"DROPPED {name} '{n}': living, aged {age}")
                never.discard(n)
        people.append({**recs[0], "events": evs, "never": sorted(never),
                       "precise_time": int(b["time"][3:5]) not in (0, 30)})
    return people, log


# --- scoring ------------------------------------------------------------------------------

def compare(items: list[tuple[bool, float]]) -> dict:
    """items: (event fell in a favoured period, share of life favoured)."""
    n = len(items)
    if not n:
        return {"n": 0, "fit": None, "chance": None, "z": None}
    obs = sum(h for h, _ in items)
    exp = sum(p for _, p in items)
    var = sum(p * (1 - p) for _, p in items)
    return {"n": n, "fit": round(obs / n, 3), "chance": round(exp / n, 3),
            "z": round((obs - exp) / math.sqrt(var), 2) if var else 0.0}


def lords_at(moon: float, birth: datetime, when: datetime, depth: int) -> list[str]:
    """Vimshottari lords running at `when`, from Mahadasha down `depth` levels."""
    _, lord, _, start = dasha._dasha_origin(moon, birth)
    seq = dasha._sequence_from(lord) * 2
    for md in seq:
        end = start + timedelta(days=dasha._YEARS[md] * dasha._YEAR_DAYS)
        if end > when:
            break
        start = end
    out, span = [md], dasha._YEARS[md]
    for _ in range(depth - 1):
        for sub in dasha._sequence_from(out[-1]):
            yrs = span * dasha._YEARS[sub] / C.VIMSHOTTARI_TOTAL
            end = start + timedelta(days=yrs * dasha._YEAR_DAYS)
            if end > when:
                break
            start = end
        out.append(sub)
        span = yrs
    return out


def _birth_utc(p: dict) -> datetime:
    b = p["birth"]
    return datetime.fromisoformat(f"{b['date']}T{b['time'][:5]}") - timedelta(hours=float(b["tz_offset_hours"]))


def _event_utc(p: dict, e: dict) -> datetime:
    return datetime.fromisoformat(e["date"]) + timedelta(hours=12 - float(p["birth"]["tz_offset_hours"]))


def _person_items(p: dict, step_days: int) -> dict:
    """Per-test (hit, chance) pairs for one person."""
    utc = _birth_utc(p)
    b = p["birth"]
    k = build_kundali(name="", birth_dt_utc=utc, lat=b["lat"], lon=b["lon"],
                      tz_offset_hours=float(b["tz_offset_hours"]), place_label="",
                      asof_utc=datetime(2026, 12, 1), include_transits=False)
    core.set_ayanamsa("lahiri")
    deaths = [datetime.fromisoformat(e["date"]) for e in p["events"] if e["type"] == "death"]
    end = min(deaths + [datetime.now()])
    samples = [utc + timedelta(days=x) for x in range(int(15 * 365.25), (end - utc).days, step_days)]
    day_events = [e for e in p["events"] if e["precision"] == "day"]
    out: dict[str, list] = defaultdict(list)
    if not samples:
        return out

    # KP: promise of the event and Vimshottari (KP ayanamsa Moon) sub-period / sub-sub-period lords.
    kp = k["kp"]
    if kp.get("available"):
        verdict = {e["id"]: e["verdict"] for e in kp["events"]}
        facts = {KP_EVENT[e["type"]]: True for e in p["events"]
                 if KP_EVENT.get(e["type"]) in ("marriage", "children", "foreign_travel")}
        facts.update({NEVER_EVENT[n]: False for n in p["never"] if n in NEVER_EVENT})
        for ev, happened in facts.items():
            out["kp_promise_happened" if happened else "kp_promise_never"].append(verdict[ev] != "not_promised")
        pl = {q["planet"]: q for q in kp["planets"]}
        sig = {n: {h for lv in "ABCD" for h in pl[n]["signifies"][lv]} for n in pl}
        groups = {e["id"]: set(e["group"]) for e in kp_engine.EVENTS}
        moon = pl["Moon"]["longitude"]
        lifetime = [lords_at(moon, utc, s, 3) for s in samples]
        for e in day_events:
            ev = KP_EVENT.get(e["type"])
            if not ev:
                continue
            g = groups[ev]
            fits = lambda lords: bool(sig[lords[1]] & g and sig[lords[2]] & g)
            out["kp_timing"].append((fits(lords_at(moon, utc, _event_utc(p, e), 3)),
                                     sum(map(fits, lifetime)) / len(lifetime)))
            out["control"].append((fits(random.choice(lifetime)), sum(map(fits, lifetime)) / len(lifetime)))

    # Parashara: the Rectify rules (karakas + lords of the event's houses) on Lahiri Vimshottari.
    lagna = k["lagna"]["sign_index"]
    moon = next(q["longitude"] for q in k["planets"] if q["name"] == "Moon")
    mdad = [lords_at(moon, utc, s, 2) for s in samples]
    yogas = [set(y["planets"]) for y in k["yogas"]
             if y.get("present") and any(w in y["name"] for w in GOOD_YOGAS)]
    adult = [s for s in samples if 18 * 365.25 < (s - utc).days < 60 * 365.25]
    transit_houses = None
    for e in day_events:
        when = _event_utc(p, e)
        md, ad = lords_at(moon, utc, when, 2)
        if e["type"] in RECTIFY_RULE:
            rule = rectify.EVENT_RULES[RECTIFY_RULE[e["type"]]]
            rel = set(rule["karakas"]) | {rectify._house_lord(lagna, h) for h in rule["houses"]}
            out["parashara_timing"].append((md in rel or ad in rel,
                                            sum(a in rel or b_ in rel for a, b_ in mdad) / len(mdad)))
        if e["type"] in CAREER and yogas:
            act = lambda a, b_: any(a in y or b_ in y for y in yogas)
            out["yoga_activation"].append((act(md, ad), sum(act(a, b_) for a, b_ in mdad) / len(mdad)))
        if e["type"] in DOUBLE_TRANSIT_HOUSE and adult:
            if transit_houses is None:
                transit_houses = [_double_transit(s, lagna) for s in adult]
            h = DOUBLE_TRANSIT_HOUSE[e["type"]]
            out["double_transit"].append((h in _double_transit(when, lagna),
                                          sum(h in x for x in transit_houses) / len(transit_houses)))

    if any(e["type"] == "marriage" for e in p["events"]):
        mg = next(y for y in k["yogas"] if y["name"].startswith("Mangal"))
        out["mangal_dosha" if mg["present"] and not mg["dosha_cancelled"] else "no_mangal_dosha"].append(
            any(e["type"] == "divorce" for e in p["events"]))
    return out


def _double_transit(when: datetime, lagna: int) -> set[int]:
    jd = gochar._jd(when)
    touched = lambda planet: {gochar._house((gochar._sign(jd, planet, "true") + d - 1) % 12, lagna)
                              for d in gochar._DRISHTI[planet]}
    return touched("Jupiter") & touched("Saturn")


def _share(xs: list[bool]) -> dict:
    return {"n": len(xs), "share": round(sum(xs) / len(xs), 3) if xs else None}


def run(people: list[dict], *, step_days: int = 14, seed: int = 1) -> dict:
    random.seed(seed)
    acc: dict[str, list] = defaultdict(list)
    for p in people:
        for name, items in _person_items(p, step_days).items():
            acc[name].extend(items)
    return {
        "people": len(people),
        "precise_time_people": sum(p["precise_time"] for p in people),
        "tests": {
            "kp_promise": {"happened_and_promised": _share(acc["kp_promise_happened"]),
                           "never_happened_but_promised": _share(acc["kp_promise_never"])},
            "kp_timing": compare(acc["kp_timing"]),
            "parashara_timing": compare(acc["parashara_timing"]),
            "yoga_activation": compare(acc["yoga_activation"]),
            "double_transit": compare(acc["double_transit"]),
            "mangal_divorce": {"with_dosha_divorced": _share(acc["mangal_dosha"]),
                               "without_dosha_divorced": _share(acc["no_mangal_dosha"])},
            "control_random_dates": compare(acc["control"]),
        },
    }


TEST_LABELS = {
    "kp_timing": "KP: sub-period and sub-sub-period lords signify the event's houses",
    "parashara_timing": "Parashara (Rectify rules): Mahadasha or Antardasha lord is a karaka or house lord",
    "yoga_activation": "Yogas: a Raja/Dhana/Mahapurusha/Gajakesari/Budha-Aditya planet runs at career events",
    "double_transit": "Double transit: Jupiter and Saturn both on the 7th/5th/10th at marriage/child/career",
    "control_random_dates": "Control: random dates instead of the real ones (should show no effect)",
}


def report_text(res: dict, log: list[str]) -> str:
    t = res["tests"]
    lines = [f"Event benchmark: {res['people']} people ({res['precise_time_people']} with a birth time "
             f"not on the hour or half-hour). |z| below 2 is indistinguishable from chance.", ""]
    for key, label in TEST_LABELS.items():
        s = t[key]
        if s["n"]:
            lines.append(f"{label}\n    {s['n']} events: fit {s['fit']:.0%}, chance {s['chance']:.0%}, z {s['z']:+.2f}")
    kp = t["kp_promise"]
    if kp["happened_and_promised"]["n"]:
        lines.append(f"KP promise: events that happened, verdict promised or mixed: "
                     f"{kp['happened_and_promised']['share']:.0%} of {kp['happened_and_promised']['n']}")
    if kp["never_happened_but_promised"]["n"]:
        lines.append(f"KP promise: events that never happened, verdict promised or mixed: "
                     f"{kp['never_happened_but_promised']['share']:.0%} of {kp['never_happened_but_promised']['n']}")
    md = t["mangal_divorce"]
    if md["with_dosha_divorced"]["n"] and md["without_dosha_divorced"]["n"]:
        lines.append(f"Mangal dosha: divorced {md['with_dosha_divorced']['share']:.0%} of "
                     f"{md['with_dosha_divorced']['n']} married people with it, "
                     f"{md['without_dosha_divorced']['share']:.0%} of {md['without_dosha_divorced']['n']} without")
    if log:
        lines += ["", f"Data checks ({len(log)}):"] + [f"  {line}" for line in log]
    return "\n".join(lines)
