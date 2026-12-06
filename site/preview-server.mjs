/**
 * Zero-dependency local preview server for Living Profile Engine (port 3000).
 * Serves the generated GitHub Pages site + live on-demand SVG rendering via profile_os.
 */

import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { execFile } from "node:child_process";
import { fileURLToPath } from "node:url";
import {
  computeNextRefreshDelayMs,
  parseCardRequest,
  parseRefreshIntervalMs,
  resolveSafeStaticPath,
} from "./preview-utils.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");
const PORT = Number(process.env.PORT || 3000);

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml; charset=utf-8",
  ".png": "image/png",
  ".json": "application/json; charset=utf-8",
  ".pdf": "application/pdf",
  ".md": "text/markdown; charset=utf-8",
};

const renderCache = new Map();

function loadRefreshIntervalMs() {
  let profileYmlText = "";
  const profilePath = path.join(ROOT, "profile.yml");
  if (fs.existsSync(profilePath)) {
    profileYmlText = fs.readFileSync(profilePath, "utf-8");
  }
  return parseRefreshIntervalMs({
    envHours: process.env.REFRESH_INTERVAL_HOURS,
    profileYmlText,
  });
}

function readLastSyncedMs() {
  const candidates = [
    path.join(ROOT, "assets", "STATUS.json"),
    path.join(ROOT, ".cache", "profile_os", "last_raw.json"),
    path.join(ROOT, "assets", "profile.json"),
  ];
  for (const file of candidates) {
    if (fs.existsSync(file)) {
      try {
        return fs.statSync(file).mtimeMs;
      } catch {
        // continue to next candidate
      }
    }
  }
  return 0;
}

const REFRESH_INTERVAL_MS = loadRefreshIntervalMs();
const syncState = {
  intervalMs: REFRESH_INTERVAL_MS,
  intervalHours: REFRESH_INTERVAL_MS / (60 * 60 * 1000),
  lastSyncedMs: readLastSyncedMs(),
  nextSyncAtMs: 0,
  refreshing: false,
  lastError: null,
};

let refreshTimer = null;

function scheduleNextAutoRefresh() {
  if (refreshTimer) {
    clearTimeout(refreshTimer);
    refreshTimer = null;
  }
  const now = Date.now();
  const plan = computeNextRefreshDelayMs(syncState.lastSyncedMs, now, syncState.intervalMs);
  syncState.nextSyncAtMs = plan.dueNow ? now + syncState.intervalMs : plan.nextSyncAtMs;
  const delay = plan.dueNow ? 0 : plan.delayMs;
  refreshTimer = setTimeout(() => {
    runAutoRefresh();
  }, delay);
  if (typeof refreshTimer.unref === "function") {
    refreshTimer.unref();
  }
}

function runAutoRefresh() {
  if (syncState.refreshing) {
    return;
  }
  syncState.refreshing = true;
  execFile(
    "python3",
    ["-m", "profile_os", "build", "--lane", "slow"],
    {
      cwd: ROOT,
      env: { ...process.env, PYTHONPATH: path.join(ROOT, "src") },
      maxBuffer: 4 * 1024 * 1024,
    },
    (err, stdout, stderr) => {
      syncState.refreshing = false;
      const completedAt = Date.now();
      if (err) {
        syncState.lastError = (stderr || err.message || "Refresh failed").trim();
        console.error(`[profile-os auto-refresh] failed (keeping last good data): ${syncState.lastError}`);
      } else {
        syncState.lastError = null;
        syncState.lastSyncedMs = readLastSyncedMs() || completedAt;
        renderCache.clear();
        console.log(`[profile-os auto-refresh] ${stdout.trim()}`);
      }
      // Schedule the next automatic refresh 6 hours from now
      syncState.nextSyncAtMs = completedAt + syncState.intervalMs;
      refreshTimer = setTimeout(() => {
        runAutoRefresh();
      }, syncState.intervalMs);
      if (typeof refreshTimer.unref === "function") {
        refreshTimer.unref();
      }
    }
  );
}

function renderCardViaPython({ card, theme, variant, mode }) {
  const key = `${card}:${theme}:${variant}:${mode}`;
  if (renderCache.has(key)) {
    return Promise.resolve(renderCache.get(key));
  }
  const pySnippet = [
    "import sys, json",
    "from pathlib import Path",
    "from profile_os.config import load_config, load_theme",
    "from profile_os.cli import collect_raw_data",
    "from profile_os.normalize import normalize_profile",
    "from profile_os.render.cards import (",
    "  render_architecture_card, render_profile_card, render_stats_card, render_languages_card,",
    "  render_heatmap_card, render_projects_card, render_timeline_card,",
    ")",
    "root = Path(sys.argv[1])",
    "card, theme_name, variant, mode = sys.argv[2:6]",
    "cfg = load_config(root)",
    "theme = load_theme(root, theme_name, cfg.get('theme'))",
    "cached_raw = root / '.cache' / 'profile_os' / 'last_raw.json'",
    "raw = json.loads(cached_raw.read_text(encoding='utf-8')) if cached_raw.exists() else collect_raw_data(cfg, root=root, lane='slow')",
    "profile = normalize_profile(cfg, raw)",
    "builders = {",
    "  'profile': lambda: render_profile_card(profile, theme, cfg, root, variant=variant, mode_override=mode),",
    "  'architecture': lambda: render_architecture_card(profile, theme, variant=variant),",
    "  'stats': lambda: render_stats_card(profile, theme, variant=variant),",
    "  'languages': lambda: render_languages_card(profile, theme, variant=variant),",
    "  'heatmap': lambda: render_heatmap_card(profile, theme, variant=variant),",
    "  'projects': lambda: render_projects_card(profile, theme, variant=variant),",
    "  'timeline': lambda: render_timeline_card(profile, theme, variant=variant),",
    "}",
    "sys.stdout.write(builders[card]())",
  ].join("\n");

  return new Promise((resolve, reject) => {
    execFile(
      "python3",
      ["-c", pySnippet, ROOT, card, theme, variant, mode],
      {
        cwd: ROOT,
        env: { ...process.env, PYTHONPATH: path.join(ROOT, "src") },
        maxBuffer: 4 * 1024 * 1024,
      },
      (err, stdout, stderr) => {
        if (err) {
          reject(new Error(stderr || err.message));
          return;
        }
        renderCache.set(key, stdout);
        resolve(stdout);
      }
    );
  });
}

const BASE_SECURITY_HEADERS = {
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
};

const SVG_CSP = "default-src 'none'; style-src 'unsafe-inline'";

const server = http.createServer(async (req, res) => {
  try {
    const method = (req.method || "GET").toUpperCase();
    if (method !== "GET" && method !== "HEAD") {
      res.writeHead(405, {
        ...BASE_SECURITY_HEADERS,
        Allow: "GET, HEAD",
        "Content-Type": "application/json; charset=utf-8",
      });
      res.end(JSON.stringify({ error: "Method not allowed" }));
      return;
    }

    const url = new URL(req.url || "/", `http://localhost:${PORT}`);
    if (url.pathname === "/api/sync-status") {
      res.writeHead(200, {
        ...BASE_SECURITY_HEADERS,
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "no-cache",
      });
      res.end(
        method === "HEAD"
          ? undefined
          : JSON.stringify({
              intervalHours: syncState.intervalHours,
              lastSyncedAt: syncState.lastSyncedMs ? new Date(syncState.lastSyncedMs).toISOString() : null,
              nextSyncAt: syncState.nextSyncAtMs ? new Date(syncState.nextSyncAtMs).toISOString() : null,
              refreshing: syncState.refreshing,
            })
      );
      return;
    }

    if (url.pathname.startsWith("/api/card/")) {
      const parsed = parseCardRequest(url.pathname, url.searchParams);
      if (!parsed || parsed.error) {
        res.writeHead(400, { ...BASE_SECURITY_HEADERS, "Content-Type": "application/json; charset=utf-8" });
        res.end(JSON.stringify({ error: parsed?.error || "Invalid request" }));
        return;
      }
      const svgHeaders = {
        ...BASE_SECURITY_HEADERS,
        "Content-Type": "image/svg+xml; charset=utf-8",
        "Content-Security-Policy": SVG_CSP,
        "Cache-Control": "no-cache",
      };
      // Fast-path: serve prebuilt static SVG when matching default retro-crt + dot-matrix
      if (parsed.theme === "retro-crt" && parsed.mode === "dot-matrix") {
        const suffix = parsed.variant === "light" ? "-light" : "";
        const staticSvg = path.join(ROOT, "assets", `${parsed.card}${suffix}.svg`);
        if (fs.existsSync(staticSvg)) {
          res.writeHead(200, svgHeaders);
          res.end(method === "HEAD" ? undefined : fs.readFileSync(staticSvg));
          return;
        }
      }
      const svg = await renderCardViaPython(parsed);
      res.writeHead(200, svgHeaders);
      res.end(method === "HEAD" ? undefined : svg);
      return;
    }

    const filePath = resolveSafeStaticPath(ROOT, url.pathname);
    if (!filePath || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
      res.writeHead(404, { ...BASE_SECURITY_HEADERS, "Content-Type": "text/plain; charset=utf-8" });
      res.end(method === "HEAD" ? undefined : "Not Found");
      return;
    }

    const ext = path.extname(filePath).toLowerCase();
    const headers = {
      ...BASE_SECURITY_HEADERS,
      "Content-Type": MIME[ext] || "application/octet-stream",
    };
    if (ext === ".svg") {
      headers["Content-Security-Policy"] = SVG_CSP;
    }
    if (ext === ".html" || ext === ".svg" || ext === ".json" || ext === ".md") {
      headers["Cache-Control"] = "no-cache";
    }
    res.writeHead(200, headers);
    if (method === "HEAD") {
      res.end();
      return;
    }
    fs.createReadStream(filePath).pipe(res);
  } catch (err) {
    console.error("[profile-os preview-server] request error:", err);
    res.writeHead(500, { ...BASE_SECURITY_HEADERS, "Content-Type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ error: "Internal server error" }));
  }
});

server.listen(PORT, "0.0.0.0", () => {
  scheduleNextAutoRefresh();
  console.log(
    `Living Profile Engine preview running at http://localhost:${PORT} (auto-refresh every ${syncState.intervalHours}h)`
  );
});
