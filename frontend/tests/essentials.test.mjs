import { test } from "node:test";
import assert from "node:assert/strict";
import { topYogas, runningDasha } from "../src/lib/essentials.ts";

const y = (name, score, active = false, planets = ["Sun"]) => ({ name, score, active, planets, kind: "yoga" });

test("topYogas takes the three highest scores across all groups", () => {
  const a = {
    yogas: { active_now: [y("A", 60, true), y("B", 76, true)], strong_awaiting: [y("C", 80)], softened_awaiting: [y("D", 66), y("E", 10)] },
    doshas: { to_note: [y("X", 99)], cancelled: [] },
  };
  assert.deepEqual(topYogas(a).map((x) => x.name), ["C", "B", "D"]);
});

test("topYogas handles a missing assessment and short lists", () => {
  assert.deepEqual(topYogas(undefined), []);
  assert.deepEqual(topYogas({ yogas: { active_now: [y("A", 5)], strong_awaiting: [], softened_awaiting: [] } }).map((x) => x.name), ["A"]);
});

test("runningDasha returns the active lords and the antardasha end", () => {
  const dasha = {
    active: { mahadasha: "Moon", antardasha: "Rahu", pratyantardasha: "Jupiter" },
    mahadashas: [
      { lord: "Sun", active: false, end: "2020-01-01T00:00:00Z", antardashas: [] },
      { lord: "Moon", active: true, end: "2030-01-01T00:00:00Z",
        antardashas: [{ lord: "Moon", active: false, end: "2026-01-01T00:00:00Z" }, { lord: "Rahu", active: true, end: "2028-01-22T00:00:00Z" }] },
    ],
  };
  assert.deepEqual(runningDasha(dasha), { md: "Moon", ad: "Rahu", pd: "Jupiter", mdEnd: "2030-01-01T00:00:00Z", adEnd: "2028-01-22T00:00:00Z" });
});

test("runningDasha is null outside the cycle", () => {
  assert.equal(runningDasha({ active: { mahadasha: null, antardasha: null, pratyantardasha: null }, mahadashas: [] }), null);
});
