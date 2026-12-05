"""Deterministic offline sample dataset anchored to priyankparan's real repos."""

from __future__ import annotations

import datetime
from typing import Any


def _deterministic_calendar(end_date: datetime.date, days: int = 365) -> list[dict[str, Any]]:
    start = end_date - datetime.timedelta(days=days - 1)
    out: list[dict[str, Any]] = []
    for i in range(days):
        d = start + datetime.timedelta(days=i)
        gh_weekday = (d.weekday() + 1) % 7
        h = (i * 37 + d.day * 13 + d.month * 7) % 19
        sprint = (i % 29) in (3, 4, 5, 6, 17, 18, 19)
        if i >= days - 7:
            cnt = 2 + (i % 4)
        elif sprint:
            cnt = 3 + (h % 5)
        elif h < 7:
            cnt = 0
        elif h < 14:
            cnt = 1 + (h % 3)
        else:
            cnt = 3 + (h % 4)
        out.append({"date": d.isoformat(), "contributionCount": cnt, "weekday": gh_weekday})
    return out


def build_sample_raw_data(username: str = "priyankparan") -> dict[str, Any]:
    anchor = datetime.date(2026, 12, 5)
    days = _deterministic_calendar(anchor, 365)
    total_contribs = sum(d["contributionCount"] for d in days)

    repos = [
        {
            "name": "System-Scripts",
            "full_name": f"{username}/System-Scripts",
            "description": "Transparent Arch Linux maintenance scripts for Pacman/AUR, Flatpak, Timeshift snapshots, and SSD TRIM",
            "html_url": f"https://github.com/{username}/System-Scripts",
            "stargazers_count": 1,
            "forks_count": 0,
            "language": "Shell",
            "pushed_at": "2026-11-28T14:20:00Z",
            "topics": ["arch-linux", "bash", "flatpak", "pacman", "paru", "sysadmin", "timeshift"],
            "fork": False,
            "archived": False,
        },
        {
            "name": "PocketNet",
            "full_name": f"{username}/PocketNet",
            "description": "ESP32 Pocket Net hardware schematics and firmware",
            "html_url": f"https://github.com/{username}/PocketNet",
            "stargazers_count": 0,
            "forks_count": 0,
            "language": "C",
            "pushed_at": "2026-11-19T09:42:00Z",
            "topics": ["esp32", "kicad", "pcb", "hardware", "embedded"],
            "fork": False,
            "archived": False,
        },
        {
            "name": "priyankparan",
            "full_name": f"{username}/priyankparan",
            "description": "Living Profile Engine — profile-as-code generator for @priyankparan",
            "html_url": f"https://github.com/{username}/priyankparan",
            "stargazers_count": 0,
            "forks_count": 0,
            "language": "Python",
            "pushed_at": "2026-12-05T08:00:00Z",
            "topics": ["python", "svg", "github-actions", "profile-readme"],
            "fork": False,
            "archived": False,
        },
    ]

    lang_by_repo = {
        f"{username}/System-Scripts": {"Shell": 28400, "Makefile": 2100},
        f"{username}/PocketNet": {"C": 44200, "C++": 11800, "Shell": 4600},
        f"{username}/priyankparan": {"Python": 39500, "CSS": 6200, "HTML": 4800},
    }
    languages: dict[str, int] = {}
    for repo_langs in lang_by_repo.values():
        for k, v in repo_langs.items():
            languages[k] = languages.get(k, 0) + v

    weeks = [{"contributionDays": days[idx : idx + 7]} for idx in range(0, len(days), 7)]

    return {
        "data_source": "sample",
        "user": {
            "login": username,
            "name": "Eliather",
            "bio": "ECE student · hardware tinkerer · Arch + Hyprland",
            "location": "India",
            "blog": f"https://{username}.github.io",
            "avatar_url": f"https://avatars.githubusercontent.com/{username}",
            "public_repos": 4,
            "followers": 12,
        },
        "repos": repos,
        "languages": languages,
        "languages_by_repo": lang_by_repo,
        "graphql": {
            "status": {
                "emoji": "",
                "message": "Compiling...",
                "expiresAt": None,
                "indicatesLimitedAvailability": False,
            },
            "pinnedItems": {
                "nodes": [
                    {
                        "name": "System-Scripts",
                        "nameWithOwner": f"{username}/System-Scripts",
                        "description": repos[0]["description"],
                        "url": repos[0]["html_url"],
                        "stargazerCount": 1,
                        "forkCount": 0,
                        "pushedAt": repos[0]["pushed_at"],
                        "primaryLanguage": {"name": "Shell", "color": "#89e051"},
                        "repositoryTopics": {"nodes": [{"topic": {"name": t}} for t in repos[0]["topics"]]},
                    },
                    {
                        "name": "PocketNet",
                        "nameWithOwner": f"{username}/PocketNet",
                        "description": repos[1]["description"],
                        "url": repos[1]["html_url"],
                        "stargazerCount": 0,
                        "forkCount": 0,
                        "pushedAt": repos[1]["pushed_at"],
                        "primaryLanguage": {"name": "C", "color": "#555555"},
                        "repositoryTopics": {"nodes": [{"topic": {"name": t}} for t in repos[1]["topics"]]},
                    },
                    {
                        "name": "priyankparan",
                        "nameWithOwner": f"{username}/priyankparan",
                        "description": repos[2]["description"],
                        "url": repos[2]["html_url"],
                        "stargazerCount": 0,
                        "forkCount": 0,
                        "pushedAt": repos[2]["pushed_at"],
                        "primaryLanguage": {"name": "Python", "color": "#3572A5"},
                        "repositoryTopics": {"nodes": [{"topic": {"name": t}} for t in repos[2]["topics"]]},
                    },
                ]
            },
            "contributionsCollection": {
                "totalCommitContributions": int(total_contribs * 0.78),
                "totalIssueContributions": 14,
                "totalPullRequestContributions": 26,
                "totalPullRequestReviewContributions": 9,
                "contributionCalendar": {
                    "totalContributions": total_contribs,
                    "weeks": weeks,
                },
            },
        },
        "releases": [
            {
                "repo": "priyankparan",
                "tag_name": "v1.0.0",
                "name": "Living Profile Engine v1.0",
                "published_at": "2026-12-05T08:00:00Z",
                "html_url": f"https://github.com/{username}/priyankparan/releases/tag/v1.0.0",
            }
        ],
        "events": [
            {
                "type": "PushEvent",
                "repo": {"name": f"{username}/priyankparan"},
                "created_at": "2026-12-05T08:00:00Z",
                "payload": {"commits": [{"message": "feat: add modular profile-os renderer"}]},
            },
            {
                "type": "PushEvent",
                "repo": {"name": f"{username}/System-Scripts"},
                "created_at": "2026-11-28T14:20:00Z",
                "payload": {"commits": [{"message": "chore: harden Timeshift snapshot checks"}]},
            },
            {
                "type": "PushEvent",
                "repo": {"name": f"{username}/PocketNet"},
                "created_at": "2026-11-19T09:42:00Z",
                "payload": {"commits": [{"message": "hw: route ESP32 RF decoupling caps"}]},
            },
        ],
    }
