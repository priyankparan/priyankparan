/**
 * Pure validation & routing helpers for the local preview server.
 */

export const ALLOWED_CARDS = new Set([
  "profile",
  "stats",
  "languages",
  "heatmap",
  "projects",
  "timeline",
]);

export const ALLOWED_THEMES = new Set(["retro-crt", "ruan-mei", "mono"]);
export const ALLOWED_VARIANTS = new Set(["dark", "light"]);
export const ALLOWED_MODES = new Set(["dot-matrix", "ascii", "pixel", "duotone"]);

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

export function resolveSafeStaticPath(rootDir, urlPath) {
  const clean = decodeURIComponent(urlPath.split("?")[0]);
  if (clean.includes("..")) return null;
  if (clean === "/" || clean === "/index.html") {
    return `${rootDir}/site/index.html`;
  }
  if (clean === "/style.css") {
    return `${rootDir}/site/style.css`;
  }
  if (clean.startsWith("/assets/")) {
    return `${rootDir}${clean}`;
  }
  return null;
}
