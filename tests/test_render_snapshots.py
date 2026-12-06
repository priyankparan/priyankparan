"""End-to-end deterministic build, SVG validation, and monochrome README snapshot tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from profile_os.cli import build_all
from profile_os.config import find_repo_root, load_config, load_theme
from profile_os.normalize import normalize_profile
from profile_os.render.cards import (
    render_activity_graph_card,
    render_header_card,
    render_snake_card,
    render_stats_card,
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

    def test_all_four_profile_cards_pass_validation_in_dark_and_light(self) -> None:
        builders = {
            "header": lambda v: render_header_card(self.profile, self.theme, variant=v),
            "stats": lambda v: render_stats_card(self.profile, self.theme, variant=v),
            "activity-graph": lambda v: render_activity_graph_card(self.profile, self.theme, variant=v),
            "snake": lambda v: render_snake_card(self.profile, self.theme, variant=v),
        }
        for name, fn in builders.items():
            for variant in ("dark", "light"):
                svg1 = fn(variant)
                svg2 = fn(variant)
                self.assertEqual(svg1, svg2, f"{name} ({variant}) is non-deterministic")
                res = validate_svg_content(svg1, f"{name}{'-light' if variant == 'light' else ''}")
                self.assertTrue(res.ok, f"{name} ({variant}) failed validation: {res.errors}")

    def test_readme_follows_monochrome_scholarly_field_notebook_guide(self) -> None:
        self.assertEqual(self.profile.projects, ())
        self.assertIsNone(self.profile.building)
        self.assertIsNone(self.profile.notes)
        md = render_readme(self.profile, self.theme, self.cfg, self.root)
        for marker in (
            "header.svg",
            "header-light.svg",
            "### I. A B S T R A C T",
            "### II. I N S T R U M E N T S",
            "### III. F I E L D",
            "stats.svg",
            "activity-graph.svg",
            "snake.svg",
        ):
            self.assertIn(marker, md)
        for forbidden in (
            "architecture.svg",
            "architecture-light.svg",
            "PocketNet",
            "C U R R E N T",
            "S P E C I M E N S",
            "I N &nbsp; P R O G R E S S",
            "| No. |",
            "N O T E S",
            "Contact:",
            "Study vault:",
            "LinkedIn",
            "mailto:",
            "languages.svg",
            "README.ja.md",
            "STATUS.md",
            "profile.json",
        ):
            self.assertNotIn(forbidden, md)

        stats_svg = render_stats_card(self.profile, self.theme, variant="dark")
        self.assertIn("FIELD METRICS &amp; STREAK", stats_svg)
        self.assertIn("active days in window", stats_svg)
        self.assertNotIn("EXP)", stats_svg)

    def test_future_in_progress_projects_render_clickable_links_without_completed_default(self) -> None:
        import copy

        cfg_with_projects = copy.deepcopy(self.cfg)
        cfg_with_projects["projects"] = {"source": "pinned", "max": 2, "hide": ["priyankparan"]}
        prof = normalize_profile(cfg_with_projects, build_test_raw_data("priyankparan"))
        self.assertTrue(len(prof.projects) > 0)
        md = render_readme(prof, self.theme, cfg_with_projects, self.root)
        self.assertIn("### II. I N &nbsp; P R O G R E S S", md)
        self.assertIn("### III. I N S T R U M E N T S", md)
        self.assertIn("### IV. F I E L D", md)
        self.assertIn("| In Progress |", md)
        self.assertIn("](https://github.com/priyankparan/", md)
        self.assertNotIn("| Complete |", md)

    def test_build_all_writes_only_minimal_profile_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "assets"
            validations, outputs, fast_fp, slow_fp = build_all(
                self.root,
                cfg=self.cfg,
                profile=self.profile,
                theme=self.theme,
                out_dir=out_dir,
                write_readme=False,
                write_status=True,
            )
            self.assertEqual(len(validations), 8)  # 4 cards x dark/light
            self.assertTrue(all(v.ok for v in validations))
            self.assertEqual(len(fast_fp), 64)
            self.assertEqual(len(slow_fp), 64)
            self.assertTrue((out_dir / "STATUS.json").exists())
            self.assertFalse((out_dir / "architecture.svg").exists())
            self.assertFalse((out_dir / "architecture-light.svg").exists())
            self.assertFalse((out_dir / "profile.json").exists())
            self.assertFalse((out_dir / "og.png").exists())
            self.assertFalse((out_dir / "resume.pdf").exists())

    def test_header_crt_effect_applies_in_dark_mode_and_omits_light_mode(self) -> None:
        dark_svg = render_header_card(self.profile, self.theme, variant="dark")
        dark_reduced_svg = render_header_card(self.profile, self.theme, variant="dark", motion="reduced")
        light_svg = render_header_card(self.profile, self.theme, variant="light")

        for marker in (
            'class="crt-screen"',
            'id="crt-scanlines"',
            'class="crt-scanlines"',
            ".crt-title{filter:drop-shadow(",
            "@keyframes crt-glow-flicker{",
            "animation:crt-glow-flicker 9s linear infinite",
            ".crt-title,.crt-text,.crt-accent{animation:none}",
            "rgba(57,255,20,",
            'fill="#ffffff"',
        ):
            self.assertIn(marker, dark_svg)

        self.assertIn('class="crt-screen"', dark_reduced_svg)
        self.assertNotIn("@keyframes crt-glow-flicker", dark_reduced_svg)

        for forbidden in (
            "crt-screen",
            "crt-scanlines",
            "crt-glow-flicker",
            "rgba(57,255,20,",
            "#39ff14",
        ):
            self.assertNotIn(forbidden, light_svg)

    def test_preview_renderer_escapes_unsafe_html_and_preserves_pictures(self) -> None:
        from profile_os.preview import render_markdown_to_html, render_preview_page

        md = render_readme(self.profile, self.theme, self.cfg, self.root) + "\n<script>alert(1)</script>\n"
        rendered = render_markdown_to_html(md)
        self.assertEqual(rendered.count('<div class="crt-screen-wrapper">'), 1)
        self.assertIn('<div class="crt-screen-wrapper"><figure class="card-figure"><img class="card-img" src="/assets/header.svg"', rendered)
        self.assertIn('data-dark="/assets/header.svg"', rendered)
        self.assertIn('data-light="/assets/header-light.svg"', rendered)
        self.assertIn('data-dark="/assets/snake.svg"', rendered)
        self.assertNotIn("<script>alert(1)</script>", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)

        page = render_preview_page(self.root, username="priyankparan")
        self.assertIn('html[data-mode="dark"] .crt-screen-wrapper::after', page)
        self.assertIn('html[data-mode="light"] .crt-screen-wrapper::after', page)


if __name__ == "__main__":
    unittest.main()
