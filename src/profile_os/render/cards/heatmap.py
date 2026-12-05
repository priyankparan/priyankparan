"""Retro pixel contribution calendar heatmap SVG card."""

from __future__ import annotations

from ...model import Profile, Theme
from ..svg import card_shell, fmt_int, svg_text

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def render_heatmap_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    w, h = 900, 218
    pal = theme.palette(variant)
    font = theme.font_mono
    days = sorted(profile.stats.calendar, key=lambda d: d.date)
    max_cnt = max((d.count for d in days), default=1) or 1

    s: list[str] = []
    s.append(svg_text(28, 38, "CONTRIBUTION HEATMAP", fill=pal.accent, font=font, size=13, weight=700, letter_spacing="2.5"))
    s.append(
        svg_text(
            w - 28,
            38,
            f"{fmt_int(profile.stats.contributions)} CONTRIBUTIONS · {profile.stats.current_streak}D STREAK",
            fill=pal.muted,
            font=font,
            size=11,
            anchor="end",
        )
    )
    s.append(f'<line x1="28" x2="{w - 28}" y1="50" y2="50" stroke="{pal.border}"/>')

    # Group into weeks of up to 7 days (53 columns max)
    weeks = [days[i : i + 7] for i in range(0, len(days), 7)][-53:]
    x_start = 62
    y_start = 78
    cell = 12
    gap = 3
    step = cell + gap

    # Weekday axis labels
    for row_idx, lbl in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        s.append(svg_text(28, y_start + row_idx * step + 10, lbl, fill=pal.muted, font=font, size=10))

    # Month labels along top (prevent overlap on partial leading weeks)
    last_month = ""
    last_label_w = -99
    s.append('<g shape-rendering="crispEdges">')
    for w_idx, week in enumerate(weeks):
        if week:
            m_str = week[0].date[5:7]
            if m_str != last_month and m_str.isdigit():
                last_month = m_str
                m_idx = int(m_str) - 1
                next_changes_immediately = (
                    w_idx == 0 and len(weeks) > 1 and bool(weeks[1]) and weeks[1][0].date[5:7] != m_str
                )
                if 0 <= m_idx < 12 and w_idx < 51 and not next_changes_immediately and (w_idx - last_label_w) >= 3:
                    s.append(svg_text(x_start + w_idx * step, y_start - 8, MONTHS[m_idx], fill=pal.muted, font=font, size=10))
                    last_label_w = w_idx
        for day in week:
            row = day.weekday % 7
            if day.count <= 0:
                level = 0
            else:
                ratio = day.count / max_cnt
                if ratio < 0.25:
                    level = 1
                elif ratio < 0.50:
                    level = 2
                elif ratio < 0.78:
                    level = 3
                else:
                    level = 4
            cx = x_start + w_idx * step
            cy = y_start + row * step
            s.append(f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="2" fill="{pal.heat[level]}"/>')
    s.append("</g>")

    # Legend at bottom-right
    ly = h - 18
    s.append(svg_text(w - 156, ly, "Less", fill=pal.muted, font=font, size=10, anchor="end"))
    for idx, col in enumerate(pal.heat):
        s.append(f'<rect x="{w - 148 + idx * 16}" y="{ly - 9}" width="11" height="11" rx="2" fill="{col}"/>')
    s.append(svg_text(w - 28, ly, "More", fill=pal.muted, font=font, size=10, anchor="end"))

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} contribution heatmap",
        aria_label=f"365-day contribution heatmap for {profile.identity.username}",
        theme=theme,
        variant=variant,
        body="".join(s),
    )
