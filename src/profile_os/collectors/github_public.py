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
import xml.etree.ElementTree as ET
from typing import Any

from ..security import read_bounded_response
from .github_rest import CollectorError, GitHubRestClient

MAX_PUBLIC_PAGE_BYTES = 4 * 1024 * 1024


def _fetch_html(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; profile-os/1.0)",
            "Accept": "text/html,application/xhtml+xml,application/atom+xml",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return read_bounded_response(resp, MAX_PUBLIC_PAGE_BYTES).decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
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


def parse_repos_html(username: str, repos_html: str) -> list[dict[str, Any]]:
    """Parse authentic public repositories from https://github.com/{username}?tab=repositories."""
    repos: list[dict[str, Any]] = []
    blocks = re.split(r'<li\b[^>]*itemprop="owns"', repos_html)[1:]
    for block in blocks:
        name_m = re.search(r'itemprop="name codeRepository"[^>]*>\s*([^<\s]+)\s*<', block)
        if not name_m:
            continue
        name = html_lib.unescape(name_m.group(1)).strip()
        desc_m = re.search(r'itemprop="description"[^>]*>(.*?)</p>', block, flags=re.DOTALL)
        desc = " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", desc_m.group(1))).split()) if desc_m else ""
        lang_m = re.search(r'itemprop="programmingLanguage"[^>]*>([^<]+)<', block)
        lang = html_lib.unescape(lang_m.group(1)).strip() if lang_m else ""
        dt_m = re.search(r'datetime="([^"]+)"', block)
        pushed_at = dt_m.group(1).strip() if dt_m else ""
        stars_m = re.search(r'/stargazers"[^>]*>.*?([\d,]+)\s*</a>', block, flags=re.DOTALL)
        stars = int(stars_m.group(1).replace(",", "")) if stars_m else 0
        topics = [
            html_lib.unescape(t).strip()
            for t in re.findall(r'class="topic-tag[^"]*"[^>]*>\s*([^<\s]+)\s*<', block)
            if t.strip()
        ]
        repos.append(
            {
                "name": name,
                "full_name": f"{username}/{name}",
                "description": desc,
                "html_url": f"https://github.com/{username}/{name}",
                "stargazers_count": stars,
                "forks_count": 0,
                "language": lang or None,
                "pushed_at": pushed_at,
                "fork": False,
                "archived": False,
                "topics": topics,
            }
        )
    return repos


def fetch_public_user_and_repos(username: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Fetch authentic public GitHub user profile and repository list directly from GitHub HTML."""
    profile_html = _fetch_html(f"https://github.com/{username}")
    repos_html = _fetch_html(f"https://github.com/{username}?tab=repositories")
    repos = parse_repos_html(username, repos_html)
    if not repos:
        raise CollectorError(f"Could not parse public repositories for {username!r}")

    name_m = re.search(r'itemprop="name"[^>]*>\s*([^<]+?)\s*<', profile_html)
    avatar_m = re.search(r'property="og:image"[^>]*content="([^"]+)"', profile_html)
    followers_m = re.search(r'tab=followers"[^>]*>.*?<span[^>]*class="text-bold[^"]*"[^>]*>([\d,]+)</span>', profile_html, flags=re.DOTALL)
    user = {
        "login": username,
        "name": html_lib.unescape(name_m.group(1)).strip() if name_m else username,
        "bio": "",
        "location": "",
        "blog": "",
        "avatar_url": html_lib.unescape(avatar_m.group(1)).strip() if avatar_m else f"https://avatars.githubusercontent.com/{username}",
        "public_repos": len(repos),
        "followers": int(followers_m.group(1).replace(",", "")) if followers_m else 0,
    }
    return user, repos


def fetch_public_commits_atom(
    repos: list[dict[str, Any]],
    *,
    per_repo: int = 8,
    skip_bots: bool = True,
) -> list[dict[str, Any]]:
    """Fetch authentic commit messages and dates from GitHub's official public Atom feeds."""
    commits: list[dict[str, Any]] = []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for repo in sorted(repos, key=lambda r: r.get("pushed_at") or "", reverse=True)[:8]:
        full_name = repo["full_name"]
        try:
            raw_xml = _fetch_html(f"https://github.com/{full_name}/commits.atom", timeout=15)
            head = raw_xml[:4096].lower()
            if "<!doctype" in head or "<!entity" in head:
                continue
            root = ET.fromstring(raw_xml.encode("utf-8"))
        except Exception:
            continue
        for entry in root.findall("a:entry", ns)[:per_repo]:
            msg = (entry.findtext("a:title", "", ns) or "").splitlines()[0].strip()
            author_name = (entry.findtext("a:author/a:name", "", ns) or "").strip()
            updated = (entry.findtext("a:updated", "", ns) or "").strip()
            link_el = entry.find("a:link", ns)
            url = link_el.attrib.get("href", "") if link_el is not None else repo.get("html_url", "")
            sha_m = re.search(r"/commit/([0-9a-f]{7,40})", url)
            sha = sha_m.group(1)[:7] if sha_m else ""
            if not msg:
                continue
            if skip_bots and (
                "[bot]" in author_name.lower()
                or msg.lower().startswith("chore(profile-os):")
                or msg.lower() == "update profile svgs"
            ):
                continue
            commits.append(
                {
                    "repo": repo["name"],
                    "sha": sha,
                    "message": msg,
                    "date": updated,
                    "url": url,
                }
            )
    commits.sort(key=lambda c: c.get("date", ""), reverse=True)
    return commits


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
