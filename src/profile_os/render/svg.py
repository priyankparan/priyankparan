"""Deterministic SVG primitives, theme overlays, and accessibility helpers."""

from __future__ import annotations

from ..model import Theme, ThemePalette


def esc(text: object) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def fmt_int(value: int) -> str:
    return format(int(value), ",")


def truncate(text: str, max_chars: int) -> str:
    s = " ".join(text.split())
    if len(s) <= max_chars:
        return s
    return s[: max(1, max_chars - 1)].rstrip() + "…"


def wrap_text(text: str, max_chars: int, max_lines: int = 2) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        if len(cur) + 1 + len(w) <= max_chars:
            cur = f"{cur} {w}"
        else:
            lines.append(cur)
            cur = w
            if len(lines) == max_lines - 1:
                break
    remaining = words[sum(len(l.split()) for l in lines) :]
    if remaining:
        lines.append(truncate(" ".join(remaining), max_chars))
    return lines[:max_lines]


def svg_text(
    x: float,
    y: float,
    content: str,
    *,
    fill: str,
    font: str,
    size: int = 12,
    weight: int | None = None,
    anchor: str | None = None,
    letter_spacing: str | None = None,
    extra: str = "",
) -> str:
    attrs = [f'x="{x}"', f'y="{y}"', f'font-family="{font}"', f'font-size="{size}"', f'fill="{fill}"']
    if weight is not None:
        attrs.append(f'font-weight="{weight}"')
    if anchor:
        attrs.append(f'text-anchor="{anchor}"')
    if letter_spacing:
        attrs.append(f'letter-spacing="{letter_spacing}"')
    if extra:
        attrs.append(extra)
    return f'<text {" ".join(attrs)}>{esc(content)}</text>'


def plum_blossom(
    cx: float,
    cy: float,
    r: float,
    petal_color: str,
    center_color: str,
    *,
    opacity: float = 0.88,
) -> str:
    """Render a delicate 5-petal Xianzhou plum blossom vector motif."""
    petals: list[str] = []
    for k in range(5):
        deg = k * 72 - 90
        rad = deg * 3.1415926535 / 180.0
        px = cx + (r * 0.56) * __import__("math").cos(rad)
        py = cy + (r * 0.56) * __import__("math").sin(rad)
        petals.append(
            f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{r * 0.44:.2f}" fill="{petal_color}" fill-opacity="{opacity:.2f}"/>'
        )
    petals.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.24:.2f}" fill="{center_color}"/>')
    return f'<g class="plum-motif">{"".join(petals)}</g>'


def corner_brackets(w: int, h: int, color: str, inset: int = 14, arm: int = 10, accent: str | None = None) -> str:
    del accent
    parts = []
    for px, py, dx, dy in (
        (inset, inset, 1, 1),
        (w - inset, inset, -1, 1),
        (inset, h - inset, 1, -1),
        (w - inset, h - inset, -1, -1),
    ):
        parts.append(
            f'<path d="M{px} {py + dy * arm} V{py} H{px + dx * arm}" fill="none" stroke="{color}" stroke-opacity=".45" stroke-width="1"/>'
        )
    return "".join(parts)


def card_shell(
    w: int,
    h: int,
    *,
    title: str,
    aria_label: str,
    theme: Theme,
    variant: str,
    body: str,
    extra_defs: str = "",
    extra_style: str = "",
    motion: str = "auto",
) -> str:
    pal: ThemePalette = theme.palette(variant)
    is_dark = variant != "light"

    defs = [
        '<filter id="glow" x="-20%" y="-50%" width="140%" height="200%">'
        '<feGaussianBlur stdDeviation="2.6" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    ]
    if theme.scanlines and is_dark:
        defs.append(
            '<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse">'
            '<rect width="4" height="1" fill="#000" opacity=".24"/></pattern>'
        )
    if theme.vignette and is_dark:
        defs.append(
            '<radialGradient id="vig" cx="50%" cy="50%" r="75%">'
            '<stop offset=".62" stop-color="#000" stop-opacity="0"/>'
            '<stop offset="1" stop-color="#000" stop-opacity=".48"/></radialGradient>'
        )
    if extra_defs:
        defs.append(extra_defs)

    if motion == "reduced":
        style = "<style>.cursor-blink{opacity:1 !important;animation:none !important;}</style>"
    else:
        style = (
            "<style>"
            "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:.15}}"
            ".cursor-blink{animation:blink 1.1s steps(1,end) infinite}"
            f"{extra_style}"
            "@media (prefers-reduced-motion: reduce){.cursor-blink{animation:none;opacity:1}}"
            "</style>"
        )

    overlays = ""
    if theme.scanlines and is_dark:
        overlays += f'<rect width="{w}" height="{h}" rx="10" fill="url(#scan)" pointer-events="none"/>'
    if theme.vignette and is_dark:
        overlays += f'<rect width="{w}" height="{h}" rx="10" fill="url(#vig)" pointer-events="none"/>'

    frame = (
        f'<rect width="{w}" height="{h}" rx="10" fill="{pal.panel}"/>'
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="none" stroke="{pal.border}"/>'
    )

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{esc(aria_label)}">'
        f"<title>{esc(title)}</title>"
        f"<defs>{''.join(defs)}</defs>"
        f"{style}"
        f"{frame}{body}{overlays}</svg>"
    )
