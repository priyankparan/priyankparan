"""Minimal typed domain models for the GitHub profile generator."""

from __future__ import annotations

from dataclasses import dataclass, field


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
    font_sans: str = "'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"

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


@dataclass(frozen=True)
class Identity:
    username: str
    display_name: str
    tagline: str
    role_class: str
    stack: str
    bio: str
    location: str
    website: str
    avatar_url: str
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
        return self.status or "In Progress"


@dataclass(frozen=True)
class ContributionDay:
    date: str
    count: int
    weekday: int


@dataclass(frozen=True)
class RecentCommit:
    repo: str
    sha: str
    message: str
    date: str
    url: str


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
class Profile:
    identity: Identity
    about_short: str
    about_long: str
    status: GitHubStatus
    focus: tuple[FocusArea, ...]
    projects: tuple[Repo, ...]
    stats: Stats
    links: dict[str, str]
    building: BuildingFocus | None = None
    skill_groups: tuple[SkillGroup, ...] = ()
    notes: NotesVault | None = None
    recent_commits: tuple[RecentCommit, ...] = ()
    data_source: str = "live"
