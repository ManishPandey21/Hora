import { test } from "node:test";
import assert from "node:assert/strict";
import { offsetAtInstant } from "../src/lib/timezone.ts";

test("offsetAtInstant uses the offset in force at that instant, across a DST change", () => {
  // Sydney moves to AEDT (+11) at 02:00 local on Sun 5 Oct 2025 (= Sat 16:00 UTC).
  assert.equal(offsetAtInstant("Australia/Sydney", new Date("2025-10-04T15:00:00Z")), 10);
  assert.equal(offsetAtInstant("Australia/Sydney", new Date("2025-10-04T22:00:00Z")), 11);
  assert.equal(offsetAtInstant("Asia/Kolkata", new Date("2026-12-14T06:30:00Z")), 5.5);
  assert.equal(offsetAtInstant("America/St_Johns", new Date("2026-01-10T12:00:00Z")), -3.5);
});

test("offsetAtInstant returns null for an unknown zone", () => {
  assert.equal(offsetAtInstant("Not/AZone", new Date()), null);
});
