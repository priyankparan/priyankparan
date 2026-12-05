"""Unit tests for authentic public GitHub HTML parsing and commit activity derivation."""

from __future__ import annotations

import unittest

from profile_os.collectors.github_public import (
    parse_contributions_html,
    parse_pinned_repos_html,
    parse_profile_status_html,
)
from profile_os.derive.activity import build_activity_timeline
from profile_os.model import Repo


class TestPublicCollectorParsers(unittest.TestCase):
    def test_parse_contributions_html_exact_counts(self) -> None:
        sample_html = """
        <table>
          <tr>
            <td id="contribution-day-component-0-0" data-date="2026-12-03" data-level="2"></td>
            <tool-tip for="contribution-day-component-0-0">18 contributions on December 3rd.</tool-tip>
            <td id="contribution-day-component-0-1" data-date="2026-12-04" data-level="0"></td>
            <tool-tip for="contribution-day-component-0-1">No contributions on December 4th.</tool-tip>
            <td id="contribution-day-component-0-2" data-date="2026-12-05" data-level="1"></td>
            <tool-tip for="contribution-day-component-0-2">1 contribution on December 5th.</tool-tip>
          </tr>
        </table>
        """
        total, days = parse_contributions_html(sample_html)
        self.assertEqual(total, 19)
        self.assertEqual(len(days), 3)
        self.assertEqual(days[0]["date"], "2026-12-03")
        self.assertEqual(days[0]["contributionCount"], 18)
        self.assertEqual(days[1]["contributionCount"], 0)
        self.assertEqual(days[2]["contributionCount"], 1)

    def test_parse_pinned_repos_html(self) -> None:
        html = """
        <ol class="d-flex">
          <li><span class="repo">System-Scripts</span></li>
          <li><span class="repo">PocketNet</span></li>
          <li><span class="repo">System-Scripts</span></li>
        </ol>
        """
        self.assertEqual(parse_pinned_repos_html(html), ["System-Scripts", "PocketNet"])

    def test_parse_profile_status_html_present_and_absent(self) -> None:
        empty = parse_profile_status_html("<div>no status here</div>")
        self.assertEqual(empty["message"], "")

        present = parse_profile_status_html(
            '<div class="user-status-message-wrapper f6"><span>Compiling RTL</span></div>'
        )
        self.assertEqual(present["message"], "Compiling RTL")


class TestAuthenticActivityTimeline(unittest.TestCase):
    def test_uses_exact_commit_messages_without_synthetic_backfill(self) -> None:
        repos = [
            Repo(
                name="PocketNet",
                full_name="priyankparan/PocketNet",
                description="ESP32 Pocket Net hardware schematics and firmware",
                url="https://github.com/priyankparan/PocketNet",
                stars=0,
                forks=0,
                primary_language="Shell",
                primary_language_color="#89e051",
                pushed_at="2026-12-03T18:30:00Z",
            )
        ]
        commits = [
            {
                "repo": "priyankparan",
                "message": "New profile tryout",
                "date": "2026-12-05T07:05:00Z",
                "url": "https://github.com/priyankparan/priyankparan/commit/1",
            },
            {
                "repo": "PocketNet",
                "message": "rename to PocketNet",
                "date": "2026-12-03T18:00:00Z",
                "url": "https://github.com/priyankparan/PocketNet/commit/2",
            },
        ]
        # Bot PushEvent must be filtered out; no synthetic "Updated PocketNet" may appear
        events = [
            {
                "type": "PushEvent",
                "repo": {"name": "priyankparan/priyankparan"},
                "created_at": "2026-12-05T08:00:00Z",
                "payload": {"commits": [{"message": "update profile svgs"}]},
            }
        ]
        timeline = build_activity_timeline([], events, repos, commits=commits, max_items=8)
        self.assertEqual(len(timeline), 2)
        self.assertEqual(timeline[0].title, "New profile tryout")
        self.assertEqual(timeline[1].title, "rename to PocketNet")
        for item in timeline:
            self.assertNotIn("Updated PocketNet", item.title)


if __name__ == "__main__":
    unittest.main()
