"""Pure calendar heatmap grid derivation for 365-day GitHub contribution activity."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ..model import ContributionDay

MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


@dataclass(frozen=True)
class HeatmapCell:
    col: int
    row: int
    date: str
    count: int
    level: int


@dataclass(frozen=True)
class HeatmapGrid:
    weeks: int
    cells: tuple[HeatmapCell, ...]
    month_labels: tuple[tuple[int, str], ...]
    total_contributions: int
    active_days: int
    peak_day_count: int
    peak_day_date: str
    recent_30d_contributions: int


def _intensity_level(count: int, max_count: int) -> int:
    if count <= 0:
        return 0
    if max_count <= 4:
        return min(4, count)
    ratio = count / max_count
    if ratio <= 0.25:
        return 1
    if ratio <= 0.50:
        return 2
    if ratio <= 0.75:
        return 3
    return 4


def build_contribution_heatmap(
    calendar: tuple[ContributionDay, ...],
    *,
    max_weeks: int = 53,
) -> HeatmapGrid:
    """Arrange chronological contribution days into a weekly calendar heatmap grid."""
    if not calendar or max_weeks <= 0:
        return HeatmapGrid(
            weeks=0,
            cells=(),
            month_labels=(),
            total_contributions=0,
            active_days=0,
            peak_day_count=0,
            peak_day_date="",
            recent_30d_contributions=0,
        )

    ordered = sorted(calendar, key=lambda d: d.date)
    weeks_raw: list[list[tuple[int, int, str]]] = []
    cur_week: list[tuple[int, int, str]] = []

    for day in ordered:
        try:
            wd = date.fromisoformat(day.date).weekday()  # Mon=0 .. Sun=6
        except ValueError:
            wd = 0
        if wd == 0 and cur_week:
            weeks_raw.append(cur_week)
            cur_week = []
        cur_week.append((wd, int(day.count), day.date))
    if cur_week:
        weeks_raw.append(cur_week)

    weeks_trimmed = weeks_raw[-max_weeks:]
    visible_days = [entry for wk in weeks_trimmed for entry in wk]
    max_count = max((cnt for _, cnt, _ in visible_days), default=0)

    cells: list[HeatmapCell] = []
    month_labels: list[tuple[int, str]] = []
    last_month = -1
    last_label_col = -99

    for col, wk in enumerate(weeks_trimmed):
        if wk:
            try:
                m = date.fromisoformat(wk[0][2]).month
            except ValueError:
                m = -1
            if m > 0 and m != last_month:
                last_month = m
                # Keep at least 3 columns between adjacent month labels to prevent overlap
                if col - last_label_col >= 3:
                    month_labels.append((col, MONTH_ABBR[m - 1]))
                    last_label_col = col
        for wd, cnt, dt in wk:
            cells.append(
                HeatmapCell(
                    col=col,
                    row=wd,
                    date=dt,
                    count=cnt,
                    level=_intensity_level(cnt, max_count),
                )
            )

    total_contribs = sum(d.count for d in ordered)
    active_days = sum(1 for d in ordered if d.count > 0)
    recent_30d = sum(d.count for d in ordered[-30:])

    peak_day_count = 0
    peak_day_date = ""
    for d in ordered:
        if d.count > peak_day_count:
            peak_day_count = d.count
            peak_day_date = d.date

    return HeatmapGrid(
        weeks=len(weeks_trimmed),
        cells=tuple(cells),
        month_labels=tuple(month_labels),
        total_contributions=total_contribs,
        active_days=active_days,
        peak_day_count=peak_day_count,
        peak_day_date=peak_day_date,
        recent_30d_contributions=recent_30d,
    )
