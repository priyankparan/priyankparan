"""Deterministic SHA-256 fingerprinting for fast-lane and slow-lane change detection."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .model import Profile, Theme


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    if not path.exists():
        return "missing"
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_fast_fingerprint(cfg: dict[str, Any], profile: Profile, theme: Theme, portrait_hash: str) -> str:
    payload = {
        "lane": "fast",
        "config": cfg,
        "theme": {
            "name": theme.name,
            "scanlines": theme.scanlines,
            "dark": theme.dark.__dict__,
            "light": theme.light.__dict__,
        },
        "portrait_hash": portrait_hash,
        "identity": {
            "username": profile.identity.username,
            "display_name": profile.identity.display_name,
            "bio": profile.identity.bio,
            "location": profile.identity.location,
            "website": profile.identity.website,
            "avatar_url": profile.identity.avatar_url,
        },
        "status": {
            "emoji": profile.status.emoji,
            "message": profile.status.message,
            "busy": profile.status.busy,
        },
        "pinned": [
            {
                "name": p.name,
                "summary": p.summary,
                "stars": p.stars,
                "language": p.primary_language,
                "badge": p.badge,
                "topics": list(p.topics),
            }
            for p in profile.projects
        ],
    }
    return sha256_text(canonical_json(payload))


def compute_slow_fingerprint(cfg: dict[str, Any], profile: Profile, theme: Theme, portrait_hash: str) -> str:
    fast = compute_fast_fingerprint(cfg, profile, theme, portrait_hash)
    payload = {
        "lane": "slow",
        "fast": fast,
        "stats": {
            "contributions": profile.stats.contributions,
            "commits": profile.stats.commits,
            "prs": profile.stats.prs,
            "issues": profile.stats.issues,
            "reviews": profile.stats.reviews,
            "repos": profile.stats.repos,
            "stars": profile.stats.stars,
            "followers": profile.stats.followers,
            "current_streak": profile.stats.current_streak,
            "longest_streak": profile.stats.longest_streak,
            "level": profile.stats.level,
            "weekday_totals": list(profile.stats.weekday_totals),
            "languages": dict(sorted(profile.stats.languages.items())),
            "calendar": [(d.date, d.count) for d in profile.stats.calendar],
        },
        "skills": [(s.name, s.score, s.source) for s in profile.skills],
        "activity": [(a.kind, a.title, a.repo, a.date) for a in profile.activity],
    }
    return sha256_text(canonical_json(payload))
