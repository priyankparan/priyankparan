"""GitHub REST API collector with ETag caching, retries, and rate-limit awareness."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


class CollectorError(RuntimeError):
    """Raised when a required GitHub API request fails."""


class GitHubRestClient:
    BASE_URL = "https://api.github.com"

    def __init__(
        self,
        token: str = "",
        cache_dir: Path | None = None,
        timeout: int = 20,
        max_retries: int = 3,
    ) -> None:
        self.token = token.strip()
        self.cache_dir = cache_dir
        self.timeout = timeout
        self.max_retries = max_retries
        self._etag_path = cache_dir / "etag_cache.json" if cache_dir else None
        self._cache: dict[str, dict[str, Any]] = self._load_cache()
        self.rate_limit_remaining: int | None = None

    def _load_cache(self) -> dict[str, dict[str, Any]]:
        if self._etag_path and self._etag_path.exists():
            try:
                return json.loads(self._etag_path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_cache(self) -> None:
        if not self._etag_path:
            return
        self._etag_path.parent.mkdir(parents=True, exist_ok=True)
        self._etag_path.write_text(json.dumps(self._cache, sort_keys=True), encoding="utf-8")

    def get(self, path: str, *, allow_404: bool = False) -> Any:
        url = f"{self.BASE_URL}{path}"
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "profile-os/1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        cached = self._cache.get(path)
        if cached and cached.get("etag"):
            headers["If-None-Match"] = cached["etag"]

        last_err: Exception | None = None
        for attempt in range(self.max_retries):
            req = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    rem = resp.headers.get("X-RateLimit-Remaining")
                    if rem is not None and rem.isdigit():
                        self.rate_limit_remaining = int(rem)
                    data = json.loads(resp.read().decode("utf-8"))
                    etag = resp.headers.get("ETag")
                    if etag:
                        self._cache[path] = {"etag": etag, "data": data}
                        self._save_cache()
                    return data
            except urllib.error.HTTPError as exc:
                if exc.code == 304 and cached is not None:
                    return cached["data"]
                if exc.code == 404 and allow_404:
                    return None
                if exc.code in (403, 429):
                    retry_after = exc.headers.get("Retry-After")
                    if retry_after and retry_after.isdigit() and attempt + 1 < self.max_retries:
                        time.sleep(min(int(retry_after), 10))
                        continue
                    if cached is not None and "data" in cached:
                        return cached["data"]
                    raise CollectorError(f"GitHub REST rate-limited ({exc.code}) on {path}") from exc
                if 500 <= exc.code < 600 and attempt + 1 < self.max_retries:
                    last_err = exc
                    time.sleep(1.5 * (2**attempt))
                    continue
                raise CollectorError(f"GitHub REST error {exc.code} on {path}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                last_err = exc
                if attempt + 1 < self.max_retries:
                    time.sleep(1.5 * (2**attempt))
                    continue
                raise CollectorError(f"GitHub REST network error on {path}: {exc}") from exc

        raise CollectorError(f"GitHub REST exhausted retries on {path}: {last_err}")

    def fetch_user(self, username: str) -> dict[str, Any]:
        return self.get(f"/users/{username}")

    def fetch_repos(self, username: str, include_forks: bool = False) -> list[dict[str, Any]]:
        repos: list[dict[str, Any]] = []
        page = 1
        while True:
            batch = self.get(f"/users/{username}/repos?per_page=100&type=owner&sort=pushed&page={page}")
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return [r for r in repos if (include_forks or not r.get("fork")) and not r.get("archived")]

    def fetch_languages(self, repos: list[dict[str, Any]]) -> tuple[dict[str, int], dict[str, dict[str, int]]]:
        totals: dict[str, int] = {}
        per_repo: dict[str, dict[str, int]] = {}
        lang_cache_key = "__repo_languages_by_pushed_at__"
        lang_cache: dict[str, dict[str, Any]] = self._cache.get(lang_cache_key, {})

        for repo in repos:
            full_name = repo["full_name"]
            pushed_at = repo.get("pushed_at", "")
            cached = lang_cache.get(full_name)
            if cached and cached.get("pushed_at") == pushed_at:
                langs = cached["languages"]
            else:
                langs = self.get(f"/repos/{full_name}/languages") or {}
                lang_cache[full_name] = {"pushed_at": pushed_at, "languages": langs}
            per_repo[full_name] = langs
            for lang, byte_count in langs.items():
                totals[lang] = totals.get(lang, 0) + int(byte_count)

        self._cache[lang_cache_key] = lang_cache
        self._save_cache()
        return totals, per_repo

    def fetch_latest_releases(self, repos: list[dict[str, Any]], limit: int = 6) -> list[dict[str, Any]]:
        releases: list[dict[str, Any]] = []
        rel_cache_key = "__repo_releases_by_pushed_at__"
        rel_cache: dict[str, dict[str, Any]] = self._cache.get(rel_cache_key, {})
        dirty = False

        for repo in repos[:limit]:
            full_name = repo["full_name"]
            pushed_at = repo.get("pushed_at", "")
            cached = rel_cache.get(full_name)
            if cached and cached.get("pushed_at") == pushed_at:
                rel = cached.get("release")
            else:
                try:
                    rel = self.get(f"/repos/{full_name}/releases/latest", allow_404=True)
                    rel_cache[full_name] = {"pushed_at": pushed_at, "release": rel}
                    dirty = True
                except CollectorError:
                    rel = cached.get("release") if cached else None
            if rel and isinstance(rel, dict) and rel.get("tag_name"):
                releases.append(
                    {
                        "repo": repo["name"],
                        "tag_name": rel["tag_name"],
                        "name": rel.get("name") or rel["tag_name"],
                        "published_at": rel.get("published_at") or rel.get("created_at") or "",
                        "html_url": rel.get("html_url", ""),
                    }
                )
        if dirty:
            self._cache[rel_cache_key] = rel_cache
            self._save_cache()
        return releases

    def fetch_public_events(self, username: str) -> list[dict[str, Any]]:
        try:
            events = self.get(f"/users/{username}/events/public?per_page=30")
            return events if isinstance(events, list) else []
        except CollectorError:
            return []

    def fetch_recent_commits(
        self,
        repos: list[dict[str, Any]],
        *,
        per_repo: int = 8,
        skip_bots: bool = True,
    ) -> list[dict[str, Any]]:
        """Fetch real commit messages and dates directly from each repository's git history."""
        commits: list[dict[str, Any]] = []
        cm_cache_key = "__repo_commits_by_pushed_at__"
        cm_cache: dict[str, dict[str, Any]] = self._cache.get(cm_cache_key, {})
        dirty = False

        for repo in sorted(repos, key=lambda r: r.get("pushed_at") or "", reverse=True)[:8]:
            full_name = repo["full_name"]
            pushed_at = repo.get("pushed_at", "")
            cached = cm_cache.get(full_name)
            if cached and cached.get("pushed_at") == pushed_at:
                batch = cached.get("commits")
            else:
                try:
                    batch = self.get(f"/repos/{full_name}/commits?per_page={per_repo}", allow_404=True)
                    cm_cache[full_name] = {"pushed_at": pushed_at, "commits": batch if isinstance(batch, list) else []}
                    dirty = True
                except CollectorError:
                    batch = cached.get("commits") if cached else None
            if not isinstance(batch, list):
                continue
            for item in batch:
                commit_obj = item.get("commit") or {}
                author_info = commit_obj.get("author") or {}
                gh_author = item.get("author") or {}
                author_name = str(author_info.get("name") or "")
                author_login = str(gh_author.get("login") or "")
                message_line = str(commit_obj.get("message") or "").splitlines()[0].strip()
                if not message_line:
                    continue
                if skip_bots and (
                    "[bot]" in author_name.lower()
                    or "[bot]" in author_login.lower()
                    or message_line.lower().startswith("chore(profile-os):")
                    or message_line.lower() == "update profile svgs"
                ):
                    continue
                commits.append(
                    {
                        "repo": repo["name"],
                        "sha": str(item.get("sha") or "")[:7],
                        "message": message_line,
                        "date": str(author_info.get("date") or ""),
                        "url": str(item.get("html_url") or repo.get("html_url") or ""),
                    }
                )
        if dirty:
            self._cache[cm_cache_key] = cm_cache
            self._save_cache()
        commits.sort(key=lambda c: c.get("date", ""), reverse=True)
        return commits
