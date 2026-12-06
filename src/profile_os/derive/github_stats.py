"""Pure derivation helpers for GitHub Readme Stats (top languages and activity rank)."""

from __future__ import annotations

from dataclasses import dataclass

from ..model import Stats


@dataclass(frozen=True)
class LanguageShare:
    name: str
    bytes_count: int
    percentage: float


@dataclass(frozen=True)
class ActivityRank:
    grade: str
    score: int
    progress: float


def compute_top_languages(
    languages: dict[str, int],
    *,
    max_items: int = 5,
) -> tuple[LanguageShare, ...]:
    """Rank languages deterministically by byte volume and compute percentage shares."""
    cleaned = [
        (str(name).strip(), int(val))
        for name, val in (languages or {}).items()
        if str(name).strip() and int(val) > 0
    ]
    if not cleaned or max_items <= 0:
        return ()

    cleaned.sort(key=lambda item: (-item[1], item[0].lower(), item[0]))
    total_bytes = sum(val for _, val in cleaned)
    if total_bytes <= 0:
        return ()

    top = cleaned[:max_items]
    remainder = sum(val for _, val in cleaned[max_items:])
    grouped = list(top)
    if remainder > 0:
        grouped.append(("Other", remainder))

    shares: list[LanguageShare] = []
    for name, byte_count in grouped:
        pct = round((byte_count / total_bytes) * 100.0, 1)
        shares.append(LanguageShare(name=name, bytes_count=byte_count, percentage=pct))
    return tuple(shares)


def format_language_pct(percentage: float) -> str:
    """Format a language percentage cleanly, preserving trace <0.1% shares."""
    if percentage < 0.1:
        return "<0.1%"
    return f"{percentage:.1f}%"


def format_byte_size(bytes_count: int) -> str:
    """Format byte volume as deterministic B / KB / MB units."""
    val = max(0, int(bytes_count))
    if val >= 1024 * 1024:
        return f"{val / (1024 * 1024):.1f} MB"
    if val >= 1024:
        return f"{val / 1024:.1f} KB"
    return f"{val} B"


def compute_activity_rank(stats: Stats) -> ActivityRank:
    """Compute a deterministic activity grade and circular ring ratio from live stats."""
    score = (
        stats.commits * 2
        + stats.prs * 8
        + stats.issues * 4
        + stats.reviews * 5
        + stats.stars * 6
        + stats.contributions
        + stats.longest_streak * 3
    )

    if score >= 1200:
        grade, progress = "S", 0.96
    elif score >= 650:
        grade, progress = "A+", 0.88
    elif score >= 320:
        grade, progress = "A", 0.78
    elif score >= 160:
        grade, progress = "B+", 0.66
    elif score >= 60:
        grade, progress = "B", 0.52
    else:
        grade, progress = "C", 0.34

    return ActivityRank(grade=grade, score=score, progress=progress)
