import { test } from "node:test";
import assert from "node:assert/strict";
import { hm, isNextDay, placeNow, activeIndex, natalFromKundali, scoreBand, civilWeekday } from "../src/lib/panchang.ts";

test("hm reads the wall-clock time from a local ISO string, never the browser zone", () => {
  assert.equal(hm("2026-03-03T06:44:12"), "06:44");
  assert.equal(hm(null), "—");
  assert.equal(hm(undefined), "—");
});

test("isNextDay flags end times after the Panchang date", () => {
  assert.equal(isNextDay("2026-03-04T01:00:00", "2026-03-03"), true);
  assert.equal(isNextDay("2026-03-03T23:59:00", "2026-03-03"), false);
});

test("placeNow gives the date and time at the place's UTC offset", () => {
  const utc = new Date(Date.UTC(2026, 2, 2, 20, 0, 0)); // 20:00 UTC = 01:30 next day in India
  assert.deepEqual(placeNow(5.5, utc), { date: "2026-03-03", iso: "2026-03-03T01:30:00" });
  assert.deepEqual(placeNow(-5, utc), { date: "2026-03-02", iso: "2026-03-02T15:00:00" });
});

test("activeIndex finds the running period, start inclusive and end exclusive", () => {
  const rows = [{ start: "2026-03-03T06:00:00", end: "2026-03-03T07:30:00" }, { start: "2026-03-03T07:30:00", end: "2026-03-03T09:00:00" }];
  assert.equal(activeIndex(rows, "2026-03-03T07:30:00"), 1);
  assert.equal(activeIndex(rows, "2026-03-03T06:59:59"), 0);
  assert.equal(activeIndex(rows, "2026-03-03T05:00:00"), -1);
  assert.equal(activeIndex(rows, "2026-03-03T09:00:00"), -1);
});

test("natalFromKundali takes only the Moon's nakshatra and sign indices", () => {
  const k = { meta: { ayanamsa: "raman", name: "X", birth_utc: "1979-11-21T01:21:00Z" },
              planets: [{ name: "Sun", nakshatra_index: 1, sign_index: 2 }, { name: "Moon", nakshatra_index: 17, sign_index: 7 }] };
  // The chart's ayanamsa goes along so the day's Moon is measured the same way as the natal Moon.
  assert.deepEqual(natalFromKundali(k), { natal_nakshatra_index: 17, natal_moon_sign_index: 7, ayanamsa: "raman" });
  assert.equal(natalFromKundali(null), null);
  assert.equal(natalFromKundali({ meta: { ayanamsa: "lahiri" }, planets: [] }), null);
});

test("scoreBand grades a window against the maximum", () => {
  assert.equal(scoreBand(7, 7), "excellent");
  assert.equal(scoreBand(4, 7), "good");
  assert.equal(scoreBand(1, 7), "fair");
  assert.equal(scoreBand(0, 5), "fair");
});

test("civilWeekday names the calendar day of a time, not the Vedic (sunrise) day", () => {
  assert.equal(civilWeekday("2026-12-14T02:00:00"), "Monday");
  assert.equal(civilWeekday("2026-12-13T23:59:00"), "Sunday");
});
