"""Plain, readable, unstyled Markdown README.md renderer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..derive.github_stats import compute_top_languages, format_language_pct
from ..derive.skills import extract_primary_skills
from ..model import Profile, Theme
from ..security import sanitize_http_url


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


def render_readme(
    profile: Profile,
    theme: Theme,
    cfg: dict[str, Any],
    root: Path | None = None,
    *,
    asset_base: str = "./assets",
) -> str:
    """Render a simple, readable, unstyled Markdown GitHub profile README.md."""
    del theme, cfg, root, asset_base
    user = profile.identity.username
    title = profile.identity.headline or f"{profile.identity.display_name} (@{user})"

    lines: list[str] = [f"# {title}"]
    if profile.identity.role_class or profile.identity.stack:
        meta = " · ".join(part for part in (profile.identity.role_class, profile.identity.stack) if part)
        lines.extend(["", meta])

    lines.extend(["", "## About", "", profile.about_long or profile.about_short])

    groups = profile.skill_groups or tuple(
        type("G", (), {"name": area.name, "items": area.tags})() for area in profile.focus
    )
    if groups:
        lines.extend(["", "## Focus Areas", ""])
        for group in groups:
            lines.append(f"- **{group.name}:** {', '.join(group.items)}")

    if profile.projects:
        lines.extend(["", "## Featured Projects", ""])
        for repo in profile.projects[:4]:
            repo_url = sanitize_http_url(repo.url, fallback=f"https://github.com/{user}")
            details = []
            if repo.primary_language:
                details.append(repo.primary_language)
            if repo.stars > 0:
                star_label = "star" if repo.stars == 1 else "stars"
                details.append(f"{repo.stars} {star_label}")
            tag = f" ({', '.join(details)})" if details else ""
            lines.append(f"- [{repo.name}]({repo_url}){tag} — {repo.summary}")

    st = profile.stats
    lines.extend(
        [
            "",
            "## Activity & Stats",
            "",
            f"- **Commits (365d):** {st.commits:,}",
            f"- **Pull Requests:** {st.prs:,}",
            f"- **Issues:** {st.issues:,}",
            f"- **Stars Earned:** {st.stars:,}",
            f"- **Total Contributions:** {st.contributions:,}",
            f"- **Public Repos:** {st.repos:,}",
        ]
    )

    top_langs = compute_top_languages(st.languages, max_items=5)
    if top_langs:
        lang_text = ", ".join(f"{lang.name} ({format_language_pct(lang.percentage)})" for lang in top_langs)
        lines.append(f"- **Top Languages:** {lang_text}")

    skills = extract_primary_skills(profile, max_items=8)
    if skills:
        lines.extend(["", "## Languages & Tools", "", ", ".join(b.label for b in skills)])
    elif profile.identity.stack:
        lines.extend(["", "## Languages & Tools", "", profile.identity.stack])

    footer_lines: list[str] = []
    status_msg = " ".join(profile.status.message.split()).strip()
    if status_msg:
        footer_lines.append(f"- **Now:** {status_msg}")
    footer_links = _build_footer_links(profile)
    if footer_links:
        footer_lines.append(f"- {' · '.join(footer_links)}")

    if footer_lines:
        lines.extend(["", "## Links", "", *footer_lines])

    return "\n".join(lines).strip() + "\n"
