/**
 * Pure validation & routing helpers for the local preview server.
 */

import path from "node:path";

export const ALLOWED_CARDS = new Set([
  "profile",
  "architecture",
  "stats",
  "languages",
  "heatmap",
  "projects",
  "timeline",
]);

export const ALLOWED_THEMES = new Set(["retro-crt", "ruan-mei", "mono"]);
export const ALLOWED_VARIANTS = new Set(["dark", "light"]);
export const ALLOWED_MODES = new Set(["dot-matrix", "ascii", "pixel", "duotone"]);
export const ALLOWED_ASSET_EXTS = new Set([".svg", ".png", ".json", ".pdf"]);

export function parseCardRequest(pathname, searchParams) {
  const match = /^\/api\/card\/([a-z-]+)$/.exec(pathname);
  if (!match) return null;
  const card = match[1];
  if (!ALLOWED_CARDS.has(card)) {
    return { error: `Unknown card '${card}'` };
  }
  const theme = searchParams.get("theme") || "retro-crt";
  const variant = searchParams.get("variant") || "dark";
  const mode = searchParams.get("mode") || "dot-matrix";

  if (!ALLOWED_THEMES.has(theme)) return { error: `Invalid theme '${theme}'` };
  if (!ALLOWED_VARIANTS.has(variant)) return { error: `Invalid variant '${variant}'` };
  if (!ALLOWED_MODES.has(mode)) return { error: `Invalid portrait mode '${mode}'` };

  return { card, theme, variant, mode };
}

export const DEFAULT_REFRESH_HOURS = 6;
const HOUR_MS = 60 * 60 * 1000;

export function parseRefreshIntervalMs({ envHours, profileYmlText } = {}) {
  const fromEnv = Number(envHours);
  if (Number.isFinite(fromEnv) && fromEnv >= 0.25 && fromEnv <= 168) {
    return Math.round(fromEnv * HOUR_MS);
  }
  if (typeof profileYmlText === "string") {
    const match = /^\s*refresh_interval_hours:\s*(\d+(?:\.\d+)?)\s*$/m.exec(profileYmlText);
    if (match) {
      const parsed = Number(match[1]);
      if (Number.isFinite(parsed) && parsed >= 0.25 && parsed <= 168) {
        return Math.round(parsed * HOUR_MS);
      }
    }
  }
  return DEFAULT_REFRESH_HOURS * HOUR_MS;
}

export function computeNextRefreshDelayMs(lastSyncedMs, nowMs, intervalMs) {
  const safeInterval = Number.isFinite(intervalMs) && intervalMs > 0 ? intervalMs : DEFAULT_REFRESH_HOURS * HOUR_MS;
  if (!Number.isFinite(lastSyncedMs) || lastSyncedMs <= 0) {
    return { dueNow: true, delayMs: 0, nextSyncAtMs: nowMs };
  }
  const elapsed = Math.max(0, nowMs - lastSyncedMs);
  if (elapsed >= safeInterval) {
    return { dueNow: true, delayMs: 0, nextSyncAtMs: nowMs };
  }
  const delayMs = safeInterval - elapsed;
  return {
    dueNow: false,
    delayMs,
    nextSyncAtMs: lastSyncedMs + safeInterval,
  };
}

export function resolveSafeStaticPath(rootDir, urlPath) {
  let clean;
  try {
    clean = decodeURIComponent(String(urlPath || "").split("?")[0]);
  } catch {
    return null;
  }
  if (!clean || clean.includes("\0") || clean.includes("\\")) {
    return null;
  }
  const resolvedRoot = path.resolve(rootDir);
  if (clean === "/" || clean === "/index.html") {
    return path.join(resolvedRoot, "site", "index.html");
  }
  if (clean === "/style.css") {
    return path.join(resolvedRoot, "site", "style.css");
  }
  if (clean.startsWith("/assets/")) {
    const assetsBase = path.resolve(resolvedRoot, "assets");
    const rel = clean.slice("/assets/".length);
    if (!rel) return null;
    const candidate = path.resolve(assetsBase, rel);
    if (!candidate.startsWith(assetsBase + path.sep)) {
      return null;
    }
    const ext = path.extname(candidate).toLowerCase();
    if (!ALLOWED_ASSET_EXTS.has(ext)) {
      return null;
    }
    return candidate;
  }
  return null;
}
