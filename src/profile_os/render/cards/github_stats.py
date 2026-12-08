"""Clean GitHub Stats SVG card without nested boxes."""

from __future__ import annotations

import math

from ...derive.github_stats import compute_activity_rank
from ...model import Profile, Theme
from ..svg import card_shell, fmt_int, svg_text, truncate


def _metric_icon(kind: str, x: float, y: float, color: str) -> str:
    """Render a crisp 12x12 vector glyph aligned to a stat row."""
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


def render_github_stats_card(
    profile: Profile,
    theme: Theme,
    *,
    variant: str = "dark",
    motion: str = "auto",
) -> str:
    """Render a clean 444x292 GitHub Stats card paired beside Languages without nested boxes."""
    w, h = 444, 292
    pal = theme.palette(variant)
    sans = theme.font_sans
    mono = theme.font_mono
    st = profile.stats

    rank = compute_activity_rank(st)

    s: list[str] = []
    s.append(svg_text(24, 37, "GitHub Stats", fill=pal.accent, font=sans, size=14, weight=700))
    s.append(
        svg_text(
            w - 24,
            37,
            f"@{truncate(profile.identity.username, 14)} · 365 days",
            fill=pal.muted,
            font=mono,
            size=10,
            anchor="end",
        )
    )
    s.append(f'<line x1="24" x2="{w - 24}" y1="48" y2="48" stroke="{pal.border}"/>')

    # Top open area: metrics + circular activity grade ring
    lx, ly, lw, lh = 24, 62, 396, 128
    rows = [
        ("commits", "Commits (365d)", fmt_int(st.commits)),
        ("prs", "Pull Requests", fmt_int(st.prs)),
        ("issues", "Issues", fmt_int(st.issues)),
        ("stars", "Stars Earned", fmt_int(st.stars)),
        ("contribs", "Total Contributions", fmt_int(st.contributions)),
    ]
    for idx, (icon_kind, label, value) in enumerate(rows):
        ry = ly + 18 + idx * 23
        s.append(f'<g class="stat-row stat-row-{idx}">')
        s.append(_metric_icon(icon_kind, lx + 2, ry - 10, pal.accent2))
        s.append(svg_text(lx + 22, ry, label, fill=pal.text, font=sans, size=11.5, weight=500))
        s.append(svg_text(lx + 258, ry, value, fill=pal.text, font=mono, size=12, weight=700, anchor="end"))
        s.append("</g>")

    s.append(f'<line x1="{lx + 276}" y1="{ly + 6}" x2="{lx + 276}" y2="{ly + lh - 10}" stroke="{pal.border}" stroke-opacity="0.8"/>')

    # Circular Activity Rank ring
    ring_cx = lx + 336
    ring_cy = ly + 48
    ring_r = 29
    circumference = 2.0 * math.pi * ring_r
    dash_filled = max(4.0, round(circumference * rank.progress, 2))
    dash_gap = round(circumference, 2)
    s.append('<g class="stat-grade">')
    s.append(f'<circle cx="{ring_cx}" cy="{ring_cy}" r="{ring_r}" fill="none" stroke="{pal.track}" stroke-width="5"/>')
    s.append(
        f'<circle cx="{ring_cx}" cy="{ring_cy}" r="{ring_r}" fill="none" stroke="{pal.accent}" stroke-width="5" '
        f'stroke-linecap="round" stroke-dasharray="{dash_filled:.2f} {dash_gap:.2f}" '
        f'transform="rotate(-90 {ring_cx} {ring_cy})"/>'
    )
    s.append(svg_text(ring_cx, ring_cy + 6, rank.grade, fill=pal.text, font=sans, size=17, weight=700, anchor="middle"))
    s.append(svg_text(ring_cx, ly + 100, "Activity Grade", fill=pal.muted, font=sans, size=10, weight=600, anchor="middle"))
    s.append(svg_text(ring_cx, ly + 115, f"{fmt_int(rank.score)} pts", fill=pal.accent2, font=mono, size=9.5, anchor="middle"))
    s.append("</g>")

    # Clean horizontal divider before bottom summary row
    rx, ry, rw = 24, 202, 396
    s.append(f'<line x1="{rx}" x2="{rx + rw}" y1="{ry - 6}" y2="{ry - 6}" stroke="{pal.border}"/>')

    summary_cols = [
        ("Public Repos", fmt_int(st.repos)),
        ("Code Reviews", fmt_int(st.reviews)),
        ("Followers", fmt_int(st.followers)),
    ]
    col_w = rw / len(summary_cols)
    for idx, (lbl, val) in enumerate(summary_cols):
        cx = rx + idx * col_w
        if idx > 0:
            s.append(f'<line x1="{cx:.1f}" y1="{ry + 6}" x2="{cx:.1f}" y2="{ry + 54}" stroke="{pal.border}" stroke-opacity="0.8"/>')
        s.append(f'<g class="stat-col stat-col-{idx}">')
        s.append(svg_text(cx + 12, ry + 20, lbl, fill=pal.muted, font=sans, size=10.5, weight=600))
        s.append(svg_text(cx + 12, ry + 45, val, fill=pal.text, font=mono, size=17, weight=700))
        s.append("</g>")

    extra_style = (
        "@keyframes statRowEnter{0%{opacity:0;transform:translateX(-6px)}100%{opacity:1;transform:translateX(0)}}"
        "@keyframes statFadeUp{0%{opacity:0;transform:translateY(5px)}100%{opacity:1;transform:translateY(0)}}"
        ".stat-row{opacity:0;animation:statRowEnter 380ms cubic-bezier(.22,1,.36,1) forwards}"
        ".stat-row-0{animation-delay:40ms}.stat-row-1{animation-delay:95ms}"
        ".stat-row-2{animation-delay:150ms}.stat-row-3{animation-delay:205ms}"
        ".stat-row-4{animation-delay:260ms}"
        ".stat-grade{opacity:0;animation:statFadeUp 420ms cubic-bezier(.22,1,.36,1) 180ms forwards}"
        ".stat-col{opacity:0;animation:statFadeUp 380ms cubic-bezier(.22,1,.36,1) forwards}"
        ".stat-col-0{animation-delay:220ms}.stat-col-1{animation-delay:280ms}"
        ".stat-col-2{animation-delay:340ms}"
        "@media (prefers-reduced-motion: reduce){"
        ".stat-row,.stat-grade,.stat-col{animation:none;opacity:1;transform:none}}"
    )

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} GitHub Stats",
        aria_label=(
            f"GitHub Stats for {profile.identity.username}: "
            f"{st.commits} commits, {st.prs} pull requests, {st.issues} issues, "
            f"{st.stars} stars, grade {rank.grade}"
        ),
        theme=theme,
        variant=variant,
        body="".join(s),
        extra_style=extra_style,
        motion=motion,
    )
