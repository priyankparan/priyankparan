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
            f"{profile.identity.username} monochrome 365-day contribution statistics, streak, and weekday cadence",
            base,
        ),
        "activity_graph": _picture_block(
            "activity-graph",
            f"{profile.identity.username} monochrome 26-week contribution activity graph",
            base,
        ),
        "snake": _picture_block(
            "snake",
            f"{profile.identity.username} animated monochrome contribution snake over 365-day GitHub calendar",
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

    if profile.projects:
        proj_lines = [
            "| No. | Project | What it is | Domain | Stack | Status |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
        for idx, repo in enumerate(profile.projects, start=1):
            safe_url = sanitize_http_url(repo.url, fallback=f"https://github.com/{profile.identity.username}")
            proj_lines.append(
                f"| {idx:02d} | [{repo.name}]({safe_url}) | {repo.summary} | {repo.display_domain} | {repo.display_stack} | {repo.display_status} |"
            )
        sections.append(("I N &nbsp; P R O G R E S S", proj_lines))

    groups = profile.skill_groups or tuple(
        type("G", (), {"name": area.name, "items": area.tags})() for area in profile.focus
    )
    sections.append(
        (
            "I N S T R U M E N T S &nbsp; &amp; &nbsp; M E T H O D S",
            [f"- **{group.name}:** {', '.join(group.items)}" for group in groups],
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
                pics["snake"],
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

    return "\n".join(lines).strip() + "\n"
