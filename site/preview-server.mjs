/**
 * Zero-dependency local preview server for Living Profile Engine (port 3000).
 * Serves the generated GitHub Pages site + live on-demand SVG rendering via profile_os.
 */

import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { execFile } from "node:child_process";
import { fileURLToPath } from "node:url";
import { parseCardRequest, resolveSafeStaticPath } from "./preview-utils.mjs";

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

function renderCardViaPython({ card, theme, variant, mode }) {
  const key = `${card}:${theme}:${variant}:${mode}`;
  if (renderCache.has(key)) {
    return Promise.resolve(renderCache.get(key));
  }
  const pySnippet = [
    "import sys, json",
    "from pathlib import Path",
    "from profile_os.config import load_config, load_theme",
    "from profile_os.collectors.sample import build_sample_raw_data",
    "from profile_os.normalize import normalize_profile",
    "from profile_os.render.cards import (",
    "  render_profile_card, render_stats_card, render_languages_card,",
    "  render_heatmap_card, render_projects_card, render_timeline_card,",
    ")",
    "root = Path(sys.argv[1])",
    "card, theme_name, variant, mode = sys.argv[2:6]",
    "cfg = load_config(root)",
    "theme = load_theme(root, theme_name, cfg.get('theme'))",
    "cached_raw = root / '.cache' / 'profile_os' / 'last_raw.json'",
    "raw = json.loads(cached_raw.read_text(encoding='utf-8')) if cached_raw.exists() else build_sample_raw_data(cfg['identity']['username'])",
    "profile = normalize_profile(cfg, raw)",
    "builders = {",
    "  'profile': lambda: render_profile_card(profile, theme, cfg, root, variant=variant, mode_override=mode),",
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

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url || "/", `http://localhost:${PORT}`);
    if (url.pathname.startsWith("/api/card/")) {
      const parsed = parseCardRequest(url.pathname, url.searchParams);
      if (!parsed || parsed.error) {
        res.writeHead(400, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ error: parsed?.error || "Invalid request" }));
        return;
      }
      // Fast-path: serve prebuilt static SVG when matching default retro-crt + dot-matrix
      if (parsed.theme === "retro-crt" && parsed.mode === "dot-matrix") {
        const suffix = parsed.variant === "light" ? "-light" : "";
        const staticSvg = path.join(ROOT, "assets", `${parsed.card}${suffix}.svg`);
        if (fs.existsSync(staticSvg)) {
          res.writeHead(200, { "Content-Type": "image/svg+xml; charset=utf-8", "Cache-Control": "no-cache" });
          res.end(fs.readFileSync(staticSvg));
          return;
        }
      }
      const svg = await renderCardViaPython(parsed);
      res.writeHead(200, { "Content-Type": "image/svg+xml; charset=utf-8", "Cache-Control": "no-cache" });
      res.end(svg);
      return;
    }

    const filePath = resolveSafeStaticPath(ROOT, url.pathname);
    if (!filePath || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
      res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("Not Found");
      return;
    }

    const ext = path.extname(filePath).toLowerCase();
    res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
    fs.createReadStream(filePath).pipe(res);
  } catch (err) {
    res.writeHead(500, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ error: String(err) }));
  }
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`Living Profile Engine preview running at http://localhost:${PORT}`);
});
