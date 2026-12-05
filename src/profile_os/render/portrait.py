"""Portrait pipeline supporting dot-matrix, ascii, pixel, and duotone SVG modes."""

from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Any

from ..model import ThemePalette
from ..security import SecurityError, read_bounded_response, resolve_confined_path, validate_safe_https_url
from .png_codec import RGBPixel, crop_rgb, load_rgb_image, resize_box_rgb
from .svg import esc

ASCII_RAMP = " .:-=+*#%@"
MAX_PORTRAIT_BYTES = 5 * 1024 * 1024
AVATAR_ALLOWED_HOSTS = ("avatars.githubusercontent.com", "raw.githubusercontent.com")


def _hex_to_rgb(hex_color: str) -> RGBPixel:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _lerp_rgb(c1: RGBPixel, c2: RGBPixel, t: float) -> str:
    t = max(0.0, min(1.0, t))
    r = int(round(c1[0] + (c2[0] - c1[0]) * t))
    g = int(round(c1[1] + (c2[1] - c1[1]) * t))
    b = int(round(c1[2] + (c2[2] - c1[2]) * t))
    return f"#{r:02x}{g:02x}{b:02x}"


def _resolve_portrait_file(
    root: Path,
    portrait_cfg: dict[str, Any],
    avatar_url: str = "",
    cache_dir: Path | None = None,
) -> Path | None:
    source = portrait_cfg.get("source", "file")
    if source == "file":
        rel = str(portrait_cfg.get("file", "assets/portrait.png"))
        try:
            p = resolve_confined_path(root, rel)
        except SecurityError:
            return None
        return p if p.exists() else None

    target_url = avatar_url if source == "avatar" else str(portrait_cfg.get("url", ""))
    if target_url and cache_dir:
        try:
            allowed = AVATAR_ALLOWED_HOSTS if source == "avatar" else None
            safe_url = validate_safe_https_url(target_url, allowed_hosts=allowed)
            cache_dir.mkdir(parents=True, exist_ok=True)
            out_path = cache_dir / "avatar_source.png"
            req = urllib.request.Request(safe_url, headers={"User-Agent": "profile-os/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                out_path.write_bytes(read_bounded_response(resp, MAX_PORTRAIT_BYTES))
            return out_path
        except Exception:
            pass

    rel = str(portrait_cfg.get("file", "assets/portrait.png"))
    try:
        p = resolve_confined_path(root, rel)
    except SecurityError:
        return None
    return p if p.exists() else None


def render_portrait_svg(
    root: Path,
    portrait_cfg: dict[str, Any],
    palette: ThemePalette,
    *,
    x0: int = 36,
    y0: int = 36,
    variant: str = "dark",
    mode_override: str | None = None,
    avatar_url: str = "",
    cache_dir: Path | None = None,
    font_mono: str = "monospace",
) -> str:
    path = _resolve_portrait_file(root, portrait_cfg, avatar_url=avatar_url, cache_dir=cache_dir)
    if not path or not path.exists():
        return (
            f'<text x="{x0 + 210}" y="{y0 + 145}" text-anchor="middle" '
            f'font-family="{font_mono}" font-size="14" fill="{palette.muted}">NO SIGNAL</text>'
        )

    grid = portrait_cfg.get("grid") or {}
    cols = int(grid.get("cols", 84))
    rows = int(grid.get("rows", 56))
    pitch = int(grid.get("pitch", 5))
    mode = mode_override or portrait_cfg.get("mode", "dot-matrix")
    palette_mode = portrait_cfg.get("palette", "source")

    contrast = portrait_cfg.get("contrast") or {}
    low_pct = float(contrast.get("low_pct", 8)) / 100.0
    high_pct = float(contrast.get("high_pct", 97)) / 100.0
    gamma = float(contrast.get("gamma", 1.3))

    w, h, pixels = load_rgb_image(path)
    crop = portrait_cfg.get("crop")
    if crop and len(crop) == 4 and portrait_cfg.get("source", "file") == "file":
        w, h, pixels = crop_rgb(w, h, pixels, (int(crop[0]), int(crop[1]), int(crop[2]), int(crop[3])))

    target_ar = cols / rows
    if w / h > target_ar:
        nw = max(1, int(h * target_ar))
        x_off = (w - nw) // 2
        w, h, pixels = crop_rgb(w, h, pixels, (x_off, 0, x_off + nw, h))
    else:
        nh = max(1, int(w / target_ar))
        y_off = (h - nh) // 2
        w, h, pixels = crop_rgb(w, h, pixels, (0, y_off, w, y_off + nh))

    total_w = cols * pitch
    total_h = rows * pitch

    if mode == "ascii":
        eff_cols = max(28, cols // 2)
        eff_rows = max(18, rows // 2)
        cell_w = total_w / eff_cols
        cell_h = total_h / eff_rows
    elif mode == "pixel":
        eff_cols = max(32, int(cols * 0.65))
        eff_rows = max(22, int(rows * 0.65))
        cell_w = total_w / eff_cols
        cell_h = total_h / eff_rows
    else:
        eff_cols, eff_rows = cols, rows
        cell_w = float(pitch)
        cell_h = float(pitch)

    sampled = resize_box_rgb(w, h, pixels, eff_cols, eff_rows)
    lums = [(0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0 for r, g, b in sampled]
    sl = sorted(lums)
    lo = sl[min(len(sl) - 1, int(len(sl) * low_pct))]
    hi = max(sl[min(len(sl) - 1, int(len(sl) * high_pct))], lo + 0.05)

    c_panel = _hex_to_rgb(palette.panel)
    c_accent = _hex_to_rgb(palette.accent)
    c_accent2 = _hex_to_rgb(palette.accent2)

    def pick_color(r: int, g: int, b: int, norm_l: float) -> str:
        if mode == "duotone" or palette_mode == "theme":
            if norm_l < 0.55:
                return _lerp_rgb(c_panel, c_accent, norm_l / 0.55)
            return _lerp_rgb(c_accent, c_accent2, (norm_l - 0.55) / 0.45)
        if variant == "light":
            scale = 0.78
            return f"#{int(r * scale):02x}{int(g * scale):02x}{int(b * scale):02x}"
        k = min(1.8, 255.0 / (max(r, g, b) or 1))
        return f"#{min(255, int(r * k)):02x}{min(255, int(g * k)):02x}{min(255, int(b * k)):02x}"

    out: list[str] = []
    if mode == "ascii":
        out.append(f'<g font-family="{font_mono}" font-size="{cell_h:.1f}" font-weight="700">')
        for row_idx in range(eff_rows):
            y = y0 + (row_idx + 0.82) * cell_h
            for col_idx in range(eff_cols):
                idx = row_idx * eff_cols + col_idx
                r, g, b = sampled[idx]
                nl = max(0.0, min(1.0, (lums[idx] - lo) / (hi - lo))) ** gamma
                density = (1.0 - nl) if variant == "light" else nl
                if density < 0.12:
                    continue
                ch = ASCII_RAMP[min(len(ASCII_RAMP) - 1, int(density * len(ASCII_RAMP)))]
                if ch == " ":
                    continue
                col = pick_color(r, g, b, density)
                x = x0 + col_idx * cell_w
                out.append(
                    f'<text x="{x:.1f}" y="{y:.1f}" fill="{col}" fill-opacity="{0.58 + 0.42 * density:.2f}">{esc(ch)}</text>'
                )
        out.append("</g>")
        return "".join(out)

    if mode == "pixel":
        out.append('<g shape-rendering="crispEdges">')
        gap = 0.7
        rw = max(1.0, cell_w - gap)
        rh = max(1.0, cell_h - gap)
        for idx, (r, g, b) in enumerate(sampled):
            nl = max(0.0, min(1.0, (lums[idx] - lo) / (hi - lo))) ** gamma
            if nl < 0.08:
                continue
            col = pick_color(r, g, b, nl)
            x = x0 + (idx % eff_cols) * cell_w
            y = y0 + (idx // eff_cols) * cell_h
            out.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="{col}" fill-opacity="{0.45 + 0.55 * nl:.2f}"/>'
            )
        out.append("</g>")
        return "".join(out)

    for idx, (r, g, b) in enumerate(sampled):
        nl = max(0.0, min(1.0, (lums[idx] - lo) / (hi - lo))) ** gamma
        if nl < 0.12:
            continue
        col = pick_color(r, g, b, nl)
        cx = x0 + (idx % eff_cols) * cell_w + cell_w / 2.0
        cy = y0 + (idx // eff_cols) * cell_h + cell_h / 2.0
        rad = cell_w * (0.11 + 0.29 * (nl**0.8))
        out.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.2f}" fill="{col}" fill-opacity="{0.5 + 0.5 * nl:.2f}"/>'
        )
    return "".join(out)
