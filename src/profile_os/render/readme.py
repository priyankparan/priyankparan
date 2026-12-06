"""Accessible monochrome field-notebook README.md and README.ja.md renderer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..model import Profile, Theme
from ..security import sanitize_http_url

try:
    import jinja2 as _jinja2  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    _jinja2 = None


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
        parts.append(f"[Portfolio]({website})")

    return " · ".join(parts)


def render_readme(
    profile: Profile,
    theme: Theme,
    cfg: dict[str, Any],
    root: Path,
    *,
    lang: str = "en",
    asset_base: str = "./assets",
) -> str:
    templates_dir = root / "templates"
    template_name = "README.ja.md.j2" if lang == "ja" else "README.md.j2"
    base = asset_base.rstrip("/")
    proj_name = profile.building.project if profile.building else "PocketNet"

    context = {
        "profile": profile,
        "theme": theme,
        "cfg": cfg,
        "asset_base": base,
        "lang": lang,
        "contact_line": _build_contact_line(profile),
        "divider": '<p align="center">───────── ✦ ─────────</p>',
        "pictures": {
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
        },
    }

    if _jinja2 is not None and (templates_dir / template_name).exists():
        env = _jinja2.Environment(
            loader=_jinja2.FileSystemLoader(str(templates_dir)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        return env.get_template(template_name).render(**context).strip() + "\n"

    return _render_readme_fallback(context)


def _render_readme_fallback(ctx: dict[str, Any]) -> str:
    p: Profile = ctx["profile"]
    pics: dict[str, str] = ctx["pictures"]
    contact_line: str = ctx["contact_line"]
    divider: str = ctx["divider"]
    is_ja = ctx["lang"] == "ja"

    lines: list[str] = [
        pics["header"],
        "",
        "### I. A B S T R A C T &nbsp;·&nbsp; 概要" if is_ja else "### I. A B S T R A C T",
        "",
        p.about_long,
        "",
        divider,
        "",
    ]

    if p.building:
        b = p.building
        repo_url = sanitize_http_url(b.repo, fallback=f"https://github.com/{p.identity.username}")
        lines.append(
            "### II. C U R R E N T &nbsp; O B S E R V A T I O N &nbsp;·&nbsp; 現在開発中"
            if is_ja
            else "### II. C U R R E N T &nbsp; O B S E R V A T I O N"
        )
        lines.append("")
        if is_ja:
            lines.append(f"- **{b.project}**: {b.summary}（[リポジトリ]({repo_url})）")
            lines.append(f"- **状況**: {b.status}")
            if b.next_step:
                lines.append(f"- **次のマイルストーン**: {b.next_step}")
            if b.ethics_note:
                lines.append(f"- **対象範囲**: {b.ethics_note}")
        else:
            lines.append(f"- **{b.project}**: {b.summary} ([repo]({repo_url})).")
            lines.append(f"- **Status**: {b.status}")
            if b.next_step:
                lines.append(f"- **Next**: {b.next_step}")
            if b.ethics_note:
                lines.append(f"- **Scope**: {b.ethics_note}")
        lines.extend(["", pics["architecture"], "", divider, ""])

    lines.append(
        "### III. S P E C I M E N S &nbsp;·&nbsp; プロジェクト"
        if is_ja
        else "### III. S P E C I M E N S"
    )
    lines.append("")
    lines.append(
        "| No. | Specimen | 概要 | Domain | Stack | Status |"
        if is_ja
        else "| No. | Specimen | What it is | Domain | Stack | Status |"
    )
    lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
    for idx, repo in enumerate(p.projects, start=1):
        safe_url = sanitize_http_url(repo.url, fallback=f"https://github.com/{p.identity.username}")
        lines.append(
            f"| {idx:02d} | [{repo.name}]({safe_url}) | {repo.summary} | {repo.display_domain} | {repo.display_stack} | {repo.display_status} |"
        )

    lines.extend(
        [
            "",
            divider,
            "",
            "### IV. I N S T R U M E N T S &nbsp; &amp; &nbsp; M E T H O D S &nbsp;·&nbsp; 技術"
            if is_ja
            else "### IV. I N S T R U M E N T S &nbsp; &amp; &nbsp; M E T H O D S",
            "",
        ]
    )
    groups = p.skill_groups or tuple(
        type("G", (), {"name": area.name, "items": area.tags})() for area in p.focus
    )
    for group in groups:
        lines.append(f"- **{group.name}:** {', '.join(group.items)}")

    lines.extend(
        [
            "",
            divider,
            "",
            "### V. F I E L D &nbsp; L O G &nbsp; &amp; &nbsp; M E T R I C S &nbsp;·&nbsp; 活動記録"
            if is_ja
            else "### V. F I E L D &nbsp; L O G &nbsp; &amp; &nbsp; M E T R I C S",
            "",
            pics["stats"],
            "",
            pics["activity_graph"],
            "",
            pics["snake"],
            "",
            divider,
            "",
            "### VI. N O T E S &nbsp; &amp; &nbsp; C O R R E S P O N D E N C E &nbsp;·&nbsp; ノートと連絡先"
            if is_ja
            else "### VI. N O T E S &nbsp; &amp; &nbsp; C O R R E S P O N D E N C E",
            "",
        ]
    )

    if p.notes:
        notes_url = sanitize_http_url(p.notes.url, fallback=f"https://github.com/{p.identity.username}")
        lines.append(f"- **Study vault:** {p.notes.description.strip().rstrip('.')}: [{p.notes.title}]({notes_url})")

    lines.append(f"- **Contact:** {contact_line}")

    lang_nav = (
        "[English](./README.md) · **日本語** · [Status](./STATUS.md) · [profile.json](./assets/profile.json)"
        if is_ja
        else "**English** · [日本語](./README.ja.md) · [Status](./STATUS.md) · [profile.json](./assets/profile.json)"
    )
    lines.extend(["", "---", "", lang_nav])
    return "\n".join(lines).strip() + "\n"
