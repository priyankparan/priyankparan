"""Tests for contribution streak and profile level derivation."""

from __future__ import annotations

import unittest

from profile_os.derive.streaks import compute_streaks_and_level
from profile_os.model import ContributionDay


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


if __name__ == "__main__":
    unittest.main()
