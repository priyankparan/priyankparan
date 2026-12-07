"""End-to-end deterministic build, SVG validation, and monochrome README snapshot tests."""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from profile_os.cli import build_all
from profile_os.config import find_repo_root, load_config, load_theme
from profile_os.normalize import normalize_profile
from profile_os.render.cards import (
    render_activity_graph_card,
    render_featured_repos_card,
    render_github_stats_card,
    render_header_card,
    render_heatmap_card,
    render_languages_d3_card,
    render_recent_activity_card,
    render_skills_card,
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

    def test_all_nine_profile_cards_pass_validation_in_dark_and_light(self) -> None:
        builders = {
            "header": lambda v: render_header_card(self.profile, self.theme, variant=v),
            "featured-repos": lambda v: render_featured_repos_card(self.profile, self.theme, variant=v),
            "github-stats": lambda v: render_github_stats_card(self.profile, self.theme, variant=v),
            "languages-d3": lambda v: render_languages_d3_card(self.profile, self.theme, variant=v),
            "heatmap": lambda v: render_heatmap_card(self.profile, self.theme, variant=v),
            "stats": lambda v: render_stats_card(self.profile, self.theme, variant=v),
            "activity-graph": lambda v: render_activity_graph_card(self.profile, self.theme, variant=v),
            "recent-activity": lambda v: render_recent_activity_card(self.profile, self.theme, variant=v),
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
        self.assertGreater(len(self.profile.projects), 0)
        self.assertGreater(len(self.profile.recent_commits), 0)
        self.assertIsNone(self.profile.building)
        self.assertIsNone(self.profile.notes)
        md = render_readme(self.profile, self.theme, self.cfg, self.root)
        for marker in (
            "header.svg",
            "header-light.svg",
            "### I. A B S T R A C T",
            "### II. D O M A I N S",
            "### III. F E A T U R E D",
            "### IV. F I E L D",
            "### V. T O O L C H A I N",
            "featured-repos.svg",
            "featured-repos-light.svg",
            "github-stats.svg",
            "github-stats-light.svg",
            "languages-d3.svg",
            "languages-d3-light.svg",
            "heatmap.svg",
            "heatmap-light.svg",
            "stats.svg",
            "activity-graph.svg",
            "recent-activity.svg",
            "recent-activity-light.svg",
            "skills.svg",
            "skills-light.svg",
            "**Now:**",
            "[GitHub (@priyankparan)](https://github.com/priyankparan)",
            "[Repositories](https://github.com/priyankparan?tab=repositories)",
            "[Collaborate](https://github.com/priyankparan/priyankparan/issues/new)",
        ):
            self.assertIn(marker, md)
        self.assertIn('<p align="center">\n<picture>\n  <source media="(prefers-color-scheme: light)" srcset="./assets/github-stats-light.svg">', md)
        self.assertIn('alt="priyankparan monochrome GitHub Readme Stats showing commits, PRs, issues, stars, and activity grade" width="424"', md)
        self.assertIn('alt="priyankparan monochrome D3 programming language percentage distribution across repositories" width="424"', md)
        self.assertLess(md.index("./assets/featured-repos.svg"), md.index("./assets/github-stats.svg"))
        self.assertLess(md.index("./assets/github-stats.svg"), md.index("./assets/languages-d3.svg"))
        self.assertLess(md.index("./assets/languages-d3.svg"), md.index("./assets/heatmap.svg"))
        self.assertLess(md.index("./assets/heatmap.svg"), md.index("./assets/stats.svg"))
        self.assertLess(md.index("./assets/activity-graph.svg"), md.index("./assets/recent-activity.svg"))
        self.assertLess(md.index("./assets/recent-activity.svg"), md.index("./assets/skills.svg"))
        self.assertLess(md.index("./assets/skills.svg"), md.index("**Now:**"))
        for forbidden in (
            "architecture.svg",
            "architecture-light.svg",
            "snake.svg",
            "snake-light.svg",
            "C U R R E N T",
            "S P E C I M E N S",
            "N O T E S",
            "Study vault:",
            "languages.svg",
            "README.ja.md",
            "STATUS.md",
            "profile.json",
        ):
            self.assertNotIn(forbidden, md)

        stats_svg = render_stats_card(self.profile, self.theme, variant="dark")
        for marker in ("STREAK &amp; CODING RHYTHM", "CURRENT STREAK", "LONGEST STREAK", "ACTIVE PACE", "PEAK WEEKDAY", "WEEKDAY CADENCE"):
            self.assertIn(marker, stats_svg)
        for dup in ("REPOSITORIES", "PRs ·", "EXP)"):
            self.assertNotIn(dup, stats_svg)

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

        repos_svg = render_featured_repos_card(self.profile, self.theme, variant="dark")
        self.assertTrue(validate_svg_content(repos_svg, "featured-repos").ok)
        for marker in ("FEATURED REPOSITORIES", "System-Scripts", "PocketNet"):
            self.assertIn(marker, repos_svg)

        log_svg = render_recent_activity_card(self.profile, self.theme, variant="dark")
        self.assertTrue(validate_svg_content(log_svg, "recent-activity").ok)
        for marker in ("RECENT FIELD LOG", "abc1234", "PocketNet", "System-Scripts", "2026-12-05"):
            self.assertIn(marker, log_svg)

        skills_svg = render_skills_card(self.profile, self.theme, variant="dark")
        self.assertTrue(validate_svg_content(skills_svg, "skills").ok)
        self.assertIn('height="242"', skills_svg)
        for marker in ("PRIMARY LANGUAGES &amp; TOOLS", "Python", "Bash", "Verilog", "KiCad", "ESP32", "Octave"):
            self.assertIn(marker, skills_svg)

    def test_empty_data_states_render_valid_svgs(self) -> None:
        raw_empty = build_test_raw_data("priyankparan")
        raw_empty["languages"] = {}
        raw_empty["commits"] = []
        raw_empty["graphql"]["contributionsCollection"]["contributionCalendar"]["weeks"] = []
        raw_empty["graphql"]["contributionsCollection"]["contributionCalendar"]["totalContributions"] = 0
        cfg_no_proj = copy.deepcopy(self.cfg)
        cfg_no_proj["projects"] = {"source": "none", "max": 0, "hide": ["priyankparan"]}
        prof = normalize_profile(cfg_no_proj, raw_empty)

        self.assertTrue(validate_svg_content(render_github_stats_card(prof, self.theme, variant="light"), "github-stats-light").ok)
        d3_empty_svg = render_languages_d3_card(prof, self.theme, variant="light")
        self.assertTrue(validate_svg_content(d3_empty_svg, "languages-d3-light").ok)
        self.assertIn("No public repository language metrics available yet.", d3_empty_svg)

        empty_hm = render_heatmap_card(prof, self.theme, variant="light")
        self.assertTrue(validate_svg_content(empty_hm, "heatmap-light").ok)
        self.assertIn("No public contribution calendar data available yet.", empty_hm)

        empty_repos = render_featured_repos_card(prof, self.theme, variant="light")
        self.assertTrue(validate_svg_content(empty_repos, "featured-repos-light").ok)
        self.assertIn("No public featured repositories available yet.", empty_repos)

        empty_log = render_recent_activity_card(prof, self.theme, variant="light")
        self.assertTrue(validate_svg_content(empty_log, "recent-activity-light").ok)
        self.assertIn("No recent public commit entries available yet.", empty_log)

        raw_trace = build_test_raw_data("priyankparan")
        raw_trace["languages"] = {"Python": 50000, "C++": 10}
        prof_trace = normalize_profile(self.cfg, raw_trace)
        d3_svg = render_languages_d3_card(prof_trace, self.theme, variant="dark")
        self.assertTrue(validate_svg_content(d3_svg, "languages-d3").ok)
        for marker in ("LANGUAGE DISTRIBUTION", "D3 SHARE RING", "PERCENTAGE DISTRIBUTION", "Python", "C++", "&lt;0.1%", "10 B"):
            self.assertIn(marker, d3_svg)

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

    def test_optional_contact_links_render_when_configured(self) -> None:
        cfg_links = copy.deepcopy(self.cfg)
        cfg_links["links"] = {
            "email": "priyank@example.com",
            "website": "https://priyank.dev",
            "linkedin": "https://linkedin.com/in/priyank",
        }
        prof = normalize_profile(cfg_links, build_test_raw_data("priyankparan"))
        md = render_readme(prof, self.theme, cfg_links, self.root)
        self.assertIn("[Website](https://priyank.dev)", md)
        self.assertIn("[LinkedIn](https://linkedin.com/in/priyank)", md)
        self.assertIn("[Email](mailto:priyank@example.com)", md)

    def test_build_all_writes_only_active_profile_outputs(self) -> None:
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
            self.assertEqual(len(validations), 18)  # 9 cards x dark/light
            self.assertTrue(all(v.ok for v in validations))
            self.assertEqual(len(fast_fp), 64)
            self.assertEqual(len(slow_fp), 64)
            for name in (
                "header",
                "featured-repos",
                "github-stats",
                "languages-d3",
                "heatmap",
                "stats",
                "activity-graph",
                "recent-activity",
                "skills",
            ):
                self.assertTrue((out_dir / f"{name}.svg").exists(), f"Missing {name}.svg")
                self.assertTrue((out_dir / f"{name}-light.svg").exists(), f"Missing {name}-light.svg")
            self.assertTrue((out_dir / "STATUS.json").exists())
            self.assertFalse((out_dir / "snake.svg").exists())
            self.assertFalse((out_dir / "architecture.svg").exists())
            self.assertFalse((out_dir / "profile.json").exists())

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

        for green_token in ("crt-glow-flicker", "rgba(57,255,20,", "#39ff14", "drop-shadow("):
            self.assertNotIn(green_token, dark_svg)
            self.assertNotIn(green_token, dark_reduced_svg)
            self.assertNotIn(green_token, light_svg)

        for forbidden in ("crt-screen", "crt-scanlines"):
            self.assertNotIn(forbidden, light_svg)

    def test_preview_renderer_escapes_unsafe_html_and_preserves_pictures(self) -> None:
        from profile_os.preview import render_markdown_to_html, render_preview_page

        md = render_readme(self.profile, self.theme, self.cfg, self.root) + "\n<script>alert(1)</script>\n"
        rendered = render_markdown_to_html(md)
        self.assertEqual(rendered.count('<div class="crt-screen-wrapper">'), 1)
        self.assertIn('<div class="metrics-pair-grid">', rendered)
        self.assertIn('<div class="center-block">', rendered)
        self.assertIn('data-dark="/assets/featured-repos.svg"', rendered)
        self.assertIn('data-dark="/assets/recent-activity.svg"', rendered)
        self.assertIn('data-dark="/assets/skills.svg"', rendered)
        self.assertIn('data-light="/assets/skills-light.svg"', rendered)
        self.assertIn("<strong>Now:</strong>", rendered)
        self.assertNotIn("<script>alert(1)</script>", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)

        page = render_preview_page(self.root, username="priyankparan")
        self.assertIn(".metrics-pair-grid", page)
        self.assertIn(".center-block", page)
        self.assertIn("d3-lang-tooltip", page)
        self.assertIn("@keyframes cardFigureEnter", page)
        self.assertIn("@keyframes d3RowEnter", page)
        self.assertIn("/vendor/d3.min.js", page)
        self.assertNotIn("live-github-section", page)
        self.assertNotIn("/api/github-live", page)
        self.assertNotIn("57, 255, 20", page)
        self.assertNotIn("&lt;0.1%", page)

    def test_stats_and_skills_cards_include_keyframe_entry_animations_and_respect_reduced_motion(self) -> None:
        gh_auto = render_github_stats_card(self.profile, self.theme, variant="dark")
        gh_reduced = render_github_stats_card(self.profile, self.theme, variant="dark", motion="reduced")
        self.assertIn("@keyframes statRowEnter", gh_auto)
        self.assertIn('class="stat-row stat-row-0"', gh_auto)
        self.assertIn('class="stat-grade"', gh_auto)
        self.assertIn('class="stat-col stat-col-0"', gh_auto)
        self.assertIn("prefers-reduced-motion: reduce", gh_auto)
        self.assertNotIn("@keyframes statRowEnter", gh_reduced)

        stats_auto = render_stats_card(self.profile, self.theme, variant="light")
        stats_reduced = render_stats_card(self.profile, self.theme, variant="light", motion="reduced")
        self.assertIn("@keyframes rhythmEnter", stats_auto)
        self.assertIn('class="rhythm-stat rhythm-stat-0"', stats_auto)
        self.assertIn('class="rhythm-bar rhythm-bar-0"', stats_auto)
        self.assertIn("prefers-reduced-motion: reduce", stats_auto)
        self.assertNotIn("@keyframes rhythmEnter", stats_reduced)

        skills_auto = render_skills_card(self.profile, self.theme, variant="dark")
        skills_reduced = render_skills_card(self.profile, self.theme, variant="dark", motion="reduced")
        self.assertIn("@keyframes skillBadgeEnter", skills_auto)
        self.assertIn('class="skill-row skill-row-0"', skills_auto)
        self.assertIn('class="skill-badge skill-badge-0"', skills_auto)
        self.assertIn("prefers-reduced-motion: reduce", skills_auto)
        self.assertNotIn("@keyframes skillBadgeEnter", skills_reduced)


if __name__ == "__main__":
    unittest.main()
