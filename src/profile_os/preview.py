"""Zero-dependency stdlib GitHub README preview server for port 3000."""

from __future__ import annotations

import html
import json
import os
import re
import xml.etree.ElementTree as ET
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
        if dark_src == "/assets/languages-d3.svg":
            figure_html = (
                f'<figure class="card-figure d3-lang-figure">'
                f'<img class="card-img d3-fallback-img" src="{dark_src}" data-dark="{dark_src}" data-light="{light_src}" alt="{alt}">'
                f'<div id="d3-lang-mount" class="d3-lang-mount" hidden></div>'
                f"</figure>"
            )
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
        if line == '<p align="center">':
            inner_blocks: list[str] = []
            j = i + 1
            closed = False
            while j < len(lines):
                inner = lines[j].strip()
                if inner == "</p>":
                    closed = True
                    break
                if inner:
                    inner_blocks.append(inner)
                j += 1
            if closed and inner_blocks and all(tok in placeholders for tok in inner_blocks):
                out.append('<div class="metrics-pair-grid">' + "".join(placeholders[tok] for tok in inner_blocks) + "</div>")
                i = j + 1
                continue
        if line == '<div align="center">':
            centered_lines: list[str] = []
            j = i + 1
            closed = False
            while j < len(lines):
                inner = lines[j].strip()
                if inner == "</div>":
                    closed = True
                    break
                if inner:
                    centered_lines.append(inner)
                j += 1
            if closed:
                rendered_inner = "".join(f"<p>{_render_inline(cl)}</p>" for cl in centered_lines)
                out.append(f'<div class="center-block">{rendered_inner}</div>')
                i = j + 1
                continue
        if line in ('<p align="center">───────── ✿ ─────────</p>', '<p align="center">───────── ✦ ─────────</p>'):
            out.append(
                '<div class="ornament" aria-hidden="true">'
                '<span class="ornament-rule"></span>'
                '<svg class="ornament-blossom" viewBox="0 0 24 24" width="16" height="16">'
                '<g fill="currentColor">'
                '<ellipse cx="12" cy="5.8" rx="2.6" ry="4.2"/>'
                '<ellipse cx="12" cy="5.8" rx="2.6" ry="4.2" transform="rotate(72 12 12)"/>'
                '<ellipse cx="12" cy="5.8" rx="2.6" ry="4.2" transform="rotate(144 12 12)"/>'
                '<ellipse cx="12" cy="5.8" rx="2.6" ry="4.2" transform="rotate(216 12 12)"/>'
                '<ellipse cx="12" cy="5.8" rx="2.6" ry="4.2" transform="rotate(288 12 12)"/>'
                '</g>'
                '<circle cx="12" cy="12" r="2.2" class="ornament-core"/>'
                "</svg>"
                '<span class="ornament-rule"></span>'
                "</div>"
            )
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


def _extract_d3_language_meta(root: Path) -> tuple[list[dict[str, object]], str, str]:
    """Read language distribution payload, subtitle, and repo count from generated languages-d3.svg."""
    svg_path = root / "assets" / "languages-d3.svg"
    if not svg_path.exists():
        return ([], "", "")
    try:
        tree = ET.fromstring(svg_path.read_text(encoding="utf-8"))
    except ET.ParseError:
        return ([], "", "")

    langs: list[dict[str, object]] = []
    subtitle = ""
    repos = ""
    for elem in tree.iter():
        raw_langs = elem.attrib.get("data-d3-languages")
        if raw_langs:
            try:
                parsed = json.loads(raw_langs)
                if isinstance(parsed, list):
                    langs = parsed
            except json.JSONDecodeError:
                langs = []
        if "data-d3-repos" in elem.attrib:
            repos = elem.attrib["data-d3-repos"].strip()
        if elem.tag.endswith("text") and elem.attrib.get("text-anchor") == "end" and elem.attrib.get("y") == "37":
            subtitle = (elem.text or "").strip()
    return (langs, subtitle, repos)


def render_preview_page(root: Path, username: str = "priyankparan") -> str:
    """Render the Ruan Mei themed GitHub profile README preview page."""
    readme_path = root / "README.md"
    md = readme_path.read_text(encoding="utf-8") if readme_path.exists() else "# README.md not built yet."
    body_html = render_markdown_to_html(md)
    safe_user = html.escape(username, quote=True)
    d3_langs, d3_subtitle, d3_repos = _extract_d3_language_meta(root)
    d3_payload_json = (
        json.dumps({"languages": d3_langs, "subtitle": d3_subtitle, "repos": d3_repos})
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )
    return f"""<!DOCTYPE html>
<html lang="en" data-mode="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{safe_user}/{safe_user} · README.md</title>
  <style>
    :root {{
      --bg: #081114;
      --surface: #0e1b20;
      --border: #213c44;
      --text: #eef5f3;
      --muted: #88a6a4;
      --accent: #57c7b5;
      --accent2: #d8b67b;
      --accent3: #df8ea5;
      --link: #57c7b5;
      --tooltip-bg: #0e1b20;
      --tooltip-text: #eef5f3;
    }}
    html[data-mode="light"] {{
      --bg: #f8f6f0;
      --surface: #ffffff;
      --border: #d7dfd9;
      --text: #132426;
      --muted: #536b69;
      --accent: #17736a;
      --accent2: #835d22;
      --accent3: #b5496c;
      --link: #17736a;
      --tooltip-bg: #132426;
      --tooltip-text: #f8f6f0;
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
      z-index: 20;
      background: var(--bg);
      border-bottom: 1px solid var(--border);
    }}
    .topbar-inner {{
      max-width: 940px;
      margin: 0 auto;
      padding: 12px 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }}
    .repo-path {{
      display: inline-flex;
      align-items: center;
      gap: 9px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 13px;
      color: var(--muted);
      white-space: nowrap;
    }}
    .repo-crest {{
      flex-shrink: 0;
      color: var(--accent3);
    }}
    .repo-crest-core {{
      fill: var(--accent2);
    }}
    .repo-path strong {{
      color: var(--text);
      font-weight: 600;
    }}
    .mode-group {{
      display: inline-flex;
      border: 1px solid var(--border);
      border-radius: 6px;
      background: var(--surface);
      overflow: hidden;
      flex-shrink: 0;
    }}
    .mode-btn {{
      appearance: none;
      border: 0;
      background: transparent;
      color: var(--muted);
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 12px;
      padding: 6px 13px;
      cursor: pointer;
      white-space: nowrap;
      transition: background-color 160ms ease, color 160ms ease;
    }}
    .mode-btn:hover {{
      color: var(--text);
    }}
    .mode-btn[aria-pressed="true"] {{
      background: var(--accent);
      color: var(--bg);
      font-weight: 700;
    }}
    main {{
      max-width: 940px;
      margin: 28px auto 68px;
      padding: 0 20px;
    }}
    article.readme {{
      padding: 6px 0;
    }}
    @keyframes cardFigureEnter {{
      0% {{ opacity: 0; transform: translateY(6px); }}
      100% {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes d3RowEnter {{
      0% {{ opacity: 0; transform: translateX(-5px); }}
      100% {{ opacity: 1; transform: translateX(0); }}
    }}
    .card-figure {{
      margin: 18px 0;
      animation: cardFigureEnter 420ms cubic-bezier(0.22, 1, 0.36, 1) backwards;
    }}
    .card-figure:first-child {{ margin-top: 0; }}
    .metrics-pair-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
      margin: 18px 0;
      align-items: stretch;
    }}
    .metrics-pair-grid .card-figure {{
      margin: 0;
    }}
    .card-img {{
      display: block;
      width: 100%;
      height: auto;
    }}
    @media (max-width: 768px) {{
      .metrics-pair-grid {{
        grid-template-columns: 1fr;
      }}
    }}
    .d3-lang-mount {{
      position: relative;
    }}
    .d3-lang-mount svg {{
      display: block;
      width: 100%;
      height: auto;
    }}
    .d3-tooltip {{
      position: absolute;
      top: 0;
      left: 0;
      z-index: 20;
      pointer-events: none;
      padding: 6px 10px;
      border-radius: 6px;
      border: 1px solid var(--accent2);
      background: var(--tooltip-bg);
      color: var(--tooltip-text);
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 11px;
      line-height: 1.35;
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
      box-shadow: 0 10px 24px rgba(0, 0, 0, 0.35);
    }}
    .d3-tooltip[hidden] {{
      display: none;
    }}
    .d3-tooltip-name {{
      font-weight: 700;
      color: var(--accent);
    }}
    .d3-tooltip-pct {{
      font-weight: 700;
    }}
    .d3-tooltip-size {{
      opacity: 0.78;
    }}
    .d3-slice, .d3-bar-row {{
      cursor: pointer;
      transition: opacity 150ms ease;
    }}
    .d3-bar-row {{
      animation: d3RowEnter 380ms cubic-bezier(0.22, 1, 0.36, 1) backwards;
    }}
    @media (prefers-reduced-motion: reduce) {{
      .card-figure, .d3-bar-row {{
        animation: none;
      }}
    }}
    .d3-slice:focus-visible, .d3-bar-row:focus-visible, .mode-btn:focus-visible, a:focus-visible {{
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }}
    h3 {{
      font-family: Georgia, "Cormorant Garamond", "Times New Roman", serif;
      font-size: 19px;
      font-weight: 600;
      letter-spacing: 0;
      margin: 26px 0 12px;
      color: var(--accent2);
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
    li strong {{
      color: var(--accent);
      font-weight: 600;
    }}
    a {{
      color: var(--link);
      text-decoration: underline;
      text-decoration-color: var(--border);
      text-underline-offset: 3px;
      transition: color 140ms ease, text-decoration-color 140ms ease;
    }}
    a:hover {{
      color: var(--accent2);
      text-decoration-color: var(--accent2);
    }}
    .ornament {{
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      margin: 26px 0;
      color: var(--accent3);
    }}
    .ornament-rule {{
      flex: 0 1 76px;
      height: 1px;
      background: var(--border);
    }}
    .ornament-blossom {{
      display: block;
      flex-shrink: 0;
    }}
    .ornament-core {{
      fill: var(--accent2);
    }}
    .center-block {{
      text-align: center;
      margin: 12px 0 8px;
      font-size: 13.5px;
      color: var(--muted);
    }}
    .center-block p {{
      margin: 0 0 6px;
      color: var(--muted);
    }}
    .center-block p:last-child {{
      margin-bottom: 0;
    }}
    .center-block strong {{
      color: var(--accent2);
      font-weight: 600;
    }}
    .center-block a {{
      color: var(--link);
      font-weight: 500;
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
      .topbar-inner {{ padding: 10px 14px; }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="repo-path">
        <svg class="repo-crest" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">
          <g fill="currentColor">
            <ellipse cx="12" cy="5.8" rx="2.6" ry="4.2"/>
            <ellipse cx="12" cy="5.8" rx="2.6" ry="4.2" transform="rotate(72 12 12)"/>
            <ellipse cx="12" cy="5.8" rx="2.6" ry="4.2" transform="rotate(144 12 12)"/>
            <ellipse cx="12" cy="5.8" rx="2.6" ry="4.2" transform="rotate(216 12 12)"/>
            <ellipse cx="12" cy="5.8" rx="2.6" ry="4.2" transform="rotate(288 12 12)"/>
          </g>
          <circle cx="12" cy="12" r="2.2" class="repo-crest-core"/>
        </svg>
        <span><strong>{safe_user}</strong> / README.md</span>
      </div>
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
  <script id="d3-lang-data" type="application/json">{d3_payload_json}</script>
  <script src="/vendor/d3.min.js" defer></script>
  <script>
    (function () {{
      var currentMode = "dark";
      var PALETTES = {{
        dark: {{
          bg: "#081114",
          panel: "#0e1b20",
          border: "#213c44",
          track: "#13262d",
          accent: "#57c7b5",
          accent2: "#d8b67b",
          accent3: "#df8ea5",
          text: "#eef5f3",
          muted: "#88a6a4",
          shades: ["#57c7b5", "#d8b67b", "#df8ea5", "#7ab3bf", "#3d7a74", "#284c52"]
        }},
        light: {{
          bg: "#f8f6f0",
          panel: "#ffffff",
          border: "#d7dfd9",
          track: "#ebf0ed",
          accent: "#17736a",
          accent2: "#966d2e",
          accent3: "#b5496c",
          text: "#132426",
          muted: "#536b69",
          shades: ["#17736a", "#966d2e", "#b5496c", "#3b6e82", "#59948c", "#95b2ae"]
        }}
      }};

      function renderInteractiveD3(mode) {{
        if (!window.d3) return;
        var mount = document.getElementById("d3-lang-mount");
        var dataEl = document.getElementById("d3-lang-data");
        if (!mount || !dataEl) return;
        var payload;
        try {{
          payload = JSON.parse(dataEl.textContent || "{{}}");
        }} catch (e) {{
          return;
        }}
        var langs = Array.isArray(payload.languages) ? payload.languages : [];
        if (!langs.length) return;

        var fallbackImg = mount.parentElement && mount.parentElement.querySelector(".d3-fallback-img");
        if (fallbackImg) fallbackImg.style.display = "none";
        mount.hidden = false;

        var d3 = window.d3;
        var pal = PALETTES[mode] || PALETTES.dark;
        var sans = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif";
        var font = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace";
        var w = 444, h = 292;

        d3.select(mount).selectAll("*").remove();
        var svg = d3.select(mount)
          .append("svg")
          .attr("viewBox", "0 0 " + w + " " + h)
          .attr("role", "img")
          .attr("aria-label", "Interactive programming language distribution");

        svg.append("rect").attr("width", w).attr("height", h).attr("rx", 10).attr("fill", pal.panel);
        svg.append("rect").attr("x", 0.5).attr("y", 0.5).attr("width", w - 1).attr("height", h - 1).attr("rx", 10).attr("fill", "none").attr("stroke", pal.border);

        svg.append("text").attr("x", 24).attr("y", 37).attr("font-family", sans).attr("font-size", 14).attr("font-weight", 700).attr("fill", pal.accent).text("Languages");
        svg.append("text").attr("x", w - 24).attr("y", 37).attr("text-anchor", "end").attr("font-family", font).attr("font-size", 10).attr("fill", pal.muted).text(payload.subtitle || "");
        svg.append("line").attr("x1", 24).attr("x2", w - 24).attr("y1", 48).attr("y2", 48).attr("stroke", pal.border);

        var lx = 24, ly = 62, lw = 396;
        var rx = 24, ry = 156, rw = 396;
        var repoNote = payload.repos ? "Across " + payload.repos + " repos" : "Public repos";
        svg.append("text").attr("x", lx).attr("y", ly + 10).attr("font-family", sans).attr("font-size", 11).attr("font-weight", 700).attr("fill", pal.accent2).text("Top Language");
        svg.append("text").attr("x", lx + lw).attr("y", ly + 10).attr("text-anchor", "end").attr("font-family", font).attr("font-size", 9.5).attr("fill", pal.muted).text(repoNote);

        svg.append("line").attr("x1", rx).attr("x2", rx + rw).attr("y1", ry - 6).attr("y2", ry - 6).attr("stroke", pal.border);
        svg.append("text").attr("x", rx).attr("y", ry + 13).attr("font-family", sans).attr("font-size", 11).attr("font-weight", 700).attr("fill", pal.accent2).text("Breakdown by Size");

        var cx = lx + 46, cy = ly + 50;
        svg.append("circle").attr("cx", cx).attr("cy", cy).attr("r", 24.5).attr("fill", "none").attr("stroke", pal.track).attr("stroke-width", 11);

        var totalBytes = d3.sum(langs, function (d) {{ return Math.max(0, +d.bytes || 0); }});
        var minVis = langs.length > 1 && totalBytes > 0 ? totalBytes * 0.018 : 0;
        var pie = d3.pie().sort(null).value(function (d) {{ return Math.max(+d.bytes || 0, minVis); }}).padAngle(langs.length > 1 ? 0.035 : 0);
        var arc = d3.arc().innerRadius(19).outerRadius(30).cornerRadius(2);
        var arcHover = d3.arc().innerRadius(19).outerRadius(32.5).cornerRadius(2);

        var ringG = svg.append("g").attr("transform", "translate(" + cx + "," + cy + ")");
        var slices = ringG.selectAll("path.d3-slice")
          .data(pie(langs))
          .join("path")
          .attr("class", "d3-slice")
          .attr("d", arc)
          .attr("fill", function (d, i) {{ return pal.shades[i % pal.shades.length]; }})
          .attr("stroke", pal.panel)
          .attr("stroke-width", 0.7);

        var ringPct = svg.append("text").attr("x", cx).attr("y", cy + 3.5).attr("text-anchor", "middle").attr("pointer-events", "none").attr("font-family", font).attr("font-size", 8.5).attr("font-weight", 700).attr("fill", pal.text).text(langs[0].pctLabel);
        var kLabel = svg.append("text").attr("x", lx + 96).attr("y", ly + 29).attr("font-family", sans).attr("font-size", 9.5).attr("font-weight", 600).attr("fill", pal.muted).text("Most used");
        var nLabel = svg.append("text").attr("x", lx + 96).attr("y", ly + 48).attr("font-family", sans).attr("font-size", 16).attr("font-weight", 700).attr("fill", pal.text).text(langs[0].name.slice(0, 16));
        var pLabel = svg.append("text").attr("x", lx + 96).attr("y", ly + 66).attr("font-family", font).attr("font-size", 10).attr("fill", pal.muted).text(langs[0].pctLabel + " of code · " + langs[0].sizeLabel);

        var barX = 128, barW = 180;
        var xScale = d3.scaleLinear().domain([0, 100]).range([barX, barX + barW]);
        var yBand = d3.scaleBand().domain(langs.map(function (d) {{ return d.name; }})).range([182, 238]).paddingInner(0.34).paddingOuter(0.12);
        var barH = Math.min(14, Math.max(7, yBand.bandwidth()));

        [0, 25, 50, 75, 100].forEach(function (v) {{
          var tx = xScale(v);
          svg.append("line").attr("x1", tx).attr("x2", tx).attr("y1", ry + 25).attr("y2", ry + 84).attr("stroke", pal.border).attr("stroke-opacity", 0.55).attr("stroke-dasharray", "2 2");
          svg.append("text").attr("x", tx).attr("y", ry + 95).attr("text-anchor", "middle").attr("font-family", font).attr("font-size", 8.5).attr("fill", pal.muted).text(v + "%");
        }});

        var barRows = svg.selectAll("g.d3-bar-row")
          .data(langs)
          .join("g")
          .attr("class", "d3-bar-row")
          .style("animation-delay", function (d, i) {{ return (40 + i * 55) + "ms"; }});

        barRows.each(function (d, i) {{
          var g = d3.select(this);
          var bandTop = yBand(d.name);
          var barY = bandTop + (yBand.bandwidth() - barH) / 2;
          var midY = barY + barH / 2;
          var shade = pal.shades[i % pal.shades.length];
          var wPx = d.bytes > 0 ? Math.max(3, xScale(d.pct) - barX) : 0;

          g.append("circle").attr("cx", rx + 6).attr("cy", midY).attr("r", 3.5).attr("fill", shade);
          g.append("text").attr("x", rx + 16).attr("y", midY + 3.5).attr("font-family", sans).attr("font-size", 10.5).attr("fill", pal.text).text(d.name.length > 10 ? d.name.slice(0, 9) + "…" : d.name);
          g.append("rect").attr("x", barX).attr("y", barY).attr("width", barW).attr("height", barH).attr("rx", 2.5).attr("fill", pal.track);
          g.append("rect").attr("x", barX).attr("y", barY).attr("width", wPx).attr("height", barH).attr("rx", 2.5).attr("fill", shade);
          g.append("text").attr("x", 360).attr("y", midY + 3.5).attr("text-anchor", "end").attr("font-family", font).attr("font-size", 9.5).attr("font-weight", 700).attr("fill", pal.text).text(d.pctLabel);
          g.append("text").attr("x", rx + rw).attr("y", midY + 3.5).attr("text-anchor", "end").attr("font-family", font).attr("font-size", 8.5).attr("fill", pal.muted).text(d.sizeLabel);
        }});

        var tooltip = d3.select(mount)
          .append("div")
          .attr("id", "d3-lang-tooltip")
          .attr("class", "d3-tooltip")
          .attr("role", "status")
          .attr("aria-live", "polite")
          .attr("hidden", "");
        var ttName = tooltip.append("span").attr("class", "d3-tooltip-name");
        tooltip.append("span").text(" · ");
        var ttPct = tooltip.append("span").attr("class", "d3-tooltip-pct");
        tooltip.append("span").text(" · ");
        var ttSize = tooltip.append("span").attr("class", "d3-tooltip-size");

        function exactPctText(item) {{
          if (totalBytes > 0) {{
            return ((+item.bytes / totalBytes) * 100).toFixed(2) + "%";
          }}
          return item.pctLabel || "0.00%";
        }}

        function showTooltip(event, item, targetEl) {{
          var mountRect = mount.getBoundingClientRect();
          var x, y;
          if (event && (event.clientX || event.clientY)) {{
            x = event.clientX - mountRect.left;
            y = event.clientY - mountRect.top;
          }} else if (targetEl && targetEl.getBoundingClientRect) {{
            var tr = targetEl.getBoundingClientRect();
            x = (tr.left + tr.width / 2) - mountRect.left;
            y = tr.top - mountRect.top;
          }} else {{
            x = mountRect.width / 2;
            y = mountRect.height / 2;
          }}
          ttName.text(item.name);
          ttPct.text(exactPctText(item));
          ttSize.text(item.sizeLabel || "");
          tooltip.attr("hidden", null);
          var ttRect = tooltip.node().getBoundingClientRect();
          var left = Math.max(8, Math.min(mountRect.width - ttRect.width - 8, x + 12));
          var top = y - ttRect.height - 10;
          if (top < 6) top = Math.min(mountRect.height - ttRect.height - 6, y + 14);
          tooltip.style("transform", "translate(" + Math.round(left) + "px," + Math.round(top) + "px)");
        }}

        function hideTooltip() {{
          tooltip.attr("hidden", "");
        }}

        function setHighlight(activeName) {{
          if (!activeName) {{
            slices.attr("opacity", 1).attr("d", arc);
            barRows.attr("opacity", 1);
            ringPct.text(langs[0].pctLabel);
            kLabel.text("Most used");
            nLabel.text(langs[0].name.slice(0, 16));
            pLabel.text(langs[0].pctLabel + " of code · " + langs[0].sizeLabel);
            return;
          }}
          var found = langs.find(function (l) {{ return l.name === activeName; }}) || langs[0];
          slices
            .attr("opacity", function (s) {{ return s.data.name === activeName ? 1 : 0.3; }})
            .attr("d", function (s) {{ return s.data.name === activeName ? arcHover(s) : arc(s); }});
          barRows.attr("opacity", function (d) {{ return d.name === activeName ? 1 : 0.35; }});
          ringPct.text(found.pctLabel);
          kLabel.text("Selected");
          nLabel.text(found.name.slice(0, 16));
          pLabel.text(exactPctText(found) + " of code · " + found.sizeLabel);
        }}

        slices
          .attr("tabindex", "0")
          .attr("aria-label", function (s) {{ return s.data.name + ": " + exactPctText(s.data); }})
          .on("mouseenter mousemove", function (event, s) {{ setHighlight(s.data.name); showTooltip(event, s.data, this); }})
          .on("mouseleave", function () {{ setHighlight(null); hideTooltip(); }})
          .on("focus", function (event, s) {{ setHighlight(s.data.name); showTooltip(null, s.data, this); }})
          .on("blur", function () {{ setHighlight(null); hideTooltip(); }});
        barRows
          .attr("tabindex", "0")
          .attr("aria-label", function (d) {{ return d.name + ": " + exactPctText(d); }})
          .on("mouseenter mousemove", function (event, d) {{ setHighlight(d.name); showTooltip(event, d, this); }})
          .on("mouseleave", function () {{ setHighlight(null); hideTooltip(); }})
          .on("focus", function (event, d) {{ setHighlight(d.name); showTooltip(null, d, this); }})
          .on("blur", function () {{ setHighlight(null); hideTooltip(); }});
        svg.on("mouseleave", function () {{ setHighlight(null); hideTooltip(); }});
      }}

      function setMode(mode) {{
        currentMode = mode;
        document.documentElement.setAttribute("data-mode", mode);
        document.querySelectorAll(".mode-btn").forEach(function (btn) {{
          btn.setAttribute("aria-pressed", btn.getAttribute("data-set-mode") === mode ? "true" : "false");
        }});
        document.querySelectorAll("img.card-img").forEach(function (img) {{
          var nextSrc = img.getAttribute(mode === "light" ? "data-light" : "data-dark");
          if (nextSrc) img.setAttribute("src", nextSrc);
        }});
        renderInteractiveD3(mode);
      }}
      document.querySelectorAll(".mode-btn").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          setMode(btn.getAttribute("data-set-mode") || "dark");
        }});
      }});
      window.addEventListener("DOMContentLoaded", function () {{
        renderInteractiveD3(currentMode);
      }});
    }})();
  </script>
</body>
</html>
"""


def serve_readme_preview(root: Path, *, host: str = "0.0.0.0", port: int = 3000, username: str = "priyankparan") -> None:
    """Start a minimal read-only HTTP server on port 3000 previewing README.md and generated SVGs."""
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
            if path == "/vendor/d3.min.js":
                vendor_root = (root / "node_modules" / "d3" / "dist").resolve()
                try:
                    resolved = resolve_confined_path(vendor_root, "d3.min.js")
                except SecurityError:
                    self._send(HTTPStatus.FORBIDDEN, b"Forbidden", "text/plain; charset=utf-8")
                    return
                if not resolved.exists() or not resolved.is_file():
                    self._send(HTTPStatus.NOT_FOUND, b"Not found", "text/plain; charset=utf-8")
                    return
                self._send(HTTPStatus.OK, resolved.read_bytes(), "application/javascript; charset=utf-8")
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
