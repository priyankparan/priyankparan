"""GitHub GraphQL collector for status, pinned items, and contribution calendar."""

from __future__ import annotations

import datetime
import json
import time
import urllib.error
import urllib.request
from typing import Any

from .github_rest import CollectorError

PROFILE_GRAPHQL_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    name
    bio
    location
    websiteUrl
    avatarUrl
    status {
      emoji
      message
      expiresAt
      indicatesLimitedAvailability
    }
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          nameWithOwner
          description
          url
          stargazerCount
          forkCount
          pushedAt
          primaryLanguage { name color }
          repositoryTopics(first: 8) { nodes { topic { name } } }
        }
      }
    }
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
  }
}
"""


def fetch_graphql_profile(
    username: str,
    token: str,
    window_days: int = 365,
    timeout: int = 25,
    max_retries: int = 3,
) -> dict[str, Any]:
    if not token.strip():
        raise CollectorError("GH_TOKEN is required for GitHub GraphQL queries")

    now = datetime.datetime.now(datetime.timezone.utc)
    start = now - datetime.timedelta(days=window_days)
    body = json.dumps(
        {
            "query": PROFILE_GRAPHQL_QUERY,
            "variables": {
                "login": username,
                "from": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "to": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        }
    ).encode("utf-8")

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token.strip()}",
        "Content-Type": "application/json",
        "User-Agent": "profile-os/1.0",
    }

    last_err: Exception | None = None
    for attempt in range(max_retries):
        req = urllib.request.Request("https://api.github.com/graphql", data=body, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                if payload.get("errors"):
                    msg = payload["errors"][0].get("message", "Unknown GraphQL error")
                    raise CollectorError(f"GitHub GraphQL error: {msg}")
                user = payload.get("data", {}).get("user")
                if not user:
                    raise CollectorError(f"GitHub GraphQL returned no user for {username!r}")
                return user
        except urllib.error.HTTPError as exc:
            if 500 <= exc.code < 600 and attempt + 1 < max_retries:
                last_err = exc
                time.sleep(1.5 * (2**attempt))
                continue
            raise CollectorError(f"GitHub GraphQL HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_err = exc
            if attempt + 1 < max_retries:
                time.sleep(1.5 * (2**attempt))
                continue
            raise CollectorError(f"GitHub GraphQL network error: {exc}") from exc

    raise CollectorError(f"GitHub GraphQL failed: {last_err}")
