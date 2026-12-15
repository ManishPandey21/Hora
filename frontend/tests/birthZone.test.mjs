import { test } from "node:test";
import assert from "node:assert/strict";
import { birthDay, birthWall, localClock, localWall } from "../src/lib/birthZone.ts";

const IST = { tz_offset_hours: 5.5, timezone: "Asia/Kolkata" };

test("instants become birth-place dates; plain dates stay as they are", () => {
  assert.equal(birthDay("2027-01-24T20:01:43Z", IST), "2027-01-25");
  assert.equal(birthDay("2027-01-24T18:29:00Z", IST), "2027-01-24");
  assert.equal(birthDay("1975-02-22T02:42:42.645904Z", IST), "1975-02-22");
  assert.equal(birthDay("2027-01-24", IST), "2027-01-24");
  assert.equal(birthWall("2027-01-24T20:01:43Z", IST), "2027-01-25T01:31:43Z");
  assert.equal(birthWall("2027-01-24", IST), "2027-01-24T00:00:00Z");
});

test("a chart without a named zone uses its fixed offset", () => {
  assert.equal(birthDay("2027-01-24T18:00:00Z", { tz_offset_hours: 6 }), "2027-01-25");
  assert.equal(birthDay("2027-01-24T18:00:00Z", { tz_offset_hours: 6, timezone: null }), "2027-01-25");
  assert.equal(birthDay("2027-01-24T18:00:00Z", undefined), "2027-01-24");        // no zone: UTC
});

test("a named zone follows daylight saving; a bad name falls back to the offset", () => {
  const NY = { tz_offset_hours: -5, timezone: "America/New_York" };
  assert.equal(birthDay("2030-07-01T03:30:00Z", NY), "2030-06-30");
  assert.equal(birthDay("2030-07-01T04:30:00Z", NY), "2030-07-01");                // 00:30 EDT
  assert.equal(birthDay("2030-07-01T04:30:00Z", { tz_offset_hours: -5 }), "2030-06-30");
  assert.equal(birthDay("2027-01-24T20:00:00Z", { tz_offset_hours: 5.5, timezone: "Mars/Olympus" }), "2027-01-25");
});

test("engine local times (already on the birth-place clock) are not shifted", () => {
  assert.equal(localWall("2026-11-21 08:01:09"), "2026-11-21T08:01:09Z");
  assert.equal(localWall("1979-11-21T06:14:46"), "1979-11-21T06:14:46Z");
  assert.equal(localWall("2027-01-25"), "2027-01-25T00:00:00Z");
  assert.equal(localClock("2026-11-21 08:01:09"), "08:01:09");
  assert.equal(localClock("2027-01-25"), "");
});
