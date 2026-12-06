"""Normalize raw config + collected GitHub/plugin payloads into one typed Profile model."""

from __future__ import annotations

from typing import Any

from .derive.activity import build_activity_timeline
from .derive.skills import derive_skills
from .derive.streaks import compute_streaks_and_level
from .model import (
    BuildingFocus,
    ContributionDay,
    FocusArea,
    GitHubStatus,
    Identity,
    NotesVault,
    Profile,
    Repo,
    SkillGroup,
    Stats,
)

DEFAULT_LANG_COLORS = {
    "C": "#555555",
    "C++": "#f34b7d",
    "Python": "#3572A5",
    "Shell": "#89e051",
    "Verilog": "#b2b7f8",
    "SystemVerilog": "#dae1c2",
    "Rust": "#dea584",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Makefile": "#427819",
}


def normalize_profile(cfg: dict[str, Any], raw: dict[str, Any]) -> Profile:
    user = raw.get("user") or {}
    gql = raw.get("graphql") or {}
    id_cfg = cfg["identity"]

    username = id_cfg["username"]
    display_name = user.get("name") or username if id_cfg.get("display_name") == "auto" else id_cfg["display_name"]
    location = user.get("location") or "" if id_cfg.get("location") == "auto" else id_cfg.get("location", "")

    links_cfg = dict(cfg.get("links") or {})
    website = user.get("blog") or gql.get("websiteUrl") or "" if links_cfg.get("website") == "auto" else links_cfg.get("website", "")
    links_cfg["website"] = website
    links_cfg["github"] = f"https://github.com/{username}"

    identity = Identity(
        username=username,
        display_name=display_name,
        headline=id_cfg.get("headline") or f"{display_name} (@{username})",
        tagline=id_cfg.get("tagline", ""),
        role_class=id_cfg.get("class", ""),
        os_label=id_cfg.get("os", "Linux"),
        editor=id_cfg.get("editor", "neovim"),
        stack=id_cfg.get("stack", ""),
        bio=user.get("bio") or gql.get("bio") or cfg["about"]["short"],
        location=location,
        website=website,
        pronouns=id_cfg.get("pronouns", ""),
        avatar_url=user.get("avatar_url") or gql.get("avatarUrl") or "",
        languages=tuple(id_cfg.get("languages") or ("en",)),
        favorite=cfg.get("favorite", ""),
    )

    # Resolve status ("now" line)
    now_cfg = cfg["now"]
    gql_status = gql.get("status") or {}
    if now_cfg.get("source") == "github_status" and gql_status.get("message"):
        status = GitHubStatus(
            emoji=str(gql_status.get("emoji") or ""),
            message=str(gql_status.get("message") or ""),
            expires_at=gql_status.get("expiresAt"),
            busy=bool(gql_status.get("indicatesLimitedAvailability")),
            source="github_status",
        )
    else:
        status = GitHubStatus(
            emoji="",
            message=str(now_cfg.get("fallback") or "Compiling..."),
            source=now_cfg.get("source", "fallback"),
        )

    # Parse contribution calendar
    cc = gql.get("contributionsCollection") or {}
    cal_data = cc.get("contributionCalendar") or {}
    days: list[ContributionDay] = []
    for week in cal_data.get("weeks") or []:
        for d in week.get("contributionDays") or []:
            days.append(
                ContributionDay(
                    date=str(d["date"]),
                    count=int(d["contributionCount"]),
                    weekday=int(d["weekday"]),
                )
            )
    days.sort(key=lambda d: d.date)

    total_contribs = int(cal_data.get("totalContributions", sum(d.count for d in days)))
    exp_per_level = int((cfg.get("stats") or {}).get("level", {}).get("exp_per_level", 25))
    streak_info = compute_streaks_and_level(days, total_contribs, exp_per_level=exp_per_level)

    # Build repositories & pinned list
    proj_cfg = cfg["projects"]
    hidden = set(proj_cfg.get("hide") or [])
    overrides = proj_cfg.get("pin_overrides") or {}
    lang_by_repo: dict[str, dict[str, int]] = raw.get("languages_by_repo") or {}

    all_repos: list[Repo] = []
    for r in raw.get("repos") or []:
        name = r["name"]
        full_name = r.get("full_name") or f"{username}/{name}"
        lang = r.get("language") or ""
        ov = overrides.get(name) or {}
        all_repos.append(
            Repo(
                name=name,
                full_name=full_name,
                description=r.get("description") or "",
                url=r.get("html_url") or f"https://github.com/{full_name}",
                stars=int(r.get("stargazers_count", 0)),
                forks=int(r.get("forks_count", 0)),
                primary_language=lang,
                primary_language_color=DEFAULT_LANG_COLORS.get(lang, "#5eead4"),
                pushed_at=r.get("pushed_at") or "",
                topics=tuple(sorted(r.get("topics") or ())),
                pinned=False,
                badge=str(ov.get("badge", "")),
                blurb=str(ov.get("blurb", "")),
                domain=str(ov.get("domain", "")),
                stack=str(ov.get("stack", "")),
                status=str(ov.get("status", "")),
                languages=lang_by_repo.get(full_name, {}),
            )
        )

    pinned_nodes = (gql.get("pinnedItems") or {}).get("nodes") or []
    featured: list[Repo] = []
    seen_names: set[str] = set()
    if proj_cfg.get("source", "pinned") == "pinned" and pinned_nodes:
        for node in pinned_nodes:
            if not node or not node.get("name"):
                continue
            name = node["name"]
            if name in hidden:
                continue
            ov = overrides.get(name) or {}
            pl = node.get("primaryLanguage") or {}
            topics = tuple(
                sorted(
                    t["topic"]["name"]
                    for t in ((node.get("repositoryTopics") or {}).get("nodes") or [])
                    if t and t.get("topic")
                )
            )
            featured.append(
                Repo(
                    name=name,
                    full_name=node.get("nameWithOwner") or f"{username}/{name}",
                    description=node.get("description") or "",
                    url=node.get("url") or f"https://github.com/{username}/{name}",
                    stars=int(node.get("stargazerCount", 0)),
                    forks=int(node.get("forkCount", 0)),
                    primary_language=pl.get("name") or "",
                    primary_language_color=pl.get("color") or DEFAULT_LANG_COLORS.get(pl.get("name") or "", "#5eead4"),
                    pushed_at=node.get("pushedAt") or "",
                    topics=topics,
                    pinned=True,
                    badge=str(ov.get("badge", "")),
                    blurb=str(ov.get("blurb", "")),
                    domain=str(ov.get("domain", "")),
                    stack=str(ov.get("stack", "")),
                    status=str(ov.get("status", "")),
                    languages=lang_by_repo.get(node.get("nameWithOwner") or f"{username}/{name}", {}),
                )
            )
            seen_names.add(name)

    # Order featured projects with configured pin_overrides order first (e.g. flagship PocketNet -> my-notes -> System-Scripts)
    override_order = {name: idx for idx, name in enumerate(overrides.keys())}
    for repo in sorted(all_repos, key=lambda r: (override_order.get(r.name, 999), -r.stars, r.name)):
        if len(featured) >= int(proj_cfg.get("max", 6)):
            break
        if repo.name in hidden or repo.name in seen_names:
            continue
        featured.append(repo)
        seen_names.add(repo.name)

    featured.sort(key=lambda r: (override_order.get(r.name, 999), -r.stars, r.name))
    featured = featured[: int(proj_cfg.get("max", 6))]

    languages = dict(raw.get("languages") or {})
    stats = Stats(
        contributions=total_contribs,
        commits=int(cc.get("totalCommitContributions", 0)),
        prs=int(cc.get("totalPullRequestContributions", 0)),
        issues=int(cc.get("totalIssueContributions", 0)),
        reviews=int(cc.get("totalPullRequestReviewContributions", 0)),
        repos=int(user.get("public_repos", len(all_repos))),
        own_repos=len(all_repos),
        stars=sum(r.stars for r in all_repos),
        followers=int(user.get("followers", 0)),
        current_streak=int(streak_info["current_streak"]),  # type: ignore[arg-type]
        longest_streak=int(streak_info["longest_streak"]),  # type: ignore[arg-type]
        level=int(streak_info["level"]),  # type: ignore[arg-type]
        exp_in_level=int(streak_info["exp_in_level"]),  # type: ignore[arg-type]
        exp_per_level=int(streak_info["exp_per_level"]),  # type: ignore[arg-type]
        weekday_totals=streak_info["weekday_totals"],  # type: ignore[arg-type]
        languages=languages,
        calendar=tuple(days),
    )

    skills = derive_skills(cfg["skills"], languages, all_repos or featured, total_contribs)
    activity = build_activity_timeline(
        raw.get("releases") or [],
        raw.get("events") or [],
        all_repos or featured,
        commits=raw.get("commits") or [],
    )
    focus = tuple(FocusArea(name=f["name"], tags=tuple(f["tags"])) for f in cfg["focus"])

    bld_cfg = cfg.get("building") or {}
    building = (
        BuildingFocus(
            project=str(bld_cfg.get("project", "")),
            repo=str(bld_cfg.get("repo", "")),
            summary=str(bld_cfg.get("summary", "")),
            status=str(bld_cfg.get("status", "")),
            next_step=str(bld_cfg.get("next_step", "")),
            ethics_note=str(bld_cfg.get("ethics_note", "")),
        )
        if bld_cfg.get("project")
        else None
    )

    skill_groups = tuple(
        SkillGroup(name=str(g["name"]), items=tuple(str(it) for it in g.get("items") or ()))
        for g in (cfg.get("skill_groups") or ())
    )

    notes_cfg = cfg.get("notes") or {}
    notes = (
        NotesVault(
            title=str(notes_cfg.get("title", "")),
            url=str(notes_cfg.get("url", "")),
            description=str(notes_cfg.get("description", "")),
        )
        if notes_cfg.get("title") and notes_cfg.get("url")
        else None
    )

    return Profile(
        identity=identity,
        about_short=cfg["about"]["short"],
        about_long=cfg["about"].get("long_md") or cfg["about"]["short"],
        status=status,
        focus=focus,
        skills=skills,
        projects=tuple(featured),
        stats=stats,
        activity=activity,
        links=links_cfg,
        building=building,
        skill_groups=skill_groups,
        notes=notes,
        plugins=raw.get("plugins") or {},
        data_source=str(raw.get("data_source", "live")),
    )
