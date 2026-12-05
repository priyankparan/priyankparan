"""Compute contribution streaks, weekday distribution, and LV/EXP progression."""

from __future__ import annotations

from ..model import ContributionDay


def compute_streaks_and_level(
    calendar: list[ContributionDay],
    total_contributions: int,
    exp_per_level: int = 25,
) -> dict[str, object]:
    ordered = sorted(calendar, key=lambda d: d.date)
    raw_weekday = [0] * 7
    for day in ordered:
        if 0 <= day.weekday <= 6:
            raw_weekday[day.weekday] += day.count

    weekday_totals = tuple(raw_weekday[i] for i in (1, 2, 3, 4, 5, 6, 0))

    cur = 0
    for idx, day in enumerate(reversed(ordered)):
        if day.count > 0:
            cur += 1
        elif idx == 0:
            continue
        else:
            break

    longest = 0
    run = 0
    for day in ordered:
        if day.count > 0:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0

    step = max(1, int(exp_per_level))
    level = 1 + max(0, total_contributions) // step
    exp_in_level = max(0, total_contributions) % step

    return {
        "current_streak": cur,
        "longest_streak": longest,
        "weekday_totals": weekday_totals,
        "level": level,
        "exp_in_level": exp_in_level,
        "exp_per_level": step,
    }
