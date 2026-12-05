"""Featured & pinned projects grid SVG card."""

from __future__ import annotations

from ...model import Profile, Theme
from ..svg import card_shell, svg_text, truncate, wrap_text


def render_projects_card(profile: Profile, theme: Theme, *, variant: str = "dark") -> str:
    projects = profile.projects[:6]
    rows_needed = 1 if len(projects) <= 3 else 2
    w = 900
    h = 196 if rows_needed == 1 else 326
    pal = theme.palette(variant)
    font = theme.font_mono

    s: list[str] = []
    s.append(svg_text(28, 38, "PINNED & FEATURED PROJECTS", fill=pal.accent, font=font, size=13, weight=700, letter_spacing="2.5"))
    s.append(svg_text(w - 28, 38, f"{len(projects)} REPOSITORIES", fill=pal.muted, font=font, size=11, anchor="end"))
    s.append(f'<line x1="28" x2="{w - 28}" y1="50" y2="50" stroke="{pal.border}"/>')

    card_w = 272
    card_h = 116
    gap_x = 14
    gap_y = 14

    for idx, repo in enumerate(projects):
        col = idx % 3
        row = idx // 3
        cx = 28 + col * (card_w + gap_x)
        cy = 64 + row * (card_h + gap_y)

        s.append(f'<rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="8" fill="{pal.panel}" stroke="{pal.border}"/>')
        badge = repo.badge or (repo.primary_language.upper()[:8] if repo.primary_language else "REPO")
        s.append(svg_text(cx + 14, cy + 22, truncate(repo.name, 20), fill=pal.accent, font=font, size=13, weight=700))
        s.append(svg_text(cx + card_w - 14, cy + 22, badge, fill=pal.accent2, font=font, size=10, weight=700, anchor="end"))

        lines = wrap_text(repo.summary, 35, max_lines=2)
        for l_idx, line in enumerate(lines):
            s.append(svg_text(cx + 14, cy + 46 + l_idx * 17, line, fill=pal.text, font=font, size=11))

        # Bottom metadata line
        lang_col = repo.primary_language_color or pal.accent
        s.append(f'<circle cx="{cx + 18}" cy="{cy + 96}" r="4" fill="{lang_col}"/>')
        s.append(svg_text(cx + 28, cy + 100, repo.primary_language or "Mixed", fill=pal.muted, font=font, size=10))
        date_str = repo.pushed_at[:10] if repo.pushed_at else ""
        meta_right = f"★ {repo.stars} · {date_str}" if date_str else f"★ {repo.stars}"
        s.append(svg_text(cx + card_w - 14, cy + 100, meta_right, fill=pal.muted, font=font, size=10, anchor="end"))

    return card_shell(
        w,
        h,
        title=f"{profile.identity.username} featured projects",
        aria_label=f"Featured GitHub repositories for {profile.identity.username}",
        theme=theme,
        variant=variant,
        body="".join(s),
    )
