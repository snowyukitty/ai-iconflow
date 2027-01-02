# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""The pixel half of IconFlow's own mark must be the mark's real 16px icon."""
from __future__ import annotations

import io
import os
import re
import unittest
from pathlib import Path

from PIL import Image

from iconflow import ladder

ROOT = Path(__file__).resolve().parents[1]
MASTER = (ROOT / "brand" / "master.svg").read_text(encoding="utf-8")
PROOF = ROOT / "website" / "assets" / "proof"
CELL, SEAM = 64, 8


def drawn_cells() -> dict[tuple[int, int], str]:
    """The colour of every cell painted in the pixel half, as (column, row)."""
    group = re.search(r'<g id="iconflow-pixels"[^>]*>(.*?)</g>', MASTER, re.S).group(1)
    painted = {}
    for colour, path in re.findall(r'<path fill="(#[0-9A-F]{6})" d="([^"]+)"/>', group):
        runs = re.findall(r"M(\d+) (\d+)h(\d+)v(\d+)h-\d+z", path)
        assert "".join(f"M{x} {y}h{w}v{h}h-{w}z" for x, y, w, h in runs) == path
        for x, y, width, height in (map(int, run) for run in runs):
            assert height == CELL and not (x % CELL or y % CELL or width % CELL)
            painted.update({(x // CELL + i, y // CELL): colour for i in range(width // CELL)})
    return painted


def right_half(png: bytes) -> dict[tuple[int, int], str]:
    """The same cells read from a render, at the middle of each one."""
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    step = image.width / 16
    seen = {}
    for row in range(16):
        for column in range(SEAM, 16):
            red, green, blue, alpha = image.getpixel((int((column + .5) * step), int((row + .5) * step)))
            if alpha:
                assert alpha == 255
                seen[column, row] = f"#{red:02X}{green:02X}{blue:02X}"
    return seen


class PixelHalfTests(unittest.TestCase):
    def test_the_pixel_half_is_whole_cells_right_of_the_seam(self):
        cells = drawn_cells()
        self.assertTrue(all(SEAM <= x < 16 and 0 <= y < 16 for x, y in cells))
        self.assertIn('<g id="iconflow-pixels" data-lod="glyph mark plate">', MASTER)
        self.assertEqual(ladder.source_rungs(MASTER), frozenset(ladder.RUNGS))

    def test_every_shipped_size_keeps_the_16px_half(self):
        cells = drawn_cells()
        for size in (16, 32, 48, 64, 128, 256):
            self.assertEqual(right_half((PROOF / f"icon-{size}.png").read_bytes()), cells, size)

    def test_both_halves_match_at_16px(self):
        """Left of the seam the face is the same cells, apart from the light and the soft edge."""
        image = Image.open(PROOF / "icon-16.png").convert("RGB")
        face = {"#24123F", "#FFF3E0", "#FF3D77", "#FF9DB8"}
        for (x, y), colour in drawn_cells().items():
            if colour in face and (15 - x, y) != (3, 7):
                self.assertEqual("#%02X%02X%02X" % image.getpixel((15 - x, y)), colour, (x, y))
        self.assertEqual(image.getpixel((3, 7)), (255, 255, 255))

    @unittest.skipUnless(os.environ.get("ICONFLOW_BROWSER_TESTS") == "1", "needs Chromium")
    def test_a_fresh_render_agrees(self):
        from iconflow.rasterize import Rasterizer
        with Rasterizer() as rasterizer:
            for rung, size in (("glyph", 16), ("mark", 64), ("plate", 512)):
                png = rasterizer.render(ladder.reduce_svg(MASTER, rung), size)
                self.assertEqual(right_half(png), drawn_cells(), rung)


if __name__ == "__main__":
    unittest.main()
