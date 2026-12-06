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
    render_github_stats_card,
    render_header_card,
    render_heatmap_card,
    render_languages_d3_card,
    render_skills_card,
    render_snake_card,
    render_stats_card,
)
from profile_os.render.cards.languages_d3 import _python_d3_fallback, compute_d3_language_layout
from profile_os.render.readme import render_readme
from profile_os.validate import validate_svg_content
from tests.fixtures import build_test_raw_data


class TestRenderSnapshots(unittest.TestCase):
    def setUp(self) -> None:
        self.root = find_repo_root(Path(__file__).resolve().parent)
        self.cfg = load_config(self.root)
        self.theme = load_theme(self.root, self.cfg["theme"]["name"], self.cfg["theme"])
        self.profile = normalize_profile(self.cfg, build_test_raw_data("priyankparan"))

    def test_all_seven_profile_cards_pass_validation_in_dark_and_light(self) -> None:
        builders = {
            "header": lambda v: render_header_card(self.profile, self.theme, variant=v),
            "github-stats": lambda v: render_github_stats_card(self.profile, self.theme, variant=v),
            "languages-d3": lambda v: render_languages_d3_card(self.profile, self.theme, variant=v),
            "heatmap": lambda v: render_heatmap_card(self.profile, self.theme, variant=v),
            "stats": lambda v: render_stats_card(self.profile, self.theme, variant=v),
            "activity-graph": lambda v: render_activity_graph_card(self.profile, self.theme, variant=v),
            "snake": lambda v: render_snake_card(self.profile, self.theme, variant=v),
            "skills": lambda v: render_skills_card(self.profile, self.theme, variant=v),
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
            "### IV. T O O L C H A I N",
            "github-stats.svg",
            "github-stats-light.svg",
            "languages-d3.svg",
            "languages-d3-light.svg",
            "heatmap.svg",
            "heatmap-light.svg",
            "stats.svg",
            "activity-graph.svg",
            "snake.svg",
            "skills.svg",
            "skills-light.svg",
        ):
            self.assertIn(marker, md)
        self.assertIn('<p align="center">\n<picture>\n  <source media="(prefers-color-scheme: light)" srcset="./assets/github-stats-light.svg">', md)
        self.assertIn('alt="priyankparan monochrome GitHub Readme Stats showing commits, PRs, issues, stars, and activity grade" width="424"', md)
        self.assertIn('alt="priyankparan monochrome D3 programming language percentage distribution across repositories" width="424"', md)
        self.assertLess(md.index("./assets/github-stats.svg"), md.index("./assets/languages-d3.svg"))
        self.assertLess(md.index("./assets/languages-d3.svg"), md.index("./assets/heatmap.svg"))
        self.assertLess(md.index("./assets/heatmap.svg"), md.index("./assets/stats.svg"))
        self.assertLess(md.index("./assets/snake.svg"), md.index("./assets/skills.svg"))
        self.assertLess(md.index("### III. F I E L D"), md.index("### IV. T O O L C H A I N"))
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

        gh_stats_svg = render_github_stats_card(self.profile, self.theme, variant="dark")
        for marker in (
            "GITHUB README STATS",
            "Total Commits (365d):",
            "Total PRs:",
            "Total Issues:",
            "Total Stars:",
            "ACTIVITY GRADE",
            "PUBLIC REPOS",
            "CODE REVIEWS",
            "FOLLOWERS",
        ):
            self.assertIn(marker, gh_stats_svg)
        self.assertNotIn("TOP LANGUAGES USED", gh_stats_svg)

        skills_svg = render_skills_card(self.profile, self.theme, variant="dark")
        self.assertTrue(validate_svg_content(skills_svg, "skills").ok)
        for marker in ("PRIMARY LANGUAGES &amp; TOOLS", "Python", "Bash", "Verilog", "KiCad", "ESP32", "Linux"):
            self.assertIn(marker, skills_svg)

    def test_github_stats_handles_empty_languages_gracefully(self) -> None:
        raw_no_langs = build_test_raw_data("priyankparan")
        raw_no_langs["languages"] = {}
        prof = normalize_profile(self.cfg, raw_no_langs)
        svg = render_github_stats_card(prof, self.theme, variant="light")
        res = validate_svg_content(svg, "github-stats-light")
        self.assertTrue(res.ok, res.errors)

        raw_trace = build_test_raw_data("priyankparan")
        raw_trace["languages"] = {"Python": 50000, "C++": 10}
        prof_trace = normalize_profile(self.cfg, raw_trace)
        svg_trace = render_github_stats_card(prof_trace, self.theme, variant="dark")
        res_trace = validate_svg_content(svg_trace, "github-stats")
        self.assertTrue(res_trace.ok, res_trace.errors)

        d3_svg = render_languages_d3_card(prof_trace, self.theme, variant="dark")
        self.assertTrue(validate_svg_content(d3_svg, "languages-d3").ok)
        for marker in ("LANGUAGE DISTRIBUTION", "D3 SHARE RING", "PERCENTAGE DISTRIBUTION", "Python", "C++", "&lt;0.1%", "10 B"):
            self.assertIn(marker, d3_svg)

        d3_empty_svg = render_languages_d3_card(prof, self.theme, variant="light")
        self.assertTrue(validate_svg_content(d3_empty_svg, "languages-d3-light").ok)
        self.assertIn("No public repository language metrics available yet.", d3_empty_svg)

        spec = {
            "languages": [
                {"name": "Python", "bytes": 9000, "pct": 90.0, "pctLabel": "90.0%", "sizeLabel": "8.8 KB", "shade": "#ffffff"},
                {"name": "Shell", "bytes": 1000, "pct": 10.0, "pctLabel": "10.0%", "sizeLabel": "1000 B", "shade": "#cccccc"},
            ],
            "ring": {"innerRadius": 19, "outerRadius": 30, "padAngle": 0.035, "cornerRadius": 2.0},
            "bars": {"x": 128, "width": 180, "yTop": 182, "yBottom": 238},
        }
        d3_layout = compute_d3_language_layout(spec, repo_root=self.root)
        self.assertEqual(d3_layout["engine"], "d3")
        self.assertEqual(len(d3_layout["arcs"]), 2)
        self.assertEqual(len(d3_layout["bars"]), 2)
        self.assertEqual([t["value"] for t in d3_layout["ticks"]], [0, 25, 50, 75, 100])
        py_fallback = _python_d3_fallback(spec)
        self.assertEqual(len(py_fallback["arcs"]), 2)
        self.assertEqual(len(py_fallback["bars"]), 2)

        heatmap_svg = render_heatmap_card(self.profile, self.theme, variant="dark")
        for marker in (
            "CONTRIBUTION CALENDAR HEATMAP",
            "LAST 30D",
            "active days",
            "Peak:",
            "Less",
            "More",
        ):
            self.assertIn(marker, heatmap_svg)

        raw_empty_cal = build_test_raw_data("priyankparan")
        raw_empty_cal["graphql"]["contributionsCollection"]["contributionCalendar"]["weeks"] = []
        raw_empty_cal["graphql"]["contributionsCollection"]["contributionCalendar"]["totalContributions"] = 0
        prof_empty = normalize_profile(self.cfg, raw_empty_cal)
        empty_hm = render_heatmap_card(prof_empty, self.theme, variant="light")
        self.assertTrue(validate_svg_content(empty_hm, "heatmap-light").ok)
        self.assertIn("No public contribution calendar data available yet.", empty_hm)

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
            self.assertEqual(len(validations), 16)  # 8 cards x dark/light
            self.assertTrue(all(v.ok for v in validations))
            self.assertEqual(len(fast_fp), 64)
            self.assertEqual(len(slow_fp), 64)
            self.assertTrue((out_dir / "github-stats.svg").exists())
            self.assertTrue((out_dir / "github-stats-light.svg").exists())
            self.assertTrue((out_dir / "languages-d3.svg").exists())
            self.assertTrue((out_dir / "languages-d3-light.svg").exists())
            self.assertTrue((out_dir / "heatmap.svg").exists())
            self.assertTrue((out_dir / "heatmap-light.svg").exists())
            self.assertTrue((out_dir / "skills.svg").exists())
            self.assertTrue((out_dir / "skills-light.svg").exists())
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
            'fill="#ffffff"',
        ):
            self.assertIn(marker, dark_svg)

        self.assertIn('class="crt-screen"', dark_reduced_svg)

        for green_token in (
            "crt-glow-flicker",
            "rgba(57,255,20,",
            "#39ff14",
            "drop-shadow(",
        ):
            self.assertNotIn(green_token, dark_svg)
            self.assertNotIn(green_token, dark_reduced_svg)
            self.assertNotIn(green_token, light_svg)

        for forbidden in (
            "crt-screen",
            "crt-scanlines",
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
        self.assertIn('<div class="metrics-pair-grid">', rendered)
        self.assertIn('id="d3-lang-mount"', rendered)
        self.assertIn('data-dark="/assets/languages-d3.svg"', rendered)
        self.assertIn('data-dark="/assets/snake.svg"', rendered)
        self.assertIn('data-dark="/assets/skills.svg"', rendered)
        self.assertIn('data-light="/assets/skills-light.svg"', rendered)
        self.assertNotIn("<script>alert(1)</script>", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)

        page = render_preview_page(self.root, username="priyankparan")
        self.assertIn('html[data-mode="dark"] .crt-screen-wrapper::after', page)
        self.assertIn('html[data-mode="light"] .crt-screen-wrapper::after', page)
        self.assertIn(".metrics-pair-grid", page)
        self.assertIn("grid-template-columns: 1fr;", page)
        self.assertIn("d3-lang-tooltip", page)
        self.assertIn("exactPctText", page)
        self.assertIn('/vendor/d3.min.js', page)
        self.assertNotIn("57, 255, 20", page)
        self.assertNotIn('&lt;0.1%', page)


if __name__ == "__main__":
    unittest.main()
