"""Bhrigu Nandi Nadi: directional trines from Aries, planet links by sign distance
(with the retrograde rule), sign exchanges, Nadi karakas and Jupiter/Saturn transits."""
from datetime import datetime

import pytest

from app.engine import bnn as B
from app.engine.kundali import build_kundali


def P(name, sign, degree=10.0, retro=False):
    return {"name": name, "sign_index": sign, "degree": degree, "retrograde": retro}


def test_directions_count_from_aries():
    assert B.DIRECTIONS == {"East": [0, 4, 8], "South": [1, 5, 9], "West": [2, 6, 10], "North": [3, 7, 11]}


@pytest.mark.parametrize("a,b,rel", [(0, 0, "conjunction"), (0, 4, "trine"), (0, 8, "trine"), (0, 1, "2nd"),
                                     (0, 11, "12th"), (0, 6, "7th"), (0, 2, None), (0, 3, None), (11, 0, "2nd")])
def test_relation_by_sign_distance(a, b, rel):
    assert B.relation(a, b) == rel


def test_retrograde_planet_also_acts_from_previous_sign():
    # Mercury retrograde in Scorpio (7) also acts from Libra (6); Saturn in Virgo (5) is 12th from Libra.
    links = B.links_of(P("Mercury", 7, retro=True), [P("Saturn", 5)])
    assert links == [{"planet": "Saturn", "relation": "12th", "via_retrograde": True}]
    # Without retrogression, Virgo is the 11th from Scorpio: no link.
    assert B.links_of(P("Mercury", 7), [P("Saturn", 5)]) == []


def test_retrograde_rule_works_from_the_other_side_too():
    links = B.links_of(P("Saturn", 5), [P("Mercury", 7, retro=True)])
    assert links == [{"planet": "Mercury", "relation": "2nd", "via_retrograde": True}]


def test_nodes_do_not_take_the_retrograde_rule():
    assert B.links_of(P("Rahu", 7, retro=True), [P("Saturn", 5)]) == []


def test_strongest_relation_wins_and_conjunction_gives_degree_order():
    links = B.links_of(P("Jupiter", 4, 14.7), [P("Mars", 4, 6.9), P("Moon", 4, 20.0, False)])
    assert links == [{"planet": "Mars", "relation": "conjunction", "via_retrograde": False, "position": "behind"},
                     {"planet": "Moon", "relation": "conjunction", "via_retrograde": False, "position": "ahead"}]
    # Same sign beats the 12th the retrograde rule would also give.
    assert B.links_of(P("Venus", 7), [P("Mercury", 7, 2.0, True)])[0]["relation"] == "conjunction"


def test_exchanges():
    ex = B.exchanges([P("Sun", 7), P("Mars", 4), P("Moon", 3)])
    assert ex == [{"planets": ["Sun", "Mars"], "signs": ["Scorpio", "Leo"]}]


def test_transit_activation_uses_same_sign_trine_and_seventh():
    natal = [P("Sun", 7), P("Saturn", 5), P("Mars", 4), P("Moon", 6)]
    act = B.activations(11, natal)           # transit in Pisces
    assert act == [{"planet": "Sun", "relation": "trine"}, {"planet": "Saturn", "relation": "7th"}]


@pytest.fixture(scope="module")
def k():
    return build_kundali(name="t", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.671384,
                         lon=81.193991, tz_offset_hours=5.5, place_label="p",
                         asof_utc=datetime(2026, 12, 14, 6, 0))


def test_reference_chart(k):
    b = k["bnn"]
    east = next(d for d in b["directions"] if d["direction"] == "East")
    assert [p["planet"] for p in east["planets"]] == ["Mars", "Rahu", "Jupiter"]          # by degree
    north = next(d for d in b["directions"] if d["direction"] == "North")
    assert [p["planet"] for p in north["planets"]] == ["Mercury", "Sun", "Moon", "Venus"]
    jup = next(c for c in b["karakas"] if c["planet"] == "Jupiter")
    assert jup["signifies"] == "native"
    assert [(l["planet"], l["relation"]) for l in jup["links"]] == [
        ("Mars", "conjunction"), ("Rahu", "conjunction"), ("Saturn", "2nd"), ("Ketu", "7th")]
    merc = next(c for c in b["karakas"] if c["planet"] == "Mercury")
    assert {"planet": "Saturn", "relation": "12th", "via_retrograde": True} in merc["links"]
    assert [c["planet"] for c in b["karakas"]] == ["Jupiter", "Saturn", "Venus", "Mars", "Mercury"]
    assert b["exchanges"] == [{"planets": ["Sun", "Mars"], "signs": ["Scorpio", "Leo"]}]


def test_reference_transits(k):
    t = k["bnn"]["transits"]
    sat = next(x for x in t["current"] if x["planet"] == "Saturn")
    assert sat["sign"] == "Pisces"
    assert {"planet": "Venus", "relation": "trine"} in sat["activates"]
    assert {"planet": "Saturn", "relation": "7th"} in sat["activates"]
    first = t["upcoming"][0]
    # Jupiter enters Cancer at 20:01 UTC on 24 Jan 2027, i.e. 01:31 IST on the 25th (birth-place calendar)
    assert first == {"planet": "Jupiter", "date": "2027-01-25", "sign": "Cancer", "retrograde": True,
                     "activates": [{"planet": "Sun", "relation": "trine"}, {"planet": "Moon", "relation": "trine"},
                                   {"planet": "Mercury", "relation": "trine"}, {"planet": "Venus", "relation": "trine"}]}
    assert all(u["planet"] in ("Jupiter", "Saturn") for u in t["upcoming"])


def test_no_houses_anywhere(k):
    import json
    s = json.dumps({x: y for x, y in k["bnn"].items() if x != "system_meta"})   # the notes say "Lagna is not used"
    assert '"house' not in s and "lagna" not in s.lower()


def test_without_transits_the_natal_part_still_works():
    b = B.compute_bnn(planets=[P("Sun", 7), P("Mars", 4)], transits_now=[], upcoming=[])
    assert b["transits"] == {"current": [], "upcoming": []} and b["exchanges"]


def test_direct_link_beats_a_retrograde_only_conjunction():
    # Mercury retrograde in Aries also acts from Pisces, where Venus is; but directly Venus is
    # the 12th from Mercury, and a direct link must win over one found through retrogression.
    assert B.links_of(P("Mercury", 0, retro=True), [P("Venus", 11)]) == [
        {"planet": "Venus", "relation": "12th", "via_retrograde": False}]
    assert B.links_of(P("Venus", 11), [P("Mercury", 0, retro=True)]) == [
        {"planet": "Mercury", "relation": "2nd", "via_retrograde": False}]


def test_equal_degrees_give_no_ahead_or_behind():
    assert "position" not in B.links_of(P("Sun", 3, 10.0), [P("Moon", 3, 10.0)])[0]


def test_upcoming_rows_mark_a_retrograde_return():
    b = B.compute_bnn(planets=[P("Sun", 3)], transits_now=[{"planet": "Jupiter", "sign_index": 4, "retrograde": True}],
                      upcoming=[{"planet": "Jupiter", "date": "2027-01-24", "sign": "Cancer"},
                                {"planet": "Jupiter", "date": "2027-06-25", "sign": "Leo"}])
    assert [u["retrograde"] for u in b["transits"]["upcoming"]] == [True, False]


def test_transit_rule_is_stated():
    assert "retrograde rule" in B.SYSTEM_META["transits"]
