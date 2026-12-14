import { test } from "node:test";
import assert from "node:assert/strict";
import {
  SECTION_GROUPS, ALL_SECTIONS, orderedSections, aiNeeds, isAiMethod,
  curateBcp, curateSudarshana, curatePrashna, parseVerdict, stripVerdict,
} from "../src/lib/specialized.ts";

const planets = [
  { name: "Ascendant", sign: "Scorpio", house: 1 },
  { name: "Sun", sign: "Scorpio", house: 1, dignity: { status: "Friend's Sign" }, retrograde: false, combust: false },
  { name: "Venus", sign: "Scorpio", house: 1, dignity: { status: "Neutral" }, retrograde: false, combust: true },
];
const k = {
  meta: { name: "Secret Person", place: "Secret Town", birth_utc: "1979-11-21T01:21:00Z" },
  lagna: { sign: "Scorpio", lord: "Mars" },
  planets,
  house_lords: [{ house: 1, sign: "Scorpio", lord: "Mars" }, { house: 12, sign: "Libra", lord: "Venus" }],
  specialized: {
    system_meta: { bcp: "bcp rule", sudarshana: "sud rule" },
    bcp: {
      running_year: 48, completed_years: 47, year_start: "2026-11-21", year_end: "2027-11-21",
      house: 12, sign: "Libra", sign_index: 6, occupants: [], lord: "Venus", lord_house: 1,
      lord_sign: "Scorpio", lord_house_lordships: [7, 12], aspected_by: ["Ketu"], sav: 16,
      upcoming: [
        { running_year: 48, house: 12, sign: "Libra", start: "2026-11-21", end: "2027-11-21" },
        { running_year: 49, house: 1, sign: "Scorpio", start: "2027-11-21", end: "2028-11-21" },
      ],
    },
    sudarshana: {
      running_year: 48, year_start: "2026-11-21", year_end: "2027-11-21", house_from_each: 12,
      rings: ["Lagna", "Moon", "Sun"].map((ring) => ({ ring, base_sign: "Scorpio", base_sign_index: 7, sign: "Libra",
        sign_index: 6, lord: "Venus", house_from_lagna: 12, occupants: [] })),
      confluence: [{ sign: "Libra", sign_index: 6, rings: ["Lagna", "Moon", "Sun"] }],
      months: [{ month: 1, start: "2026-11-21", end: "2026-12-21", signs: { Lagna: "Libra", Moon: "Libra", Sun: "Libra" }, current: true }],
    },
  },
};

const leaks = (o) => {
  const s = JSON.stringify(o);
  return ["Secret", "1979", "11-21", "2026-11", "2027-11", "2026-12-21"].filter((x) => s.includes(x));
};

test("section groups mirror the backend ids and keep report order", () => {
  assert.equal(SECTION_GROUPS.core.length, 11);
  assert.deepEqual(SECTION_GROUPS.specialized, ["bcp", "sudarshana"]);
  assert.deepEqual(orderedSections(["sudarshana", "vimshottari", "bcp"]), ["vimshottari", "bcp", "sudarshana"]);
  assert.equal(ALL_SECTIONS.length, 13);
});

test("aiNeeds only asks for readings the chosen sections print", () => {
  assert.deepEqual(aiNeeds(["bcp"]), { predictions: false, varshaphal: false });
  assert.deepEqual(aiNeeds(ALL_SECTIONS), { predictions: true, varshaphal: true });
});

test("isAiMethod accepts only the Phase 1 methods", () => {
  assert.ok(isAiMethod("bcp") && isAiMethod("sudarshana") && isAiMethod("prashna"));
  assert.ok(!isAiMethod("kp") && !isAiMethod("__proto__"));
});

test("BCP payload carries the year and house but no personal data or dates", () => {
  const c = curateBcp(k);
  assert.equal(c.running_year_of_life, 48);
  assert.equal(c.activated.house, 12);
  assert.equal(c.activated.sarvashtakavarga_bindus, 16);
  assert.deepEqual(c.next_years, [{ running_year: 49, house: 1, sign: "Scorpio" }]);
  assert.ok(!c.natal.planets.some((p) => p.planet === "Ascendant"));
  assert.deepEqual(leaks(c), []);
});

test("Sudarshana payload keeps rings, confluence and month numbers without dates", () => {
  const c = curateSudarshana(k);
  assert.equal(c.rings.length, 3);
  assert.equal(c.confluence[0].rings.length, 3);
  assert.deepEqual(c.months, [{ month: 1, signs: { Lagna: "Libra", Moon: "Libra", Sun: "Libra" }, current: true }]);
  assert.deepEqual(leaks(c), []);
});

test("curators return null for charts without the specialized block", () => {
  assert.equal(curateBcp({ ...k, specialized: undefined }), null);
  assert.equal(curateSudarshana({ ...k, specialized: undefined }), null);
});

test("Prashna payload has the question and chart but no coordinates or place", () => {
  const p = {
    moment_local: "2026-12-14T12:00:00", latitude: 28.61, longitude: 77.21, tz_offset_hours: 5.5,
    lagna: { sign: "Aquarius", dms: "18°", nakshatra: "Shatabhisha", lord: "Saturn" },
    planets: [{ name: "Moon", sign: "Capricorn", dms: "24°", house: 12, dignity: { status: "Neutral" }, retrograde: false, combust: false, d9_sign: "Aries" }],
    house_lords: [{ house: 12, sign: "Capricorn", lord: "Saturn" }],
    vargas: { D9: { lagna_sign_name: "Pisces" } },
    arudha_lagna: { sign: "Aries", sign_index: 0, house: 3 },
    moon: { sign: "Capricorn", house: 12, nakshatra: "Dhanishta", aspects: [], next_sign_change: { at: "2026-12-14T22:35:59" } },
    panchang: { date: "2026-12-14", weekday: "Monday", sunrise: "2026-12-14T07:05:12", sunset: "2026-12-14T17:26:08",
                tithi: { name: "Panchami" }, nakshatra: null, yoga: null, karana: null, hora_lord: "Venus",
                choghadiya: { name: "Rog", quality: "bad", start: "x", end: "y" } },
    system_meta: {}, meta: { place: "Delhi" },
  };
  const c = curatePrashna(p, "  Will I get the job?  ");
  assert.equal(c.question, "Will I get the job?");
  assert.deepEqual(c.houses, [{ house: 12, sign: "Capricorn", lord: "Saturn", occupants: ["Moon"] }]);
  const s = JSON.stringify(c);
  assert.ok(!s.includes("28.61") && !s.includes("77.21") && !s.includes("Delhi"));
  assert.equal(curatePrashna(p, "x".repeat(900)).question.length, 500);
  // sunrise/sunset on a date would pin down the place
  assert.ok(!s.includes("07:05") && !s.includes("17:26"));
  assert.equal(c.panchang.hora_lord, "Venus");
  assert.equal(c.panchang.choghadiya.name, "Rog");
});

test("parseVerdict reads the verdict line in its common shapes", () => {
  assert.equal(parseVerdict("VERDICT: Yes\n## 1. ..."), "yes");
  assert.equal(parseVerdict("**VERDICT:** No"), "no");
  assert.equal(parseVerdict("\n  verdict: mixed — partly"), "mixed");
  assert.equal(parseVerdict("## 1. The question's house"), null);
});

test("stripVerdict removes only the verdict line", () => {
  assert.equal(stripVerdict("VERDICT: Yes\n## 1. House\ntext"), "## 1. House\ntext");
  assert.equal(stripVerdict("## 1. House"), "## 1. House");
  // a verdict written in another language is not recognised, so it must stay visible
  assert.equal(stripVerdict("VERDICT: हाँ\n## 1."), "VERDICT: हाँ\n## 1.");
});
