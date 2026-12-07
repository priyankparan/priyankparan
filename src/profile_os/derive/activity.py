"""Pure derivation helpers for coding rhythm summaries and recent commit logs."""

from __future__ import annotations

from dataclasses import dataclass

from ..model import RecentCommit, Stats

WEEKDAY_NAMES = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


@dataclass(frozen=True)
class RhythmSummary:
    active_days: int
    recent_30d: int
    avg_per_active_day: float
    peak_day_count: int
    peak_day_date: str
    peak_weekday_name: str
    peak_weekday_count: int


def compute_rhythm_summary(stats: Stats) -> RhythmSummary:
    """Derive non-overlapping streak, active-day pace, and weekday rhythm metrics."""
    days = stats.calendar
    active_days = sum(1 for d in days if d.count > 0)
    recent_30d = sum(d.count for d in days[-30:]) if days else 0
    total_cal = sum(d.count for d in days)
    avg_active = round(total_cal / active_days, 1) if active_days > 0 else 0.0

    peak_day_count = 0
    peak_day_date = ""
    for d in days:
        if d.count > peak_day_count:
            peak_day_count = d.count
            peak_day_date = d.date

    wd_totals = stats.weekday_totals
    peak_wd_idx = 0
    peak_wd_val = 0
    for idx, val in enumerate(wd_totals):
        if val > peak_wd_val:
            peak_wd_val = val
            peak_wd_idx = idx
    peak_wd_name = WEEKDAY_NAMES[peak_wd_idx] if peak_wd_val > 0 else "—"

    return RhythmSummary(
        active_days=active_days,
        recent_30d=recent_30d,
        avg_per_active_day=avg_active,
        peak_day_count=peak_day_count,
        peak_day_date=peak_day_date,
        peak_weekday_name=peak_wd_name,
        peak_weekday_count=peak_wd_val,
    )


def format_commit_date(iso_date: str) -> str:
    """Return YYYY-MM-DD from an ISO-8601 timestamp, or an em-dash if missing."""
    raw = str(iso_date or "").strip()
    if len(raw) >= 10 and raw[4:5] == "-" and raw[7:8] == "-":
        return raw[:10]
    return "—"


def select_recent_commits(commits: tuple[RecentCommit, ...], *, max_items: int = 5) -> tuple[RecentCommit, ...]:
    """Select up to max_items deduplicated recent commits ordered newest-first."""
    if max_items <= 0:
        return ()
    ordered = sorted(commits, key=lambda c: c.date, reverse=True)
    selected: list[RecentCommit] = []
    seen: set[tuple[str, str, str]] = set()
    for c in ordered:
        key = (c.repo, c.sha, c.message)
        if key in seen:
            continue
        seen.add(key)
        selected.append(c)
        if len(selected) >= max_items:
            break
    return tuple(selected)
