"""D3-backed monochrome repository programming language distribution SVG card."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path
from typing import Any

from ...derive.github_stats import compute_top_languages, format_byte_size, format_language_pct
from ...model import Profile, Theme
from ..svg import card_shell, esc, fmt_int, svg_text, truncate

DARK_LANG_SHADES = ("#ffffff", "#cccccc", "#999999", "#707070", "#4a4a4a", "#303030")
LIGHT_LANG_SHADES = ("#000000", "#333333", "#5c5c5c", "#828282", "#ababab", "#d0d0d0")

_D3_SCRIPT = Path(__file__).resolve().parent.parent / "d3_languages.mjs"
_REPO_ROOT = Path(__file__).resolve().parents[3]


def _donut_arc_path(
    inner_r: float,
    outer_r: float,
    start_angle: float,
    end_angle: float,
) -> str:
    """Pure-Python SVG donut arc path fallback (D3 angle convention: 0 at 12 o'clock, clockwise)."""
    sweep = max(0.01, end_angle - start_angle)
    if sweep >= 2 * math.pi - 0.001:
        mid = start_angle + math.pi
        return (
            _donut_arc_path(inner_r, outer_r, start_angle, mid)
            + " "
            + _donut_arc_path(inner_r, outer_r, mid, start_angle + 2 * math.pi - 0.002)
        )

    def pt(r: float, ang: float) -> tuple[float, float]:
        return (r * math.sin(ang), -r * math.cos(ang))

    ox1, oy1 = pt(outer_r, start_angle)
    ox2, oy2 = pt(outer_r, end_angle)
    ix1, iy1 = pt(inner_r, end_angle)
    ix2, iy2 = pt(inner_r, start_angle)
    large = 1 if sweep > math.pi else 0
    return (
        f"M{ox1:.3f},{oy1:.3f}"
        f"A{outer_r:.3f},{outer_r:.3f},0,{large},1,{ox2:.3f},{oy2:.3f}"
        f"L{ix1:.3f},{iy1:.3f}"
        f"A{inner_r:.3f},{inner_r:.3f},0,{large},0,{ix2:.3f},{iy2:.3f}Z"
    )


def _python_d3_fallback(spec: dict[str, Any]) -> dict[str, Any]:
    """Deterministic Python mirror of d3_languages.mjs when Node/d3 is unavailable."""
    langs = list(spec.get("languages") or [])
    ring = spec["ring"]
    bars_cfg = spec["bars"]

    total_bytes = sum(max(0, int(d["bytes"])) for d in langs)
    min_visual = total_bytes * 0.018 if len(langs) > 1 and total_bytes > 0 else 0.0
    visual_vals = [max(float(d["bytes"]), min_visual) for d in langs]
    visual_sum = sum(visual_vals) or 1.0
    pad = float(ring["padAngle"]) if len(langs) > 1 else 0.0

    arcs: list[dict[str, Any]] = []
    cursor = 0.0
    for d, vis in zip(langs, visual_vals):
        span = (vis / visual_sum) * (2.0 * math.pi)
        sa = cursor + pad / 2.0
        ea = max(sa + 0.01, cursor + span - pad / 2.0)
        cursor += span
        arcs.append(
            {
                **d,
                "d": _donut_arc_path(float(ring["innerRadius"]), float(ring["outerRadius"]), sa, ea),
                "startAngle": round(sa, 4),
                "endAngle": round(ea, 4),
            }
        )

    y_top = float(bars_cfg["yTop"])
    y_bot = float(bars_cfg["yBottom"])
    n = len(langs)
    step = (y_bot - y_top) / max(1, n)
    bar_h = min(14.0, max(7.0, round(step * 0.66, 2)))
    bar_x = float(bars_cfg["x"])
    bar_w = float(bars_cfg["width"])

    bars: list[dict[str, Any]] = []
    for idx, d in enumerate(langs):
        band_top = y_top + idx * step
        bar_y = band_top + (step - bar_h) / 2.0
        w_px = max(3.0, (float(d["pct"]) / 100.0) * bar_w) if int(d["bytes"]) > 0 else 0.0
        bars.append(
            {
                **d,
                "x": round(bar_x, 2),
                "y": round(bar_y, 2),
                "w": round(w_px, 2),
                "h": round(bar_h, 2),
                "midY": round(bar_y + bar_h / 2.0, 2),
            }
        )

    ticks = [
        {"value": v, "label": f"{v}%", "x": round(bar_x + (v / 100.0) * bar_w, 2)}
        for v in (0, 25, 50, 75, 100)
    ]
    return {"engine": "python-fallback", "arcs": arcs, "bars": bars, "ticks": ticks}


def compute_d3_language_layout(spec: dict[str, Any], *, repo_root: Path | None = None) -> dict[str, Any]:
    """Compute donut arcs, band rows, linear percentage scales, and ticks via Node.js D3."""
    root = repo_root or _REPO_ROOT
    node_bin = shutil.which("node")
    d3_pkg = root / "node_modules" / "d3"
    if node_bin and _D3_SCRIPT.exists() and d3_pkg.exists():
        proc = subprocess.run(
            [node_bin, str(_D3_SCRIPT)],
            cwd=str(root),
            input=json.dumps(spec, separators=(",", ":")).encode("utf-8"),
            capture_output=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout:
            return json.loads(proc.stdout.decode("utf-8"))
    return _python_d3_fallback(spec)


def render_languages_d3_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    """Render a compact 444x292 D3-powered monochrome language distribution card."""
    w, h = 444, 292
    pal = theme.palette(variant)
    font = theme.font_mono
    is_dark = variant != "light"
    shades = DARK_LANG_SHADES if is_dark else LIGHT_LANG_SHADES

    all_langs = {
        str(k).strip(): int(v)
        for k, v in (profile.stats.languages or {}).items()
        if str(k).strip() and int(v) > 0
    }
    total_lang_count = len(all_langs)
    total_bytes = sum(all_langs.values())
    top_langs = compute_top_languages(all_langs, max_items=5)

    lang_payload = [
        {
            "name": lang.name,
            "bytes": lang.bytes_count,
            "pct": lang.percentage,
            "pctLabel": format_language_pct(lang.percentage),
            "sizeLabel": format_byte_size(lang.bytes_count),
            "shade": shades[idx % len(shades)],
        }
        for idx, lang in enumerate(top_langs)
    ]

    bar_x = 128
    bar_w = 180
    layout_spec: dict[str, Any] = {
        "languages": lang_payload,
        "ring": {"innerRadius": 19, "outerRadius": 30, "padAngle": 0.035, "cornerRadius": 2.0},
        "bars": {"x": bar_x, "width": bar_w, "yTop": 182, "yBottom": 238},
    }
    layout = compute_d3_language_layout(layout_spec) if lang_payload else {"arcs": [], "bars": [], "ticks": []}

    s: list[str] = []
    s.append(
        svg_text(
            24,
            37,
            "LANGUAGE DISTRIBUTION",
            fill=pal.accent,
            font=font,
            size=12,
            weight=700,
            letter_spacing="2.0",
        )
    )
    if top_langs:
        subtitle = f"{total_lang_count} LANGS · {format_byte_size(total_bytes)}"
    else:
        subtitle = "NO PUBLIC DATA"
    s.append(
        svg_text(
            w - 24,
            37,
            subtitle,
            fill=pal.muted,
            font=font,
            size=9,
            anchor="end",
            letter_spacing="0.6",
        )
    )
    s.append(f'<line x1="24" x2="{w - 24}" y1="48" y2="48" stroke="{pal.border}"/>')

    # Top panel: D3 Donut Ring + Dominant language callout
    lx, ly, lw, lh = 24, 58, 396, 90
    s.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')
    s.append(
        svg_text(
            lx + 14,
            ly + 17,
            "D3 SHARE RING",
            fill=pal.accent2,
            font=font,
            size=9.5,
            weight=700,
            letter_spacing="1.4",
        )
    )
    repo_note = f"ACROSS {fmt_int(profile.stats.own_repos)} REPOS" if profile.stats.own_repos > 0 else "REPOSITORIES"
    s.append(
        svg_text(
            lx + lw - 14,
            ly + 17,
            repo_note,
            fill=pal.muted,
            font=font,
            size=8.5,
            anchor="end",
            letter_spacing="0.7",
        )
    )

    # Bottom panel: D3 Percentage Distribution Horizontal Bars
    rx, ry, rw, rh = 24, 156, 396, 102
    s.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')
    s.append(
        svg_text(
            rx + 14,
            ry + 17,
            "PERCENTAGE DISTRIBUTION",
            fill=pal.accent2,
            font=font,
            size=9.5,
            weight=700,
            letter_spacing="1.4",
        )
    )
    s.append(
        svg_text(
            rx + rw - 14,
            ry + 17,
            "SHARE (%) & VOLUME",
            fill=pal.muted,
            font=font,
            size=8.5,
            anchor="end",
            letter_spacing="0.7",
        )
    )

    cx = lx + 56
    cy = ly + 52

    if top_langs:
        s.append(f'<circle cx="{cx}" cy="{cy}" r="24.5" fill="none" stroke="{pal.track}" stroke-width="11"/>')
        s.append(
            f'<circle cx="{cx}" cy="{cy}" r="15.5" fill="none" stroke="{pal.border}" stroke-dasharray="1.5 2"/>'
        )
        arc_paths = [
            f'<path d="{arc["d"]}" fill="{arc["shade"]}" stroke="{pal.panel}" stroke-width="0.7"/>'
            for arc in layout["arcs"]
        ]
        s.append(f'<g transform="translate({cx},{cy})">{"".join(arc_paths)}</g>')

        dominant = top_langs[0]
        s.append(
            svg_text(
                cx,
                cy + 3.5,
                format_language_pct(dominant.percentage),
                fill=pal.text,
                font=font,
                size=8.5,
                weight=700,
                anchor="middle",
            )
        )
        s.append(
            svg_text(
                lx + 110,
                ly + 39,
                "DOMINANT LANGUAGE",
                fill=pal.muted,
                font=font,
                size=8.5,
                weight=600,
                letter_spacing="1.0",
            )
        )
        s.append(
            svg_text(
                lx + 110,
                ly + 57,
                truncate(dominant.name, 14),
                fill=pal.text,
                font=font,
                size=15,
                weight=700,
            )
        )
        s.append(
            svg_text(
                lx + 110,
                ly + 74,
                f"{format_language_pct(dominant.percentage)} share · {format_byte_size(dominant.bytes_count)}",
                fill=pal.accent2,
                font=font,
                size=9.5,
            )
        )

        # Vertical gridlines & percentage ticks (computed by d3.scaleLinear)
        for tick in layout["ticks"]:
            tx = tick["x"]
            s.append(
                f'<line x1="{tx}" y1="{ry + 25}" x2="{tx}" y2="{ry + 84}" '
                f'stroke="{pal.border}" stroke-opacity="0.55" stroke-dasharray="2 2"/>'
            )
            s.append(
                svg_text(
                    tx,
                    ry + 94,
                    tick["label"],
                    fill=pal.muted,
                    font=font,
                    size=8,
                    anchor="middle",
                )
            )

        # Language rows & horizontal bars (positioned by d3.scaleBand + d3.scaleLinear)
        for bar in layout["bars"]:
            mid_y = bar["midY"]
            s.append(
                f'<rect x="{rx + 14}" y="{mid_y - 4:.2f}" width="8" height="8" rx="1.5" '
                f'fill="{bar["shade"]}" stroke="{pal.border}" stroke-width="0.6"/>'
            )
            s.append(
                svg_text(
                    rx + 26,
                    mid_y + 3.5,
                    truncate(str(bar["name"]), 9),
                    fill=pal.text,
                    font=font,
                    size=9.5,
                )
            )
            s.append(
                f'<rect x="{bar_x}" y="{bar["y"]}" width="{bar_w}" height="{bar["h"]}" rx="2.5" fill="{pal.track}"/>'
            )
            s.append(
                f'<rect x="{bar["x"]}" y="{bar["y"]}" width="{bar["w"]}" height="{bar["h"]}" rx="2.5" fill="{bar["shade"]}"/>'
            )
            s.append(
                svg_text(
                    356,
                    mid_y + 3.5,
                    str(bar["pctLabel"]),
                    fill=pal.text,
                    font=font,
                    size=9.5,
                    weight=700,
                    anchor="end",
                )
            )
            s.append(
                svg_text(
                    rx + rw - 14,
                    mid_y + 3.5,
                    str(bar["sizeLabel"]),
                    fill=pal.muted,
                    font=font,
                    size=8.5,
                    anchor="end",
                )
            )
    else:
        s.append(
            svg_text(
                lx + lw / 2,
                ly + 56,
                "No public language metrics available.",
                fill=pal.muted,
                font=font,
                size=10,
                anchor="middle",
            )
        )
        s.append(
            svg_text(
                rx + rw / 2,
                ry + 62,
                "No public repository language metrics available yet.",
                fill=pal.muted,
                font=font,
                size=10,
                anchor="middle",
            )
        )

    lang_summary = ", ".join(f"{item['name']} {item['pctLabel']}" for item in lang_payload[:4]) or "no language data"
    data_attr = esc(json.dumps(lang_payload, separators=(",", ":")))
    body_markup = f'<g data-d3-languages="{data_attr}" data-d3-repos="{fmt_int(profile.stats.own_repos)}">{"".join(s)}</g>'

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} D3 language percentage distribution",
        aria_label=(
            f"D3 language percentage distribution across repositories for {profile.identity.username}: "
            f"{lang_summary}"
        ),
        theme=theme,
        variant=variant,
        body=body_markup,
    )
