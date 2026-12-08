"""Clean, accessible Ruan Mei palette masthead card."""

from __future__ import annotations

from ...model import Profile, Theme
from ..svg import esc, plum_blossom, svg_text, truncate

SERIF_STACK = "'Cormorant Garamond',Georgia,'Palatino Linotype','Times New Roman',serif"


def render_header_card(
    profile: Profile,
    theme: Theme,
    *,
    variant: str = "dark",
    motion: str = "auto",
) -> str:
    """Render an approachable, clutter-free header in the Ruan Mei palette."""
    del motion
    w, h = 900, 152
    pal = theme.palette(variant)
    sans = theme.font_sans
    mono = theme.font_mono
    idn = profile.identity

    display_title = idn.headline or idn.display_name
    subtitle = truncate(
        profile.about_short or "Building embedded and security hardware from schematic to firmware.",
        115,
    )
    meta_line = idn.stack if f"@{idn.username}" in display_title else f"@{idn.username}  ·  {idn.stack}"

    frame = (
        f'<rect width="{w}" height="{h}" rx="10" fill="{pal.panel}"/>'
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="none" stroke="{pal.border}"/>'
    )

    body_parts = [
        frame,
        plum_blossom(w / 2, 27, 4.6, pal.accent3, pal.accent2, opacity=0.9),
        svg_text(
            w / 2,
            66,
            display_title,
            fill=pal.text,
            font=SERIF_STACK,
            size=28,
            weight=600,
            anchor="middle",
            letter_spacing="0.2",
        ),
        svg_text(
            w / 2,
            95,
            subtitle,
            fill=pal.accent,
            font=sans,
            size=13,
            anchor="middle",
        ),
        svg_text(
            w / 2,
            126,
            meta_line,
            fill=pal.muted,
            font=mono,
            size=10.5,
            anchor="middle",
        ),
    ]

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{esc(display_title)} — {esc(subtitle)}">'
        f"<title>{esc(display_title)}</title>"
        f"{''.join(body_parts)}</svg>"
    )
