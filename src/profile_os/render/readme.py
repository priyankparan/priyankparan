"""Zero-dependency monochrome scholarly field-notebook README.md renderer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..model import Profile, Theme
from ..security import sanitize_http_url


def _picture_block(card: str, alt: str, asset_base: str) -> str:
    dark_src = f"{asset_base}/{card}.svg"
    light_src = f"{asset_base}/{card}-light.svg"
    return (
        "<picture>\n"
        f'  <source media="(prefers-color-scheme: light)" srcset="{light_src}">\n'
        f'  <source media="(prefers-color-scheme: dark)" srcset="{dark_src}">\n'
        f'  <img src="{dark_src}" alt="{alt}" width="100%">\n'
        "</picture>"
    )


def _build_contact_line(profile: Profile) -> str:
    links = profile.links or {}
    parts: list[str] = []

    gh = sanitize_http_url(links.get("github", f"https://github.com/{profile.identity.username}"))
    if gh:
        parts.append(f"[GitHub (@{profile.identity.username})]({gh})")

    linkedin = sanitize_http_url(links.get("linkedin", ""))
    if linkedin:
        parts.append(f"[LinkedIn]({linkedin})")

    email = (links.get("email") or "").strip()
    if email and "@" in email and not any(ch in email for ch in (" ", "<", ">", "\n", "\r")):
        parts.append(f"[Email](mailto:{email})")

    website = sanitize_http_url(links.get("website", ""))
    if website:
        parts.append(f"[Website]({website})")

    return " · ".join(parts)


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
    proj_name = profile.building.project if profile.building else "PocketNet"
    divider = '<p align="center">───────── ✦ ─────────</p>'

    pics = {
        "header": _picture_block(
            "header",
            f"{profile.identity.headline} — monochrome scholarly field-notebook header",
            base,
        ),
        "architecture": _picture_block(
            "architecture",
            f"{proj_name} v1 monochrome system block diagram showing USB-C power, ESP32-S3 core, Wi-Fi/BLE passive discovery, UART/I2C/GPIO diagnostics, display interface, and optional Python companion",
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
    }

    lines: list[str] = [
        pics["header"],
        "",
        "### I. A B S T R A C T",
        "",
        profile.about_long,
        "",
        divider,
        "",
    ]

    if profile.building:
        b = profile.building
        repo_url = sanitize_http_url(b.repo) if b.repo else ""
        summary_line = (
            f"- **{b.project}**: {b.summary} ([repo]({repo_url}))."
            if repo_url
            else f"- **{b.project}**: {b.summary}."
        )
        lines.extend(
            [
                "### II. C U R R E N T &nbsp; O B S E R V A T I O N",
                "",
                summary_line,
                f"- **Status**: {b.status}",
            ]
        )
        if b.next_step:
            lines.append(f"- **Next**: {b.next_step}")
        if b.ethics_note:
            lines.append(f"- **Scope**: {b.ethics_note}")
        lines.extend(["", pics["architecture"], "", divider, ""])

    lines.extend(
        [
            "### III. S P E C I M E N S",
            "",
        ]
    )
    if profile.projects:
        lines.extend(
            [
                "| No. | Specimen | What it is | Domain | Stack | Status |",
                "| :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for idx, repo in enumerate(profile.projects, start=1):
            safe_url = sanitize_http_url(repo.url, fallback=f"https://github.com/{profile.identity.username}")
            lines.append(
                f"| {idx:02d} | [{repo.name}]({safe_url}) | {repo.summary} | {repo.display_domain} | {repo.display_stack} | {repo.display_status} |"
            )
    else:
        lines.append(
            "_No public specimen repositories catalogued yet — entries will be indexed as hardware milestones mature._"
        )

    lines.extend(
        [
            "",
            divider,
            "",
            "### IV. I N S T R U M E N T S &nbsp; &amp; &nbsp; M E T H O D S",
            "",
        ]
    )
    groups = profile.skill_groups or tuple(
        type("G", (), {"name": area.name, "items": area.tags})() for area in profile.focus
    )
    for group in groups:
        lines.append(f"- **{group.name}:** {', '.join(group.items)}")

    lines.extend(
        [
            "",
            divider,
            "",
            "### V. F I E L D &nbsp; L O G &nbsp; &amp; &nbsp; M E T R I C S",
            "",
            pics["stats"],
            "",
            pics["activity_graph"],
            "",
            pics["snake"],
            "",
            divider,
            "",
            "### VI. N O T E S &nbsp; &amp; &nbsp; C O R R E S P O N D E N C E",
            "",
        ]
    )

    if profile.notes:
        notes_url = sanitize_http_url(profile.notes.url, fallback=f"https://github.com/{profile.identity.username}")
        lines.append(f"- **Study vault:** {profile.notes.description.strip().rstrip('.')}: [{profile.notes.title}]({notes_url})")

    lines.append(f"- **Contact:** {_build_contact_line(profile)}")
    return "\n".join(lines).strip() + "\n"
