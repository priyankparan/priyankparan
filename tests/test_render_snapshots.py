"""End-to-end deterministic build, SVG validation, and multi-surface snapshot tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from profile_os.cli import build_all
from profile_os.config import find_repo_root, load_config, load_theme
from profile_os.normalize import normalize_profile
from profile_os.render.cards import (
    render_architecture_card,
    render_heatmap_card,
    render_languages_card,
    render_profile_card,
    render_projects_card,
    render_stats_card,
    render_timeline_card,
)
from profile_os.render.readme import render_readme
from profile_os.validate import validate_svg_content
from tests.fixtures import build_test_raw_data


class TestRenderSnapshots(unittest.TestCase):
    def setUp(self) -> None:
        self.root = find_repo_root(Path(__file__).resolve().parent)
        self.cfg = load_config(self.root)
        self.theme = load_theme(self.root, self.cfg["theme"]["name"], self.cfg["theme"])
        self.profile = normalize_profile(self.cfg, build_test_raw_data("priyankparan"))

    def test_all_seven_cards_pass_validation_in_dark_and_light(self) -> None:
        builders = {
            "profile": lambda v: render_profile_card(self.profile, self.theme, self.cfg, self.root, variant=v),
            "architecture": lambda v: render_architecture_card(self.profile, self.theme, variant=v),
            "stats": lambda v: render_stats_card(self.profile, self.theme, variant=v),
            "languages": lambda v: render_languages_card(self.profile, self.theme, variant=v),
            "heatmap": lambda v: render_heatmap_card(self.profile, self.theme, variant=v),
            "projects": lambda v: render_projects_card(self.profile, self.theme, variant=v),
            "timeline": lambda v: render_timeline_card(self.profile, self.theme, variant=v),
        }
        for name, fn in builders.items():
            for variant in ("dark", "light"):
                svg1 = fn(variant)
                svg2 = fn(variant)
                self.assertEqual(svg1, svg2, f"{name} ({variant}) is non-deterministic")
                res = validate_svg_content(svg1, f"{name}{'-light' if variant == 'light' else ''}")
                self.assertTrue(res.ok, f"{name} ({variant}) failed validation: {res.errors}")

    def test_readme_follows_seven_section_electronics_security_guide(self) -> None:
        md = render_readme(self.profile, self.theme, self.cfg, self.root, lang="en")
        for heading in (
            "# Priyank | Electronics + Embedded Security",
            "## About",
            "## Currently building",
            "## Featured projects",
            "| Project | What it is | Domain | Stack | Status |",
            "## Skills",
            "## Notes",
            "## Contact",
        ):
            self.assertIn(heading, md)
        # Cut decorative stats/streak/heatmap clutter and dead placeholders from README
        self.assertNotIn("stats.svg", md)
        self.assertNotIn("heatmap.svg", md)
        self.assertNotIn("you@example.com", md)
        self.assertIn("architecture.svg", md)
        self.assertIn("languages.svg", md)

    def test_build_all_writes_valid_outputs_to_temp_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "assets"
            validations, outputs, fast_fp, slow_fp = build_all(
                self.root,
                cfg=self.cfg,
                profile=self.profile,
                theme=self.theme,
                out_dir=out_dir,
                write_readme=False,
                write_site=False,
                write_status=False,
            )
            self.assertEqual(len(validations), 14)  # 7 cards x dark/light
            self.assertTrue(all(v.ok for v in validations))
            self.assertEqual(len(fast_fp), 64)
            self.assertEqual(len(slow_fp), 64)
            self.assertTrue((out_dir / "profile.json").exists())
            self.assertTrue((out_dir / "og.png").exists())
            self.assertTrue((out_dir / "resume.pdf").exists())
            self.assertTrue((out_dir / "og.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertTrue((out_dir / "resume.pdf").read_bytes().startswith(b"%PDF-1.4"))


if __name__ == "__main__":
    unittest.main()
