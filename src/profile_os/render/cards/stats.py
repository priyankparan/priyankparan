"""Monochrome scholarly streak, active pace & weekday cadence card (no metric overlap)."""

from __future__ import annotations

from ...derive.activity import compute_rhythm_summary
from ...model import Profile, Theme
from ..svg import card_shell, fmt_int, svg_text


def render_stats_card(
    profile: Profile,
    theme: Theme,
    *,
    variant: str = "dark",
    motion: str = "auto",
) -> str:
    w, h = 900, 224
    pal = theme.palette(variant)
    font = theme.font_mono
    st = profile.stats
    rhythm = compute_rhythm_summary(st)

    s: list[str] = []
    s.append(svg_text(28, 40, "STREAK & CODING RHYTHM", fill=pal.accent, font=font, size=13, weight=700, letter_spacing="2.4"))
    s.append(svg_text(w - 28, 40, "365-DAY CADENCE", fill=pal.muted, font=font, size=11, anchor="end"))
    s.append(f'<line x1="28" x2="{w - 28}" y1="52" y2="52" stroke="{pal.border}"/>')

    peak_sub = (
        f"Peak: {fmt_int(rhythm.peak_day_count)} on {rhythm.peak_day_date}"
        if rhythm.peak_day_count > 0 and rhythm.peak_day_date
        else "No peak day recorded yet"
    )
    peak_wd_sub = (
        f"{fmt_int(rhythm.peak_weekday_count)} contributions on {rhythm.peak_weekday_name[:3]}"
        if rhythm.peak_weekday_count > 0
        else "No weekday activity yet"
    )

    # Left 2x2 non-overlapping rhythm grid
    metrics = [
        ("CURRENT STREAK", f"{st.current_streak}d", f"{fmt_int(rhythm.active_days)} active days in window"),
        ("LONGEST STREAK", f"{st.longest_streak}d", peak_sub),
        ("ACTIVE PACE", f"{rhythm.avg_per_active_day:.1f}/day", f"{fmt_int(rhythm.recent_30d)} in last 30 days"),
        ("PEAK WEEKDAY", rhythm.peak_weekday_name, peak_wd_sub),
    ]
    for idx, (label, big, sub) in enumerate(metrics):
        col = idx % 2
        row = idx // 2
        bx = 28 + col * 246
        by = 68 + row * 68
        s.append(f'<g class="rhythm-stat rhythm-stat-{idx}">')
        s.append(f'<rect x="{bx}" y="{by}" width="232" height="58" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')
        s.append(svg_text(bx + 14, by + 19, label, fill=pal.accent2, font=font, size=10, weight=700, letter_spacing="1.5"))
        s.append(svg_text(bx + 14, by + 38, big, fill=pal.text, font=font, size=16, weight=700))
        s.append(svg_text(bx + 14, by + 51, sub, fill=pal.muted, font=font, size=10))
        s.append("</g>")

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
        s.append(f'<g class="rhythm-bar rhythm-bar-{i}">')
        s.append(f'<rect x="{cx}" y="{by}" width="22" height="{bh}" fill="{fill}"/>')
        s.append(svg_text(cx + 11, by - 5, str(val), fill=pal.text if is_peak else pal.muted, font=font, size=9, anchor="middle"))
        s.append("</g>")
        s.append(svg_text(cx + 11, ry + 116, day_lbl, fill=pal.muted, font=font, size=10, anchor="middle"))
    s.append("</g>")

    extra_style = (
        "@keyframes rhythmEnter{0%{opacity:0;transform:translateY(6px)}100%{opacity:1;transform:translateY(0)}}"
        ".rhythm-stat,.rhythm-bar{opacity:0;animation:rhythmEnter 400ms cubic-bezier(.22,1,.36,1) forwards}"
        ".rhythm-stat-0{animation-delay:50ms}.rhythm-stat-1{animation-delay:105ms}"
        ".rhythm-stat-2{animation-delay:160ms}.rhythm-stat-3{animation-delay:215ms}"
        ".rhythm-bar-0{animation-delay:90ms}.rhythm-bar-1{animation-delay:125ms}"
        ".rhythm-bar-2{animation-delay:160ms}.rhythm-bar-3{animation-delay:195ms}"
        ".rhythm-bar-4{animation-delay:230ms}.rhythm-bar-5{animation-delay:265ms}"
        ".rhythm-bar-6{animation-delay:300ms}"
        "@media (prefers-reduced-motion: reduce){"
        ".rhythm-stat,.rhythm-bar{animation:none;opacity:1;transform:none}}"
    )

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} streak and coding rhythm",
        aria_label=(
            f"Streak and coding rhythm for {profile.identity.username}: "
            f"{st.current_streak} day current streak, {st.longest_streak} day longest streak, "
            f"{rhythm.active_days} active days"
        ),
        theme=theme,
        variant=variant,
        body="".join(s),
        extra_style=extra_style,
        motion=motion,
    )
