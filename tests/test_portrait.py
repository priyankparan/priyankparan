"""Tests for all 4 SVG portrait pipeline modes (dot-matrix, ascii, pixel, duotone)."""

from __future__ import annotations

import unittest
from pathlib import Path

from profile_os.config import find_repo_root, load_config, load_theme
from profile_os.render.portrait import render_portrait_svg


class TestPortraitPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.root = find_repo_root(Path(__file__).resolve().parent)
        self.cfg = load_config(self.root)
        self.theme = load_theme(self.root, "retro-crt", self.cfg["theme"])

    def test_all_four_modes_render_valid_elements(self) -> None:
        dot = render_portrait_svg(self.root, self.cfg["portrait"], self.theme.dark, mode_override="dot-matrix")
        self.assertIn("<circle ", dot)

        asc = render_portrait_svg(self.root, self.cfg["portrait"], self.theme.dark, mode_override="ascii")
        self.assertIn("<text ", asc)

        pix = render_portrait_svg(self.root, self.cfg["portrait"], self.theme.dark, mode_override="pixel")
        self.assertIn("<rect ", pix)

        duo = render_portrait_svg(self.root, self.cfg["portrait"], self.theme.dark, mode_override="duotone")
        self.assertIn("<circle ", duo)
        self.assertNotEqual(dot, duo)


if __name__ == "__main__":
    unittest.main()
