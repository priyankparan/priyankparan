"""Recent activity timeline SVG card."""

from __future__ import annotations

from ...model import Profile, Theme
from ..svg import card_shell, svg_text, truncate

KIND_TAG = {
    "release": "REL ",
    "pr": "PR  ",
    "push": "PUSH",
    "repo": "REPO",
    "feed": "POST",
}


def render_timeline_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    items = profile.activity[:5]
    w = 900
    h = max(160, 82 + len(items) * 28)
    pal = theme.palette(variant)
    font = theme.font_mono

    s: list[str] = []
    s.append(svg_text(28, 38, "RECENT ACTIVITY LOG", fill=pal.accent, font=font, size=13, weight=700, letter_spacing="2.5"))
    s.append(svg_text(w - 28, 38, "RELEASES · PRS · COMMITS", fill=pal.muted, font=font, size=11, anchor="end"))
    s.append(f'<line x1="28" x2="{w - 28}" y1="50" y2="50" stroke="{pal.border}"/>')

    # Vertical timeline rail
    if items:
        y_first = 74
        y_last = 74 + (len(items) - 1) * 28
        s.append(f'<line x1="40" x2="40" y1="{y_first}" y2="{y_last}" stroke="{pal.border}" stroke-width="1.5"/>')

    for idx, item in enumerate(items):
        y = 78 + idx * 28
        dot_fill = pal.accent2 if item.kind == "release" else pal.accent
        s.append(f'<circle cx="40" cy="{y - 4}" r="4" fill="{dot_fill}"/>')
        tag = KIND_TAG.get(item.kind, "ACT ")
        s.append(svg_text(58, y, tag, fill=pal.accent2 if item.kind == "release" else pal.accent, font=font, size=11, weight=700))
        s.append(svg_text(104, y, item.date or "recent", fill=pal.muted, font=font, size=11))
        s.append(svg_text(196, y, truncate(item.repo, 18), fill=pal.text, font=font, size=11, weight=700))
        s.append(svg_text(348, y, truncate(item.title, 62), fill=pal.muted, font=font, size=11))

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} recent activity",
        aria_label=f"Recent GitHub activity timeline for {profile.identity.username}",
        theme=theme,
        variant=variant,
        body="".join(s),
    )
