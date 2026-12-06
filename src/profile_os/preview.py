"""Zero-dependency stdlib GitHub README preview server for port 3000."""

from __future__ import annotations

import html
import os
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from .security import SecurityError, resolve_confined_path, sanitize_http_url

PICTURE_BLOCK_RE = re.compile(
    r"<picture>\s*"
    r'<source\s+media="\(prefers-color-scheme:\s*light\)"\s+srcset="(?P<light>[^"]+)">\s*'
    r'<source\s+media="\(prefers-color-scheme:\s*dark\)"\s+srcset="(?P<dark>[^"]+)">\s*'
    r'<img\s+src="[^"]+"\s+alt="(?P<alt>[^"]*)"[^>]*>\s*'
    r"</picture>",
    re.MULTILINE,
)

LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")


def _safe_asset_href(raw: str) -> str:
    cleaned = raw.strip().lstrip("./")
    if cleaned.startswith("assets/") and cleaned.endswith(".svg") and ".." not in cleaned:
        return "/" + cleaned
    return ""


def _render_inline(text: str) -> str:
    """Safely render inline Markdown (**bold** and [label](url)) with strict HTML escaping."""
    tokens: list[str] = []

    def _stash_link(match: re.Match[str]) -> str:
        label = html.escape(match.group(1), quote=True)
        url = match.group(2).strip()
        if url.startswith("mailto:"):
            safe = url if "@" in url and not any(c in url for c in (" ", "<", ">", '"', "'")) else ""
        else:
            safe = sanitize_http_url(url)
        if not safe:
            return label
        idx = len(tokens)
        tokens.append(f'<a href="{html.escape(safe, quote=True)}" target="_blank" rel="noopener noreferrer">{label}</a>')
        return f"\x00LINK{idx}\x00"

    escaped = html.escape(LINK_RE.sub(_stash_link, text), quote=False)
    escaped = BOLD_RE.sub(r"<strong>\1</strong>", escaped)
    for idx, anchor in enumerate(tokens):
        escaped = escaped.replace(f"\x00LINK{idx}\x00", anchor)
    # Preserve spaced-capital heading entities used by the scholarly README
    escaped = escaped.replace("&amp;nbsp;", "&nbsp;").replace("&amp;amp;", "&amp;")
    return escaped


def render_markdown_to_html(markdown_text: str) -> str:
    """Convert the generated GitHub profile README.md into safe HTML blocks."""
    placeholders: dict[str, str] = {}

    def _stash_picture(match: re.Match[str]) -> str:
        light_src = _safe_asset_href(match.group("light"))
        dark_src = _safe_asset_href(match.group("dark"))
        alt = html.escape(match.group("alt"), quote=True)
        if not dark_src or not light_src:
            return ""
        key = f"@@PIC_{len(placeholders)}@@"
        figure_html = (
            f'<figure class="card-figure">'
            f'<img class="card-img" src="{dark_src}" data-dark="{dark_src}" data-light="{light_src}" alt="{alt}">'
            f"</figure>"
        )
        if dark_src == "/assets/header.svg":
            figure_html = f'<div class="crt-screen-wrapper">{figure_html}</div>'
        placeholders[key] = figure_html
        return f"\n{key}\n"

    processed = PICTURE_BLOCK_RE.sub(_stash_picture, markdown_text)
    lines = processed.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line in placeholders:
            out.append(placeholders[line])
            i += 1
            continue
        if line == '<p align="center">───────── ✦ ─────────</p>':
            out.append('<div class="ornament" aria-hidden="true">───────── ✦ ─────────</div>')
            i += 1
            continue
        if line.startswith("### "):
            out.append(f"<h3>{_render_inline(line[4:])}</h3>")
            i += 1
            continue
        if line.startswith("## "):
            out.append(f"<h2>{_render_inline(line[3:])}</h2>")
            i += 1
            continue
        if line.startswith("# "):
            out.append(f"<h1>{_render_inline(line[2:])}</h1>")
            i += 1
            continue
        if line.startswith("- "):
            items: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(f"<li>{_render_inline(lines[i].strip()[2:])}</li>")
                i += 1
            out.append(f"<ul>{''.join(items)}</ul>")
            continue
        if line.startswith("|") and line.endswith("|"):
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
                i += 1
            if len(rows) >= 2 and all(set(c.replace(":", "").replace("-", "").strip()) == set() for c in rows[1]):
                header_html = "".join(f"<th>{_render_inline(c)}</th>" for c in rows[0])
                body_rows = []
                for r in rows[2:]:
                    body_rows.append("<tr>" + "".join(f"<td>{_render_inline(c)}</td>" for c in r) + "</tr>")
                out.append(
                    f'<div class="table-wrap"><table><thead><tr>{header_html}</tr></thead>'
                    f"<tbody>{''.join(body_rows)}</tbody></table></div>"
                )
            continue
        out.append(f"<p>{_render_inline(line)}</p>")
        i += 1
    return "\n".join(out)


def render_preview_page(root: Path, username: str = "priyankparan") -> str:
    """Render a minimal GitHub-style monochrome README viewer page."""
    readme_path = root / "README.md"
    md = readme_path.read_text(encoding="utf-8") if readme_path.exists() else "# README.md not built yet."
    body_html = render_markdown_to_html(md)
    safe_user = html.escape(username, quote=True)
    return f"""<!DOCTYPE html>
<html lang="en" data-mode="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{safe_user}/{safe_user} · README.md</title>
  <style>
    :root {{
      --bg: #000000;
      --surface: #0a0a0a;
      --border: #262626;
      --text: #ffffff;
      --muted: #a3a3a3;
      --link: #ffffff;
    }}
    html[data-mode="light"] {{
      --bg: #ffffff;
      --surface: #fafafa;
      --border: #dcdcdc;
      --text: #000000;
      --muted: #525252;
      --link: #000000;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      font-size: 15px;
      line-height: 1.65;
      -webkit-font-smoothing: antialiased;
    }}
    .topbar {{
      position: sticky;
      top: 0;
      z-index: 10;
      background: var(--bg);
      border-bottom: 1px solid var(--border);
    }}
    .topbar-inner {{
      max-width: 920px;
      margin: 0 auto;
      padding: 12px 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }}
    .repo-path {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 13px;
      color: var(--muted);
    }}
    .repo-path strong {{ color: var(--text); font-weight: 600; }}
    .mode-group {{
      display: inline-flex;
      border: 1px solid var(--border);
      border-radius: 6px;
      overflow: hidden;
    }}
    .mode-btn {{
      appearance: none;
      border: 0;
      background: transparent;
      color: var(--muted);
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 12px;
      padding: 6px 12px;
      cursor: pointer;
    }}
    .mode-btn[aria-pressed="true"] {{
      background: var(--text);
      color: var(--bg);
      font-weight: 600;
    }}
    main {{
      max-width: 920px;
      margin: 28px auto 64px;
      padding: 0 20px;
    }}
    article.readme {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 32px;
      background: var(--bg);
    }}
    .card-figure {{
      margin: 18px 0;
    }}
    .card-figure:first-child {{ margin-top: 0; }}
    .card-img {{
      display: block;
      width: 100%;
      height: auto;
    }}
    .crt-screen-wrapper {{
      position: relative;
      margin: 0 0 18px;
      border-radius: 7px;
      overflow: hidden;
    }}
    .crt-screen-wrapper .card-figure {{
      margin: 0;
    }}
    html[data-mode="dark"] .crt-screen-wrapper {{
      box-shadow: 0 0 0 1px rgba(57, 255, 20, 0.16), 0 0 18px rgba(57, 255, 20, 0.08);
    }}
    html[data-mode="dark"] .crt-screen-wrapper .card-img {{
      filter: drop-shadow(0 0 6px rgba(57, 255, 20, 0.12));
    }}
    html[data-mode="dark"] .crt-screen-wrapper::after {{
      content: "";
      position: absolute;
      inset: 0;
      pointer-events: none;
      border-radius: inherit;
      background:
        repeating-linear-gradient(
          to bottom,
          rgba(0, 0, 0, 0.2) 0px,
          rgba(0, 0, 0, 0.2) 1px,
          transparent 1px,
          transparent 3px
        ),
        radial-gradient(ellipse at center, transparent 65%, rgba(57, 255, 20, 0.04) 100%);
    }}
    html[data-mode="light"] .crt-screen-wrapper {{
      box-shadow: none;
    }}
    html[data-mode="light"] .crt-screen-wrapper .card-img {{
      filter: none;
    }}
    html[data-mode="light"] .crt-screen-wrapper::after {{
      display: none;
    }}
    h3 {{
      font-size: 14px;
      font-weight: 600;
      letter-spacing: 0.06em;
      margin: 22px 0 12px;
      color: var(--text);
    }}
    p {{
      margin: 0 0 14px;
      color: var(--text);
    }}
    ul {{
      margin: 0 0 14px;
      padding-left: 20px;
    }}
    li {{
      margin-bottom: 6px;
    }}
    a {{
      color: var(--link);
      text-decoration: underline;
      text-underline-offset: 3px;
    }}
    .ornament {{
      text-align: center;
      color: var(--muted);
      margin: 22px 0;
      font-size: 13px;
      letter-spacing: 0.08em;
    }}
    .table-wrap {{
      overflow-x: auto;
      margin: 12px 0 16px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      text-align: left;
      padding: 9px 12px;
      border: 1px solid var(--border);
      vertical-align: top;
    }}
    th {{
      background: var(--surface);
      font-weight: 600;
    }}
    @media (max-width: 640px) {{
      article.readme {{ padding: 18px; }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="repo-path"><strong>{safe_user}</strong> / README.md</div>
      <div class="mode-group" role="group" aria-label="GitHub appearance mode">
        <button type="button" class="mode-btn" data-set-mode="dark" aria-pressed="true">Dark</button>
        <button type="button" class="mode-btn" data-set-mode="light" aria-pressed="false">Light</button>
      </div>
    </div>
  </header>
  <main>
    <article class="readme">
      {body_html}
    </article>
  </main>
  <script>
    (function () {{
      function setMode(mode) {{
        document.documentElement.setAttribute("data-mode", mode);
        document.querySelectorAll(".mode-btn").forEach(function (btn) {{
          btn.setAttribute("aria-pressed", btn.getAttribute("data-set-mode") === mode ? "true" : "false");
        }});
        document.querySelectorAll("img.card-img").forEach(function (img) {{
          var nextSrc = img.getAttribute(mode === "light" ? "data-light" : "data-dark");
          if (nextSrc) img.setAttribute("src", nextSrc);
        }});
      }}
      document.querySelectorAll(".mode-btn").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          setMode(btn.getAttribute("data-set-mode") || "dark");
        }});
      }});
    }})();
  </script>
</body>
</html>
"""


def serve_readme_preview(root: Path, *, host: str = "0.0.0.0", port: int = 3000, username: str = "priyankparan") -> None:
    """Start a minimal read-only HTTP server on port 3000 previewing README.md and ./assets/*.svg."""
    assets_root = (root / "assets").resolve()

    class PreviewHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            del format, args

        def _send(self, status: HTTPStatus, body: bytes, content_type: str, extra_headers: dict[str, str] | None = None) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = unquote(parsed.path)
            if path in ("/", "/index.html", "/README.md"):
                page = render_preview_page(root, username=username).encode("utf-8")
                self._send(HTTPStatus.OK, page, "text/html; charset=utf-8")
                return
            if path.startswith("/assets/") and path.endswith(".svg"):
                rel = path.lstrip("/")
                try:
                    resolved = resolve_confined_path(assets_root, rel.removeprefix("assets/"))
                except SecurityError:
                    self._send(HTTPStatus.FORBIDDEN, b"Forbidden", "text/plain; charset=utf-8")
                    return
                if not resolved.exists() or not resolved.is_file():
                    self._send(HTTPStatus.NOT_FOUND, b"Not found", "text/plain; charset=utf-8")
                    return
                self._send(
                    HTTPStatus.OK,
                    resolved.read_bytes(),
                    "image/svg+xml; charset=utf-8",
                    {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"},
                )
                return
            self._send(HTTPStatus.NOT_FOUND, b"Not found", "text/plain; charset=utf-8")

    port_num = int(os.environ.get("PORT", port))
    server = ThreadingHTTPServer((host, port_num), PreviewHandler)
    print(f"GitHub README preview listening on http://{host}:{port_num}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
