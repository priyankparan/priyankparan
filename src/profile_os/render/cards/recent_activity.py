"""Clean Recent Commits SVG card without nested inner box."""

from __future__ import annotations

from ...derive.activity import format_commit_date, select_recent_commits
from ...model import Profile, Theme
from ..svg import card_shell, svg_text, truncate


def render_recent_activity_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    """Render a clean open list of recent repository commits."""
    pal = theme.palette(variant)
    sans = theme.font_sans
    mono = theme.font_mono
    commits = select_recent_commits(profile.recent_commits, max_items=5)

    w = 900
    row_h = 30
    start_y = 62
    body_h = 46 if not commits else len(commits) * row_h + 10
    h = start_y + body_h + 18

    s: list[str] = []
    s.append(svg_text(28, 38, "Recent Commits", fill=pal.accent, font=sans, size=14, weight=700))
    subtitle = f"Latest {len(commits)} commits" if commits else "Repository activity"
    s.append(svg_text(w - 28, 38, subtitle, fill=pal.muted, font=mono, size=10.5, anchor="end"))
    s.append(f'<line x1="28" x2="{w - 28}" y1="50" y2="50" stroke="{pal.border}"/>')

    if not commits:
        s.append(
            svg_text(
                w / 2,
                start_y + 28,
                "No recent public commit entries available yet.",
                fill=pal.muted,
                font=sans,
                size=12,
                anchor="middle",
            )
        )
    else:
        for idx, commit in enumerate(commits):
            ry = start_y + 22 + idx * row_h
            if idx > 0:
                div_y = start_y + 3 + idx * row_h
                s.append(
                    f'<line x1="28" x2="{w - 28}" y1="{div_y}" y2="{div_y}" '
                    f'stroke="{pal.border}" stroke-opacity="0.65"/>'
                )
            date_lbl = format_commit_date(commit.date)
            sha_lbl = commit.sha[:7] if commit.sha else "-------"
            repo_lbl = truncate(commit.repo, 18)
            msg_lbl = truncate(commit.message, 62)

            s.append(svg_text(30, ry, date_lbl, fill=pal.muted, font=mono, size=10.5))
            s.append(svg_text(118, ry, sha_lbl, fill=pal.accent2, font=mono, size=10.5, weight=600))
            s.append(svg_text(184, ry, repo_lbl, fill=pal.text, font=sans, size=12, weight=600))
            s.append(svg_text(332, ry, msg_lbl, fill=pal.muted, font=sans, size=12))

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} recent commits",
        aria_label=(
            f"Recent commit activity for {profile.identity.username}: "
            f"{len(commits)} recent commits"
        ),
        theme=theme,
        variant=variant,
        body="".join(s),
    )
