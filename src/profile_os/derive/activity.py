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
    commits: list[dict[str, Any]] | None = None,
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

    # Authentic repository commit history (exact commit messages from GitHub)
    for cm in commits or []:
        repo_name = str(cm.get("repo", ""))
        msg = str(cm.get("message", "")).strip()
        date = _short_date(str(cm.get("date", "")))
        if not msg:
            continue
        key = ("push", repo_name, msg)
        if key not in seen:
            seen.add(key)
            items.append(
                ActivityItem(
                    kind="push",
                    title=msg[:78],
                    repo=repo_name,
                    date=date,
                    url=str(cm.get("url", "")),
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
            ev_commits = payload.get("commits") or []
            if not ev_commits:
                continue
            msg = ev_commits[0].get("message", "").splitlines()[0].strip()
            if not msg or msg.lower().startswith("chore(profile-os):") or msg.lower() == "update profile svgs":
                continue
            title = msg[:78]
            kind = "push"
            url = f"https://github.com/{repo_full}"
        else:
            continue

        key = (kind, repo_short, title)
        if key not in seen:
            seen.add(key)
            items.append(ActivityItem(kind=kind, title=title, repo=repo_short, date=date, url=url))

    items.sort(key=lambda a: (a.date, a.repo, a.title), reverse=True)
    return tuple(items[:max_items])
