"""Self-hosted monochrome contribution snake SVG generated from real 365-day calendar data."""

from __future__ import annotations

from datetime import date

from ...model import Profile, Theme
from ..svg import card_shell, fmt_int, svg_text

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _level(count: int, max_count: int) -> int:
    if count <= 0:
        return 0
    if max_count <= 4:
        return min(4, count)
    ratio = count / max_count
    if ratio <= 0.25:
        return 1
    if ratio <= 0.50:
        return 2
    if ratio <= 0.75:
        return 3
    return 4


def _build_snake_css(
    path_cells: list[tuple[int, int]],
    x0: int,
    y0: int,
    step: int,
    seg_count: int = 6,
    duration_s: float = 28.0,
) -> str:
    """Build deterministic pure-CSS keyframe animation moving a snake along grid waypoints."""
    if len(path_cells) < 2:
        return ""
    # Sample ~44 evenly spaced waypoints along the boustrophedon sweep across the calendar
    n_wp = min(44, len(path_cells))
    indices = [round(i * (len(path_cells) - 1) / max(1, n_wp - 1)) for i in range(n_wp)]
    waypoints = [path_cells[idx] for idx in indices]

    frames: list[str] = []
    for k, (col, row) in enumerate(waypoints):
        pct = (k / max(1, len(waypoints) - 1)) * 100.0
        tx = x0 + col * step
        ty = y0 + row * step
        frames.append(f"{pct:.2f}%{{transform:translate({tx}px,{ty}px)}}")

    rules = [f"@keyframes snk-path{{{''.join(frames)}}}"]
    for seg in range(seg_count):
        delay = -(seg * 0.22)
        rules.append(
            f".snk-s{seg}{{animation:snk-path {duration_s:.1f}s linear {delay:.2f}s infinite;}}"
        )
    rules.append(
        "@media (prefers-reduced-motion: reduce){"
        ".snk-seg{animation:none !important;}"
        "}"
    )
    return "".join(rules)


def render_snake_card(
    profile: Profile,
    theme: Theme,
    *,
    variant: str = "dark",
    motion: str = "auto",
) -> str:
    """Render an animated monochrome contribution snake over Priyank's live 53x7 calendar."""
    w, h = 900, 218
    pal = theme.palette(variant)
    font = theme.font_mono
    days = profile.stats.calendar

    # Strictly follow the grayscale heat ramp: dark #1a1a1a..#ffffff, light #f2f2f2..#000000
    max_count = max((d.count for d in days), default=0)

    cell = 12
    gap = 3
    step = cell + gap
    x0 = 64
    y0 = 80

    weeks: list[list[tuple[int, int, str]]] = []
    cur_week: list[tuple[int, int, str]] = []
    for d in days:
        try:
            wd = date.fromisoformat(d.date).weekday()  # Mon=0..Sun=6
        except ValueError:
            wd = 0
        if wd == 0 and cur_week:
            weeks.append(cur_week)
            cur_week = []
        cur_week.append((wd, d.count, d.date))
    if cur_week:
        weeks.append(cur_week)
    weeks = weeks[-53:]

    s: list[str] = []
    s.append(
        svg_text(
            28,
            40,
            "CONTRIBUTION SNAKE",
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
            f"{fmt_int(profile.stats.contributions)} CONTRIBUTIONS  ·  {profile.stats.current_streak}D STREAK",
            fill=pal.muted,
            font=font,
            size=10,
            anchor="end",
            letter_spacing="0.8",
        )
    )
    s.append(f'<line x1="28" x2="{w - 28}" y1="52" y2="52" stroke="{pal.border}"/>')

    # Weekday labels
    for wd, label in ((0, "Mon"), (2, "Wed"), (4, "Fri")):
        s.append(svg_text(x0 - 10, y0 + wd * step + 10, label, fill=pal.muted, font=font, size=9, anchor="end"))

    # Month labels + contribution grid cells
    last_month = -1
    rects: list[str] = []
    active_cols = len(weeks)
    for col, wk in enumerate(weeks):
        if wk:
            try:
                m = date.fromisoformat(wk[0][2]).month
            except ValueError:
                m = -1
            if m != last_month and m > 0:
                last_month = m
                s.append(svg_text(x0 + col * step, y0 - 8, MONTHS[m - 1], fill=pal.muted, font=font, size=9))
        for wd, cnt, _ in wk:
            lvl = _level(cnt, max_count)
            cx = x0 + col * step
            cy = y0 + wd * step
            rects.append(
                f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="2" fill="{pal.heat[lvl]}"/>'
            )

    s.append(f'<g shape-rendering="crispEdges">{"".join(rects)}</g>')

    # Build a smooth boustrophedon sweep across the active grid columns for the snake
    cols = max(1, active_cols)
    sweep: list[tuple[int, int]] = []
    for row in range(7):
        col_iter = range(cols) if row % 2 == 0 else range(cols - 1, -1, -1)
        for col in col_iter:
            sweep.append((col, row))

    snake_color = pal.accent
    snake_css = ""
    if motion != "reduced":
        snake_css = _build_snake_css(sweep, x0, y0, step, seg_count=6, duration_s=28.0)

    # Render 6-segment monochrome snake (head crisp solid, tail subtly tapered in opacity)
    opacities = (1.0, 0.88, 0.74, 0.58, 0.42, 0.28)
    insets = (0.5, 1.0, 1.4, 1.8, 2.2, 2.6)
    default_col = min(cols - 1, max(0, cols // 2))
    snake_parts: list[str] = []
    for idx in range(len(opacities) - 1, -1, -1):
        ins = insets[idx]
        sz = cell - ins * 2
        fallback_tx = x0 + max(0, default_col - idx) * step
        fallback_ty = y0 + 3 * step
        cls = f"snk-seg snk-s{idx}" if motion != "reduced" else "snk-seg"
        snake_parts.append(
            f'<g class="{cls}" transform="translate({fallback_tx},{fallback_ty})">'
            f'<rect x="{ins:.1f}" y="{ins:.1f}" width="{sz:.1f}" height="{sz:.1f}" rx="3" '
            f'fill="{snake_color}" fill-opacity="{opacities[idx]:.2f}" stroke="{pal.bg}" stroke-width="0.9"/>'
            "</g>"
        )
    if snake_css:
        s.append(f"<style>{snake_css}</style>")
    s.append(f"<g>{''.join(snake_parts)}</g>")

    # Legend at bottom-right
    lx = w - 168
    ly = h - 22
    s.append(svg_text(lx - 8, ly + 9, "Less", fill=pal.muted, font=font, size=9, anchor="end"))
    for i, c in enumerate(pal.heat):
        s.append(f'<rect x="{lx + i * 14}" y="{ly}" width="10" height="10" rx="2" fill="{c}"/>')
    s.append(svg_text(lx + 5 * 14 + 4, ly + 9, "More", fill=pal.muted, font=font, size=9))

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} monochrome contribution snake",
        aria_label=f"Animated monochrome contribution snake across {profile.identity.username}'s 365-day calendar ({profile.stats.contributions} contributions)",
        theme=theme,
        variant=variant,
        body="".join(s),
        motion=motion,
    )
