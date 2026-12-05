"""Deterministic 1200x630 Open Graph PNG card renderer (Pillow or pure-Python stdlib)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..model import Profile, Theme
from .png_codec import RGBPixel, crop_rgb, load_rgb_image, resize_box_rgb, write_rgb_png


def _hex_rgb(hex_col: str) -> RGBPixel:
    h = hex_col.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# Compact 5x7 pixel bitmap font for clean deterministic retro OG titles (zero font-file dependency)
_FONT_5X7: dict[str, tuple[str, ...]] = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "01010", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00100", "00100", "01000", "10000", "00000"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    "%": ("11001", "11010", "00100", "00100", "01011", "10011", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def render_og_png(
    profile: Profile,
    theme: Theme,
    cfg: dict[str, Any],
    root: Path,
    out_path: Path,
) -> Path:
    """Render a crisp 1200x630 Open Graph PNG social preview card."""
    w, h = 1200, 630
    pal = theme.palette("dark")
    bg = _hex_rgb(pal.bg)
    panel = _hex_rgb(pal.panel)
    border = _hex_rgb(pal.border)
    accent = _hex_rgb(pal.accent)
    accent2 = _hex_rgb(pal.accent2)
    text_col = _hex_rgb(pal.text)
    muted = _hex_rgb(pal.muted)
    track = _hex_rgb(pal.track)

    buf = bytearray(bg) * (w * h)

    def fill_rect(x0: int, y0: int, rw: int, rh: int, col: RGBPixel) -> None:
        r, g, b = col
        x1 = min(w, max(0, x0 + rw))
        y1 = min(h, max(0, y0 + rh))
        xs = max(0, x0)
        ys = max(0, y0)
        row_bytes = bytes((r, g, b)) * max(0, x1 - xs)
        if not row_bytes:
            return
        for y in range(ys, y1):
            start = (y * w + xs) * 3
            buf[start : start + len(row_bytes)] = row_bytes

    def draw_text(x: int, y: int, s: str, scale: int, col: RGBPixel) -> None:
        cx = x
        for ch in s.upper():
            glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
            for ry, row in enumerate(glyph):
                for rx, bit in enumerate(row):
                    if bit == "1":
                        fill_rect(cx + rx * scale, y + ry * scale, scale, scale, col)
            cx += 6 * scale

    # Outer border + corner brackets
    fill_rect(20, 20, w - 40, 2, border)
    fill_rect(20, h - 22, w - 40, 2, border)
    fill_rect(20, 20, 2, h - 40, border)
    fill_rect(w - 22, 20, 2, h - 40, border)
    for bx, by in ((36, 36), (w - 60, 36), (36, h - 40), (w - 60, h - 40)):
        fill_rect(bx, by, 24, 3, accent)

    # Left portrait card frame
    px0, py0, pw, ph = 56, 68, 490, 360
    fill_rect(px0, py0, pw, ph, panel)
    fill_rect(px0, py0, pw, 2, border)
    fill_rect(px0, py0 + ph - 2, pw, 2, border)
    fill_rect(px0, py0, 2, ph, border)
    fill_rect(px0 + pw - 2, py0, 2, ph, border)

    # Blit cropped portrait into left frame
    portrait_rel = (cfg.get("portrait") or {}).get("file", "assets/portrait.png")
    portrait_path = (root / portrait_rel).resolve()
    if portrait_path.exists():
        iw, ih, ipx = load_rgb_image(portrait_path)
        crop = (cfg.get("portrait") or {}).get("crop")
        if crop and len(crop) == 4:
            iw, ih, ipx = crop_rgb(iw, ih, ipx, (int(crop[0]), int(crop[1]), int(crop[2]), int(crop[3])))
        tw, th = pw - 24, ph - 24
        resized = resize_box_rgb(iw, ih, ipx, tw, th)
        for ry in range(th):
            row_start = ((py0 + 12 + ry) * w + (px0 + 12)) * 3
            base = ry * tw
            row_chunk = bytearray(tw * 3)
            for rx in range(tw):
                r, g, b = resized[base + rx]
                # Subtle CRT scanline darkening every 3rd row
                if ry % 3 == 0:
                    r, g, b = int(r * 0.82), int(g * 0.82), int(b * 0.82)
                off = rx * 3
                row_chunk[off] = r
                row_chunk[off + 1] = g
                row_chunk[off + 2] = b
            buf[row_start : row_start + tw * 3] = row_chunk

    # Left footer under portrait
    draw_text(56, 456, f"LV.{profile.stats.level}", 4, accent)
    draw_text(56, 502, f"STREAK {profile.stats.current_streak}D / BEST {profile.stats.longest_streak}D", 2, muted)
    draw_text(56, 536, f"PROFILE-OS // {theme.name}", 2, accent2)

    # Right column identity + ability bars
    rx = 592
    draw_text(rx, 80, profile.identity.username, 7, accent)
    draw_text(rx, 148, profile.identity.tagline.replace("·", "/"), 3, accent2)
    fill_rect(rx, 186, 540, 2, border)
    draw_text(rx, 212, f"CLASS  {profile.identity.role_class[:36]}", 2, text_col)
    draw_text(rx, 244, f"OS     {profile.identity.os_label[:36]}", 2, text_col)
    draw_text(rx, 276, f"COMMITS {profile.stats.contributions} / 365D", 2, text_col)
    draw_text(rx, 308, f"STATUS  {profile.status.display_text[:34]}", 2, accent)

    draw_text(rx, 360, "ABILITY MATRIX", 3, accent)
    for idx, skill in enumerate(profile.skills[:5]):
        sy = 402 + idx * 34
        draw_text(rx, sy, skill.name[:7], 2, text_col)
        lit = round(skill.score / 5)
        for seg in range(20):
            fill_rect(rx + 116 + seg * 16, sy - 1, 12, 16, accent if seg < lit else track)
        draw_text(rx + 448, sy, f"{skill.score}%", 2, muted)

    write_rgb_png(out_path, w, h, bytes(buf))
    return out_path
