"""Monochrome Recent Field Log (latest repository commits) SVG card."""

from __future__ import annotations

from ...derive.activity import format_commit_date, select_recent_commits
from ...model import Profile, Theme
from ..svg import card_shell, svg_text, truncate


def render_recent_activity_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    """Render a crisp 4-5 line monochrome log of recent repository commits."""
    pal = theme.palette(variant)
    font = theme.font_mono
    commits = select_recent_commits(profile.recent_commits, max_items=5)

    w = 900
    row_h = 30
    panel_x, panel_y, panel_w = 28, 64, 844
    panel_h = 54 if not commits else max(72, len(commits) * row_h + 18)
    h = panel_y + panel_h + 36  # leaves clean clearance above bottom corner brackets

    s: list[str] = []
    s.append(
        svg_text(
            28,
            40,
            "RECENT FIELD LOG",
            fill=pal.accent,
            font=font,
            size=13,
            weight=700,
            letter_spacing="2.4",
        )
    )
    subtitle = f"LATEST {len(commits)} COMMITS · LIVE REPOSITORY FEED" if commits else "LIVE REPOSITORY FEED"
    s.append(
        svg_text(
            w - 28,
            40,
            subtitle,
            fill=pal.muted,
            font=font,
            size=10,
            anchor="end",
            letter_spacing="0.8",
        )
    )
    s.append(f'<line x1="28" x2="{w - 28}" y1="52" y2="52" stroke="{pal.border}"/>')

    s.append(
        f'<rect x="{panel_x}" y="{panel_y}" width="{panel_w}" height="{panel_h}" '
        f'rx="8" fill="{pal.panel}" stroke="{pal.border}"/>'
    )

    if not commits:
        s.append(
            svg_text(
                w / 2,
                panel_y + 32,
                "No recent public commit entries available yet.",
                fill=pal.muted,
                font=font,
                size=11,
                anchor="middle",
            )
        )
    else:
        for idx, commit in enumerate(commits):
            ry = panel_y + 28 + idx * row_h
            if idx > 0:
                div_y = panel_y + 9 + idx * row_h
                s.append(
                    f'<line x1="{panel_x + 14}" x2="{panel_x + panel_w - 14}" '
                    f'y1="{div_y}" y2="{div_y}" stroke="{pal.border}" stroke-opacity="0.65"/>'
                )
            date_lbl = format_commit_date(commit.date)
            sha_lbl = commit.sha[:7] if commit.sha else "-------"
            repo_lbl = truncate(commit.repo, 18)
            msg_lbl = truncate(commit.message, 62)

            s.append(svg_text(panel_x + 16, ry, date_lbl, fill=pal.muted, font=font, size=10))
            s.append(svg_text(panel_x + 104, ry, sha_lbl, fill=pal.accent2, font=font, size=10, weight=600))
            s.append(svg_text(panel_x + 170, ry, repo_lbl, fill=pal.text, font=font, size=10.5, weight=700))
            s.append(svg_text(panel_x + 318, ry, msg_lbl, fill=pal.accent2, font=font, size=10.5))

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} recent field log",
        aria_label=(
            f"Recent commit activity log for {profile.identity.username}: "
            f"{len(commits)} recent commits"
        ),
        theme=theme,
        variant=variant,
        body="".join(s),
    )
