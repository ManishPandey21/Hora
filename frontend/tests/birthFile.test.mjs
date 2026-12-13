import { test } from "node:test";
import assert from "node:assert/strict";
import { buildBirthFile, parseBirthFile, birthFileName } from "../src/lib/birthFile.ts";

const base = {
  name: "Manish Pandey",
  date: "1979-11-21",
  hour: 6, minute: 51, second: 0,
  place: { label: "Akash Nagar, Chhattisgarh", latitude: 18.671384, longitude: 81.193991, timezone: "Asia/Kolkata" },
  tz_offset_hours: 5.5, tz_manual: true,
  ayanamsa: "lahiri", node_type: "true", chart_style: "north",
};

test("round trip", () => {
  const f = buildBirthFile(base);
  assert.equal(f.app, "hora-birth-details");
  assert.equal(f.version, 1);
  assert.deepEqual(parseBirthFile(JSON.stringify(f)), f);
});

test("null offset and empty timezone accepted", () => {
  const f = buildBirthFile({ ...base, tz_offset_hours: null, tz_manual: false, place: { ...base.place, timezone: "" } });
  assert.deepEqual(parseBirthFile(JSON.stringify(f)), f);
});

test("extra keys ignored", () => {
  const f = buildBirthFile(base);
  assert.deepEqual(parseBirthFile(JSON.stringify({ ...f, extra: 1 })), f);
});

const bad = (patch) => JSON.stringify({ ...buildBirthFile(base), ...patch });
test("rejects invalid files", () => {
  assert.equal(parseBirthFile("not json"), null);
  assert.equal(parseBirthFile("[]"), null);
  assert.equal(parseBirthFile(bad({ app: "other" })), null);
  assert.equal(parseBirthFile(bad({ version: 2 })), null);
  assert.equal(parseBirthFile(bad({ hour: 24 })), null);
  assert.equal(parseBirthFile(bad({ minute: 1.5 })), null);
  assert.equal(parseBirthFile(bad({ date: "1979-13-01" })), null);
  assert.equal(parseBirthFile(bad({ date: "21/11/1979" })), null);
  assert.equal(parseBirthFile(bad({ ayanamsa: "xyz" })), null);
  assert.equal(parseBirthFile(bad({ node_type: "x" })), null);
  assert.equal(parseBirthFile(bad({ chart_style: "east" })), null);
  assert.equal(parseBirthFile(bad({ place: { ...base.place, latitude: 91 } })), null);
  assert.equal(parseBirthFile(bad({ place: { ...base.place, longitude: "81" } })), null);
  assert.equal(parseBirthFile(bad({ tz_offset_hours: 20 })), null);
  assert.equal(parseBirthFile(bad({ name: 5 })), null);
});

test("file names", () => {
  assert.equal(birthFileName("Manish Pandey"), "Manish_Pandey_birth.json");
  assert.equal(birthFileName("मनीष पांडे"), "मनीष_पांडे_birth.json");
  assert.equal(birthFileName("  "), "birth_details.json");
  assert.equal(birthFileName("a/b\\c:d"), "a_b_c_d_birth.json");
});
