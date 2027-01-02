# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""The block in IconFlow's own mark must hold the mark's real 16px icon."""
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
CELL, LEFT, TOP = 16, 320, 752


def drawn_cells() -> set[tuple[int, int]]:
    """Every 16-unit cell painted inside the block, as (column, row)."""
    group = re.search(r'<g id="iconflow-signature">(.*?)</g>', MASTER, re.S).group(1)
    cells = set()
    for x, y, width, height in re.findall(r"M(\d+) (\d+)h(\d+)v(\d+)h-\d+z", group):
        x, y, width, height = int(x), int(y), int(width), int(height)
        assert height == CELL and not (x - LEFT) % CELL and not (y - TOP) % CELL
        cells |= {((x - LEFT) // CELL + i, (y - TOP) // CELL) for i in range(width // CELL)}
    return cells


class BlockTests(unittest.TestCase):
    def test_a_blue_frame_holds_every_pale_cell(self):
        """Pale cells on the rim cut the block's edge on a white page."""
        self.assertIn('fill="#2F62E8" d="M304 736H592V1024H304Z"', MASTER)
        self.assertEqual((304 + CELL, 736 + CELL), (LEFT, TOP))
        self.assertTrue(all(0 <= x < 16 and 0 <= y < 16 for x, y in drawn_cells()))

    def test_the_block_is_whole_pixels_at_16_and_64(self):
        self.assertIn('id="iconflow-block" data-lod="glyph mark plate" fill="#2F62E8" d="M320 768H576V1024H320Z"',
                      MASTER)
        self.assertEqual(ladder.source_rungs(MASTER), frozenset(ladder.RUNGS))

    def test_the_shipped_16px_icon_is_what_the_block_shows(self):
        with Image.open(io.BytesIO((ROOT / "website/assets/proof/icon-16.png").read_bytes())) as image:
            alpha = image.convert("RGBA").getchannel("A")
            shipped = {(x, y) for y in range(16) for x in range(16) if alpha.getpixel((x, y)) >= 128}
        self.assertEqual(drawn_cells(), shipped)

    @unittest.skipUnless(os.environ.get("ICONFLOW_BROWSER_TESTS") == "1", "needs Chromium")
    def test_a_fresh_render_agrees(self):
        from iconflow.rasterize import Rasterizer
        with Rasterizer() as rasterizer:
            png = rasterizer.render(ladder.reduce_svg(MASTER, "glyph"), 16)
        alpha = Image.open(io.BytesIO(png)).convert("RGBA").getchannel("A")
        self.assertEqual(drawn_cells(), {(x, y) for y in range(16) for x in range(16)
                                         if alpha.getpixel((x, y)) >= 128})


if __name__ == "__main__":
    unittest.main()
