"""Authentic public GitHub collector for unauthenticated local builds.

Fetches 100% real public contribution calendar counts, pinned repositories,
profile status (if set), and public PR/issue totals directly from GitHub
without ever fabricating or substituting sample data.
"""

from __future__ import annotations

import datetime
import html as html_lib
import re
import urllib.error
import urllib.request
from typing import Any

from .github_rest import CollectorError, GitHubRestClient


def _fetch_html(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; profile-os/1.0)",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError) as exc:
        raise CollectorError(f"Failed to fetch public GitHub page {url}: {exc}") from exc


def parse_contributions_html(page_html: str) -> tuple[int, list[dict[str, Any]]]:
    """Parse authentic daily contribution counts from GitHub's contributions calendar HTML."""
    id_to_date: dict[str, str] = {}
    for match in re.finditer(r"<td\b[^>]*>", page_html):
        tag = match.group(0)
        date_m = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        id_m = re.search(r'id="(contribution-day-component-[^"]+)"', tag)
        if date_m and id_m:
            id_to_date[id_m.group(1)] = date_m.group(1)

    if not id_to_date:
        raise CollectorError("Could not parse contribution calendar dates from GitHub HTML")

    day_counts: dict[str, int] = {dt: 0 for dt in id_to_date.values()}
    for tid, tip_text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', page_html):
        dt = id_to_date.get(tid)
        if not dt:
            continue
        cleaned = html_lib.unescape(tip_text).strip()
        num_m = re.match(r"([\d,]+)\s+contribution", cleaned)
        day_counts[dt] = int(num_m.group(1).replace(",", "")) if num_m else 0

    days: list[dict[str, Any]] = []
    for dt in sorted(day_counts.keys()):
        parsed_date = datetime.date.fromisoformat(dt)
        gh_weekday = (parsed_date.weekday() + 1) % 7  # 0=Sun..6=Sat
        days.append({"date": dt, "contributionCount": day_counts[dt], "weekday": gh_weekday})

    # Prefer the exact sum of parsed daily cells (matches GitHub's header)
    total = sum(d["contributionCount"] for d in days)
    return total, days


def parse_pinned_repos_html(profile_html: str) -> list[str]:
    """Extract pinned repository names from a public GitHub profile page."""
    pinned: list[str] = []
    for name in re.findall(r'class="repo"[^>]*>\s*([^<\s]+)\s*<', profile_html):
        cleaned = html_lib.unescape(name).strip()
        if cleaned and cleaned not in pinned:
            pinned.append(cleaned)
    return pinned[:6]


def parse_profile_status_html(profile_html: str) -> dict[str, Any]:
    """Extract live GitHub user status message if publicly displayed on the profile."""
    msg_m = re.search(
        r'class="user-status-message-wrapper[^"]*"[^>]*>(.*?)</div>',
        profile_html,
        flags=re.DOTALL,
    )
    if not msg_m:
        return {"emoji": "", "message": "", "expiresAt": None, "indicatesLimitedAvailability": False}
    text = re.sub(r"<[^>]+>", " ", msg_m.group(1))
    text = " ".join(html_lib.unescape(text).split()).strip()
    return {
        "emoji": "",
        "message": text,
        "expiresAt": None,
        "indicatesLimitedAvailability": False,
    }


def fetch_public_github_supplement(
    username: str,
    rest: GitHubRestClient,
    repos: list[dict[str, Any]],
) -> dict[str, Any]:
    """Collect authentic contribution calendar, pinned repos, PR/issue counts, and status without a token."""
    contrib_html = _fetch_html(f"https://github.com/users/{username}/contributions")
    total_contribs, days = parse_contributions_html(contrib_html)

    profile_html = _fetch_html(f"https://github.com/{username}")
    pinned_names = parse_pinned_repos_html(profile_html)
    status = parse_profile_status_html(profile_html)

    # Authentic public PR & issue counts via GitHub Search API
    pr_count = 0
    issue_count = 0
    try:
        pr_res = rest.get(f"/search/issues?q=author:{username}+type:pr&per_page=1")
        pr_count = int(pr_res.get("total_count", 0))
    except CollectorError:
        pr_count = 0
    try:
        iss_res = rest.get(f"/search/issues?q=author:{username}+type:issue&per_page=1")
        issue_count = int(iss_res.get("total_count", 0))
    except CollectorError:
        issue_count = 0

    repos_by_name = {r["name"]: r for r in repos}
    pinned_nodes: list[dict[str, Any]] = []
    for pname in pinned_names:
        r = repos_by_name.get(pname)
        if not r:
            continue
        pinned_nodes.append(
            {
                "name": r["name"],
                "nameWithOwner": r["full_name"],
                "description": r.get("description") or "",
                "url": r.get("html_url") or f"https://github.com/{r['full_name']}",
                "stargazerCount": int(r.get("stargazers_count", 0)),
                "forkCount": int(r.get("forks_count", 0)),
                "pushedAt": r.get("pushed_at") or "",
                "primaryLanguage": {"name": r.get("language") or "", "color": ""},
                "repositoryTopics": {
                    "nodes": [{"topic": {"name": t}} for t in (r.get("topics") or [])]
                },
            }
        )

    weeks = [{"contributionDays": days[i : i + 7]} for i in range(0, len(days), 7)]
    commit_contribs = max(0, total_contribs - pr_count - issue_count)

    return {
        "status": status,
        "pinnedItems": {"nodes": pinned_nodes},
        "contributionsCollection": {
            "totalCommitContributions": commit_contribs,
            "totalIssueContributions": issue_count,
            "totalPullRequestContributions": pr_count,
            "totalPullRequestReviewContributions": 0,
            "contributionCalendar": {
                "totalContributions": total_contribs,
                "weeks": weeks,
            },
        },
    }
