import test from "node:test";
import assert from "node:assert/strict";
import { parseCardRequest, resolveSafeStaticPath } from "./preview-utils.mjs";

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

test("resolveSafeStaticPath blocks directory traversal", () => {
  assert.equal(resolveSafeStaticPath("/repo", "/assets/../../etc/passwd"), null);
  assert.equal(resolveSafeStaticPath("/repo", "/"), "/repo/site/index.html");
  assert.equal(resolveSafeStaticPath("/repo", "/assets/profile.svg"), "/repo/assets/profile.svg");
});
