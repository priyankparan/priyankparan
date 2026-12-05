"""Tests for derived skills, streaks, level calculation, and activity timeline."""

from __future__ import annotations

import unittest

from profile_os.derive.skills import derive_skills
from profile_os.derive.streaks import compute_streaks_and_level
from profile_os.model import ContributionDay, Repo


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

    def test_hybrid_and_derived_skills(self) -> None:
        repos = [
            Repo(
                name="System-Scripts",
                full_name="priyankparan/System-Scripts",
                description="",
                url="https://github.com/priyankparan/System-Scripts",
                stars=1,
                forks=0,
                primary_language="Shell",
                primary_language_color="#89e051",
                pushed_at="2026-12-01T00:00:00Z",
                topics=("arch-linux", "linux", "sysadmin"),
            )
        ]
        cfg = {
            "mode": "hybrid",
            "overrides": {"ANALOG": 86},
            "evidence": {
                "ANALOG": {"languages": [], "topics": ["analog"]},
                "LINUX": {"languages": ["Shell"], "topics": ["arch-linux", "linux"]},
            },
        }
        skills = derive_skills(cfg, {"Shell": 30000, "Python": 10000}, repos, 300)
        by_name = {s.name: s for s in skills}
        self.assertEqual(by_name["ANALOG"].score, 86)
        self.assertEqual(by_name["ANALOG"].source, "hybrid")
        self.assertEqual(by_name["LINUX"].source, "derived")
        self.assertGreaterEqual(by_name["LINUX"].score, 70)
        self.assertLessEqual(by_name["LINUX"].score, 98)


if __name__ == "__main__":
    unittest.main()
