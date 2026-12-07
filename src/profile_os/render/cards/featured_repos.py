"""Monochrome 2-column Featured Repositories showcase SVG card."""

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
    """Render a compact 2-column monochrome showcase of pinned/top GitHub repositories."""
    pal = theme.palette(variant)
    font = theme.font_mono
    repos = profile.projects[:4]

    w = 900
    cols = 2
    rows = 0 if not repos else (1 if len(repos) <= 2 else 2)
    tile_h = 104.0
    gap_x = 14.0
    gap_y = 14.0
    start_y = 66.0
    h = 146 if rows == 0 else (204 if rows == 1 else 322)

    s: list[str] = []
    s.append(
        svg_text(
            28,
            40,
            "FEATURED REPOSITORIES",
            fill=pal.accent,
            font=font,
            size=13,
            weight=700,
            letter_spacing="2.4",
        )
    )
    count_lbl = f"{len(repos)} SHOWN · {fmt_int(profile.stats.repos)} PUBLIC"
    s.append(
        svg_text(
            w - 28,
            40,
            count_lbl,
            fill=pal.muted,
            font=font,
            size=10,
            anchor="end",
            letter_spacing="0.8",
        )
    )
    s.append(f'<line x1="28" x2="{w - 28}" y1="52" y2="52" stroke="{pal.border}"/>')

    if not repos:
        s.append(
            svg_text(
                w / 2,
                100,
                "No public featured repositories available yet.",
                fill=pal.muted,
                font=font,
                size=11,
                anchor="middle",
            )
        )
    else:
        inner_w = 844.0
        tile_w = (inner_w - gap_x) / cols
        for idx, repo in enumerate(repos):
            row = idx // cols
            col = idx % cols
            # Span single repo cleanly or align 2-col grid
            if len(repos) == 1:
                tx = 28.0
                cur_w = inner_w
            else:
                tx = 28.0 + col * (tile_w + gap_x)
                cur_w = tile_w
            ty = start_y + row * (tile_h + gap_y)

            s.append(
                f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{cur_w:.1f}" height="{tile_h:.1f}" '
                f'rx="8" fill="{pal.panel}" stroke="{pal.border}"/>'
            )

            # Top row: repo icon + title + star count
            s.append(_repo_icon(tx + 15, ty + 14, pal.accent2))
            s.append(
                svg_text(
                    round(tx + 33, 1),
                    round(ty + 25, 1),
                    truncate(repo.name, 26),
                    fill=pal.text,
                    font=font,
                    size=13,
                    weight=700,
                )
            )
            star_txt = fmt_int(repo.stars)
            s.append(
                svg_text(
                    round(tx + cur_w - 15, 1),
                    round(ty + 25, 1),
                    star_txt,
                    fill=pal.accent2,
                    font=font,
                    size=10.5,
                    weight=600,
                    anchor="end",
                )
            )
            s.append(_star_icon(tx + cur_w - 29 - max(1, len(star_txt)) * 6.5, ty + 16, pal.muted))

            # Middle: wrapped 2-line description
            max_chars = 104 if len(repos) == 1 else 60
            desc_lines = wrap_text(repo.summary, max_chars=max_chars, max_lines=2)
            for l_idx, line in enumerate(desc_lines):
                s.append(
                    svg_text(
                        round(tx + 16, 1),
                        round(ty + 47 + l_idx * 15, 1),
                        line,
                        fill=pal.muted,
                        font=font,
                        size=10,
                    )
                )

            # Bottom metadata row: language · topics (left) and updated date (right)
            meta_parts: list[str] = []
            if repo.primary_language:
                meta_parts.append(repo.primary_language)
            if repo.forks > 0:
                meta_parts.append(f"{fmt_int(repo.forks)} forks")
            if repo.topics:
                meta_parts.append(" / ".join(repo.topics[:2]))
            meta_left = " · ".join(meta_parts) if meta_parts else "Public repository"
            updated_lbl = format_commit_date(repo.pushed_at)

            s.append(f'<line x1="{tx + 15:.1f}" x2="{tx + cur_w - 15:.1f}" y1="{ty + 78:.1f}" y2="{ty + 78:.1f}" stroke="{pal.border}" stroke-opacity="0.7"/>')
            s.append(
                svg_text(
                    round(tx + 16, 1),
                    round(ty + 94, 1),
                    truncate(meta_left, 38),
                    fill=pal.accent2,
                    font=font,
                    size=9.5,
                    weight=600,
                )
            )
            s.append(
                svg_text(
                    round(tx + cur_w - 15, 1),
                    round(ty + 94, 1),
                    f"UPD {updated_lbl}" if updated_lbl != "—" else "",
                    fill=pal.muted,
                    font=font,
                    size=9,
                    anchor="end",
                    letter_spacing="0.5",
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
