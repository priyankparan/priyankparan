"""Typed domain models for Living Profile Engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class ThemePalette:
    bg: str
    panel: str
    border: str
    track: str
    accent: str
    accent2: str
    accent3: str
    text: str
    muted: str
    heat: tuple[str, str, str, str, str]


@dataclass(frozen=True)
class Theme:
    name: str
    label: str
    description: str
    scanlines: bool
    vignette: bool
    font_mono: str
    dark: ThemePalette
    light: ThemePalette

    def palette(self, variant: str) -> ThemePalette:
        return self.light if variant == "light" else self.dark


@dataclass(frozen=True)
class FocusArea:
    name: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class GitHubStatus:
    emoji: str = ""
    message: str = ""
    expires_at: str | None = None
    busy: bool = False
    source: str = "fallback"

    @property
    def display_text(self) -> str:
        prefix = f"{self.emoji} " if self.emoji else ""
        return f"{prefix}{self.message}".strip()


@dataclass(frozen=True)
class Identity:
    username: str
    display_name: str
    tagline: str
    role_class: str
    os_label: str
    editor: str
    stack: str
    bio: str
    location: str
    website: str
    pronouns: str
    avatar_url: str
    languages: tuple[str, ...]
    favorite: str
    headline: str = ""


@dataclass(frozen=True)
class BuildingFocus:
    project: str
    repo: str
    summary: str
    status: str
    next_step: str = ""
    ethics_note: str = ""


@dataclass(frozen=True)
class SkillGroup:
    name: str
    items: tuple[str, ...]


@dataclass(frozen=True)
class NotesVault:
    title: str
    url: str
    description: str


@dataclass(frozen=True)
class Repo:
    name: str
    full_name: str
    description: str
    url: str
    stars: int
    forks: int
    primary_language: str
    primary_language_color: str
    pushed_at: str
    topics: tuple[str, ...] = ()
    pinned: bool = False
    badge: str = ""
    blurb: str = ""
    domain: str = ""
    stack: str = ""
    status: str = ""
    languages: dict[str, int] = field(default_factory=dict)

    @property
    def summary(self) -> str:
        return self.blurb or self.description or "Public repository on GitHub"

    @property
    def display_domain(self) -> str:
        return self.domain or self.badge.title() or "Project"

    @property
    def display_stack(self) -> str:
        return self.stack or self.primary_language or "—"

    @property
    def display_status(self) -> str:
        return self.status or "Active"


@dataclass(frozen=True)
class ContributionDay:
    date: str
    count: int
    weekday: int


@dataclass(frozen=True)
class Stats:
    contributions: int
    commits: int
    prs: int
    issues: int
    reviews: int
    repos: int
    own_repos: int
    stars: int
    followers: int
    current_streak: int
    longest_streak: int
    level: int
    exp_in_level: int
    exp_per_level: int
    weekday_totals: tuple[int, int, int, int, int, int, int]
    languages: dict[str, int]
    calendar: tuple[ContributionDay, ...]


@dataclass(frozen=True)
class SkillScore:
    name: str
    score: int
    source: str
    evidence_summary: str = ""


@dataclass(frozen=True)
class ActivityItem:
    kind: str
    title: str
    repo: str
    date: str
    url: str = ""


@dataclass(frozen=True)
class Profile:
    identity: Identity
    about_short: str
    about_long: str
    status: GitHubStatus
    focus: tuple[FocusArea, ...]
    skills: tuple[SkillScore, ...]
    projects: tuple[Repo, ...]
    stats: Stats
    activity: tuple[ActivityItem, ...]
    links: dict[str, str]
    building: BuildingFocus | None = None
    skill_groups: tuple[SkillGroup, ...] = ()
    notes: NotesVault | None = None
    plugins: dict[str, Any] = field(default_factory=dict)
    data_source: str = "live"

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "data_source": self.data_source,
            "identity": {
                "username": self.identity.username,
                "display_name": self.identity.display_name,
                "headline": self.identity.headline,
                "tagline": self.identity.tagline,
                "class": self.identity.role_class,
                "os": self.identity.os_label,
                "editor": self.identity.editor,
                "stack": self.identity.stack,
                "bio": self.identity.bio,
                "location": self.identity.location,
                "website": self.identity.website,
                "pronouns": self.identity.pronouns,
                "avatar_url": self.identity.avatar_url,
                "languages": list(self.identity.languages),
                "favorite": self.identity.favorite,
            },
            "about": {"short": self.about_short, "long": self.about_long},
            "building": asdict(self.building) if self.building else None,
            "now": asdict(self.status),
            "focus": [{"name": f.name, "tags": list(f.tags)} for f in self.focus],
            "skill_groups": [{"name": g.name, "items": list(g.items)} for g in self.skill_groups],
            "skills": [asdict(s) for s in self.skills],
            "notes": asdict(self.notes) if self.notes else None,
            "projects": [
                {
                    "name": p.name,
                    "full_name": p.full_name,
                    "summary": p.summary,
                    "url": p.url,
                    "stars": p.stars,
                    "forks": p.forks,
                    "language": p.primary_language,
                    "badge": p.badge,
                    "domain": p.display_domain,
                    "stack": p.display_stack,
                    "status": p.display_status,
                    "topics": list(p.topics),
                    "pushed_at": p.pushed_at,
                }
                for p in self.projects
            ],
            "stats": {
                "contributions": self.stats.contributions,
                "commits": self.stats.commits,
                "prs": self.stats.prs,
                "issues": self.stats.issues,
                "reviews": self.stats.reviews,
                "repos": self.stats.repos,
                "own_repos": self.stats.own_repos,
                "stars": self.stats.stars,
                "followers": self.stats.followers,
                "current_streak": self.stats.current_streak,
                "longest_streak": self.stats.longest_streak,
                "level": self.stats.level,
                "exp_in_level": self.stats.exp_in_level,
                "exp_per_level": self.stats.exp_per_level,
                "weekday_totals": list(self.stats.weekday_totals),
                "languages": dict(sorted(self.stats.languages.items(), key=lambda kv: (-kv[1], kv[0]))),
            },
            "activity": [asdict(a) for a in self.activity],
            "links": {k: v for k, v in sorted(self.links.items()) if v},
        }
