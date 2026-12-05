"""Build a normalized chronological activity timeline from releases, events, and repos."""

from __future__ import annotations

from typing import Any

from ..model import ActivityItem, Repo


def _short_date(iso: str) -> str:
    return iso[:10] if len(iso) >= 10 else iso


def build_activity_timeline(
    releases: list[dict[str, Any]],
    events: list[dict[str, Any]],
    repos: list[Repo],
    max_items: int = 8,
) -> tuple[ActivityItem, ...]:
    items: list[ActivityItem] = []
    seen: set[tuple[str, str, str]] = set()

    for rel in releases:
        repo_name = str(rel.get("repo", ""))
        title = f"Released {rel.get('tag_name', '')}: {rel.get('name', '')}".strip(": ")
        date = _short_date(str(rel.get("published_at", "")))
        key = ("release", repo_name, title)
        if key not in seen:
            seen.add(key)
            items.append(
                ActivityItem(
                    kind="release",
                    title=title,
                    repo=repo_name,
                    date=date,
                    url=str(rel.get("html_url", "")),
                )
            )

    for ev in events:
        etype = ev.get("type", "")
        repo_full = (ev.get("repo") or {}).get("name", "")
        repo_short = repo_full.split("/")[-1] if "/" in repo_full else repo_full
        date = _short_date(str(ev.get("created_at", "")))
        payload = ev.get("payload") or {}

        if etype == "PullRequestEvent" and payload.get("action") in ("opened", "closed"):
            pr = payload.get("pull_request") or {}
            verb = "Merged PR" if pr.get("merged") else "Opened PR"
            title = f"{verb}: {pr.get('title', 'Pull request')}"
            kind = "pr"
            url = str(pr.get("html_url", f"https://github.com/{repo_full}"))
        elif etype == "CreateEvent" and payload.get("ref_type") == "repository":
            title = f"Created repository {repo_short}"
            kind = "repo"
            url = f"https://github.com/{repo_full}"
        elif etype == "PushEvent":
            commits = payload.get("commits") or []
            msg = commits[0].get("message", "").splitlines()[0] if commits else f"Pushed updates to {repo_short}"
            title = msg[:76]
            kind = "push"
            url = f"https://github.com/{repo_full}"
        else:
            continue

        key = (kind, repo_short, date)
        if key not in seen:
            seen.add(key)
            items.append(ActivityItem(kind=kind, title=title, repo=repo_short, date=date, url=url))

    if len(items) < 4:
        for repo in sorted(repos, key=lambda r: r.pushed_at, reverse=True):
            date = _short_date(repo.pushed_at)
            key = ("push", repo.name, date)
            if key not in seen:
                seen.add(key)
                items.append(
                    ActivityItem(
                        kind="push",
                        title=f"Updated {repo.name} ({repo.primary_language or 'code'})",
                        repo=repo.name,
                        date=date,
                        url=repo.url,
                    )
                )

    items.sort(key=lambda a: (a.date, a.repo, a.title), reverse=True)
    return tuple(items[:max_items])
