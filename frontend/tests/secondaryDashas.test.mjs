import { test } from "node:test";
import assert from "node:assert/strict";
import { secondaryDashas } from "../src/lib/secondaryDashas.ts";

const ad = (lord, start, end, active = false) => ({ lord, start: start + "T00:00:00Z", end: end + "T00:00:00Z", active, years: 1, level: "Antardasha" });
const md = (lord, start, end, active, ads, extra = {}) => ({ lord, start: start + "T00:00:00Z", end: end + "T00:00:00Z", active, years: 4, level: "Mahadasha", antardashas: ads, ...extra });

const tree = (system, kind, extra = {}) => ({
  system, kind, start_lord: "A", mahadashas: [
    md("A", "2020-01-01", "2024-01-01", false, [ad("A", "2020-01-01", "2022-01-01"), ad("B", "2022-01-01", "2024-01-01")]),
    md("B", "2024-01-01", "2028-01-01", true, [ad("B", "2024-01-01", "2026-01-01"), ad("C", "2026-01-01", "2027-01-01", true), ad("A", "2027-01-01", "2028-01-01")], { planet: "Sun" }),
    md("C", "2028-01-01", "2032-01-01", false, [ad("C", "2028-01-01", "2030-01-01"), ad("A", "2030-01-01", "2031-01-01"), ad("B", "2031-01-01", "2032-01-01")]),
  ], active: { mahadasha: "B", antardasha: "C" }, ...extra,
});

test("keeps only the current period and the next three antardashas per system", () => {
  const out = secondaryDashas({ yogini: tree("Yogini", "yogini"), ashtottari: tree("Ashtottari", "planet", { applicable: false, applicable_reason: "not met" }), chara: tree("Chara", "sign") });
  assert.deepEqual(Object.keys(out), ["yogini", "ashtottari", "chara"]);
  const y = out.yogini;
  assert.deepEqual(y.current, { mahadasha: "B", mahadasha_planet: "Sun", mahadasha_period: { from: "2024-01-01", to: "2028-01-01" }, antardasha: "C", antardasha_period: { from: "2026-01-01", to: "2027-01-01" } });
  assert.deepEqual(y.upcoming.map((u) => `${u.mahadasha}/${u.antardasha}@${u.from}`), ["B/A@2027-01-01", "C/C@2028-01-01", "C/A@2030-01-01"]);
  assert.equal(out.ashtottari.applicable, false);
  assert.equal(out.ashtottari.applicable_reason, "not met");
  assert.equal("mahadashas" in y, false);
  // small: no full trees
  assert.ok(JSON.stringify(out).length < 2500);
});

test("missing systems and charts outside every period", () => {
  assert.equal(secondaryDashas(undefined), undefined);
  const t = tree("Chara", "sign"); t.mahadashas.forEach((m) => { m.active = false; m.antardashas.forEach((a) => (a.active = false)); });
  t.active = { mahadasha: null, antardasha: null };
  assert.equal(secondaryDashas({ chara: t }).chara.current, null);
});

test("never reveals the birth date (Chara's first period starts at birth)", () => {
  const t = tree("Chara", "sign");
  const out = secondaryDashas({ chara: t }, "2024-01-01T01:21:00Z");
  const s = JSON.stringify(out);
  assert.equal(s.includes("2024-01-01"), false);
  assert.equal(out.chara.current.mahadasha_period.from, "birth");
});

test("Kalachakra carries its pada table and the gati of each Mahadasha it lists", () => {
  const t = tree("Kalachakra", "sign", {
    moon_nakshatra: "Jyeshtha", moon_pada: 2, group: "apasavya", paramayus: 83, deha: "Libra", jeeva: "Virgo",
    balance_years: 15.34, system_meta: { source: "BPHS" },
  });
  t.mahadashas[1].gati = null;
  t.mahadashas[2].gati = "Simhavalokana";
  const out = secondaryDashas({ kalachakra: t });
  assert.deepEqual(Object.keys(out), ["kalachakra"]);
  const k = out.kalachakra;
  assert.deepEqual(k.pada_table, { moon_nakshatra: "Jyeshtha", moon_pada: 2, group: "apasavya", paramayus: 83, deha: "Libra", jeeva: "Virgo" });
  assert.equal(k.current.mahadasha_gati, undefined);
  assert.deepEqual(k.upcoming.map((u) => u.mahadasha_gati), [undefined, "Simhavalokana", "Simhavalokana"]);
  // the other systems carry none of this
  const y = secondaryDashas({ yogini: tree("Yogini", "yogini") }).yogini;
  assert.equal("pada_table" in y, false);
});

test("dates are the birth place's calendar days, the same the screen and the PDF show", () => {
  const t = tree("Yogini", "yogini");
  const late = (iso) => iso.replace("T00:00:00Z", "T20:00:00Z");     // 20:00 UTC = 01:30 IST next day
  t.mahadashas.forEach((m) => { m.start = late(m.start); m.end = late(m.end); m.antardashas.forEach((a) => { a.start = late(a.start); a.end = late(a.end); }); });
  const ist = secondaryDashas({ yogini: t }, undefined, { tz_offset_hours: 5.5, timezone: "Asia/Kolkata" }).yogini;
  assert.deepEqual(ist.current.antardasha_period, { from: "2026-01-02", to: "2027-01-02" });
  const utc = secondaryDashas({ yogini: t }).yogini;
  assert.deepEqual(utc.current.antardasha_period, { from: "2026-01-01", to: "2027-01-01" });
});
