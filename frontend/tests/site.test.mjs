import { test } from "node:test";
import assert from "node:assert/strict";
import { apiPath, normaliseBasePath, vanshavaliLinks } from "../src/lib/site.ts";

test("vanshavaliLinks points back to Vanshavali and to its Donate (support) section", () => {
  assert.deepEqual(vanshavaliLinks("https://vanshavali.app"), {
    home: "https://vanshavali.app/",
    donate: "https://vanshavali.app/about#support",
  });
  assert.deepEqual(vanshavaliLinks(" https://vanshavali.app/ "), {
    home: "https://vanshavali.app/",
    donate: "https://vanshavali.app/about#support",
  });
});

test("vanshavaliLinks hides the bar for anything but plain HTTPS", () => {
  for (const bad of [undefined, "", "   ", "http://vanshavali.app", "javascript:alert(1)", "https://u:p@vanshavali.app", "vanshavali.app", "//vanshavali.app"]) {
    assert.equal(vanshavaliLinks(bad), null, String(bad));
  }
});

test("base path is normalised and prefixes this app's own API routes", () => {
  assert.equal(normaliseBasePath(undefined), "");
  assert.equal(normaliseBasePath(""), "");
  assert.equal(normaliseBasePath("/hora/"), "/hora");
  assert.equal(normaliseBasePath("/apps/hora"), "/apps/hora");
  assert.equal(normaliseBasePath("hora"), "");
  assert.equal(normaliseBasePath("https://evil.example"), "");
  assert.equal(normaliseBasePath("//evil.example"), "");
  assert.equal(apiPath("/api/kundali", ""), "/api/kundali");
  assert.equal(apiPath("/api/geocode?q=x", "/hora"), "/hora/api/geocode?q=x");
});
