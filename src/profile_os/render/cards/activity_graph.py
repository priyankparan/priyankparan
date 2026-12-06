"""Strictly monochrome 26-week contribution activity line & area graph card."""

from __future__ import annotations

from datetime import date

from ...model import Profile, Theme
from ..svg import card_shell, fmt_int, svg_text

MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _build_weekly_series(profile: Profile, num_weeks: int = 26) -> list[tuple[str, int]]:
    """Aggregate real daily calendar entries into chronological weekly totals."""
    days = profile.stats.calendar
    if not days:
        return []
    # Group consecutive 7-day buckets from the end so the rightmost point is always the latest week
    tail = days[-(num_weeks * 7) :]
    buckets: list[tuple[str, int]] = []
    for idx in range(0, len(tail), 7):
        chunk = tail[idx : idx + 7]
        if not chunk:
            continue
        total = sum(d.count for d in chunk)
        buckets.append((chunk[0].date, total))
    return buckets[-num_weeks:]


def _month_label(iso_date: str) -> str:
    try:
        dt = date.fromisoformat(iso_date)
        return MONTH_ABBR[dt.month - 1]
    except ValueError:
        return ""


def render_activity_graph_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    """Render a high-contrast monochrome contribution activity curve over the past 26 weeks."""
    w, h = 900, 236
    pal = theme.palette(variant)
    font = theme.font_mono

    series = _build_weekly_series(profile, num_weeks=26)
    total_window = sum(v for _, v in series)
    peak_val = max((v for _, v in series), default=0)
    peak_idx = next((i for i, (_, v) in enumerate(series) if v == peak_val), 0)

    # Chart bounding box
    plot_l, plot_r = 66, w - 34
    plot_t, plot_b = 72, 194
    plot_w = plot_r - plot_l
    plot_h = plot_b - plot_t

    y_max = max(peak_val, 4)
    # Round y_max up to a neat multiple of 4
    y_max = ((y_max + 3) // 4) * 4

    s: list[str] = []
    s.append(
        svg_text(
            28,
            40,
            "CONTRIBUTION ACTIVITY GRAPH",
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
            f"26-WEEK OBSERVATION  ·  {fmt_int(total_window)} TOTAL  ·  PEAK {fmt_int(peak_val)}/WK",
            fill=pal.muted,
            font=font,
            size=10,
            anchor="end",
            letter_spacing="0.8",
        )
    )
    s.append(f'<line x1="28" x2="{w - 28}" y1="52" y2="52" stroke="{pal.border}"/>')

    # Horizontal dotted reference lines & Y-axis labels
    for step in range(5):
        frac = step / 4.0
        gy = plot_b - frac * plot_h
        tick_val = int(round(frac * y_max))
        dash_attr = ' stroke-dasharray="2 4"' if step > 0 else ""
        op = "0.9" if step == 0 else "0.55"
        s.append(
            f'<line x1="{plot_l}" x2="{plot_r}" y1="{gy:.1f}" y2="{gy:.1f}" '
            f'stroke="{pal.border}" stroke-opacity="{op}"{dash_attr}/>'
        )
        s.append(
            svg_text(
                plot_l - 10,
                gy + 3.5,
                str(tick_val),
                fill=pal.muted,
                font=font,
                size=10,
                anchor="end",
            )
        )

    if series:
        n = len(series)
        dx = plot_w / max(1, n - 1)
        pts: list[tuple[float, float]] = []
        for i, (_, val) in enumerate(series):
            px = plot_l + i * dx
            py = plot_b - (val / y_max) * plot_h
            pts.append((px, py))

        # Subtle monochrome gradient area under the line
        area_coords = (
            f"{pts[0][0]:.1f},{plot_b:.1f} "
            + " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
            + f" {pts[-1][0]:.1f},{plot_b:.1f}"
        )
        s.append(f'<polygon points="{area_coords}" fill="url(#act-area)"/>')

        # Crisp polyline curve
        line_coords = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        s.append(
            f'<polyline points="{line_coords}" fill="none" stroke="{pal.accent}" '
            f'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
        )

        # Data vertex dots & month labels
        last_month = ""
        for i, ((iso_d, val), (px, py)) in enumerate(zip(series, pts)):
            r = 4.2 if (i == peak_idx and peak_val > 0) else (2.7 if val > 0 else 1.8)
            fill = pal.accent if val > 0 else pal.bg
            s.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.1f}" fill="{fill}" '
                f'stroke="{pal.accent}" stroke-width="1.3"/>'
            )
            m_lbl = _month_label(iso_d)
            if m_lbl and m_lbl != last_month:
                last_month = m_lbl
                s.append(
                    svg_text(
                        px,
                        plot_b + 18,
                        m_lbl.upper(),
                        fill=pal.muted,
                        font=font,
                        size=9,
                        anchor="middle",
                        letter_spacing="1.0",
                    )
                )

        # Peak callout marker (offset cleanly from peak dot to prevent overlap)
        if peak_val > 0:
            pkx, pky = pts[peak_idx]
            if pkx > plot_r - 80:
                anchor = "end"
                label_x = pkx - 10
                label_y = max(plot_t + 11, pky + 3)
            elif pkx < plot_l + 80:
                anchor = "start"
                label_x = pkx + 10
                label_y = max(plot_t + 11, pky + 3)
            else:
                anchor = "middle"
                label_x = pkx
                label_y = max(plot_t + 10, pky - 10)
            s.append(
                svg_text(
                    label_x,
                    label_y,
                    f"peak {peak_val}",
                    fill=pal.text,
                    font=font,
                    size=10,
                    weight=700,
                    anchor=anchor,
                )
            )

    extra_defs = (
        '<linearGradient id="act-area" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{pal.accent}" stop-opacity="0.22"/>'
        f'<stop offset="100%" stop-color="{pal.accent}" stop-opacity="0.01"/>'
        "</linearGradient>"
    )

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} contribution activity graph",
        aria_label=f"26-week monochrome contribution activity graph for {profile.identity.username}: {total_window} contributions, peak {peak_val} per week",
        theme=theme,
        variant=variant,
        body="".join(s),
        extra_defs=extra_defs,
    )
