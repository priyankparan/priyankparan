"""Monochrome primary languages and tools skill-badge row SVG card."""

from __future__ import annotations

from ...derive.skills import extract_primary_skills
from ...model import Profile, Theme, ThemePalette
from ..svg import card_shell, svg_text, truncate


def _skill_icon(key: str, x: float, y: float, pal: ThemePalette) -> str:
    """Render a crisp 24x24 monochrome vector icon for a language or tool."""
    accent = pal.accent
    accent2 = pal.accent2
    muted = pal.muted
    panel = pal.panel
    border = pal.border

    if key == "c":
        glyph = (
            f'<polygon points="12,2.2 20.4,7.1 20.4,16.9 12,21.8 3.6,16.9 3.6,7.1" '
            f'fill="none" stroke="{accent}" stroke-width="1.4" stroke-linejoin="round"/>'
            f'<path d="M15.4 9.1 A4.3 4.3 0 1 0 15.4 14.9" fill="none" stroke="{accent}" stroke-width="2.1" stroke-linecap="round"/>'
        )
    elif key == "cpp":
        glyph = (
            f'<path d="M10.4 9.0 A4.0 4.0 0 1 0 10.4 15.0" fill="none" stroke="{accent}" stroke-width="2.1" stroke-linecap="round"/>'
            f'<path d="M13.8 9.9 V14.1 M11.7 12 H15.9" fill="none" stroke="{accent2}" stroke-width="1.65" stroke-linecap="round"/>'
            f'<path d="M18.8 9.9 V14.1 M16.7 12 H20.9" fill="none" stroke="{accent2}" stroke-width="1.65" stroke-linecap="round"/>'
        )
    elif key == "python":
        glyph = (
            f'<path d="M12 2.8 C8.6 2.8 8.9 4.5 8.9 4.5 V6.7 H12.2 V7.5 H7.4 C7.4 7.5 4.4 7.2 4.4 11.4 '
            f'C4.4 15.6 7 15.3 7 15.3 H8.5 V13.3 C8.5 13.3 8.4 10.9 10.9 10.9 H14.8 C14.8 10.9 17.1 10.9 17.1 8.8 V5 '
            f'C17.1 5 17.4 2.8 12 2.8 Z" fill="{accent}"/>'
            f'<circle cx="10.4" cy="4.9" r="0.85" fill="{panel}"/>'
            f'<path d="M12 21.2 C15.4 21.2 15.1 19.5 15.1 19.5 V17.3 H11.8 V16.5 H16.6 C16.6 16.5 19.6 16.8 19.6 12.6 '
            f'C19.6 8.4 17 8.7 17 8.7 H15.5 V10.7 C15.5 10.7 15.6 13.1 13.1 13.1 H9.2 C9.2 13.1 6.9 13.1 6.9 15.2 V19 '
            f'C6.9 19 6.6 21.2 12 21.2 Z" fill="none" stroke="{accent2}" stroke-width="1.25" stroke-linejoin="round"/>'
            f'<circle cx="13.6" cy="19.1" r="0.8" fill="{accent2}"/>'
        )
    elif key == "bash":
        glyph = (
            f'<rect x="2.5" y="4" width="19" height="16" rx="2.5" fill="none" stroke="{accent}" stroke-width="1.4"/>'
            f'<line x1="2.5" y1="8.2" x2="21.5" y2="8.2" stroke="{border}" stroke-width="1.1"/>'
            f'<path d="M6.5 11.6 L9.8 14 L6.5 16.4" fill="none" stroke="{accent}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<line x1="11.8" y1="16.4" x2="16.8" y2="16.4" stroke="{accent2}" stroke-width="1.6" stroke-linecap="round"/>'
        )
    elif key == "verilog":
        glyph = (
            f'<line x1="3" y1="19.5" x2="21" y2="19.5" stroke="{border}" stroke-width="1.0"/>'
            f'<line x1="8.5" y1="4.5" x2="8.5" y2="19.5" stroke="{muted}" stroke-width="0.9" stroke-dasharray="1.5 1.5"/>'
            f'<line x1="15.5" y1="4.5" x2="15.5" y2="19.5" stroke="{muted}" stroke-width="0.9" stroke-dasharray="1.5 1.5"/>'
            f'<path d="M3 10 H5.5 V5.5 H8.5 V10 H12 V5.5 H15.5 V10 H18.5 V5.5 H21" '
            f'fill="none" stroke="{accent}" stroke-width="1.5" stroke-linecap="square" stroke-linejoin="miter"/>'
            f'<path d="M3 17.5 H8.5 V13 H15.5 V17.5 H21" '
            f'fill="none" stroke="{accent2}" stroke-width="1.5" stroke-linecap="square" stroke-linejoin="miter"/>'
        )
    elif key == "kicad":
        glyph = (
            f'<path d="M7.5 17.5 H11 L16.5 12 V8.3" fill="none" stroke="{accent}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M7.5 7 H10.5 L15.8 12.3 L18 15.4" fill="none" stroke="{accent2}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<circle cx="6" cy="17.5" r="2.6" fill="{panel}" stroke="{accent}" stroke-width="1.5"/>'
            f'<circle cx="6" cy="17.5" r="0.8" fill="{accent}"/>'
            f'<circle cx="16.5" cy="6" r="2.6" fill="{panel}" stroke="{accent}" stroke-width="1.5"/>'
            f'<circle cx="16.5" cy="6" r="0.8" fill="{accent}"/>'
            f'<circle cx="6" cy="7" r="2.1" fill="{panel}" stroke="{accent2}" stroke-width="1.3"/>'
            f'<circle cx="18" cy="17.5" r="2.1" fill="{panel}" stroke="{accent2}" stroke-width="1.3"/>'
        )
    elif key == "esp32":
        pins = "".join(
            [
                f'<line x1="{p}" y1="3.4" x2="{p}" y2="6.5" stroke="{accent2}" stroke-width="1.3" stroke-linecap="round"/>'
                f'<line x1="{p}" y1="17.5" x2="{p}" y2="20.6" stroke="{accent2}" stroke-width="1.3" stroke-linecap="round"/>'
                f'<line x1="3.4" y1="{p}" x2="6.5" y2="{p}" stroke="{accent2}" stroke-width="1.3" stroke-linecap="round"/>'
                f'<line x1="17.5" y1="{p}" x2="20.6" y2="{p}" stroke="{accent2}" stroke-width="1.3" stroke-linecap="round"/>'
                for p in (9.5, 12, 14.5)
            ]
        )
        glyph = (
            f"{pins}"
            f'<rect x="6.5" y="6.5" width="11" height="11" rx="1.5" fill="none" stroke="{accent}" stroke-width="1.5"/>'
            f'<rect x="9.6" y="9.6" width="4.8" height="4.8" rx="0.6" fill="none" stroke="{accent2}" stroke-width="1.1"/>'
            f'<circle cx="8.2" cy="8.2" r="0.8" fill="{accent}"/>'
        )
    elif key == "linux":
        glyph = (
            f'<ellipse cx="12" cy="14.2" rx="5.1" ry="5.5" fill="{accent}"/>'
            f'<circle cx="12" cy="7.2" r="3.5" fill="{accent}"/>'
            f'<ellipse cx="12" cy="14.8" rx="3.0" ry="4.1" fill="{panel}"/>'
            f'<circle cx="10.6" cy="6.6" r="0.7" fill="{panel}"/>'
            f'<circle cx="13.4" cy="6.6" r="0.7" fill="{panel}"/>'
            f'<polygon points="10.4,8.0 13.6,8.0 12,9.7" fill="{panel}" stroke="{accent2}" stroke-width="0.6"/>'
            f'<ellipse cx="9.2" cy="19.5" rx="2.1" ry="1.0" fill="{accent2}"/>'
            f'<ellipse cx="14.8" cy="19.5" rx="2.1" ry="1.0" fill="{accent2}"/>'
        )
    elif key == "octave":
        glyph = (
            f'<circle cx="12" cy="12" r="7.5" fill="none" stroke="{accent}" stroke-width="1.5"/>'
            f'<circle cx="12" cy="12" r="3.2" fill="none" stroke="{accent2}" stroke-width="1.2" stroke-dasharray="2 1.5"/>'
            f'<rect x="5" y="4.5" width="3" height="3" rx="0.6" fill="{accent}"/>'
            f'<rect x="16.2" y="15.8" width="3" height="3" rx="0.6" fill="{accent2}"/>'
        )
    elif key == "js":
        glyph = (
            f'<rect x="3" y="3" width="18" height="18" rx="2.5" fill="none" stroke="{accent}" stroke-width="1.4"/>'
            f'<path d="M10.8 9.2 V15.4 C10.8 16.9 9.8 17.6 8.4 17.6 C7.5 17.6 6.8 17.2 6.4 16.6" '
            f'fill="none" stroke="{accent}" stroke-width="1.7" stroke-linecap="round"/>'
            f'<path d="M17.4 10.6 C17.0 9.6 16.1 9.2 15.1 9.2 C13.8 9.2 13.0 9.9 13.0 11.0 C13.0 12.1 13.8 12.6 15.1 13.0 '
            f'C16.5 13.4 17.5 14.0 17.5 15.4 C17.5 16.8 16.4 17.6 14.9 17.6 C13.7 17.6 12.8 17.0 12.4 16.0" '
            f'fill="none" stroke="{accent2}" stroke-width="1.7" stroke-linecap="round"/>'
        )
    elif key == "git":
        glyph = (
            f'<line x1="7.5" y1="6.5" x2="7.5" y2="17.5" stroke="{accent}" stroke-width="1.6" stroke-linecap="round"/>'
            f'<path d="M7.5 14.5 C7.5 11.5 16.5 12 16.5 9.2" fill="none" stroke="{accent2}" stroke-width="1.6" stroke-linecap="round"/>'
            f'<circle cx="7.5" cy="5.5" r="2.1" fill="{panel}" stroke="{accent}" stroke-width="1.5"/>'
            f'<circle cx="7.5" cy="18.5" r="2.1" fill="{panel}" stroke="{accent}" stroke-width="1.5"/>'
            f'<circle cx="16.5" cy="7.5" r="2.1" fill="{panel}" stroke="{accent2}" stroke-width="1.5"/>'
        )
    else:
        glyph = (
            f'<rect x="3" y="4.5" width="18" height="15" rx="2.5" fill="none" stroke="{accent}" stroke-width="1.4"/>'
            f'<path d="M9 9.5 L6 12 L9 14.5 M15 9.5 L18 12 L15 14.5 M13 9 L11 15" '
            f'fill="none" stroke="{accent2}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'
        )

    return f'<g transform="translate({x:.1f},{y:.1f})">{glyph}</g>'


def render_skills_card(
    profile: Profile,
    theme: Theme,
    *,
    variant: str = "dark",
    motion: str = "auto",
) -> str:
    """Render a monochrome 4x2 grid of skill badges representing primary languages and tools."""
    pal = theme.palette(variant)
    font = theme.font_mono
    skills = extract_primary_skills(profile, max_items=8)

    w = 900
    cols = 4
    rows = 1 if len(skills) <= cols else 2
    tile_h = 64.0
    gap_x = 12.0
    gap_y = 12.0
    start_y = 66.0
    h = 166 if not skills else (164 if rows == 1 else 242)

    s: list[str] = []
    s.append(
        svg_text(
            28,
            40,
            "PRIMARY LANGUAGES & TOOLS",
            fill=pal.accent,
            font=font,
            size=13,
            weight=700,
            letter_spacing="2.4",
        )
    )
    s.append(
        svg_text(
            w - 28,
            40,
            f"{len(skills)} INSTRUMENTS · STACK INDEX",
            fill=pal.muted,
            font=font,
            size=10,
            anchor="end",
            letter_spacing="0.8",
        )
    )
    s.append(f'<line x1="28" x2="{w - 28}" y1="52" y2="52" stroke="{pal.border}"/>')

    if not skills:
        s.append(
            svg_text(
                w / 2,
                110,
                "No primary languages or tools configured yet.",
                fill=pal.muted,
                font=font,
                size=11,
                anchor="middle",
            )
        )
    else:
        inner_w = 844.0
        tile_w = (inner_w - gap_x * (cols - 1)) / cols
        for row_idx in range(rows):
            row_start = row_idx * cols
            row_items = skills[row_start : row_start + cols]
            row_count = len(row_items)
            row_total_w = row_count * tile_w + (row_count - 1) * gap_x
            row_start_x = (w - row_total_w) / 2.0
            ty = start_y + row_idx * (tile_h + gap_y)
            s.append(f'<g class="skill-row skill-row-{row_idx}">')
            for col, badge in enumerate(row_items):
                idx = row_start + col
                tx = row_start_x + col * (tile_w + gap_x)
                s.append(f'<g class="skill-badge skill-badge-{idx}">')
                s.append(
                    f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{tile_w:.1f}" height="{tile_h:.1f}" '
                    f'rx="8" fill="{pal.panel}" stroke="{pal.border}"/>'
                )
                # Subtle framed icon badge on left of each tile
                s.append(
                    f'<rect x="{tx + 12:.1f}" y="{ty + 12:.1f}" width="40" height="40" '
                    f'rx="6" fill="{pal.bg}" stroke="{pal.border}"/>'
                )
                s.append(f'<g transform="translate({tx + 17.6:.1f},{ty + 17.6:.1f}) scale(1.2)">')
                s.append(_skill_icon(badge.key, 0.0, 0.0, pal))
                s.append("</g>")
                s.append(
                    svg_text(
                        round(tx + 64, 1),
                        round(ty + 30, 1),
                        truncate(badge.label, 12),
                        fill=pal.text,
                        font=font,
                        size=14,
                        weight=700,
                    )
                )
                s.append(
                    svg_text(
                        round(tx + 64, 1),
                        round(ty + 47, 1),
                        truncate(badge.category, 14),
                        fill=pal.muted,
                        font=font,
                        size=9.5,
                        weight=600,
                        letter_spacing="0.9",
                    )
                )
                s.append("</g>")
            s.append("</g>")

    extra_style = (
        "@keyframes skillBadgeEnter{0%{opacity:0;transform:translateY(6px)}100%{opacity:1;transform:translateY(0)}}"
        ".skill-badge{opacity:0;animation:skillBadgeEnter 400ms cubic-bezier(.22,1,.36,1) forwards}"
        ".skill-badge-0{animation-delay:50ms}.skill-badge-1{animation-delay:95ms}"
        ".skill-badge-2{animation-delay:140ms}.skill-badge-3{animation-delay:185ms}"
        ".skill-badge-4{animation-delay:220ms}.skill-badge-5{animation-delay:265ms}"
        ".skill-badge-6{animation-delay:310ms}.skill-badge-7{animation-delay:355ms}"
        "@media (prefers-reduced-motion: reduce){"
        ".skill-badge{animation:none;opacity:1;transform:none}}"
    )

    names = ", ".join(b.label for b in skills) if skills else "none"
    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} primary languages and tools",
        aria_label=f"Primary programming languages and tools for {profile.identity.username}: {names}",
        theme=theme,
        variant=variant,
        body="".join(s),
        extra_style=extra_style,
        motion=motion,
    )
