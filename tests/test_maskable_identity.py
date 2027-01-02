# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""A linked maskable source must be the master's mark — read on its plate too.

A card master's figure is its card. The same mark composed full-bleed for a
launcher's crop has no card left, so 0.7 compared a card with a mark and
refused a correct maskable source. The check now also reads the mark drawn on
the plate; a different mark still fails.
"""
import io
import os
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from iconflow import qa

PAPER, GRAPHITE = (255, 244, 232, 255), (25, 26, 32, 255)
SIZE = qa._IDENTITY_SIZE


def _png(image):
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def _mark(draw, box, shape):
    left, top, right, bottom = box
    if shape == "blob":
        # A wide body with two ears: not a box, not symmetric.
        width, height = right - left, bottom - top
        draw.ellipse([left, top + height * 0.3, right, bottom], fill=PAPER)
        draw.ellipse([left + width * 0.15, top, left + width * 0.35, top + height * 0.5], fill=PAPER)
        draw.ellipse([left + width * 0.4, top, left + width * 0.6, top + height * 0.5], fill=PAPER)
    else:
        draw.rectangle([left, top + (bottom - top) * 0.4, right, top + (bottom - top) * 0.6], fill=PAPER)


def card_master(shape="blob"):
    """A graphite card with a large paper mark, flattened on a paper surround."""
    image = Image.new("RGBA", (SIZE, SIZE), PAPER)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([10, 10, SIZE - 11, SIZE - 11], radius=52, fill=GRAPHITE)
    _mark(draw, (40, 50, SIZE - 30, SIZE - 50), shape)
    return _png(image)


def full_bleed(shape="blob", scale=0.8):
    image = Image.new("RGBA", (SIZE, SIZE), GRAPHITE)
    draw = ImageDraw.Draw(image)
    inset = (1 - scale) / 2 * SIZE
    _mark(draw, (40 * scale + inset, 50 * scale + inset,
                 (SIZE - 30) * scale + inset, (SIZE - 50) * scale + inset), shape)
    return _png(image)


ORANGE, VIOLET, NIGHT, ROSE = (244, 98, 11, 255), (123, 77, 240, 255), (36, 18, 63, 255), (255, 61, 119, 255)


def two_tone(scale=1.0, *, face="eyes", left=ORANGE, right=VIOLET, ears=True, field=NIGHT):
    """A free-standing head in two mid tones: no light and dark half to split."""
    image = Image.new("RGBA", (SIZE, SIZE), field)
    draw = ImageDraw.Draw(image)
    inset = (1 - scale) / 2 * SIZE

    def at(*box):
        return [value * scale + inset for value in box]

    if ears:
        draw.polygon(at(10, 90, 10, 2, 100, 60), fill=left)
        draw.polygon(at(246, 90, 246, 2, 156, 60), fill=right)
    draw.rectangle(at(4, 56, 128, 240), fill=left)
    draw.rectangle(at(128, 56, 252, 240), fill=right)
    if face == "eyes":
        draw.rectangle(at(50, 100, 80, 150), fill=NIGHT)
        draw.rectangle(at(176, 100, 206, 150), fill=NIGHT)
        draw.rectangle(at(112, 190, 144, 226), fill=ROSE)
    elif face == "band":
        draw.rectangle(at(30, 130, 226, 190), fill=NIGHT)
    return _png(image)


class SamePictureTests(unittest.TestCase):
    def found(self, linked):
        return [f.code for f in qa.maskable_identity_findings(
            two_tone(), linked, source_label="maskable.svg")]

    def test_a_scaled_copy_in_two_mid_tones_is_the_same_mark(self):
        for scale in (0.8, 0.625, 0.5):
            self.assertEqual(self.found(two_tone(scale)), [])

    def test_another_face_or_colour_or_outline_is_not_the_same_picture(self):
        for other in (two_tone(0.625, face="band"), two_tone(0.625, left=VIOLET, right=ORANGE),
                      two_tone(0.625, left=VIOLET), two_tone(0.625, ears=False)):
            self.assertFalse(qa._same_picture(two_tone(), other))

    def test_field_cut_off_between_two_ears_is_still_field(self):
        def eared(scale):
            image = Image.new("RGBA", (SIZE, SIZE), NIGHT)
            draw = ImageDraw.Draw(image)
            inset = (1 - scale) / 2 * SIZE
            for box, fill in (((8, 0, 88, 120), ORANGE), ((168, 0, 248, 120), VIOLET),
                              ((8, 80, 128, 240), ORANGE), ((128, 80, 248, 240), VIOLET)):
                draw.rectangle([v * scale + inset for v in box], fill=fill)
            return _png(image)

        self.assertTrue(qa._same_picture(eared(1), eared(0.625)))

    def test_a_small_missing_or_swapped_detail_is_another_picture(self):
        """An outside reviewer passed a head without a face through the first version."""
        self.assertFalse(qa._same_picture(two_tone(), two_tone(0.625, face="none")))

        def badge(upright, scale=1.0):
            image = Image.new("RGBA", (SIZE, SIZE), PAPER)
            draw = ImageDraw.Draw(image)
            inset = (1 - scale) / 2 * SIZE
            bar = (118, 70, 138, 186) if upright else (70, 118, 186, 138)
            draw.ellipse([v * scale + inset for v in (8, 8, 248, 248)], fill=VIOLET)
            draw.rectangle([v * scale + inset for v in bar], fill=ORANGE)
            return _png(image)

        self.assertTrue(qa._same_picture(badge(True), badge(True, 0.625)))
        self.assertFalse(qa._same_picture(badge(True), badge(False, 0.625)))

    def test_a_dark_shape_is_not_every_dark_shape(self):
        def dark(shape):
            image = Image.new("RGBA", (SIZE, SIZE))
            draw = ImageDraw.Draw(image)
            if shape == "cross":
                draw.line([40, 40, 216, 216], fill=(0, 0, 0, 255), width=30)
                draw.line([216, 40, 40, 216], fill=(0, 0, 0, 255), width=30)
            else:
                draw.rectangle([32, 32, 224, 224], fill=(0, 0, 0, 255))
            return _png(image)

        self.assertTrue(qa._same_picture(dark("cross"), dark("cross")))
        self.assertFalse(qa._same_picture(dark("cross"), dark("square")))

    def test_a_mark_that_touches_all_four_edges_can_be_compared(self):
        def disc(inset):
            image = Image.new("RGBA", (SIZE, SIZE), NIGHT)
            draw = ImageDraw.Draw(image)
            box = [inset, inset, SIZE - 1 - inset, SIZE - 1 - inset]
            draw.pieslice(box, 90, 270, fill=ORANGE)
            draw.pieslice(box, 270, 90, fill=VIOLET)
            return _png(image)

        self.assertTrue(qa._same_picture(disc(0), disc(48)))

    def test_another_face_in_two_mid_tones_is_still_refused(self):
        self.assertEqual(self.found(two_tone(0.625, face="band")), ["maskable-drift"])

    def test_a_drawing_without_a_flat_field_has_no_picture_to_compare(self):
        image = Image.new("RGBA", (SIZE, SIZE), ORANGE)
        image.paste(VIOLET, (SIZE // 2, 0, SIZE, SIZE))
        self.assertFalse(qa._same_picture(_png(image), _png(image)))


@unittest.skipUnless(os.environ.get("ICONFLOW_BROWSER_TESTS") == "1", "needs Chromium")
class OwnMarkTests(unittest.TestCase):
    def test_iconflows_launcher_source_is_its_mark_and_needs_its_open_eye(self):
        from iconflow import ladder
        from iconflow.rasterize import Rasterizer

        brand = Path(__file__).resolve().parents[1] / "brand"
        master = (brand / "master.svg").read_text(encoding="utf-8")
        linked = (brand / "maskable.svg").read_text(encoding="utf-8")
        blind = linked.replace("M768 448h64v64h-64zM704 512h128v64h-128zM704 576h128v64h-128z", "")
        self.assertNotEqual(blind, linked)
        with Rasterizer() as rasterizer:
            whole, same, other = (rasterizer.render(ladder.reduce_svg(svg, "plate"), SIZE, bg="#FFE08A")
                                  for svg in (master, linked, blind))
        self.assertTrue(qa._same_picture(whole, same))
        self.assertFalse(qa._same_picture(whole, other))


class PlateIdentityTests(unittest.TestCase):
    def test_the_same_mark_full_bleed_is_the_same_mark(self):
        self.assertEqual(qa.maskable_identity_findings(
            card_master(), full_bleed(), source_label="maskable.svg"), [])

    def test_another_mark_full_bleed_is_still_refused(self):
        found = qa.maskable_identity_findings(
            card_master(), full_bleed("bar"), source_label="maskable.svg")
        self.assertEqual([f.code for f in found], ["maskable-drift"])

    def test_another_mark_on_the_same_card_is_still_refused(self):
        found = qa.maskable_identity_findings(
            card_master(), card_master("bar"), source_label="maskable.svg")
        self.assertEqual([f.code for f in found], ["maskable-drift"])

    def test_a_silhouette_without_a_plate_reads_one_way(self):
        image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
        _mark(ImageDraw.Draw(image), (40, 50, SIZE - 30, SIZE - 50), "blob")
        self.assertEqual(len(qa._figure_candidates(_png(image))), 1)


if __name__ == "__main__":
    unittest.main()
