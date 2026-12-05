"""Accessible README.md and README.ja.md renderer (Jinja2 when available + pure-Python fallback)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..model import Profile, Theme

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

    context = {
        "profile": profile,
        "theme": theme,
        "cfg": cfg,
        "asset_base": asset_base.rstrip("/"),
        "lang": lang,
        "pictures": {
            "profile": _picture_block(
                "profile",
                f"{profile.identity.display_name} (@{profile.identity.username}) retro profile card",
                asset_base.rstrip("/"),
            ),
            "stats": _picture_block(
                "stats",
                f"{profile.identity.username} 365-day contribution statistics and weekly cadence",
                asset_base.rstrip("/"),
            ),
            "languages": _picture_block(
                "languages",
                f"{profile.identity.username} programming language breakdown",
                asset_base.rstrip("/"),
            ),
            "heatmap": _picture_block(
                "heatmap",
                f"{profile.identity.username} 365-day contribution heatmap",
                asset_base.rstrip("/"),
            ),
            "projects": _picture_block(
                "projects",
                f"{profile.identity.username} pinned and featured GitHub repositories",
                asset_base.rstrip("/"),
            ),
            "timeline": _picture_block(
                "timeline",
                f"{profile.identity.username} recent GitHub activity timeline",
                asset_base.rstrip("/"),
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
    is_ja = ctx["lang"] == "ja"

    lang_nav = (
        "[English](./README.md) · **日本語** · [Status & Health](./STATUS.md) · [profile.json](./assets/profile.json)"
        if is_ja
        else "**English** · [日本語](./README.ja.md) · [Status & Health](./STATUS.md) · [profile.json](./assets/profile.json)"
    )

    lines: list[str] = [
        f'<div align="center">\n\n{lang_nav}\n\n{pics["profile"]}\n\n</div>',
        "",
    ]

    if is_ja:
        lines.extend(
            [
                f"## {p.identity.display_name} (`@{p.identity.username}`)",
                "",
                f"> **{p.identity.role_class}** — {p.about_short}",
                "",
                f"- **現在のステータス**: `{p.status.display_text}`",
                f"- **環境**: {p.identity.os_label} · エディタ: `{p.identity.editor}`",
                f"- **技術スタック**: {p.identity.stack}",
                "",
                "### 注力分野",
                "",
            ]
        )
    else:
        lines.extend(
            [
                f"## {p.identity.display_name} (`@{p.identity.username}`)",
                "",
                f"> **{p.identity.role_class}** — {p.about_short}",
                "",
                p.about_long,
                "",
                f"- **Now**: `{p.status.display_text}`",
                f"- **Environment**: {p.identity.os_label} · Editor: `{p.identity.editor}`",
                f"- **Stack**: {p.identity.stack}",
                "",
                "### Focus Areas",
                "",
            ]
        )

    for area in p.focus:
        tags = ", ".join(area.tags)
        lines.append(f"- **{area.name}** — {tags}")

    lines.extend(["", "### 注目のプロジェクト" if is_ja else "### Featured Projects", "", pics["projects"], ""])
    lines.append("| Repository | Summary | Language | Stars |" if not is_ja else "| リポジトリ | 概要 | 言語 | Stars |")
    lines.append("| :--- | :--- | :--- | ---: |")
    for repo in p.projects:
        badge = f" `{repo.badge}`" if repo.badge else ""
        lines.append(f"| [{repo.name}]({repo.url}){badge} | {repo.summary} | {repo.primary_language or '—'} | {repo.stars} |")

    lines.extend(
        [
            "",
            "### 統計・言語・コントリビューション" if is_ja else "### Activity, Stats & Heatmap",
            "",
            pics["stats"],
            "",
            pics["languages"],
            "",
            pics["heatmap"],
            "",
            pics["timeline"],
            "",
            "<details>",
            "<summary>テキスト版データ（スクリーンリーダー / 検索用）</summary>" if is_ja else "<summary>Accessible text breakdown (screen-reader & search friendly)</summary>",
            "",
            f"- **365-day Contributions**: {p.stats.contributions:,} (Commits: {p.stats.commits:,}, PRs: {p.stats.prs}, Issues: {p.stats.issues})",
            f"- **Streak & Level**: {p.stats.current_streak}d current · {p.stats.longest_streak}d best · LV.{p.stats.level}",
            "- **Skills**: " + " · ".join(f"{s.name} {s.score}% ({s.source})" for s in p.skills),
            "",
            "</details>",
            "",
            "---",
            "",
            "Built deterministically by **profile-os** from [`profile.yml`](./profile.yml). "
            "Health & fingerprint log in [`STATUS.md`](./STATUS.md).",
        ]
    )
    return "\n".join(lines).strip() + "\n"
