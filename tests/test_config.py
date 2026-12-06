"""Tests for profile.yml loading, JSON Schema validation, and monochrome theme loading."""

from __future__ import annotations

import copy
import unittest
from pathlib import Path

from profile_os.config import (
    find_repo_root,
    list_themes,
    load_config,
    load_schema,
    load_theme,
    validate_against_schema,
    validate_semantic_rules,
)


class TestConfigValidation(unittest.TestCase):
    def setUp(self) -> None:
        self.root = find_repo_root(Path(__file__).resolve().parent)
        self.cfg = load_config(self.root)
        self.schema = load_schema(self.root)

    def test_profile_yml_is_valid(self) -> None:
        self.assertEqual(self.cfg["version"], 1)
        self.assertEqual(self.cfg["identity"]["username"], "priyankparan")
        self.assertEqual(validate_against_schema(self.cfg, self.schema), [])
        self.assertEqual(validate_semantic_rules(self.cfg, self.root), [])

    def test_unknown_top_level_key_rejected(self) -> None:
        bad = copy.deepcopy(self.cfg)
        bad["typo_key"] = True
        errs = validate_against_schema(bad, self.schema)
        self.assertTrue(any("typo_key" in e for e in errs))

    def test_window_days_out_of_range_rejected(self) -> None:
        bad = copy.deepcopy(self.cfg)
        bad["stats"]["window_days"] = 999
        errs = validate_against_schema(bad, self.schema)
        self.assertTrue(any("maximum 365" in e or "999" in e for e in errs))

    def test_missing_theme_rejected(self) -> None:
        bad = copy.deepcopy(self.cfg)
        bad["theme"]["name"] = "nonexistent-theme"
        errs = validate_semantic_rules(bad, self.root)
        self.assertTrue(any("nonexistent-theme" in e for e in errs))

    def test_monochrome_theme_loads_with_dark_and_light(self) -> None:
        names = list_themes(self.root)
        self.assertEqual(names, ["mono"])
        theme = load_theme(self.root, "mono", self.cfg.get("theme"))
        self.assertEqual(len(theme.dark.heat), 5)
        self.assertEqual(len(theme.light.heat), 5)

    def test_zero_repo_projects_config_is_valid(self) -> None:
        self.assertEqual(self.cfg["projects"]["source"], "none")
        self.assertEqual(self.cfg["projects"]["max"], 0)
        self.assertEqual(validate_against_schema(self.cfg, self.schema), [])


if __name__ == "__main__":
    unittest.main()
