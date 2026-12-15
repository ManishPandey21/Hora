from datetime import datetime, timedelta

from app.engine import birthzone as BZ


def test_named_zone_is_used_when_it_matches_the_birth_offset():
    z = BZ.resolve(5.5, "Asia/Kolkata", datetime(1979, 11, 21, 1, 21))
    assert z.name == "Asia/Kolkata"
    assert z.day("2027-01-24T20:01:43Z") == "2027-01-25"          # 01:31 IST
    assert z.day("2027-01-24T18:29:00Z") == "2027-01-24"          # 23:59 IST


def test_hand_typed_offset_wins_over_a_disagreeing_zone():
    # The user overrode the offset: the zone's +5:30 does not match +6, so the fixed offset is used.
    z = BZ.resolve(6.0, "Asia/Kolkata", datetime(1979, 11, 21, 1, 21))
    assert z.name is None
    assert z.day("2027-01-24T17:59:00Z") == "2027-01-24" and z.day("2027-01-24T18:00:00Z") == "2027-01-25"


def test_unknown_zone_falls_back_to_the_offset():
    assert BZ.resolve(5.5, "Mars/Olympus", datetime(2000, 1, 1)).name is None


def test_named_zone_follows_daylight_saving_for_later_dates():
    # Born in New York in winter (UTC-5); a summer moment is read at UTC-4.
    z = BZ.resolve(-5.0, "America/New_York", datetime(1990, 1, 10, 15, 0))
    assert z.name == "America/New_York"
    assert z.day("2030-07-01T03:30:00Z") == "2030-06-30"           # 23:30 EDT
    fixed = BZ.BirthZone(-5.0)
    assert fixed.day("2030-07-01T03:30:00Z") == "2030-06-30"       # 22:30 at a fixed UTC-5
    assert z.day("2030-07-01T04:30:00Z") == "2030-07-01" and fixed.day("2030-07-01T04:30:00Z") == "2030-06-30"


def test_plain_dates_and_datetimes():
    z = BZ.BirthZone(5.5)
    assert z.day("2027-01-24") == "2027-01-24"                     # already a calendar date
    assert z.day(datetime(2027, 1, 24, 20, 0)) == "2027-01-25"
    assert z.day("1975-02-22T02:42:42.645904Z") == "1975-02-22"


def test_default_zone_is_utc_and_use_restores_it():
    assert BZ.day("2027-01-24T20:00:00Z") == "2027-01-24"
    with BZ.use(BZ.BirthZone(5.5)):
        assert BZ.day("2027-01-24T20:00:00Z") == "2027-01-25"
    assert BZ.day("2027-01-24T20:00:00Z") == "2027-01-24"


def _chart(tz_name):
    from app.engine.kundali import build_kundali
    return build_kundali(name="t", birth_dt_utc=datetime(1979, 11, 21, 1, 21), lat=18.67, lon=81.19,
                         tz_offset_hours=5.5, timezone_name=tz_name, place_label="p",
                         asof_utc=datetime(2026, 12, 12))


def test_chart_reports_its_zone_and_dates_follow_it():
    k = _chart("Asia/Kolkata")
    assert k["meta"]["timezone"] == "Asia/Kolkata" and k["meta"]["tz_offset_hours"] == 5.5
    assert _chart(None)["meta"]["timezone"] is None
    up = k["gochar"]["upcoming_ingresses"]
    assert next(u for u in up if u["planet"] == "Jupiter")["date"] == "2027-01-25"
    # yoga seasons and the Varshaphal timeline use birth-place dates of the dasha instants
    seasons = [y["season"] for grp in k["yoga_assessment"]["yogas"].values() for y in grp if y.get("season")]
    with BZ.use(BZ.BirthZone(5.5, "Asia/Kolkata")):
        for s in seasons:
            md = next(m for m in k["dasha"]["mahadashas"] if m["lord"] == s["md"]
                      and BZ.day(m["start"]) <= s["from"] <= BZ.day(m["end"]))
            ad = next(a for a in md["antardashas"] if a["lord"] == s["ad"] and BZ.day(a["start"]) == s["from"])
            assert s["to"] == BZ.day(ad["end"])


def test_pdf_dasha_dates_are_birth_place_dates():
    from app import report
    from app.i18n import set_lang
    set_lang("en")
    k = _chart("Asia/Kolkata")
    # a boundary late in the UTC day falls on the next IST day
    late = next(a for m in k["dasha"]["mahadashas"] for a in m["antardashas"]
                if int(a["start"][11:13]) * 60 + int(a["start"][14:16]) >= 18 * 60 + 30)
    utc_day = datetime.fromisoformat(late["start"][:10])
    ist = (utc_day + timedelta(days=1)).strftime("%d %b %Y")
    html_ = report.build_report_html(k, sections=["vimshottari"])
    assert ist in html_ and utc_day.strftime("%d %b %Y") not in html_.split(ist)[0][-200:]
