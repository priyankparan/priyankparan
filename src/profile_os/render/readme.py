"""Accessible README.md and README.ja.md renderer (Jinja2 when available + pure-Python fallback)."""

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
        "pictures": {
            "profile": _picture_block(
                "profile",
                f"{profile.identity.display_name} (@{profile.identity.username}) profile card",
                base,
            ),
            "architecture": _picture_block(
                "architecture",
                f"{proj_name} v1 system block diagram showing USB-C power, ESP32-S3 core, Wi-Fi/BLE passive discovery, UART/I2C/GPIO diagnostics, display interface, and optional Python companion",
                base,
            ),
            "stats": _picture_block(
                "stats",
                f"{profile.identity.username} 365-day contribution statistics and weekly cadence",
                base,
            ),
            "languages": _picture_block(
                "languages",
                f"{profile.identity.username} top repository languages breakdown",
                base,
            ),
            "heatmap": _picture_block(
                "heatmap",
                f"{profile.identity.username} 365-day contribution heatmap",
                base,
            ),
            "projects": _picture_block(
                "projects",
                f"{profile.identity.username} featured GitHub repositories",
                base,
            ),
            "timeline": _picture_block(
                "timeline",
                f"{profile.identity.username} recent GitHub commit activity",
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
    is_ja = ctx["lang"] == "ja"

    lines: list[str] = [
        f"# {p.identity.headline}",
        "",
        p.about_short,
        "",
        "## プロフィール" if is_ja else "## About",
        "",
        p.about_long,
        "",
    ]

    if p.building:
        b = p.building
        repo_url = sanitize_http_url(b.repo, fallback=f"https://github.com/{p.identity.username}")
        lines.append("## 現在開発中" if is_ja else "## Currently building")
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
        lines.extend(["", pics["architecture"], ""])

    lines.append("## 注目のプロジェクト" if is_ja else "## Featured projects")
    lines.append("")
    lines.append(
        "| Project | 概要 | Domain | Stack | Status |"
        if is_ja
        else "| Project | What it is | Domain | Stack | Status |"
    )
    lines.append("| :--- | :--- | :--- | :--- | :--- |")
    for repo in p.projects:
        safe_url = sanitize_http_url(repo.url, fallback=f"https://github.com/{p.identity.username}")
        lines.append(
            f"| [{repo.name}]({safe_url}) | {repo.summary} | {repo.display_domain} | {repo.display_stack} | {repo.display_status} |"
        )

    lines.extend(["", "## スキル" if is_ja else "## Skills", ""])
    groups = p.skill_groups or tuple(
        type("G", (), {"name": area.name, "items": area.tags})() for area in p.focus
    )
    for group in groups:
        lines.append(f"- **{group.name}:** {', '.join(group.items)}")

    lines.extend(["", pics["languages"], ""])

    if p.notes:
        notes_url = sanitize_http_url(p.notes.url, fallback=f"https://github.com/{p.identity.username}")
        lines.extend(
            [
                "## ノート" if is_ja else "## Notes",
                "",
                f"{p.notes.description.strip().rstrip('.')}: [{p.notes.title}]({notes_url})",
                "",
            ]
        )

    lang_nav = (
        "[English](./README.md) · **日本語** · [Status](./STATUS.md) · [profile.json](./assets/profile.json)"
        if is_ja
        else "**English** · [日本語](./README.ja.md) · [Status](./STATUS.md) · [profile.json](./assets/profile.json)"
    )
    lines.extend(
        [
            "## 連絡先" if is_ja else "## Contact",
            "",
            contact_line,
            "",
            "---",
            "",
            lang_nav,
        ]
    )
    return "\n".join(lines).strip() + "\n"
