"""Tests for contribution streak and profile level derivation."""

from __future__ import annotations

import unittest

from profile_os.derive.activity import compute_rhythm_summary, format_commit_date, select_recent_commits
from profile_os.derive.github_stats import (
    compute_activity_rank,
    compute_top_languages,
    format_byte_size,
    format_language_pct,
)
from profile_os.derive.heatmap import build_contribution_heatmap
from profile_os.derive.skills import extract_primary_skills
from profile_os.derive.streaks import compute_streaks_and_level
from profile_os.model import ContributionDay, FocusArea, GitHubStatus, Identity, Profile, RecentCommit, SkillGroup, Stats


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

    def test_language_percentage_and_byte_size_formatting(self) -> None:
        self.assertEqual(format_language_pct(0.0), "<0.1%")
        self.assertEqual(format_language_pct(0.04), "<0.1%")
        self.assertEqual(format_language_pct(88.1), "88.1%")
        self.assertEqual(format_byte_size(80), "80 B")
        self.assertEqual(format_byte_size(161666), "157.9 KB")
        self.assertEqual(format_byte_size(2 * 1024 * 1024), "2.0 MB")

    def test_extract_primary_skills_deduplicates_and_prioritizes_stack(self) -> None:
        st = Stats(
            contributions=10, commits=5, prs=0, issues=0, reviews=0,
            repos=2, own_repos=2, stars=0, followers=0, current_streak=1,
            longest_streak=1, level=1, exp_in_level=10, exp_per_level=25,
            weekday_totals=(0, 0, 0, 0, 0, 0, 0),
            languages={"Python": 9000, "Shell": 4000, "C++": 120},
            calendar=(),
        )
        prof = Profile(
            identity=Identity(
                username="priyankparan",
                display_name="Priyank",
                tagline="",
                role_class="",
                stack="C · Python · Verilog · Bash · KiCad",
                bio="",
                location="",
                website="",
                avatar_url="",
            ),
            about_short="",
            about_long="",
            status=GitHubStatus(),
            focus=(FocusArea("Hardware", ("KiCad", "ESP32")),),
            projects=(),
            stats=st,
            links={},
            skill_groups=(
                SkillGroup("Hardware", ("KiCad", "FPGA / Verilog", "ESP32", "analog and power electronics")),
                SkillGroup("Security", ("Linux hardening", "wireless/RF protocol security")),
            ),
        )
        badges = extract_primary_skills(prof, max_items=8)
        self.assertEqual(
            [b.label for b in badges],
            ["C", "Python", "Verilog", "Bash", "KiCad", "C++", "ESP32", "Linux"],
        )
        self.assertEqual([b.key for b in badges], ["c", "python", "verilog", "bash", "kicad", "cpp", "esp32", "linux"])
        self.assertEqual(extract_primary_skills(prof, max_items=0), ())

    def test_rhythm_summary_and_recent_commits_derivation(self) -> None:
        days = (
            ContributionDay("2026-12-01", 3, 2),
            ContributionDay("2026-12-02", 0, 3),
            ContributionDay("2026-12-03", 9, 4),
        )
        st = Stats(
            contributions=12, commits=10, prs=1, issues=1, reviews=0,
            repos=3, own_repos=3, stars=2, followers=1, current_streak=1,
            longest_streak=2, level=1, exp_in_level=12, exp_per_level=25,
            weekday_totals=(2, 3, 0, 9, 0, 0, 0), languages={}, calendar=days,
        )
        rhythm = compute_rhythm_summary(st)
        self.assertEqual(rhythm.active_days, 2)
        self.assertEqual(rhythm.recent_30d, 12)
        self.assertEqual(rhythm.avg_per_active_day, 6.0)
        self.assertEqual(rhythm.peak_day_count, 9)
        self.assertEqual(rhythm.peak_day_date, "2026-12-03")
        self.assertEqual(rhythm.peak_weekday_name, "Thursday")
        self.assertEqual(rhythm.peak_weekday_count, 9)

        self.assertEqual(format_commit_date("2026-12-03T18:30:00Z"), "2026-12-03")
        self.assertEqual(format_commit_date(""), "—")

        commits = (
            RecentCommit("PocketNet", "aaa1111", "Older commit", "2026-12-01T10:00:00Z", "https://github.com/u/PocketNet"),
            RecentCommit("System-Scripts", "bbb2222", "Latest commit", "2026-12-05T10:00:00Z", "https://github.com/u/System-Scripts"),
            RecentCommit("System-Scripts", "bbb2222", "Latest commit", "2026-12-05T10:00:00Z", "https://github.com/u/System-Scripts"),
        )
        selected = select_recent_commits(commits, max_items=5)
        self.assertEqual(len(selected), 2)
        self.assertEqual(selected[0].sha, "bbb2222")
        self.assertEqual(selected[1].sha, "aaa1111")


if __name__ == "__main__":
    unittest.main()
