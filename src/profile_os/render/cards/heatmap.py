"""Monochrome 53-week GitHub contribution activity calendar heatmap SVG card."""

from __future__ import annotations

from ...derive.heatmap import build_contribution_heatmap
from ...model import Profile, Theme
from ..svg import card_shell, fmt_int, svg_text


def render_heatmap_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    """Render a high-contrast monochrome contribution calendar heatmap from 365-day activity."""
    w, h = 900, 224
    pal = theme.palette(variant)
    font = theme.font_mono
    grid = build_contribution_heatmap(profile.stats.calendar, max_weeks=53)

    cell = 12
    gap = 3
    step = cell + gap
    x0 = 64
    y0 = 84

    s: list[str] = []
    s.append(
        svg_text(
            28,
            40,
            "CONTRIBUTION CALENDAR HEATMAP",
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
            f"{fmt_int(grid.total_contributions)} IN 365D  ·  {fmt_int(grid.recent_30d_contributions)} LAST 30D",
            fill=pal.muted,
            font=font,
            size=10,
            anchor="end",
            letter_spacing="0.8",
        )
    )
    s.append(f'<line x1="28" x2="{w - 28}" y1="52" y2="52" stroke="{pal.border}"/>')

    # Weekday axis labels
    for wd, label in ((0, "Mon"), (2, "Wed"), (4, "Fri")):
        s.append(svg_text(x0 - 10, y0 + wd * step + 10, label, fill=pal.muted, font=font, size=9, anchor="end"))

    # Month labels above columns
    for col, month_txt in grid.month_labels:
        s.append(svg_text(x0 + col * step, y0 - 10, month_txt, fill=pal.muted, font=font, size=9))

    # Daily heatmap squares
    if grid.cells:
        rects: list[str] = []
        for item in grid.cells:
            cx = x0 + item.col * step
            cy = y0 + item.row * step
            rects.append(
                f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="2" fill="{pal.heat[item.level]}"/>'
            )
        s.append(f'<g shape-rendering="crispEdges">{"".join(rects)}</g>')
    else:
        s.append(
            svg_text(
                w / 2,
                y0 + 52,
                "No public contribution calendar data available yet.",
                fill=pal.muted,
                font=font,
                size=11,
                anchor="middle",
            )
        )

    # Bottom summary + Less..More intensity legend (aligned with grid edges, clear of corner brackets)
    ly = h - 25
    if grid.peak_day_count > 0 and grid.peak_day_date:
        summary_txt = f"{fmt_int(grid.active_days)} active days  ·  Peak: {fmt_int(grid.peak_day_count)} on {grid.peak_day_date}"
    else:
        summary_txt = "0 active days in 365-day window"
    s.append(svg_text(x0, ly + 9, summary_txt, fill=pal.muted, font=font, size=9))

    lx = 756
    s.append(svg_text(lx - 8, ly + 9, "Less", fill=pal.muted, font=font, size=9, anchor="end"))
    for i, c in enumerate(pal.heat):
        s.append(f'<rect x="{lx + i * 14}" y="{ly}" width="10" height="10" rx="2" fill="{c}"/>')
    s.append(svg_text(lx + 5 * 14 + 4, ly + 9, "More", fill=pal.muted, font=font, size=9))

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} contribution calendar heatmap",
        aria_label=(
            f"365-day monochrome contribution calendar heatmap for {profile.identity.username}: "
            f"{grid.total_contributions} contributions across {grid.active_days} active days, "
            f"{grid.recent_30d_contributions} in the last 30 days"
        ),
        theme=theme,
        variant=variant,
        body="".join(s),
    )
