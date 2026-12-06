"""Offline deterministic test-only fixture data for unit tests.

Strictly confined to tests/ — production builds always collect 100% live
GitHub data and fail closed if live collection cannot succeed.
"""

from __future__ import annotations

import datetime
from typing import Any


def build_test_raw_data(username: str = "priyankparan") -> dict[str, Any]:
    """Build deterministic test-only raw payload matching the GitHub collector shape."""
    anchor = datetime.date(2026, 12, 5)
    days: list[dict[str, Any]] = []
    for offset in range(364, -1, -1):
        d = anchor - datetime.timedelta(days=offset)
        gh_weekday = (d.weekday() + 1) % 7
        count = 4 if offset < 5 else (2 if offset % 17 == 0 else 0)
        days.append({"date": d.isoformat(), "contributionCount": count, "weekday": gh_weekday})

    weeks = [{"contributionDays": days[i : i + 7]} for i in range(0, len(days), 7)]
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
            "pushed_at": "2026-11-27T17:19:03Z",
            "fork": False,
            "archived": False,
            "topics": ["arch-linux", "linux"],
        },
        {
            "name": "PocketNet",
            "full_name": f"{username}/PocketNet",
            "description": "ESP32 Pocket Net hardware schematics and firmware",
            "html_url": f"https://github.com/{username}/PocketNet",
            "stargazers_count": 0,
            "forks_count": 0,
            "language": "Shell",
            "pushed_at": "2026-12-03T18:30:00Z",
            "fork": False,
            "archived": False,
            "topics": ["esp32", "hardware"],
        },
        {
            "name": "priyankparan",
            "full_name": f"{username}/priyankparan",
            "description": "GitHub profile README for @priyankparan",
            "html_url": f"https://github.com/{username}/priyankparan",
            "stargazers_count": 0,
            "forks_count": 0,
            "language": "Python",
            "pushed_at": "2026-12-05T07:05:00Z",
            "fork": False,
            "archived": False,
            "topics": [],
        },
    ]

    return {
        "data_source": "test-fixture",
        "user": {
            "login": username,
            "name": "Eliather",
            "bio": "",
            "location": "",
            "blog": "",
            "avatar_url": f"https://avatars.githubusercontent.com/{username}",
            "public_repos": len(repos),
            "followers": 0,
        },
        "repos": repos,
        "languages": {"Shell": 24600, "Python": 9100},
        "languages_by_repo": {
            f"{username}/System-Scripts": {"Shell": 18200},
            f"{username}/PocketNet": {"Shell": 6400},
            f"{username}/priyankparan": {"Python": 9100},
        },
        "releases": [],
        "events": [],
        "commits": [
            {
                "repo": "priyankparan",
                "sha": "abc1234",
                "message": "New profile tryout",
                "date": "2026-12-05T07:05:00Z",
                "url": f"https://github.com/{username}/priyankparan/commit/abc1234",
            },
            {
                "repo": "PocketNet",
                "sha": "def5678",
                "message": "add project tracker",
                "date": "2026-12-03T18:30:00Z",
                "url": f"https://github.com/{username}/PocketNet/commit/def5678",
            },
            {
                "repo": "System-Scripts",
                "sha": "999aaaa",
                "message": "Refine README for general Arch Linux users",
                "date": "2026-11-27T17:19:03Z",
                "url": f"https://github.com/{username}/System-Scripts/commit/999aaaa",
            },
        ],
        "graphql": {
            "status": {
                "emoji": "",
                "message": "",
                "expiresAt": None,
                "indicatesLimitedAvailability": False,
            },
            "pinnedItems": {
                "nodes": [
                    {
                        "name": "System-Scripts",
                        "nameWithOwner": f"{username}/System-Scripts",
                        "description": "Transparent Arch Linux maintenance scripts for Pacman/AUR, Flatpak, Timeshift snapshots, and SSD TRIM",
                        "url": f"https://github.com/{username}/System-Scripts",
                        "stargazerCount": 1,
                        "forkCount": 0,
                        "pushedAt": "2026-11-27T17:19:03Z",
                        "primaryLanguage": {"name": "Shell", "color": "#89e051"},
                        "repositoryTopics": {"nodes": [{"topic": {"name": "arch-linux"}}]},
                    }
                ]
            },
            "contributionsCollection": {
                "totalCommitContributions": total_contribs,
                "totalIssueContributions": 0,
                "totalPullRequestContributions": 0,
                "totalPullRequestReviewContributions": 0,
                "contributionCalendar": {
                    "totalContributions": total_contribs,
                    "weeks": weeks,
                },
            },
        },
        "plugins": {},
    }
