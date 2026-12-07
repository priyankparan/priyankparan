"""Zero-dependency monochrome scholarly field-notebook README.md renderer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..model import Profile, Theme
from ..security import sanitize_http_url


def _picture_block(card: str, alt: str, asset_base: str, *, width: str = "100%") -> str:
    dark_src = f"{asset_base}/{card}.svg"
    light_src = f"{asset_base}/{card}-light.svg"
    return (
        "<picture>\n"
        f'  <source media="(prefers-color-scheme: light)" srcset="{light_src}">\n'
        f'  <source media="(prefers-color-scheme: dark)" srcset="{dark_src}">\n'
        f'  <img src="{dark_src}" alt="{alt}" width="{width}">\n'
        "</picture>"
    )


def _centered_markdown_block(lines: list[str]) -> str:
    inner = "\n\n".join(line for line in lines if line.strip())
    return f'<div align="center">\n\n{inner}\n\n</div>'


def _build_footer_links(profile: Profile) -> list[str]:
    user = profile.identity.username
    gh_url = sanitize_http_url(
        profile.links.get("github", f"https://github.com/{user}"),
        fallback=f"https://github.com/{user}",
    )
    items = [
        f"[GitHub (@{user})]({gh_url})",
        f"[Repositories](https://github.com/{user}?tab=repositories)",
        f"[Collaborate](https://github.com/{user}/{user}/issues/new)",
    ]

    website = sanitize_http_url(profile.links.get("website") or profile.identity.website)
    if website:
        items.append(f"[Website]({website})")

    linkedin = sanitize_http_url(profile.links.get("linkedin", ""))
    if linkedin:
        items.append(f"[LinkedIn]({linkedin})")

    email = (profile.links.get("email") or "").strip()
    if email and "@" in email and not any(c in email for c in (" ", "<", ">", '"', "'")):
        items.append(f"[Email](mailto:{email})")

    return items


ROMAN_NUMERALS = ("I", "II", "III", "IV", "V", "VI")


def render_readme(
    profile: Profile,
    theme: Theme,
    cfg: dict[str, Any],
    root: Path | None = None,
    *,
    asset_base: str = "./assets",
) -> str:
    """Render the strictly monochrome GitHub profile README.md using pure Python stdlib."""
    del theme, cfg, root
    base = asset_base.rstrip("/")
    divider = '<p align="center">───────── ✦ ─────────</p>'

    pics = {
        "header": _picture_block(
            "header",
            f"{profile.identity.headline} — monochrome scholarly field-notebook header",
            base,
        ),
        "featured_repos": _picture_block(
            "featured-repos",
            f"{profile.identity.username} monochrome featured GitHub repositories showcase",
            base,
        ),
        "github_stats": _picture_block(
            "github-stats",
            f"{profile.identity.username} monochrome GitHub Readme Stats showing commits, PRs, issues, stars, and activity grade",
            base,
            width="424",
        ),
        "languages_d3": _picture_block(
            "languages-d3",
            f"{profile.identity.username} monochrome D3 programming language percentage distribution across repositories",
            base,
            width="424",
        ),
        "heatmap": _picture_block(
            "heatmap",
            f"{profile.identity.username} monochrome 365-day contribution activity calendar heatmap",
            base,
        ),
        "stats": _picture_block(
            "stats",
            f"{profile.identity.username} monochrome 365-day streak, active pace, and weekday coding rhythm",
            base,
        ),
        "activity_graph": _picture_block(
            "activity-graph",
            f"{profile.identity.username} monochrome 26-week contribution activity graph",
            base,
        ),
        "recent_activity": _picture_block(
            "recent-activity",
            f"{profile.identity.username} monochrome recent repository commit log",
            base,
        ),
        "skills": _picture_block(
            "skills",
            f"{profile.identity.username} monochrome skill badges for primary programming languages and tools",
            base,
        ),
    }

    sections: list[tuple[str, list[str]]] = [
        ("A B S T R A C T", [profile.about_long]),
    ]

    groups = profile.skill_groups or tuple(
        type("G", (), {"name": area.name, "items": area.tags})() for area in profile.focus
    )
    sections.append(
        (
            "D O M A I N S &nbsp; &amp; &nbsp; M E T H O D S",
            [f"- **{group.name}:** {', '.join(group.items)}" for group in groups],
        )
    )

    if profile.projects:
        repo_links = [
            f"[{repo.name}]({sanitize_http_url(repo.url, fallback=f'https://github.com/{profile.identity.username}')})"
            for repo in profile.projects[:4]
        ]
        sections.append(
            (
                "F E A T U R E D &nbsp; R E P O S I T O R I E S",
                [
                    pics["featured_repos"],
                    "",
                    _centered_markdown_block([" · ".join(repo_links)]),
                ],
            )
        )

    paired_stats_block = "\n".join(
        [
            '<p align="center">',
            pics["github_stats"],
            pics["languages_d3"],
            "</p>",
        ]
    )

    sections.append(
        (
            "F I E L D &nbsp; L O G &nbsp; &amp; &nbsp; M E T R I C S",
            [
                paired_stats_block,
                "",
                pics["heatmap"],
                "",
                pics["stats"],
                "",
                pics["activity_graph"],
                "",
                pics["recent_activity"],
            ],
        )
    )

    sections.append(
        (
            "T O O L C H A I N &nbsp; &amp; &nbsp; S K I L L S",
            [
                pics["skills"],
            ],
        )
    )

    lines: list[str] = [pics["header"], ""]
    for idx, (heading, body_lines) in enumerate(sections):
        numeral = ROMAN_NUMERALS[idx] if idx < len(ROMAN_NUMERALS) else str(idx + 1)
        if idx > 0:
            lines.extend(["", divider, ""])
        lines.append(f"### {numeral}. {heading}")
        lines.append("")
        lines.extend(body_lines)

    # Compact monochrome status & contact footer
    footer_lines: list[str] = []
    status_msg = " ".join(profile.status.message.split()).strip()
    if status_msg:
        footer_lines.append(f"**Now:** {status_msg}")
    footer_links = _build_footer_links(profile)
    if footer_links:
        footer_lines.append(" · ".join(footer_links))

    if footer_lines:
        lines.extend(["", divider, "", _centered_markdown_block(footer_lines)])

    return "\n".join(lines).strip() + "\n"
