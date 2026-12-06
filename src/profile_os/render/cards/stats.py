"""Monochrome scholarly field-metrics, streak & weekday cadence card."""

from __future__ import annotations

from ...model import Profile, Theme
from ..svg import card_shell, fmt_int, svg_text


def render_stats_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    w, h = 900, 224
    pal = theme.palette(variant)
    font = theme.font_mono
    st = profile.stats
    active_days = sum(1 for d in st.calendar if d.count > 0)

    s: list[str] = []
    s.append(svg_text(28, 40, "FIELD METRICS & STREAK", fill=pal.accent, font=font, size=13, weight=700, letter_spacing="2.4"))
    s.append(svg_text(w - 28, 40, "365-DAY WINDOW", fill=pal.muted, font=font, size=11, anchor="end"))
    s.append(f'<line x1="28" x2="{w - 28}" y1="52" y2="52" stroke="{pal.border}"/>')

    # Left 2x2 metric grid
    metrics = [
        ("CONTRIBUTIONS", fmt_int(st.contributions), f"{active_days} active days in window"),
        ("COMMITS", fmt_int(st.commits), f"{st.prs} PRs · {st.issues} issues · {st.reviews} reviews"),
        ("STREAK", f"{st.current_streak}d current", f"{st.longest_streak}d longest run"),
        ("REPOSITORIES", f"{st.repos} public", f"{st.stars} stars · {st.followers} followers"),
    ]
    for idx, (label, big, sub) in enumerate(metrics):
        col = idx % 2
        row = idx // 2
        bx = 28 + col * 246
        by = 68 + row * 68
        s.append(f'<rect x="{bx}" y="{by}" width="232" height="58" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')
        s.append(svg_text(bx + 14, by + 19, label, fill=pal.accent2, font=font, size=10, weight=700, letter_spacing="1.5"))
        s.append(svg_text(bx + 14, by + 38, big, fill=pal.text, font=font, size=16, weight=700))
        s.append(svg_text(bx + 14, by + 51, sub, fill=pal.muted, font=font, size=10))

    # Right panel: weekday rhythm bar chart (Mon..Sun)
    rx, ry, rw, rh = 532, 68, 340, 126
    s.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')
    s.append(svg_text(rx + 16, ry + 20, "WEEKDAY CADENCE", fill=pal.accent2, font=font, size=10, weight=700, letter_spacing="1.5"))

    labels = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    max_val = max(max(st.weekday_totals), 1)
    bar_bottom = ry + 100
    max_bar_h = 62
    s.append('<g shape-rendering="crispEdges">')
    for i, (day_lbl, val) in enumerate(zip(labels, st.weekday_totals)):
        cx = rx + 26 + i * 44
        bh = max(4, int(round((val / max_val) * max_bar_h)))
        by = bar_bottom - bh
        is_peak = val == max_val and val > 0
        fill = pal.accent2 if is_peak else pal.accent
        s.append(f'<rect x="{cx}" y="{ry + 36}" width="22" height="{max_bar_h + 2}" fill="{pal.track}" opacity=".55"/>')
        s.append(f'<rect x="{cx}" y="{by}" width="22" height="{bh}" fill="{fill}"/>')
        s.append(svg_text(cx + 11, ry + 116, day_lbl, fill=pal.muted, font=font, size=10, anchor="middle"))
        s.append(svg_text(cx + 11, by - 5, str(val), fill=pal.text if is_peak else pal.muted, font=font, size=9, anchor="middle"))
    s.append("</g>")

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} contribution stats",
        aria_label=f"GitHub stats for {profile.identity.username}: {st.contributions} contributions, {st.current_streak} day streak",
        theme=theme,
        variant=variant,
        body="".join(s),
    )
