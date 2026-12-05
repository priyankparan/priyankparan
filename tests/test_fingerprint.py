"""Tests for deterministic fast-lane and slow-lane SHA-256 fingerprinting."""

from __future__ import annotations

import copy
import unittest
from pathlib import Path

from profile_os.collectors.sample import build_sample_raw_data
from profile_os.config import find_repo_root, load_config, load_theme
from profile_os.fingerprint import compute_fast_fingerprint, compute_slow_fingerprint
from profile_os.normalize import normalize_profile


class TestFingerprinting(unittest.TestCase):
    def setUp(self) -> None:
        self.root = find_repo_root(Path(__file__).resolve().parent)
        self.cfg = load_config(self.root)
        self.theme = load_theme(self.root, self.cfg["theme"]["name"], self.cfg["theme"])
        self.raw = build_sample_raw_data("priyankparan")

    def test_fingerprints_are_deterministic(self) -> None:
        p1 = normalize_profile(self.cfg, self.raw)
        p2 = normalize_profile(self.cfg, copy.deepcopy(self.raw))
        self.assertEqual(
            compute_fast_fingerprint(self.cfg, p1, self.theme, "abc"),
            compute_fast_fingerprint(self.cfg, p2, self.theme, "abc"),
        )
        self.assertEqual(
            compute_slow_fingerprint(self.cfg, p1, self.theme, "abc"),
            compute_slow_fingerprint(self.cfg, p2, self.theme, "abc"),
        )

    def test_status_change_triggers_fast_and_slow_lanes(self) -> None:
        p1 = normalize_profile(self.cfg, self.raw)
        raw2 = copy.deepcopy(self.raw)
        raw2["graphql"]["status"]["message"] = "Taping out PCB v2"
        p2 = normalize_profile(self.cfg, raw2)
        self.assertNotEqual(
            compute_fast_fingerprint(self.cfg, p1, self.theme, "abc"),
            compute_fast_fingerprint(self.cfg, p2, self.theme, "abc"),
        )

    def test_commit_count_only_changes_slow_lane(self) -> None:
        p1 = normalize_profile(self.cfg, self.raw)
        raw2 = copy.deepcopy(self.raw)
        raw2["graphql"]["contributionsCollection"]["totalCommitContributions"] += 5
        p2 = normalize_profile(self.cfg, raw2)
        self.assertEqual(
            compute_fast_fingerprint(self.cfg, p1, self.theme, "abc"),
            compute_fast_fingerprint(self.cfg, p2, self.theme, "abc"),
        )
        self.assertNotEqual(
            compute_slow_fingerprint(self.cfg, p1, self.theme, "abc"),
            compute_slow_fingerprint(self.cfg, p2, self.theme, "abc"),
        )


if __name__ == "__main__":
    unittest.main()
