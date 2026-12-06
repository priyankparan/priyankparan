"""Tests for contribution streak and profile level derivation."""

from __future__ import annotations

import unittest

from profile_os.derive.github_stats import compute_activity_rank, compute_top_languages
from profile_os.derive.heatmap import build_contribution_heatmap
from profile_os.derive.streaks import compute_streaks_and_level
from profile_os.model import ContributionDay, Stats


class TestDeriveMetrics(unittest.TestCase):
    def test_streak_and_level_math(self) -> None:
        days = [
            ContributionDay("2026-12-01", 2, 2),
            ContributionDay("2026-12-02", 4, 3),
            ContributionDay("2026-12-03", 0, 4),
            ContributionDay("2026-12-04", 3, 5),
            ContributionDay("2026-12-05", 0, 6),  # today empty should not break yesterday's streak
        ]
        res = compute_streaks_and_level(days, total_contributions=105, exp_per_level=25)
        self.assertEqual(res["current_streak"], 1)
        self.assertEqual(res["longest_streak"], 2)
        self.assertEqual(res["level"], 5)
        self.assertEqual(res["exp_in_level"], 5)

    def test_top_languages_ranking_grouping_and_empty(self) -> None:
        self.assertEqual(compute_top_languages({}), ())
        self.assertEqual(compute_top_languages({"Python": 0, "C": -5}), ())

        shares = compute_top_languages(
            {
                "Python": 5000,
                "C": 2500,
                "Verilog": 1000,
                "Shell": 700,
                "HTML": 500,
                "CSS": 200,
                "Makefile": 100,
            },
            max_items=5,
        )
        self.assertEqual(len(shares), 6)
        self.assertEqual([s.name for s in shares], ["Python", "C", "Verilog", "Shell", "HTML", "Other"])
        self.assertEqual(shares[0].percentage, 50.0)
        self.assertEqual(shares[-1].percentage, 3.0)

    def test_activity_rank_scaling(self) -> None:
        low = Stats(
            contributions=10, commits=5, prs=0, issues=0, reviews=0,
            repos=1, own_repos=1, stars=0, followers=0, current_streak=1,
            longest_streak=1, level=1, exp_in_level=10, exp_per_level=25,
            weekday_totals=(0, 0, 0, 0, 0, 0, 0), languages={}, calendar=(),
        )
        high = Stats(
            contributions=600, commits=450, prs=30, issues=12, reviews=10,
            repos=8, own_repos=8, stars=20, followers=15, current_streak=14,
            longest_streak=30, level=25, exp_in_level=0, exp_per_level=25,
            weekday_totals=(0, 0, 0, 0, 0, 0, 0), languages={}, calendar=(),
        )
        r_low = compute_activity_rank(low)
        r_high = compute_activity_rank(high)
        self.assertEqual(r_low.grade, "C")
        self.assertEqual(r_high.grade, "S")
        self.assertGreater(r_high.progress, r_low.progress)

    def test_contribution_heatmap_grid_and_recent_totals(self) -> None:
        empty = build_contribution_heatmap(())
        self.assertEqual(empty.weeks, 0)
        self.assertEqual(empty.cells, ())
        self.assertEqual(empty.total_contributions, 0)

        days = tuple(
            ContributionDay(
                date=f"2026-11-{d:02d}",
                count=8 if d == 20 else (2 if d % 3 == 0 else 0),
                weekday=0,
            )
            for d in range(1, 31)
        )
        grid = build_contribution_heatmap(days, max_weeks=53)
        self.assertGreaterEqual(grid.weeks, 4)
        self.assertEqual(len(grid.cells), 30)
        self.assertEqual(grid.peak_day_count, 8)
        self.assertEqual(grid.peak_day_date, "2026-11-20")
        self.assertEqual(grid.recent_30d_contributions, grid.total_contributions)
        peak_cell = next(c for c in grid.cells if c.date == "2026-11-20")
        self.assertEqual(peak_cell.level, 4)


if __name__ == "__main__":
    unittest.main()
