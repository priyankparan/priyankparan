import test from "node:test";
import assert from "node:assert/strict";
import {
  computeNextRefreshDelayMs,
  parseCardRequest,
  parseRefreshIntervalMs,
  resolveSafeStaticPath,
} from "./preview-utils.mjs";

test("parseCardRequest accepts valid theme, variant, and portrait mode", () => {
  const params = new URLSearchParams("theme=ruan-mei&variant=light&mode=ascii");
  const parsed = parseCardRequest("/api/card/profile", params);
  assert.deepEqual(parsed, {
    card: "profile",
    theme: "ruan-mei",
    variant: "light",
    mode: "ascii",
  });
});

test("parseCardRequest rejects unknown card or injected parameters", () => {
  const badCard = parseCardRequest("/api/card/evil", new URLSearchParams());
  assert.ok(badCard?.error);

  const badTheme = parseCardRequest("/api/card/stats", new URLSearchParams("theme=../../etc/passwd"));
  assert.ok(badTheme?.error);

  const badMode = parseCardRequest("/api/card/profile", new URLSearchParams("mode=shell"));
  assert.ok(badMode?.error);
});

test("resolveSafeStaticPath blocks directory traversal, malformed URIs, and disallowed asset types", () => {
  assert.equal(resolveSafeStaticPath("/repo", "/assets/../../etc/passwd"), null);
  assert.equal(resolveSafeStaticPath("/repo", "/assets/%2e%2e/%2e%2e/etc/passwd"), null);
  assert.equal(resolveSafeStaticPath("/repo", "/assets/%E0%A4%A"), null);
  assert.equal(resolveSafeStaticPath("/repo", "/assets/script.sh"), null);
  assert.equal(resolveSafeStaticPath("/repo", "/assets/profile.svg\0.png"), null);
  assert.equal(resolveSafeStaticPath("/repo", "/"), "/repo/site/index.html");
  assert.equal(resolveSafeStaticPath("/repo", "/assets/profile.svg"), "/repo/assets/profile.svg");
});

test("parseRefreshIntervalMs defaults to 6 hours and parses profile.yml or env overrides", () => {
  const sixHoursMs = 6 * 60 * 60 * 1000;
  assert.equal(parseRefreshIntervalMs({}), sixHoursMs);
  assert.equal(
    parseRefreshIntervalMs({ profileYmlText: "automation:\n  refresh_interval_hours: 6\n" }),
    sixHoursMs
  );
  assert.equal(
    parseRefreshIntervalMs({ envHours: "12", profileYmlText: "refresh_interval_hours: 6" }),
    12 * 60 * 60 * 1000
  );
  assert.equal(parseRefreshIntervalMs({ envHours: "invalid" }), sixHoursMs);
});

test("computeNextRefreshDelayMs schedules accurately before and after 6 hours", () => {
  const sixHoursMs = 6 * 60 * 60 * 1000;
  const base = Date.UTC(2026, 11, 5, 6, 0, 0);

  const fresh = computeNextRefreshDelayMs(base, base + 2 * 60 * 60 * 1000, sixHoursMs);
  assert.equal(fresh.dueNow, false);
  assert.equal(fresh.delayMs, 4 * 60 * 60 * 1000);
  assert.equal(fresh.nextSyncAtMs, base + sixHoursMs);

  const overdue = computeNextRefreshDelayMs(base, base + sixHoursMs + 1000, sixHoursMs);
  assert.equal(overdue.dueNow, true);
  assert.equal(overdue.delayMs, 0);

  const missing = computeNextRefreshDelayMs(0, base, sixHoursMs);
  assert.equal(missing.dueNow, true);
  assert.equal(missing.delayMs, 0);
});
