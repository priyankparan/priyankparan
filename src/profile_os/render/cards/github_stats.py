"""Monochrome GitHub Readme Stats SVG card (commits, PRs, activity grade, and top languages)."""

from __future__ import annotations

import math

from ...derive.github_stats import compute_activity_rank, compute_top_languages
from ...model import Profile, Theme
from ..svg import card_shell, fmt_int, svg_text, truncate

DARK_LANG_SHADES = ("#ffffff", "#cccccc", "#999999", "#6e6e6e", "#484848", "#2e2e2e")
LIGHT_LANG_SHADES = ("#000000", "#333333", "#5c5c5c", "#858585", "#adadad", "#d4d4d4")


def _metric_icon(kind: str, x: float, y: float, color: str) -> str:
    """Render a crisp 12x12 monochrome vector glyph aligned to a stat row."""
    if kind == "commits":
        return (
            f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.3" stroke-linecap="round">'
            '<line x1="1" y1="6" x2="3.8" y2="6"/>'
            '<circle cx="6" cy="6" r="2.2"/>'
            '<line x1="8.2" y1="6" x2="11" y2="6"/>'
            "</g>"
        )
    if kind == "prs":
        return (
            f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.3" stroke-linecap="round">'
            '<circle cx="3" cy="2.5" r="1.4"/>'
            '<circle cx="3" cy="9.5" r="1.4"/>'
            '<circle cx="9" cy="8.5" r="1.4"/>'
            '<line x1="3" y1="3.9" x2="3" y2="8.1"/>'
            '<path d="M5.2 2.8 H7.2 C8.4 2.8 9 3.6 9 4.8 V7.1"/>'
            "</g>"
        )
    if kind == "issues":
        return (
            f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.3">'
            '<circle cx="6" cy="6" r="4.4"/>'
            f'<circle cx="6" cy="6" r="1.1" fill="{color}" stroke="none"/>'
            "</g>"
        )
    if kind == "stars":
        return (
            f'<g transform="translate({x},{y})">'
            '<polygon points="6,1.2 7.4,4.3 10.8,4.7 8.3,7.1 8.9,10.5 6,8.8 3.1,10.5 3.7,7.1 1.2,4.7 4.6,4.3" '
            f'fill="none" stroke="{color}" stroke-width="1.2" stroke-linejoin="round"/>'
            "</g>"
        )
    return (
        f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="1,7 3.4,7 5,2.5 7.2,9.5 8.8,5.5 11,5.5"/>'
        "</g>"
    )


def render_github_stats_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    """Render a self-hosted monochrome GitHub Readme Stats card with commits, PRs, and top languages."""
    w, h = 900, 224
    pal = theme.palette(variant)
    font = theme.font_mono
    st = profile.stats
    is_dark = variant != "light"
    shades = DARK_LANG_SHADES if is_dark else LIGHT_LANG_SHADES

    rank = compute_activity_rank(st)
    top_langs = compute_top_languages(st.languages, max_items=5)

    s: list[str] = []
    s.append(
        svg_text(
            28,
            40,
            "GITHUB README STATS",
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
            f"@{profile.identity.username.upper()}  ·  365-DAY SUMMARY",
            fill=pal.muted,
            font=font,
            size=10,
            anchor="end",
            letter_spacing="0.8",
        )
    )
    s.append(f'<line x1="28" x2="{w - 28}" y1="52" y2="52" stroke="{pal.border}"/>')

    # Left panel: GitHub Readme Stats metrics + circular activity grade ring
    lx, ly, lw, lh = 28, 68, 412, 134
    s.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')

    rows = [
        ("commits", "Total Commits (365d):", fmt_int(st.commits)),
        ("prs", "Total PRs:", fmt_int(st.prs)),
        ("issues", "Total Issues:", fmt_int(st.issues)),
        ("stars", "Total Stars:", fmt_int(st.stars)),
        ("contribs", "Contributions (365d):", fmt_int(st.contributions)),
    ]
    for idx, (icon_kind, label, value) in enumerate(rows):
        ry = ly + 22 + idx * 23
        s.append(_metric_icon(icon_kind, lx + 16, ry - 10, pal.accent2))
        s.append(svg_text(lx + 36, ry, label, fill=pal.accent2, font=font, size=11, weight=600))
        s.append(svg_text(lx + 292, ry, value, fill=pal.text, font=font, size=12, weight=700, anchor="end"))

    # Subtle vertical separator before activity ring
    s.append(f'<line x1="{lx + 306}" y1="{ly + 16}" x2="{lx + 306}" y2="{ly + lh - 16}" stroke="{pal.border}"/>')

    # Circular Activity Rank ring
    ring_cx = lx + 359
    ring_cy = ly + 56
    ring_r = 31
    circumference = 2.0 * math.pi * ring_r
    dash_filled = max(4.0, round(circumference * rank.progress, 2))
    dash_gap = round(circumference, 2)
    s.append(
        f'<circle cx="{ring_cx}" cy="{ring_cy}" r="{ring_r}" fill="none" stroke="{pal.track}" stroke-width="5.5"/>'
    )
    s.append(
        f'<circle cx="{ring_cx}" cy="{ring_cy}" r="{ring_r}" fill="none" stroke="{pal.accent}" stroke-width="5.5" '
        f'stroke-linecap="round" stroke-dasharray="{dash_filled:.2f} {dash_gap:.2f}" '
        f'transform="rotate(-90 {ring_cx} {ring_cy})"/>'
    )
    s.append(
        svg_text(
            ring_cx,
            ring_cy + 6,
            rank.grade,
            fill=pal.text,
            font=font,
            size=18,
            weight=700,
            anchor="middle",
        )
    )
    s.append(
        svg_text(
            ring_cx,
            ly + 114,
            "ACTIVITY GRADE",
            fill=pal.muted,
            font=font,
            size=8.5,
            weight=600,
            anchor="middle",
            letter_spacing="1.0",
        )
    )

    # Right panel: Top Languages Used (stacked bar + monochrome 2-column legend)
    rx, ry, rw, rh = 456, 68, 416, 134
    s.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')
    s.append(
        svg_text(
            rx + 16,
            ry + 21,
            "TOP LANGUAGES USED",
            fill=pal.accent2,
            font=font,
            size=10,
            weight=700,
            letter_spacing="1.5",
        )
    )
    subtitle = "BY CODE VOLUME" if top_langs else "NO PUBLIC DATA"
    s.append(svg_text(rx + rw - 16, ry + 21, subtitle, fill=pal.muted, font=font, size=9, anchor="end", letter_spacing="0.8"))

    bar_x = rx + 16
    bar_y = ry + 35
    bar_w = rw - 32
    bar_h = 12

    extra_defs = f'<clipPath id="lang-bar-clip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6"/></clipPath>'
    s.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6" fill="{pal.track}"/>')

    if top_langs:
        total_bytes = sum(lang.bytes_count for lang in top_langs)
        seg_parts: list[str] = []
        cursor_x = float(bar_x)
        for idx, lang in enumerate(top_langs):
            if idx == len(top_langs) - 1:
                seg_w = max(1.0, (bar_x + bar_w) - cursor_x)
            else:
                seg_w = max(3.0, (lang.bytes_count / total_bytes) * bar_w)
            fill = shades[idx % len(shades)]
            seg_parts.append(
                f'<rect x="{cursor_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" fill="{fill}"/>'
            )
            if idx > 0:
                seg_parts.append(
                    f'<line x1="{cursor_x:.2f}" y1="{bar_y}" x2="{cursor_x:.2f}" y2="{bar_y + bar_h}" '
                    f'stroke="{pal.panel}" stroke-width="1"/>'
                )
            cursor_x += seg_w
        s.append(f'<g clip-path="url(#lang-bar-clip)">{"".join(seg_parts)}</g>')

        # 2-column monochrome legend (up to 6 items: 3 rows x 2 columns)
        for idx, lang in enumerate(top_langs[:6]):
            col = idx % 2
            row = idx // 2
            col_x = rx + 16 + col * 196
            val_x = col_x + 184
            row_y = ry + 70 + row * 24
            swatch_fill = shades[idx % len(shades)]
            pct_label = "<0.1%" if lang.percentage < 0.1 else f"{lang.percentage:.1f}%"
            s.append(
                f'<rect x="{col_x}" y="{row_y - 8}" width="9" height="9" rx="2" fill="{swatch_fill}" '
                f'stroke="{pal.border}" stroke-width="0.6"/>'
            )
            s.append(
                svg_text(
                    col_x + 15,
                    row_y,
                    truncate(lang.name, 14),
                    fill=pal.text,
                    font=font,
                    size=11,
                )
            )
            s.append(
                svg_text(
                    val_x,
                    row_y,
                    pct_label,
                    fill=pal.muted,
                    font=font,
                    size=10,
                    weight=700,
                    anchor="end",
                )
            )
    else:
        s.append(
            svg_text(
                rx + rw / 2,
                ry + 86,
                "No public language metrics available yet.",
                fill=pal.muted,
                font=font,
                size=11,
                anchor="middle",
            )
        )

    lang_summary = ", ".join(
        f"{l.name} {'<0.1%' if l.percentage < 0.1 else f'{l.percentage:.1f}%'}" for l in top_langs[:3]
    ) or "no language data"
    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} GitHub Readme Stats",
        aria_label=(
            f"GitHub Readme Stats for {profile.identity.username}: "
            f"{st.commits} commits, {st.prs} pull requests, {st.stars} stars, top languages: {lang_summary}"
        ),
        theme=theme,
        variant=variant,
        body="".join(s),
        extra_defs=extra_defs,
    )
