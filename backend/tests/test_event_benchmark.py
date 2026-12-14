"""Event benchmark: data validation and chance-corrected scoring."""

from datetime import date

from app.benchmark import events as E


def _person(pid="P1", name="Test Person", time="10:17", tz=-5.0, zone=None, rodden="AA",
            source="birth_certificate", born="1950-03-10", events=(), never=()):
    return {"id": pid, "name": name, "birth": {
        "date": born, "time": time, "time_source": source, "rodden": rodden, "place": "Somewhere",
        "lat": 40.7128, "lon": -74.006, "tz_offset_hours": tz, "timezone": zone},
        "events": [dict(type=t, date=d, precision="day", note=n) for t, d, n in events],
        "never": list(never), "source": "test"}


def test_offset_that_disagrees_with_the_named_zone_is_rejected():
    # New York on 1 July 1950 was on daylight time (-4), not -5.
    p = _person(born="1950-07-01", tz=-5.0, zone="America/New_York")
    people, log = E.validate([p], today=date(2026, 12, 1))
    assert people == []
    assert any("America/New_York" in line and "-4" in line for line in log)


def test_offset_that_matches_the_named_zone_is_kept():
    p = _person(born="1950-07-01", tz=-4.0, zone="America/New_York")
    people, _ = E.validate([p], today=date(2026, 12, 1))
    assert len(people) == 1


def test_same_person_with_two_birth_times_is_excluded():
    a, b = _person(time="10:17"), _person(pid="P9", time="10:47")
    people, log = E.validate([a, b], today=date(2026, 12, 1))
    assert people == [] and any("birth data differs" in line for line in log)


def test_records_of_one_person_are_merged():
    a = _person(events=[("marriage", "1975-06-01", "First")])
    b = _person(pid="P9", events=[("child_birth", "1977-02-03", "Son")])
    people, _ = E.validate([a, b], today=date(2026, 12, 1))
    assert len(people) == 1 and len(people[0]["events"]) == 2


def test_low_rated_or_rectified_times_are_excluded():
    people, log = E.validate([_person(rodden="B"), _person(pid="P2", name="Other", source="rectified")],
                             today=date(2026, 12, 1))
    assert people == [] and len([line for line in log if "EXCLUDED" in line]) == 2


def test_near_duplicate_events_with_different_dates_are_dropped():
    p = _person(events=[("marriage", "1996-03-27", "A"), ("marriage", "1996-03-28", "A"),
                        ("marriage", "2014-08-23", "B")])
    people, log = E.validate([p], today=date(2026, 12, 1))
    assert [e["date"] for e in people[0]["events"]] == ["2014-08-23"]
    assert any("CONFLICT" in line for line in log)


def test_adoption_is_not_a_birth():
    p = _person(events=[("child_birth", "2001-03-10", "Adopts son"), ("child_birth", "2006-05-27", "Daughter")])
    people, _ = E.validate([p], today=date(2026, 12, 1))
    assert [e["date"] for e in people[0]["events"]] == ["2006-05-27"]


def test_never_facts_of_young_living_people_are_dropped():
    young = _person(born="1995-01-01", never=["never_married"])
    old = _person(pid="P2", name="Old", born="1930-01-01", never=["no_children"])
    people, _ = E.validate([young, old], today=date(2026, 12, 1))
    assert {p["name"]: p["never"] for p in people} == {"Test Person": [], "Old": ["no_children"]}


def test_never_fact_that_contradicts_an_event_is_dropped():
    p = _person(born="1930-01-01", never=["never_married"], events=[("marriage", "1960-01-01", "x")])
    people, log = E.validate([p], today=date(2026, 12, 1))
    assert people[0]["never"] == [] and any("contradicts" in line for line in log)


def test_rounded_times_are_marked():
    people, _ = E.validate([_person(time="03:00"), _person(pid="P2", name="B", time="03:17")],
                           today=date(2026, 12, 1))
    assert {p["name"]: p["precise_time"] for p in people} == {"Test Person": False, "B": True}


def test_chance_comparison():
    s = E.compare([(True, 0.5), (False, 0.5), (True, 0.5), (False, 0.5)])
    assert s == {"n": 4, "fit": 0.5, "chance": 0.5, "z": 0.0}
    assert E.compare([(True, 0.1)] * 10)["z"] > 3


def test_lords_at_matches_the_dasha_engine():
    from datetime import datetime
    from app.engine import dasha
    birth, when = datetime(1979, 11, 21, 1, 17), datetime(2024, 2, 25, 6, 0)
    a = dasha.compute_vimshottari(230.4, birth, when, include_pratyantar=True)["active"]
    assert E.lords_at(230.4, birth, when, 3) == [a["mahadasha"], a["antardasha"], a["pratyantardasha"]]


def test_run_reports_every_test_on_real_data():
    people, _ = E.validate(E.load([E.DEFAULT_DATASET])[:6], today=date(2026, 12, 1))
    res = E.run(people, step_days=60)
    assert set(res["tests"]) == {"kp_promise", "kp_timing", "parashara_timing", "yoga_activation",
                                 "double_transit", "mangal_divorce", "control_random_dates"}
    assert 0 <= res["tests"]["kp_timing"]["fit"] <= 1
    assert res["people"] == len(people)
