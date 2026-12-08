"""Clean 2-column Featured Repositories showcase SVG card without nested boxes."""

from __future__ import annotations

from ...derive.activity import format_commit_date
from ...model import Profile, Theme
from ..svg import card_shell, fmt_int, svg_text, truncate, wrap_text


def _repo_icon(x: float, y: float, color: str) -> str:
    return (
        f'<g transform="translate({x:.1f},{y:.1f})" fill="none" stroke="{color}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M2.5 1.8 H9.5 A1.2 1.2 0 0 1 10.7 3 V11.2 H3.7 A1.2 1.2 0 0 0 2.5 12.4 Z"/>'
        '<path d="M2.5 12.4 V3 A1.2 1.2 0 0 1 3.7 1.8"/>'
        '<line x1="2.5" y1="9.6" x2="10.7" y2="9.6"/>'
        "</g>"
    )


def _star_icon(x: float, y: float, color: str) -> str:
    return (
        f'<g transform="translate({x:.1f},{y:.1f})">'
        '<polygon points="5,0.8 6.2,3.4 9.1,3.8 7,5.8 7.5,8.7 5,7.3 2.5,8.7 3,5.8 0.9,3.8 3.8,3.4" '
        f'fill="none" stroke="{color}" stroke-width="1.1" stroke-linejoin="round"/>'
        "</g>"
    )


def render_featured_repos_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    """Render a clean 2-column showcase of pinned/top GitHub repositories without nested borders."""
    pal = theme.palette(variant)
    sans = theme.font_sans
    mono = theme.font_mono
    repos = profile.projects[:4]

    w = 900
    cols = 2
    rows = 0 if not repos else (1 if len(repos) <= 2 else 2)
    row_h = 98.0
    gap_x = 32.0
    gap_y = 18.0
    start_y = 66.0
    h = 136 if rows == 0 else (182 if rows == 1 else 298)

    s: list[str] = []
    s.append(svg_text(28, 38, "Featured Repositories", fill=pal.accent, font=sans, size=14, weight=700))
    count_lbl = f"{len(repos)} shown · {fmt_int(profile.stats.repos)} public"
    s.append(svg_text(w - 28, 38, count_lbl, fill=pal.muted, font=mono, size=10.5, anchor="end"))
    s.append(f'<line x1="28" x2="{w - 28}" y1="50" y2="50" stroke="{pal.border}"/>')

    if not repos:
        s.append(
            svg_text(
                w / 2,
                96,
                "No public featured repositories available yet.",
                fill=pal.muted,
                font=sans,
                size=12,
                anchor="middle",
            )
        )
    else:
        inner_w = 844.0
        col_w = (inner_w - gap_x) / cols
        if len(repos) >= 2:
            # Subtle center column hairline
            s.append(
                f'<line x1="{w / 2:.1f}" x2="{w / 2:.1f}" y1="{start_y + 4:.1f}" '
                f'y2="{h - 22:.1f}" stroke="{pal.border}" stroke-opacity="0.7"/>'
            )
        if rows == 2:
            mid_y = start_y + row_h + gap_y / 2 - 4
            s.append(f'<line x1="28" x2="{w - 28}" y1="{mid_y:.1f}" y2="{mid_y:.1f}" stroke="{pal.border}" stroke-opacity="0.7"/>')

        for idx, repo in enumerate(repos):
            row = idx // cols
            col = idx % cols
            if len(repos) == 1:
                tx = 28.0
                cur_w = inner_w
            else:
                tx = 28.0 + col * (col_w + gap_x)
                cur_w = col_w
            ty = start_y + row * (row_h + gap_y)

            s.append(_repo_icon(tx + 2, ty + 6, pal.accent2))
            s.append(
                svg_text(
                    round(tx + 20, 1),
                    round(ty + 17, 1),
                    truncate(repo.name, 26),
                    fill=pal.text,
                    font=sans,
                    size=14,
                    weight=700,
                )
            )
            star_txt = fmt_int(repo.stars)
            s.append(
                svg_text(
                    round(tx + cur_w - 2, 1),
                    round(ty + 17, 1),
                    star_txt,
                    fill=pal.accent2,
                    font=mono,
                    size=11,
                    weight=600,
                    anchor="end",
                )
            )
            s.append(_star_icon(tx + cur_w - 16 - max(1, len(star_txt)) * 6.5, ty + 8, pal.muted))

            max_chars = 104 if len(repos) == 1 else 58
            desc_lines = wrap_text(repo.summary, max_chars=max_chars, max_lines=2)
            for l_idx, line in enumerate(desc_lines):
                s.append(
                    svg_text(
                        round(tx + 2, 1),
                        round(ty + 41 + l_idx * 17, 1),
                        line,
                        fill=pal.muted,
                        font=sans,
                        size=11.5,
                    )
                )

            meta_parts: list[str] = []
            if repo.primary_language:
                meta_parts.append(repo.primary_language)
            if repo.forks > 0:
                meta_parts.append(f"{fmt_int(repo.forks)} forks")
            if repo.topics:
                meta_parts.append(" / ".join(repo.topics[:2]))
            meta_left = " · ".join(meta_parts) if meta_parts else "Public repository"
            updated_lbl = format_commit_date(repo.pushed_at)

            s.append(
                svg_text(
                    round(tx + 2, 1),
                    round(ty + 86, 1),
                    truncate(meta_left, 38),
                    fill=pal.accent2,
                    font=mono,
                    size=10,
                    weight=600,
                )
            )
            s.append(
                svg_text(
                    round(tx + cur_w - 2, 1),
                    round(ty + 86, 1),
                    f"Updated {updated_lbl}" if updated_lbl != "—" else "",
                    fill=pal.muted,
                    font=mono,
                    size=9.5,
                    anchor="end",
                )
            )

    repo_names = ", ".join(r.name for r in repos) if repos else "none"
    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} featured repositories",
        aria_label=f"Featured GitHub repositories for {profile.identity.username}: {repo_names}",
        theme=theme,
        variant=variant,
        body="".join(s),
    )
