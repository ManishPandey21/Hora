import { test } from "node:test";
import assert from "node:assert/strict";
import {
  SECTION_GROUPS, ALL_SECTIONS, orderedSections, aiNeeds, isAiMethod,
  curateBcp, curateSudarshana, curatePrashna, curateBnn, curateKp, parseVerdict, stripVerdict, SYSTEM_PROMPTS,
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
  assert.deepEqual(SECTION_GROUPS.specialized, ["bcp", "sudarshana", "bnn", "kp"]);
  assert.deepEqual(orderedSections(["sudarshana", "vimshottari", "bcp"]), ["vimshottari", "bcp", "sudarshana"]);
  assert.equal(ALL_SECTIONS.length, 15);
});

test("aiNeeds only asks for readings the chosen sections print", () => {
  assert.deepEqual(aiNeeds(["bcp"]), { predictions: false, varshaphal: false });
  assert.deepEqual(aiNeeds(ALL_SECTIONS), { predictions: true, varshaphal: true });
});

test("isAiMethod accepts only the specialized methods", () => {
  assert.ok(isAiMethod("bcp") && isAiMethod("sudarshana") && isAiMethod("prashna") && isAiMethod("bnn") && isAiMethod("kp"));
  assert.ok(!isAiMethod("jaimini") && !isAiMethod("__proto__"));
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


const bnnK = {
  ...k,
  bnn: {
    directions: [{ direction: "East", signs: ["Aries", "Leo", "Sagittarius"], planets: [{ planet: "Mars", sign: "Leo", degree: 6.94 }] }],
    planets: [],
    karakas: [{ planet: "Jupiter", signifies: "native", sign: "Leo", sign_index: 4, degree: 14.72, retrograde: false,
                direction: "East", links: [{ planet: "Mars", relation: "conjunction", via_retrograde: false, position: "behind" }] }],
    exchanges: [{ planets: ["Sun", "Mars"], signs: ["Scorpio", "Leo"] }],
    transits: {
      current: [{ planet: "Saturn", sign: "Pisces", retrograde: false, activates: [{ planet: "Venus", relation: "trine" }] }],
      upcoming: [{ planet: "Jupiter", date: "2027-01-24", sign: "Cancer", activates: [{ planet: "Sun", relation: "trine" }] }],
    },
    system_meta: { links: "rule" },
  },
};

test("BNN payload: karakas, links and transits, with no houses, dates of birth or names", () => {
  const c = curateBnn(bnnK);
  assert.equal(c.karakas[0].planet, "Jupiter");
  assert.equal(c.karakas[0].links[0].planet, "Mars");
  assert.deepEqual(c.exchanges, [{ planets: ["Sun", "Mars"], signs: ["Scorpio", "Leo"] }]);
  assert.equal(c.transits.upcoming[0].date, "2027-01-24");      // a future transit date, not a birth date
  const s = JSON.stringify(c);
  assert.ok(!/house|lagna|lord/i.test(s.replace(c.rules ? JSON.stringify(c.rules) : "", "")));
  assert.deepEqual(leaks(c).filter((x) => x !== "2027-11"), []);
  assert.equal(curateBnn({ ...k, bnn: undefined }), null);
  // natal degrees together would give away the birth date and time
  assert.ok(!/degree/.test(JSON.stringify(c)), "no degrees in the BNN payload");
});

test("BNN prompt carries the Nadi karaka guardrail", () => {
  const p = SYSTEM_PROMPTS.bnn;
  assert.match(p, /Jupiter[^\n]*native/);
  assert.match(p, /Saturn[^\n]*career/);
  assert.match(p, /Venus[^\n]*spouse/);
  assert.match(p, /Mars[^\n]*husband/);
  assert.match(p, /Mercury[^\n]*education/);
  assert.match(p, /never[^\n]*house lord/i);
  assert.match(p, /retrograde[^\n]*moving back/i);
});


const kpK = {
  ...k,
  kp: {
    available: true, ayanamsa_value: 23.47929,
    cusps: [{ house: 7, longitude: 41.82, sign: "Taurus", degree: 11.82, sign_lord: "Venus", star_lord: "Moon", sub_lord: "Mars" }],
    planets: [{ planet: "Sun", longitude: 214.65, sign: "Scorpio", degree: 4.65, retrograde: false, house: 12,
                sign_lord: "Mars", star_lord: "Saturn", sub_lord: "Saturn", signifies: { A: [10], B: [12], C: [3, 4], D: [10] } }],
    house_significators: [{ house: 10, A: ["Sun"], B: ["Saturn"], C: [], D: ["Sun"] }],
    events: [{ id: "job", cusp: 10, group: [2, 6, 10, 11], negating: [1, 5, 9], sub_lord: "Sun", sub_lord_star_lord: "Saturn",
               sub_lord_houses: [1, 12], star_lord_houses: [3, 4, 10], houses: [1, 3, 4, 10, 12], verdict: "promised", significators: ["Sun", "Saturn"], strong_significators: ["Sun"],
               windows_basis: "strong", windows: [{ mahadasha: "Moon", antardasha: "Sun", start: "2034-07-08", end: "2035-01-07", ruling: ["Moon"] }] }],
    notes: ["children_without_marriage"],
    ruling_planets: { at: "2026-12-14T06:00:00Z", day_lord: "Moon", asc: { sign_lord: "Saturn", star_lord: "Rahu", sub_lord: "Venus" },
                      moon: { sign_lord: "Saturn", star_lord: "Mars", sub_lord: "Rahu" }, nodes: ["Rahu"], planets: ["Moon", "Saturn"] },
    dasha_now: { mahadasha: "Moon", antardasha: "Rahu", pratyantardasha: null },
    system_meta: { promise: "rule" },
  },
};

test("KP payload: verdicts, sub-lord chains, significators and windows, with no degrees or identity", () => {
  const c = curateKp(kpK);
  assert.equal(c.events[0].event, "job");
  assert.equal(c.events[0].verdict, "promised");
  assert.deepEqual(c.events[0].windows[0], { mahadasha: "Moon", antardasha: "Sun", start: "2034-07-08", end: "2035-01-07", ruling: ["Moon"] });
  // Sign, star and sub of every cusp and planet together pin the birth minute: only the event chains go.
  assert.equal(c.cusp_sub_lords, undefined);
  assert.deepEqual(c.planets[0], { planet: "Sun", bhava: 12, signifies: { A: [10], B: [12], C: [3, 4], D: [10] } });
  assert.deepEqual(c.ruling_planets.planets, ["Moon", "Saturn"]);
  assert.equal(c.ruling_planets.cast_on, "2026-12-14");
  const s = JSON.stringify(c);
  assert.ok(!/degree|longitude|ayanamsa/.test(s), "no degrees: cusps and planets together give away the birth moment");
  assert.ok(!s.includes("2026-12-14T06"), "no exact moment");
  assert.deepEqual(leaks(c), []);
  assert.equal(curateKp({ ...k, kp: undefined }), null);
  assert.equal(curateKp({ ...k, kp: { available: false, reason: "latitude" } }), null);
});

test("KP stars follow the Ruling Planets passed in, not the ones stored at calculation time", () => {
  const fresh = { ...kpK.kp.ruling_planets, at: "2027-06-01T10:00:00Z", planets: ["Sun"] };
  const c = curateKp({ ...kpK, kp: { ...kpK.kp, ruling_planets: fresh } });
  assert.deepEqual(c.events[0].windows[0].ruling, ["Sun"]);
  assert.equal(c.ruling_planets.cast_on, "2027-06-01");
});

test("KP payload carries both house lists and the consistency notes", () => {
  const c = curateKp(kpK);
  assert.deepEqual(c.events[0].sub_lord_occupies_or_owns, [1, 12]);
  assert.deepEqual(c.events[0].star_lord_occupies_or_owns, [3, 4, 10]);
  assert.deepEqual(c.events[0].houses_judged, [1, 3, 4, 10, 12]);
  assert.deepEqual(c.consistency_notes, ["children_without_marriage"]);
  assert.deepEqual(curateKp({ ...kpK, kp: { ...kpK.kp, notes: undefined } }).consistency_notes, []);
});

test("KP prompt keeps the AI on the computed verdicts and dates", () => {
  const p = SYSTEM_PROMPTS.kp;
  assert.match(p, /never[^\n]*(change|overrule)[^\n]*verdict/i);
  assert.match(p, /only the (dates|windows)/i);
  assert.match(p, /not_promised/);
  assert.match(p, /sub-lord occupies or owns/);
  assert.match(p, /children_without_marriage/);
});
