# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""0.10: semantic layers and the ``ios`` target.

Each regression names the design-consult finding it closes (C-F01..C-F21,
recorded in docs/MILESTONE_v0.10.md). Everything runs without Chromium except
the class marked NEEDS_CHROMIUM.
"""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

# Imported before any test patches ``iconflow.rasterize.Rasterizer``: a module
# first imported under that patch would bind the fake renderer for good.
from iconflow import headless, ios, qa, review  # noqa: F401
from iconflow.audit import AuditInputs, run_audit
from iconflow.casebook import AXES
from iconflow.cli import main
from iconflow.config import IconFlowConfig, contract_inputs, review_build_contract
from iconflow.detect import detect_targets
from iconflow.plan import (
    PlanError, RenderPlan, audit_ios, audit_origins, compute_plan, consumed_roles,
    write_plan,
)

NEEDS_CHROMIUM = unittest.skipUnless(
    os.environ.get("ICONFLOW_BROWSER_TESTS") == "1",
    "set ICONFLOW_BROWSER_TESTS=1 after installing Chromium",
)
ROOT = Path(__file__).resolve().parents[1]
RATIONALE = [f"--rationale={axis}=read the {axis} strip on the sheet" for axis in AXES]
PASSING = "legibility=4 distinctiveness=4 balance=4 color=4 scalability=4 craft=4"

CARD = ('<rect id="iconflow-background" x="40" y="40" width="944" height="944" '
        'rx="212" fill="#191A20"/>')
MARK = '<circle cx="512" cy="512" r="300" fill="#FFF4E8"/>'


def svg(body: str, view_box: str = "0 0 1024 1024") -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view_box}">{body}</svg>\n'


DECLARED = svg(CARD + MARK)
UNTAGGED = svg(CARD.replace(' id="iconflow-background"', "") + MARK)


def png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


def disc(size: int, colour, ground=(0, 0, 0, 0)) -> bytes:
    image = Image.new("RGBA", (size, size), ground)
    margin = size // 4
    ImageDraw.Draw(image).ellipse((margin, margin, size - margin, size - margin), fill=colour)
    return png(image)


class Layered:
    """A renderer that honours the background layer: an opaque card when the
    SVG still declares one, the mark alone on transparency when it does not.
    The mark is light in the light scheme and pale blue in the dark one, so a
    test can see which scheme drew it."""

    renders: list = []
    #: Declares the sibling protocol, so the dark scheme is opened beside it.
    shares_browser = True

    def __init__(self, color_scheme="light", share=None):
        self.color_scheme = color_scheme
        self._share = share

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return None

    def render(self, text, size, bg="transparent"):
        import re

        Layered.renders.append((self.color_scheme, size, "iconflow-background" in text))
        mark = (255, 244, 232, 255) if self.color_scheme == "light" else (200, 220, 255, 255)
        # The layer proof switches painting off with an inline important opacity.
        card_off = re.search(r'id="iconflow-background"[^>]*opacity:0 !important', text)
        mark_off = re.search(r'<(?!rect id="iconflow-background")[^>]*opacity:0 !important', text)
        image = Image.new("RGBA", (size, size)) if mark_off else Image.open(io.BytesIO(disc(size, mark)))
        if "iconflow-background" in text and not card_off:
            # The card: inset like the house card, or the canvas once stretched.
            card = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            inset = 0 if 'width="1024"' in text and 'x="0"' in text else max(1, size // 16)
            ImageDraw.Draw(card).rectangle((inset, inset, size - 1 - inset, size - 1 - inset),
                                           fill=(25, 26, 32, 255))
            card.alpha_composite(image)
            image = card
        return png(image)

    def render_rect(self, text, width, height, bg="transparent"):
        return self.render(text, width, bg)


def write(directory: Path, name: str, text: str) -> Path:
    path = directory / name
    path.write_text(text, encoding="utf-8")
    return path


def files_of(plan: RenderPlan) -> dict[str, bytes]:
    return {record.path: record.data for record in plan.files}


def ios_build(directory: Path, master_text: str = DECLARED, **kwargs) -> RenderPlan:
    master = write(directory, "master.svg", master_text)
    return compute_plan(master, ["ios"], bg_color="#ffffff", rasterizer=Layered(), **kwargs)


# --------------------------------------------------------------- the layers

class LayerTests(unittest.TestCase):
    def test_declared_background_resolves_with_its_fill(self):
        layers = ios.resolve(DECLARED)
        self.assertTrue(layers.declared)
        self.assertEqual(layers.fill, "#191A20")

    def test_C_F04_an_untagged_card_is_never_inferred(self):
        # 944x944 is 84.98% of the canvas: the inference the design proposed
        # would not even have found the house card. Only a declaration counts.
        layers = ios.resolve(UNTAGGED)
        self.assertFalse(layers.declared)
        self.assertIn('id="iconflow-background"', layers.hint)
        self.assertIn("looks like a card", layers.hint)

    def test_C_F05_C_F06_backgrounds_that_cannot_be_honoured_are_refused(self):
        cases = {
            "nested": svg(f"<g>{CARD}</g>{MARK}"),
            "not first": svg(MARK + CARD),
            "group": svg('<g id="iconflow-background"><rect width="1024" height="1024" '
                         'fill="#000"/></g>' + MARK),
            "transform": svg(CARD.replace("/>", ' transform="scale(2)"/>') + MARK),
            "style": svg(CARD.replace("/>", ' style="fill:red"/>') + MARK),
            "class": svg(CARD.replace("/>", ' class="card"/>') + MARK),
            "opacity": svg(CARD.replace("/>", ' opacity="0.5"/>') + MARK),
            "fill-opacity": svg(CARD.replace("/>", ' fill-opacity="0.5"/>') + MARK),
            "ladder": svg(CARD.replace("/>", ' data-lod="plate"/>') + MARK),
            "no fill": svg(CARD.replace(' fill="#191A20"', "") + MARK),
            "fill none": svg(CARD.replace('fill="#191A20"', 'fill="none"') + MARK),
            "translucent": svg(CARD.replace('fill="#191A20"', 'fill="#19192080"') + MARK),
            "pattern": svg('<defs><pattern id="p" width="8" height="8"/></defs>'
                           + CARD.replace('fill="#191A20"', 'fill="url(#p)"') + MARK),
            "missing paint": svg(CARD.replace('fill="#191A20"', 'fill="url(#gone)"') + MARK),
            "duplicate": svg(CARD + CARD.replace('x="40"', 'x="41"') + MARK),
            "use href": svg(CARD + '<use href="#iconflow-background"/>' + MARK),
            "xlink href": svg(CARD + '<use xmlns:xlink="http://www.w3.org/1999/xlink" '
                              'xlink:href="#iconflow-background"/>' + MARK),
            "clip reference": svg('<defs><clipPath id="c"><use href="#iconflow-background"/>'
                                  '</clipPath></defs>' + CARD + MARK),
            "stylesheet": svg('<style>#iconflow-background{fill:red}</style>' + CARD + MARK),
            "display": svg(CARD.replace("/>", ' display="none"/>') + MARK),
            "visibility": svg(CARD.replace("/>", ' visibility="hidden"/>') + MARK),
            "type selector": svg('<style>rect{fill:red}</style>' + CARD + MARK),
            "type selector, circle card": svg(
                '<style>circle { fill: red }</style><circle id="iconflow-background" '
                'cx="512" cy="512" r="500" fill="#000"/>' + MARK),
            "sibling": svg('<style>rect + circle{fill:#fff}</style>' + CARD + MARK),
            "position": svg('<style>.m:first-child{fill:#fff}</style>' + CARD + MARK),
            "universal": svg('<style>*{fill:#fff}</style>' + CARD + MARK),
            "attribute": svg('<style>[fill]{opacity:.5}</style>' + CARD + MARK),
            "child of svg": svg('<style>svg > rect{opacity:.5}</style>' + CARD + MARK),
            "the replacement's type": svg(
                '<style>rect { fill: red }</style><circle id="iconflow-background" '
                'cx="512" cy="512" r="500" fill="#000"/>' + MARK),
            "uppercase pseudo-class": svg('<style>.m:NTH-CHILD(3){x:1}</style>' + CARD + MARK),
            "escaped id": svg('<style>#iconflow\\-background{fill:red}</style>' + CARD + MARK),
            "hover": svg('<style>.m:hover{fill:red}</style>' + CARD + MARK),
            "rule after a ;-ended at-rule": svg(
                '<style>@layer icons; rect { fill:red }</style><circle id="iconflow-background" '
                'cx="512" cy="512" r="500" fill="#000"/>' + MARK),
            "rule nested in @media and @supports": svg(
                '<style>@media screen { @supports (x:y) { rect { fill:red } } }</style>'
                + CARD + MARK),
            "rule after a string with a brace": svg(
                '<style>.m{content:"}"} rect{fill:red}</style>' + CARD + MARK),
            "a nested rule (CSS Nesting)": svg('<style>svg { rect { fill:red } }</style>'
                                               + CARD + MARK),
            "X01 comment markers in strings": svg(
                '<style>.m{content:"/*"} rect{fill:red} .m{content:"*/"}</style>' + CARD + MARK),
            "X02 a nested background id": svg(
                '<style>svg { #iconflow-background { fill:red } }</style>' + CARD + MARK),
            "X03 an escaped at-rule": svg(
                '<style>@m\\65 dia all { rect { fill:red } }</style>' + CARD + MARK),
            "X04 escaped braces": svg(
                '<style>.m{--x:a\\{ } rect{fill:red} .m{--x:a\\} }</style>' + CARD + MARK),
            "X04 a string broken by a newline": svg(
                '<style>.m{content:"\n} rect{fill:red} .m{content:"\n}</style>' + CARD + MARK),
            "X05 @scope": svg('<style>@scope (svg) { .m { fill:red } }</style>' + CARD + MARK),
            "X07 a quoted condition (refused by design)": svg(
                '<style>@supports (font-family: "Icon Font") { .m { fill:#fff } }</style>'
                + CARD + MARK),
            "@layer statement": svg('<style>@layer icons; .m{x:1}</style>' + CARD + MARK),
            "@keyframes": svg('<style>@keyframes k { from { opacity: 0 } } .m{x:1}</style>'
                              + CARD + MARK),
            "AA02 conditional processing": svg(CARD.replace("/>", ' requiredExtensions=""/>') + MARK),
            "AB01 a percent-escaped reference": svg(
                CARD + '<use href="#iconflow%2Dbackground"/>' + MARK),
            "AB01 a lower-case escape in a mask": svg(
                '<defs><mask id="k"><use href="#iconflow%2dbackground"/></mask></defs>'
                + CARD + MARK.replace("<circle", '<circle mask="url(#k)"')),
            "AB01 an escaped xlink reference": svg(
                CARD + '<use xmlns:xlink="http://www.w3.org/1999/xlink" '
                'xlink:href="#%69conflow-background"/>' + MARK),
            "AB02 a stylesheet inside the card": svg(
                CARD.replace("/>", "><style>.s{stop-color:#204060}</style></rect>") + MARK),
            "AB02 an animation inside the card": svg(
                CARD.replace("/>", '><set attributeName="fill" to="red"/></rect>') + MARK),
            "AC01 a reference split by a newline": svg(
                CARD + '<use href="#iconflow-&#10;background"/>' + MARK),
            "AC01 a reference split by a tab and a CR": svg(
                CARD + '<use href="#iconflow&#9;-back&#13;ground"/>' + MARK),
            "AC02 a stylesheet inside the card's metadata": svg(
                CARD.replace("/>", "><metadata><style>.s{stop-color:#204060}</style>"
                             "</metadata></rect>") + MARK),
            "AC03 an XHTML stylesheet": svg(
                '<h:style xmlns:h="http://www.w3.org/1999/xhtml">rect{fill:#ff0000}</h:style>'
                + CARD + MARK),
            "AD01 a foreign element named like a shape": svg(
                CARD.replace("<rect ", '<p:rect xmlns:p="urn:private" ') + MARK),
            "AD01 a foreign gradient": svg(
                '<defs><p:linearGradient xmlns:p="urn:private" id="g"/></defs>'
                + CARD.replace('fill="#191A20"', 'fill="url(#g)"') + MARK),
            "AC03 a linked stylesheet": svg(
                '<h:link xmlns:h="http://www.w3.org/1999/xhtml" rel="stylesheet" href="a.css"/>'
                + CARD + MARK),
            "@media inside @media": svg(
                '<style>@media all { @media all { .m{x:1} } }</style>' + CARD + MARK),
            "Y01 comment markers in an unquoted url": svg(
                '<style>.m{--x:url(#/*)} rect{fill:red} .m{--x:url(#*/)}</style>' + CARD + MARK),
            "Y02 a motion path along the card": svg(
                '<style>.m{offset-path:URL(#iconflow-background)}</style>' + CARD + MARK),
            "Y02 a motion path along the card, inline": svg(CARD + MARK.replace(
                "<circle", '<circle style="offset-path:url(#iconflow-background)"')),
        }
        for label, text in cases.items():
            with self.subTest(label), self.assertRaises(ios.LayerError):
                ios.resolve(text)

    def test_W02_X06_pathological_stylesheets_are_answered_in_linear_time(self):
        # In a child process with a hard timeout: a super-linear scanner must
        # fail this test, not hang the suite.
        import subprocess
        import sys

        script = '''
import sys
from iconflow import ios
CARD = {card!r}
def svg(css):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><style>'
            + css + '</style>' + CARD + '<circle class="m" r="9"/></svg>')
refused = ['.m' + ' ' * 20000 + ':hover{{x:1}}', '.m ' + '> ' * 8000 + '{{x:1}}',
           '@media all {{' * 20000 + '.m{{x:1}}' + '}}' * 20000, '/*x' * 20000]
for css in refused:
    try:
        ios.resolve(svg(css))
    except ios.LayerError:
        continue
    sys.exit('accepted: ' + css[:40])
assert ios.resolve(svg('svg' + ' ' * 20000 + '.m{{x:1}}')).declared
assert ios.resolve(svg('.m{{x:1}}' * 20000)).declared
'''.format(card=CARD)
        done = subprocess.run([sys.executable, "-c", script], cwd=ROOT, timeout=30,
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_W03_legal_identifiers_are_accepted(self):
        for css in ('.-accent{fill:#fff}', '.\u5716\u6848{fill:#fff}', '#-mark{x:1}',
                    '.iconflow-background-accent{x:1}', 'g>.m{x:1}',
                    'rect/**/.m{fill:#fff}',  # X01: a comment is no combinator
                    '@MEDIA (prefers-color-scheme: dark) { .m { fill: #fff } }',
                    '.m{fill:#fff;stroke:#000;}; .n{x:1}'):
            with self.subTest(css):
                self.assertTrue(ios.resolve(svg(f'<style>{css}</style>' + CARD + MARK)).declared)

    def test_AC02_text_only_descriptions_inside_the_card_remain_allowed(self):
        described = svg(CARD.replace("/>", "><title>card</title><desc>the plate</desc>"
                                     "<metadata>made with IconFlow</metadata></rect>") + MARK)
        self.assertTrue(ios.resolve(described).declared)

    def test_AC04_full_bleed_geometry_round_trips(self):
        far = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="10000049 0 1024 1024">'
               '<rect id="iconflow-background" x="10000049" y="0" width="1024" height="1024" '
               'fill="#191A20"/><rect x="10000349" y="300" width="424" height="424" '
               'fill="#FFF4E8"/></svg>')
        self.assertIn('x="10000049"', ios.full_bleed(far))

    def test_R01_id_class_and_media_rules_remain_allowed(self):
        style = ('<style>/* rect{} */ .m{fill:#fff} #x{fill:red} g > .m, svg .m{x:1} '
                 'rect.m{x:1} .iconflow-background-accent{fill:red} '
                 '@media (prefers-color-scheme: dark){.m{fill:#eee}}</style>')
        self.assertTrue(ios.resolve(svg(style + CARD + MARK.replace("<circle", '<circle class="m"')))
                        .declared)

    def test_a_gradient_background_is_honoured(self):
        text = svg('<defs><linearGradient id="g"><stop offset="0" stop-color="#123"/>'
                   '</linearGradient></defs>'
                   + CARD.replace('fill="#191A20"', 'fill="url(#g)"') + MARK)
        self.assertEqual(ios.resolve(text).fill, "url(#g)")
        self.assertIn('fill="url(#g)"', ios.full_bleed(text))

    def test_full_bleed_covers_the_view_box_and_mark_only_drops_the_card(self):
        text = svg(CARD + MARK, view_box="-10 20 1024 1024")
        bleed = ios.full_bleed(text)
        self.assertIn('x="-10" y="20" width="1024" height="1024"', bleed)
        self.assertNotIn('rx="212"', bleed)
        self.assertIn("<circle", bleed)
        mark = ios.mark_only(text)
        self.assertNotIn("iconflow-background", mark)
        self.assertIn("<circle", mark)

    def test_C_F02_derivations_are_independent_of_order(self):
        first = (ios.full_bleed(DECLARED), ios.mark_only(DECLARED))
        second = (ios.full_bleed(DECLARED), ios.mark_only(DECLARED))
        reverse = (ios.mark_only(DECLARED), ios.full_bleed(DECLARED))
        self.assertEqual(first, second)
        self.assertEqual(first, reverse[::-1])
        self.assertIn("iconflow-background", DECLARED)  # the master is never mutated

    def test_C_F09_C_F19_composer_layer_is_one_rung_with_lf(self):
        text = svg(CARD + '<g data-lod="plate">' + MARK + '</g>'
                   '<g data-lod="glyph"><rect width="9" height="9"/></g>')
        layer = ios.composer_svg(text.replace("\n", "\r\n"))
        self.assertNotIn("data-lod", layer)
        self.assertNotIn("<rect", layer)  # the glyph rung is not the 1024 rung
        self.assertNotIn("\r", layer)
        self.assertTrue(layer.endswith("\n") and not layer.endswith("\n\n"))

    def test_variants_policy(self):
        self.assertEqual(ios.appearances("auto", declared=True, linked=False), ios.APPEARANCES)
        self.assertEqual(ios.appearances("auto", declared=False, linked=True), ios.APPEARANCES)
        self.assertEqual(ios.appearances("auto", declared=False, linked=False), ("light",))
        self.assertEqual(ios.appearances("system", declared=True, linked=True), ("light",))
        with self.assertRaises(ValueError):
            ios.appearances("dark", declared=True, linked=False)


# ------------------------------------------------------------- the encodings

class EncodingTests(unittest.TestCase):
    def test_C_F10_light_composites_translucency_before_dropping_alpha(self):
        half = Image.new("RGBA", (4, 4), (255, 0, 0, 128))
        light = Image.open(io.BytesIO(ios.light_png(png(half), "#0000ff")))
        self.assertEqual(light.mode, "RGB")
        red, _green, blue = light.getpixel((0, 0))
        self.assertTrue(100 < red < 160 and 100 < blue < 160, light.getpixel((0, 0)))

    def test_C_F08_tinted_ignores_invisible_rgb_and_never_stretches(self):
        hidden = Image.new("RGBA", (4, 4), (255, 255, 255, 0))
        other = Image.new("RGBA", (4, 4), (0, 255, 0, 0))
        self.assertEqual(ios.tinted_png(png(hidden)), ios.tinted_png(png(other)))
        grey = Image.new("RGBA", (4, 4), (128, 128, 128, 255))
        tinted = Image.open(io.BytesIO(ios.tinted_png(png(grey))))
        self.assertEqual(tinted.mode, "L")
        self.assertEqual(tinted.getpixel((0, 0)), 128)  # a fixed mapping: no min-max stretch
        white = Image.new("RGBA", (4, 4), (255, 255, 255, 255))
        self.assertEqual(Image.open(io.BytesIO(ios.tinted_png(png(white)))).getpixel((1, 1)), 255)

    def test_R08_a_low_bit_depth_grey_is_not_an_8_bit_tinted_icon(self):
        import struct
        import zlib

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

        # A 2-bit greyscale PNG, written by hand (Pillow writes L as 8-bit).
        rows = b"".join(b"\x00" + bytes(256) for _ in range(1024))
        two_bit = (b"\x89PNG\r\n\x1a\n"
                   + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 2, 0, 0, 0, 0))
                   + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
        self.assertEqual(Image.open(io.BytesIO(two_bit)).mode, "L")
        files = self.valid()
        files[ios.TINTED] = two_bit
        with self.assertRaises(ValueError) as caught:
            ios.validate_files(files, ios.APPEARANCES)
        self.assertIn("bit depth", str(caught.exception))

    def test_V06_a_second_ihdr_or_a_broken_chunk_is_refused(self):
        import struct
        import zlib

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

        def ihdr(depth):
            return chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, depth, 0, 0, 0, 0))

        rows = b"".join(b"\x00" + bytes(256) for _ in range(1024))
        signature = b"\x89PNG\r\n\x1a\n"
        twice = signature + ihdr(8) + ihdr(2) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
        valid = png(Image.new("L", (1024, 1024)))
        for label, payload in (("second IHDR", twice), ("truncated", valid[:-20]),
                               ("trailing bytes", valid + b"junk")):
            files = self.valid()
            files[ios.TINTED] = payload
            with self.subTest(label), self.assertRaises(ValueError):
                ios.validate_files(files, ios.APPEARANCES)

    def test_contents_json_is_the_shape_actool_compiled(self):
        document = json.loads(ios.contents_json(ios.APPEARANCES))
        self.assertEqual(document["info"], {"author": "iconflow", "version": 1})
        self.assertEqual([image["filename"] for image in document["images"]],
                         ["icon-1024.png", "icon-1024-dark.png", "icon-1024-tinted.png"])
        self.assertNotIn("appearances", document["images"][0])
        self.assertEqual(document["images"][2]["appearances"],
                         [{"appearance": "luminosity", "value": "tinted"}])
        for image in document["images"]:
            self.assertEqual((image["idiom"], image["platform"], image["size"]),
                             ("universal", "ios", "1024x1024"))
        light_only = json.loads(ios.contents_json(("light",)))
        self.assertEqual(len(light_only["images"]), 1)

    def valid(self) -> dict:
        light = Image.new("RGB", (1024, 1024), (25, 26, 32))
        dark = Image.open(io.BytesIO(disc(1024, (255, 244, 232, 255))))
        tinted = Image.new("L", (1024, 1024), 0)
        return {ios.CONTENTS: ios.contents_json(ios.APPEARANCES), ios.LIGHT: png(light),
                ios.DARK: png(dark), ios.TINTED: png(tinted)}

    def test_C_F10_C_F11_the_validator_refuses_what_actool_accepts(self):
        ios.validate_files(self.valid(), ios.APPEARANCES)
        rgba = png(Image.new("RGBA", (1024, 1024), (25, 26, 32, 255)))
        rgb_tinted = png(Image.new("RGB", (1024, 1024)))
        opaque_dark = png(Image.new("RGBA", (1024, 1024), (9, 9, 9, 255)))
        small = png(Image.new("RGB", (512, 512)))
        trns = io.BytesIO()
        Image.new("L", (1024, 1024)).save(trns, "PNG", transparency=0)
        for label, change in {
            "light with alpha": {ios.LIGHT: rgba},
            "light too small": {ios.LIGHT: small},
            "tinted in colour": {ios.TINTED: rgb_tinted},
            "tinted with tRNS": {ios.TINTED: trns.getvalue()},
            "opaque dark": {ios.DARK: opaque_dark},
            "not a png": {ios.DARK: b"GIF89a"},
            "catalog lies": {ios.CONTENTS: ios.contents_json(("light",))},
            "stray file": {f"{ios.IOS_DIR}/extra.png": rgba},
        }.items():
            files = {**self.valid(), **change}
            with self.subTest(label), self.assertRaises(ValueError):
                ios.validate_files(files, ios.APPEARANCES)
        files = self.valid()
        del files[ios.TINTED]
        with self.assertRaises(ValueError):
            ios.validate_files(files, ios.APPEARANCES)


# ---------------------------------------------------------------- the probes

def shipped_files(dark_png: bytes) -> dict[str, bytes]:
    return {ios.DARK: dark_png, ios.TINTED: ios.tinted_png(dark_png)}


class ProbeTests(unittest.TestCase):
    plan = ios.Plan(ios.APPEARANCES, declared=True, linked=False, fill="#191A20", hint="")

    def test_a_light_mark_passes(self):
        metrics = ios.measure(shipped_files(disc(1024, (255, 244, 232, 255))), ios.APPEARANCES)
        self.assertEqual(ios.findings(metrics, self.plan), ([], []))

    def test_C_F07_a_dark_mark_on_a_light_card_is_refused(self):
        metrics = ios.measure(shipped_files(disc(1024, (20, 20, 22, 255))), ios.APPEARANCES)
        warnings, _ = ios.findings(metrics, self.plan)
        self.assertEqual({w.code for w in warnings}, {"ios-dark-contrast", "ios-tinted-faint"})
        self.assertIn("ios_dark_svg", warnings[0])
        self.assertIn('ios_variants = "system"', warnings[0])

    def test_C_F07_a_bright_dot_cannot_rescue_an_invisible_core(self):
        image = Image.open(io.BytesIO(disc(1024, (20, 20, 22, 255))))
        ImageDraw.Draw(image).ellipse((500, 500, 540, 540), fill=(255, 255, 255, 255))
        metrics = ios.measure(shipped_files(png(image)), ios.APPEARANCES)
        self.assertLess(metrics["dark_legible_share"], ios.DARK_LEGIBLE_SHARE)

    def test_cuts_in_the_card_colour_are_not_counted_against_the_mark(self):
        image = Image.open(io.BytesIO(disc(1024, (255, 244, 232, 255))))
        ImageDraw.Draw(image).rectangle((300, 300, 724, 724), fill=(25, 26, 32, 255))
        files = shipped_files(png(image))
        uncounted = ios.measure(files, ios.APPEARANCES)
        counted = ios.measure(files, ios.APPEARANCES, counter=(25, 26, 32))
        self.assertGreater(counted["dark_counter_share"], 0.3)
        self.assertGreater(counted["dark_legible_share"], uncounted["dark_legible_share"])
        self.assertEqual(counted["dark_legible_share"], 1.0)

    def test_R09_contrast_is_judged_on_the_composited_pixel(self):
        image = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 1023, 613), fill=(128, 128, 128, 128))  # 60%: half-transparent grey
        draw.rectangle((0, 614, 1023, 1023), fill=(255, 255, 255, 255))  # 40%: white
        metrics = ios.measure(shipped_files(png(image)), ios.APPEARANCES)
        self.assertAlmostEqual(metrics["dark_legible_share"], 0.4, delta=0.01)
        warnings, _ = ios.findings(metrics, self.plan)
        self.assertIn("ios-dark-contrast", {w.code for w in warnings})

    def test_R10_colours_that_become_one_grey_are_advised(self):
        image = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 1023, 400), fill=(0, 255, 0, 255))
        draw.rectangle((0, 401, 1023, 800), fill=(255, 125, 0, 255))
        metrics = ios.measure(shipped_files(png(image)), ios.APPEARANCES)
        warnings, advisories = ios.findings(metrics, self.plan)
        self.assertEqual(warnings, [])
        self.assertIn("ios-tinted-merge", {a.code for a in advisories})
        self.assertIn("#00FF00", " ".join(advisories))

    def test_V07_translucent_regions_that_merge_are_advised_too(self):
        image = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 1023, 400), fill=(0, 255, 0, 200))
        draw.rectangle((0, 401, 1023, 800), fill=(255, 125, 0, 200))
        metrics = ios.measure(shipped_files(png(image)), ios.APPEARANCES)
        _, advisories = ios.findings(metrics, self.plan)
        self.assertIn("ios-tinted-merge", {a.code for a in advisories})

    def test_an_empty_dark_layer_is_refused(self):
        empty = png(Image.new("RGBA", (1024, 1024), (0, 0, 0, 0)))
        warnings, _ = ios.findings(ios.measure(shipped_files(empty), ios.APPEARANCES), self.plan)
        self.assertEqual([w.code for w in warnings], ["ios-dark-empty"])

    def test_C_F21_leaving_variants_to_ios_only_advises(self):
        system = ios.Plan(("light",), declared=False, linked=False, fill=None, hint="declare it")
        warnings, advisories = ios.findings({}, system)
        self.assertEqual(warnings, [])
        self.assertEqual([a.code for a in advisories],
                         ["ios-variants-system", "ios-light-flattened"])

    def test_C_F16_a_dark_preview_shows_the_ground_through_its_transparency(self):
        files = {ios.DARK: png(Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))),
                 ios.LIGHT: png(Image.new("RGB", (1024, 1024), (255, 255, 255)))}
        shown = ios.previews(files, ("light", "dark"), 64)
        centre = shown["dark"].getpixel((32, 32))
        self.assertLess(max(centre[:3]), 80)  # the dark ground, never white
        self.assertEqual(centre[3], 255)
        self.assertEqual(shown["dark"].getpixel((0, 0))[3], 0)  # outside the mask
        self.assertNotIn("tinted", ios.previews(files, ("light",), 64))


# ------------------------------------------------------------ build and plan

class BuildTests(unittest.TestCase):
    def setUp(self):
        Layered.renders = []
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_a_declared_master_ships_all_three_appearances(self):
        plan = ios_build(self.dir)
        self.assertEqual(plan.produced, [ios.CONTENTS, ios.LIGHT, ios.DARK, ios.TINTED,
                                         ios.COMPOSER_MARK, ios.README])
        files = files_of(plan)
        light = Image.open(io.BytesIO(files[ios.LIGHT]))
        self.assertEqual(light.getpixel((2, 2)), (25, 26, 32))  # full bleed: no inset border
        self.assertEqual(Image.open(io.BytesIO(files[ios.DARK])).getpixel((2, 2))[3], 0)
        # the dark variant is drawn in the dark scheme, the light one in the build's
        self.assertIn(("dark", 1024, False), Layered.renders)
        self.assertIn(("light", 1024, True), Layered.renders)

    def test_an_untagged_master_ships_the_light_icon_alone(self):
        plan = ios_build(self.dir, UNTAGGED)
        self.assertEqual(plan.produced, [ios.CONTENTS, ios.LIGHT, ios.README])
        self.assertIn(b"iOS draws its own dark and tinted", files_of(plan)[ios.README])

    def test_system_variants_ship_the_light_icon_alone(self):
        plan = ios_build(self.dir, ios_variants="system")
        self.assertEqual(plan.produced, [ios.CONTENTS, ios.LIGHT, ios.README])
        self.assertEqual(plan.parameters["ios_variants"], "system")

    def test_a_linked_dark_source_is_captured_and_rendered(self):
        dark = write(self.dir, "dark.svg", svg('<circle cx="512" cy="512" r="200" fill="#fff"/>'))
        plan = ios_build(self.dir, UNTAGGED, ios_dark_svg=dark)
        self.assertIn("ios_dark", plan.inputs)
        self.assertIn(ios.DARK, plan.produced)
        self.assertNotIn(ios.COMPOSER_MARK, plan.produced)  # no declared foreground

    def test_C_F05_an_invalid_declaration_fails_the_build(self):
        with self.assertRaises(ios.LayerError):
            ios_build(self.dir, svg(f"<g>{CARD}</g>{MARK}"))

    def test_C_F19_text_files_are_lf_only(self):
        files = files_of(ios_build(self.dir))
        for path in (ios.CONTENTS, ios.README, ios.COMPOSER_MARK):
            self.assertNotIn(b"\r", files[path], path)

    def test_C_F01_C_F02_older_targets_and_parameters_are_untouched(self):
        master = write(self.dir, "master.svg", DECLARED)
        without = compute_plan(master, ["web", "tauri"], rasterizer=Layered())
        with_ios = compute_plan(master, ["web", "tauri", "ios"], rasterizer=Layered())
        old = files_of(without)
        new = files_of(with_ios)
        self.assertEqual({path: new[path] for path in old}, old)
        self.assertNotIn("ios_variants", without.parameters)
        self.assertEqual(with_ios.produced[:len(without.produced)], without.produced)

    def test_C_F01_the_contract_binds_ios_only_where_it_changes_bytes(self):
        dark = write(self.dir, "dark.svg", svg(MARK))

        def contract(targets, **kwargs):
            return review_build_contract(**contract_inputs(
                theme_color="#000000", background_color="#ffffff", electron_radius=0,
                tray_template_mode="auto", color_scheme="light", targets=targets, **kwargs))

        base = contract(["web"])
        self.assertEqual(contract(["web"], ios_dark_svg=dark, ios_variants="system"), base)
        self.assertEqual(contract(["web", "ios"]), base)
        self.assertEqual(contract(["web", "ios"], ios_variants="system")["ios_variants"], "system")
        self.assertIn("ios_dark_source_sha256", contract(["ios"], ios_dark_svg=dark))
        self.assertNotIn("ios_dark_source_sha256",
                         contract(["ios"], ios_dark_svg=dark, ios_variants="system"))

    def test_the_dark_source_is_consumed_only_by_ios_derivation(self):
        def roles(targets, variants="auto"):
            return consumed_roles(targets, tray_svg=None, maskable_svg=None, monochrome_svg=None,
                                  ios_dark_svg="dark.svg", ios_variants=variants)

        self.assertEqual(roles(["web"]), {"master"})
        self.assertEqual(roles(["ios"]), {"master", "ios_dark"})
        self.assertEqual(roles(["ios"], "system"), {"master"})

    def test_C_F18_a_build_refuses_to_leave_stale_ios_files_behind(self):
        out = self.dir / "out"
        write_plan(ios_build(self.dir), out)
        light_only = ios_build(self.dir, ios_variants="system")
        before = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
        with self.assertRaises(ValueError) as caught:
            write_plan(light_only, out)
        self.assertIn(ios.DARK, str(caught.exception))
        after = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
        self.assertEqual(before, after)
        fresh = self.dir / "fresh"
        self.assertEqual(write_plan(light_only, fresh), light_only.produced)

    def test_PF05_dropping_ios_leaves_the_old_catalog_like_any_other_target(self):
        # Dissent PF05: the refusal guards one catalog's coherence (a
        # Contents.json that no longer names a PNG beside it). A build that
        # writes no iOS file leaves an earlier, self-consistent catalog alone,
        # as write_plan leaves every other target's earlier files.
        out = self.dir / "out"
        write_plan(ios_build(self.dir), out)
        before = {p.relative_to(out).as_posix(): p.read_bytes()
                  for p in out.rglob("*") if p.is_file()}
        without_ios = compute_plan(self.dir / "master.svg", ["tauri"], rasterizer=Layered())
        produced = write_plan(without_ios, out)
        self.assertFalse(set(produced) & set(ios.ALL_FILES))
        for path, data in before.items():
            with self.subTest(path=path):
                self.assertEqual((out / path).read_bytes(), data)

    def test_R13_a_dangling_link_left_by_an_earlier_build_is_refused(self):
        out = self.dir / "out"
        light_only = ios_build(self.dir, ios_variants="system")
        write_plan(light_only, self.dir / "fresh")
        target = out / ios.DARK
        target.parent.mkdir(parents=True)
        try:
            os.symlink(self.dir / "nowhere.png", target)
        except (OSError, NotImplementedError):
            self.skipTest("this platform cannot create a symlink here")
        with self.assertRaises(ValueError):
            write_plan(light_only, out)
        self.assertFalse((out / ios.LIGHT).exists())

    def test_R05_an_unused_dark_source_is_never_read(self):
        from iconflow.plan import capture_sources

        master = write(self.dir, "master.svg", DECLARED)
        broken = write(self.dir, "dark.svg", "<not an svg")
        for targets, variants in ((["web"], "auto"), (["ios"], "system")):
            with self.subTest(targets=targets, variants=variants):
                captured = capture_sources(master, targets, ios_dark_svg=broken,
                                           ios_variants=variants, consumed_only=False)
                self.assertNotIn("ios_dark", captured)
        with self.assertRaises(ValueError):
            capture_sources(master, ["ios"], ios_dark_svg=broken, consumed_only=False)

    def test_C_F17_the_readme_promises_only_what_was_built(self):
        readme = files_of(ios_build(self.dir))[ios.README].decode("utf-8")
        self.assertIn("starting point", readme)
        self.assertIn("not a finished `.icon` document", readme)
        self.assertIn("not\nholes", readme.replace("not holes", "not\nholes"))
        light = files_of(ios_build(self.dir, UNTAGGED))[ios.README].decode("utf-8")
        self.assertNotIn("Icon Composer", light)
        self.assertNotIn("icon-1024-dark", light)

    def test_C_F15_R04_a_hostile_composer_layer_is_refused_on_import(self):
        plan = ios_build(self.dir)
        hostile = files_of(plan)
        hostile[ios.COMPOSER_MARK] = svg('<script>alert(1)</script>' + MARK).encode("utf-8")
        other = RenderPlan.create(hostile, inputs=plan.inputs, parameters=plan.parameters,
                                  toolchain=plan.toolchain)
        with self.assertRaises(PlanError):
            audit_ios(other)

    def test_V01_an_imported_ios_set_is_validated_on_load(self):
        from iconflow.plan import export_plan, load_plan

        plan = ios_build(self.dir)
        good = export_plan(plan, self.dir / "good").parent
        self.assertEqual(load_plan(good).digest, plan.digest)  # the control loads
        for label, path, payload in (
            ("hostile composer layer", ios.COMPOSER_MARK,
             svg('<script>alert(1)</script>' + MARK).encode("utf-8")),
            ("tinted in colour", ios.TINTED, png(Image.new("RGB", (1024, 1024)))),
        ):
            changed = files_of(plan)
            changed[path] = payload
            other = RenderPlan.create(changed, inputs=plan.inputs, parameters=plan.parameters,
                                      toolchain=plan.toolchain)
            saved = export_plan(other, self.dir / label.replace(" ", "-")).parent
            with self.subTest(label), self.assertRaises(PlanError) as caught:
                load_plan(saved)
            self.assertIn("iOS app icon is not valid", str(caught.exception))

    def test_C_F01_older_contracts_keep_their_exact_keys(self):
        contract = review_build_contract(**contract_inputs(
            theme_color="#000000", background_color="#ffffff", electron_radius=0,
            tray_template_mode="auto", color_scheme="light",
            targets=["web", "tauri", "electron", "tray", "android", "emote"]))
        # The 0.9 contract for these targets, key for key.
        self.assertEqual(set(contract), {"theme_color", "background_color", "electron_radius",
                                         "tray_template_mode", "color_scheme",
                                         "tray_source_sha256"})

    def test_C_F10_C_F11_a_plan_with_a_broken_ios_file_is_refused(self):
        plan = ios_build(self.dir)
        audit_ios(plan)
        tampered = files_of(plan)
        tampered[ios.TINTED] = png(Image.new("RGB", (1024, 1024)))
        broken = RenderPlan.create(tampered, inputs=plan.inputs, parameters=plan.parameters,
                                   toolchain=plan.toolchain)
        with self.assertRaises(PlanError):
            audit_ios(broken)
        missing = files_of(plan)
        del missing[ios.TINTED], missing[ios.DARK]
        light_only = RenderPlan.create(missing, inputs=plan.inputs, parameters=plan.parameters,
                                       toolchain=plan.toolchain)
        with self.assertRaises(PlanError):  # the catalog still names dark and tinted
            audit_ios(light_only)

    def test_C_F12_provenance_names_each_shipped_ios_file(self):
        plan = ios_build(self.dir)
        origins = audit_origins(plan, maskable=False, linked=False, ios_target=True)
        self.assertEqual({key for key in origins if key.startswith("ios-")},
                         {"ios-light", "ios-dark", "ios-tinted"})
        self.assertEqual(origins["ios-tinted"]["file"], ios.TINTED)
        self.assertEqual(origins["ios-tinted"]["from"], "plan")
        self.assertNotIn("ios-light", audit_origins(plan, maskable=False, linked=False))


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        for target in ("iconflow.rasterize.Rasterizer", "iconflow.qa.Rasterizer"):
            patcher = mock.patch(target, new=Layered)
            patcher.start()
            self.addCleanup(patcher.stop)

    def audit(self, text, targets=("ios",), plan=None, **kwargs):
        master = write(self.dir, "master.svg", text)
        inputs = AuditInputs(master=master, targets=tuple(targets), **kwargs)
        return run_audit(inputs, rasterizer=Layered(), plan=plan)

    def test_the_audit_reads_the_plans_ios_files(self):
        plan = ios_build(self.dir)
        result = self.audit(DECLARED, plan=plan)
        self.assertEqual(result.frames["ios-dark"]["from"], "plan")
        self.assertIn("ios", result.metrics)

    def test_without_a_plan_the_audit_measures_the_same_bytes(self):
        result = self.audit(DECLARED)
        self.assertEqual(result.frames["ios-dark"]["from"], "render")
        planned = self.audit(DECLARED, plan=ios_build(self.dir))
        self.assertEqual(result.metrics["ios"], planned.metrics["ios"])

    def test_C_F11_a_plan_whose_appearances_the_policy_contradicts_is_refused(self):
        plan = ios_build(self.dir, ios_variants="system")
        with self.assertRaises(PlanError):
            self.audit(DECLARED, plan=plan)  # auto with a declared layer means three

    def test_C_F14_R11_a_full_bleed_square_is_fine_only_when_ios_alone_crops_it(self):
        square = svg('<rect width="1024" height="1024" fill="#123456"/>')
        master = write(self.dir, "master.svg", square)

        class Square(Layered):
            def render(self, text, size, bg="transparent"):
                return png(Image.new("RGBA", (size, size), (18, 52, 86, 255)))

        def codes(targets):
            result = run_audit(AuditInputs(master=master, targets=targets),
                               rasterizer=Square())
            return {getattr(w, "code", "") for w in result.warnings}

        self.assertNotIn("coverage-16", codes(("ios",)))
        self.assertIn("coverage-16", codes(("tauri", "ios")))  # 0.9's check, kept
        self.assertIn("coverage-16", codes(("tauri",)))
        inputs = AuditInputs(master=master, targets=("ios",))
        self.assertEqual(inputs.describe()["ios_variants"], "auto")
        self.assertNotIn("ios_variants", AuditInputs(master=master, targets=("web",)).describe())

    def test_R07_an_underivable_ios_set_is_a_finding_not_a_crash(self):
        result = self.audit(svg(f"<g>{CARD}</g>{MARK}"))
        self.assertIn("ios-underivable", {w.code for w in result.warnings})

    def test_R03_a_plan_the_inputs_did_not_make_is_refused(self):
        from iconflow.audit import check_ios_plan

        plan = ios_build(self.dir)
        inputs = AuditInputs(master=self.dir / "master.svg", targets=("ios",),
                             background_color="#ffffff")
        check_ios_plan(plan, inputs, DECLARED, None)
        light_only = files_of(plan)
        for path in (ios.DARK, ios.TINTED, ios.COMPOSER_MARK):
            del light_only[path]
        light_only[ios.CONTENTS] = ios.contents_json(("light",))
        light_only[ios.README] = ios.readme(("light",), fill=None, composer=False)
        downgraded = RenderPlan.create(light_only, inputs=plan.inputs,
                                       parameters=plan.parameters, toolchain=plan.toolchain)
        dark = write(self.dir, "dark.svg", svg(MARK))
        cases = {
            "self-consistent downgrade": (downgraded, inputs, DECLARED, None),
            "another background": (plan, AuditInputs(master=self.dir / "master.svg",
                                   targets=("ios",), background_color="#000000"),
                                   DECLARED, None),
            "a dark source it was not made from": (plan, inputs, DECLARED,
                                                   dark.read_text(encoding="utf-8")),
            "another policy": (plan, AuditInputs(master=self.dir / "master.svg",
                               targets=("ios",), ios_variants="system",
                               background_color="#ffffff"), DECLARED, None),
        }
        for label, (candidate, given, master_text, dark_text) in cases.items():
            with self.subTest(label), self.assertRaises(PlanError):
                check_ios_plan(candidate, given, master_text, dark_text)

    def test_V03_the_plan_must_come_from_this_master_and_scheme(self):
        from iconflow.audit import check_ios_plan

        red = svg('<circle cx="512" cy="512" r="400" fill="#f00"/>')
        blue = svg('<rect x="100" y="100" width="824" height="824" fill="#00f"/>')
        plan = ios_build(self.dir, red)
        inputs = AuditInputs(master=self.dir / "master.svg", targets=("ios",),
                             background_color="#ffffff")
        check_ios_plan(plan, inputs, red, None)  # the control
        with self.assertRaises(PlanError):
            check_ios_plan(plan, inputs, blue, None)
        with self.assertRaises(PlanError):
            check_ios_plan(plan, AuditInputs(master=self.dir / "master.svg", targets=("ios",),
                                             background_color="#ffffff", color_scheme="dark"),
                           red, None)
        check_ios_plan(plan, inputs, red.replace("\n", "\r\n"), None)  # newlines never matter

    def test_V04_a_composer_layer_the_master_cannot_make_is_refused(self):
        from iconflow.audit import check_ios_plan

        dark = write(self.dir, "dark.svg", svg(MARK))
        plan = ios_build(self.dir, UNTAGGED, ios_dark_svg=dark)
        inputs = AuditInputs(master=self.dir / "master.svg", targets=("ios",),
                             background_color="#ffffff", ios_dark_svg=dark)
        dark_text = dark.read_text(encoding="utf-8")
        check_ios_plan(plan, inputs, UNTAGGED, dark_text)  # the control
        added = files_of(plan)
        added[ios.COMPOSER_MARK] = svg(MARK).encode("utf-8")
        other = RenderPlan.create(added, inputs=plan.inputs, parameters=plan.parameters,
                                  toolchain=plan.toolchain)
        with self.assertRaises(PlanError) as caught:
            check_ios_plan(other, inputs, UNTAGGED, dark_text)
        self.assertIn("should not be there", str(caught.exception))

    def test_R04_text_files_must_be_the_ones_the_master_makes(self):
        from iconflow.audit import check_ios_plan

        plan = ios_build(self.dir)
        inputs = AuditInputs(master=self.dir / "master.svg", targets=("ios",),
                             background_color="#ffffff")
        for path, payload in {
            ios.COMPOSER_MARK: svg('<circle r="9"/>').encode("utf-8"),
            ios.README: b"# something else\n",
        }.items():
            changed = files_of(plan)
            changed[path] = payload
            other = RenderPlan.create(changed, inputs=plan.inputs, parameters=plan.parameters,
                                      toolchain=plan.toolchain)
            with self.subTest(path), self.assertRaises(PlanError):
                check_ios_plan(other, inputs, DECLARED, None)


class DetectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def targets(self):
        return {d.target: d.reason for d in detect_targets(self.root)}

    def test_C_F20_only_real_ios_projects_are_detected(self):
        catalog = self.root / "ios" / "AppIcon.appiconset"
        catalog.mkdir(parents=True)
        self.assertNotIn("ios", self.targets())  # IconFlow's own output is not evidence
        mac = self.root / "Mac.xcodeproj"
        mac.mkdir()
        (mac / "project.pbxproj").write_text("SDKROOT = macosx;", encoding="utf-8")
        self.assertNotIn("ios", self.targets())
        (mac / "project.pbxproj").write_text("SDKROOT = iphoneos;", encoding="utf-8")
        self.assertIn("iphoneos", self.targets()["ios"])

    def test_C_F20_framework_scaffolds(self):
        (self.root / "app.json").write_text(json.dumps({"expo": {"name": "x"}}), encoding="utf-8")
        self.assertNotIn("ios", self.targets())
        (self.root / "app.json").write_text(
            json.dumps({"expo": {"ios": {"bundleIdentifier": "a.b"}}}), encoding="utf-8")
        self.assertIn("Expo", self.targets()["ios"])
        (self.root / "app.json").write_text(json.dumps(
            {"expo": {"platforms": ["android", "web"], "ios": {}}}), encoding="utf-8")
        self.assertNotIn("ios", self.targets())  # R12: an explicit list decides
        (self.root / "app.json").write_text(json.dumps(
            {"expo": {"platforms": ["ios"]}}), encoding="utf-8")
        self.assertIn("platforms", self.targets()["ios"])
        (self.root / "app.json").unlink()
        (self.root / "pubspec.yaml").write_text("name: x", encoding="utf-8")
        (self.root / "ios" / "Runner.xcodeproj").mkdir(parents=True)
        self.assertIn("Flutter", self.targets()["ios"])


# ------------------------------------------------------- review, score, ship

def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main([*argv, "--json"])
    return code, json.loads(out.getvalue()), err.getvalue()


def write_png(path, *_args, **_kwargs):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (8, 8), (40, 40, 40)).save(path)
    return path


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        write(self.dir, "master.svg", DECLARED)
        self.config = write(self.dir, "iconflow.toml", '''schema_version = 1
[project]
name = "Card"
master = "master.svg"
output = "out"
[build]
targets = ["tauri", "ios"]
''')
        from iconflow.budget import Budget

        for target, kwargs in (
            ("iconflow.rasterize.Rasterizer", {"new": Layered}),
            ("iconflow.qa.Rasterizer", {"new": Layered}),
            ("iconflow.budget.budget_svg", {"return_value": Budget(
                source="master.svg", ground="transparent", cuts_256=1, cuts_16=1,
                parts_256=1, parts_16=1)}),
            ("iconflow.review.contact_sheet", {"side_effect": lambda m, out, **kw: write_png(out)}),
        ):
            patcher = mock.patch(target, **kwargs)
            patcher.start()
            self.addCleanup(patcher.stop)

    def review_and_score(self):
        evidence, receipt = self.dir / "evidence", self.dir / "receipt.json"
        code, envelope, err = run(["review", "--config", str(self.config),
                                   "--evidence", str(evidence)])
        self.assertEqual(code, 0, (envelope, err))
        code, envelope, err = run([
            "score", "--config", str(self.config), "--evidence", str(evidence),
            "--scores", PASSING, *RATIONALE, "--notes", "weakest: legibility",
            "--reviewer-name", "agent", "--out", str(receipt)])
        self.assertEqual(code, 0, (envelope, err))
        return evidence, receipt

    def test_C_F12_C_F13_review_score_ship_and_replay_carry_ios(self):
        evidence, receipt = self.review_and_score()
        findings = json.loads((evidence / "findings.json").read_text(encoding="utf-8"))
        self.assertIn("ios-tinted", findings["audit_provenance"]["frames"])
        self.assertEqual(findings["audit"]["ios_variants"], "auto")
        code, envelope, err = run(["ship", "--config", str(self.config), "--review", str(receipt)])
        self.assertEqual(code, 0, (envelope, err))
        self.assertTrue(envelope["outputs"]["plan"]["audited"])
        self.assertTrue((self.dir / "out" / ios.TINTED).is_file())
        code, envelope, err = run(["ship", "--config", str(self.config), "--review", str(receipt),
                                   "--plan", str(evidence / "plan"), "--out", str(self.dir / "r")])
        self.assertEqual(code, 0, (envelope, err))
        self.assertEqual((self.dir / "r" / ios.TINTED).read_bytes(),
                         (self.dir / "out" / ios.TINTED).read_bytes())

    def test_C_F12_an_ios_frame_dropped_from_the_findings_is_refused(self):
        evidence, _ = self.review_and_score()
        path = evidence / "findings.json"
        findings = json.loads(path.read_text(encoding="utf-8"))
        del findings["audit_provenance"]["frames"]["ios-dark"]
        path.write_text(json.dumps(findings), encoding="utf-8")
        code, envelope, err = run([
            "score", "--config", str(self.config), "--evidence", str(evidence),
            "--scores", PASSING, *RATIONALE, "--notes", "n", "--reviewer-name", "a",
            "--out", str(self.dir / "again.json")])
        self.assertEqual(code, 2, (envelope, err))

    def score(self, evidence):
        return run([
            "score", "--config", str(self.config), "--evidence", str(evidence),
            "--scores", PASSING, *RATIONALE, "--notes", "n", "--reviewer-name", "a",
            "--out", str(self.dir / "again.json")])

    def test_R02_ios_evidence_without_plan_bound_provenance_is_refused(self):
        evidence, _ = self.review_and_score()
        path = evidence / "findings.json"
        original = path.read_text(encoding="utf-8")
        for label, change in {
            "no provenance": lambda f: f.pop("audit_provenance"),
            "unbound provenance": lambda f: f.update(audit_provenance={
                "schema": 1, "plan": None, "audited": False, "frames": {}}),
            "no plan and no provenance": lambda f: (f.pop("audit_provenance"), f.pop("plan")),
        }.items():
            findings = json.loads(original)
            change(findings)
            path.write_text(json.dumps(findings), encoding="utf-8")
            with self.subTest(label):
                code, envelope, err = self.score(evidence)
                self.assertEqual(code, 2, (label, envelope, err))
                self.assertFalse((self.dir / "again.json").exists())

    def test_V08_a_self_consistent_downgraded_replay_is_plan_replay(self):
        from iconflow.plan import export_plan, load_plan

        evidence, receipt = self.review_and_score()
        plan = load_plan(evidence / "plan")
        light_only = files_of(plan)
        for path in (ios.DARK, ios.TINTED, ios.COMPOSER_MARK):
            del light_only[path]
        light_only[ios.CONTENTS] = ios.contents_json(("light",))
        light_only[ios.README] = ios.readme(("light",), fill=None, composer=False)
        downgraded = RenderPlan.create(light_only, inputs=plan.inputs,
                                       parameters=plan.parameters, toolchain=plan.toolchain)
        directory = export_plan(downgraded, self.dir / "downgraded").parent
        data = json.loads(receipt.read_text(encoding="utf-8"))
        data["plan"] = {**data["plan"], **downgraded.binding(),
                        "files": {f.path: {"content": f.content_sha256, "sha256": f.sha256}
                                  for f in downgraded.files}}
        receipt.write_text(json.dumps(data), encoding="utf-8")
        code, envelope, err = run(["ship", "--config", str(self.config), "--review", str(receipt),
                                   "--plan", str(directory), "--out", str(self.dir / "r")])
        self.assertEqual(code, 1, (envelope, err))
        self.assertIn("plan-replay", {w["code"] for w in envelope["warnings"]})
        self.assertIn("appearances", err)
        self.assertFalse((self.dir / "r").exists())

    def test_R07_a_tampered_ios_replay_is_plan_replay_not_a_crash(self):
        evidence, receipt = self.review_and_score()
        (evidence / "plan" / "files" / "ios" / "AppIcon.appiconset" /
         "icon-1024-tinted.png").write_bytes(png(Image.new("RGB", (1024, 1024))))
        code, envelope, err = run(["ship", "--config", str(self.config), "--review", str(receipt),
                                   "--plan", str(evidence / "plan"), "--out", str(self.dir / "r")])
        self.assertEqual(code, 1, (envelope, err))
        self.assertIn("plan-replay", {w["code"] for w in envelope["warnings"]})
        self.assertFalse((self.dir / "r").exists())

    def test_R06_moved_linked_dark_evidence_still_scores(self):
        from iconflow.headless import _comparable

        here = {"ios_dark_source": "/a/project/dark.svg", "tray_source": None}
        there = {"ios_dark_source": "/b/elsewhere/dark.svg", "tray_source": None}
        self.assertEqual(_comparable(here), _comparable(there))
        # V05: Windows evidence scored on POSIX and back
        windows = {"ios_dark_source": "D:\\project\\dark.svg", "maskable_source": "C:\\a\\m.svg"}
        posix = {"ios_dark_source": "/home/u/project/dark.svg", "maskable_source": "/srv/m.svg"}
        self.assertEqual(_comparable(windows), _comparable(posix))
        self.assertNotEqual(_comparable(windows),
                            _comparable({**posix, "ios_dark_source": "/x/other.svg"}))

    def test_C_F11_an_ios_approval_without_its_plan_is_refused(self):
        _, receipt = self.review_and_score()
        data = json.loads(receipt.read_text(encoding="utf-8"))
        del data["plan"]
        receipt.write_text(json.dumps(data), encoding="utf-8")
        code, envelope, err = run(["ship", "--config", str(self.config), "--review", str(receipt)])
        self.assertEqual(code, 1, (envelope, err))
        self.assertIn("render plan it reviewed", err)
        self.assertFalse((self.dir / "out").exists())

    def test_the_config_round_trips_the_ios_keys(self):
        from iconflow.config import config_text, load_config

        config = load_config(self.config)
        self.assertEqual((config.ios_variants, config.ios_dark_svg), ("auto", ""))
        self.assertNotIn("ios_", config_text(config))
        config.ios_variants, config.ios_dark_svg = "system", "dark.svg"
        text = config_text(config)
        self.assertIn('ios_variants = "system"', text)
        self.assertIn('ios_dark_svg = "dark.svg"', text)
        broken = write(self.dir, "bad.toml", self.config.read_text(encoding="utf-8")
                       + 'ios_variants = "never"\n')
        from iconflow.config import ConfigError

        with self.assertRaises(ConfigError):
            load_config(broken)
        self.assertIsInstance(config, IconFlowConfig)


# -------------------------------------------------------------- real pixels

@NEEDS_CHROMIUM
class RealChromiumTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_a_declared_card_master_derives_three_legible_appearances(self):
        plan = compute_plan(ROOT / "brand" / "history" / "petal-haypile" / "master.svg", ["ios"], bg_color="#191A20")
        files = files_of(plan)
        ios.validate_files(files, ios.APPEARANCES)
        layers = ios.resolve((ROOT / "brand" / "history" / "petal-haypile" / "master.svg").read_text(encoding="utf-8"))
        metrics = ios.measure(files, ios.APPEARANCES, counter=ios.counter_colour(layers.fill))
        self.assertGreater(metrics["dark_legible_share"], 0.9)
        self.assertGreater(metrics["tinted_mean"], 150)

    def test_C_F07_black_ink_on_buff_fails_after_card_removal(self):
        # Keep the original woodcut's failure independent of the current art.
        paper = CARD.replace("#191A20", "#EBCB99")
        ink = '<path fill="#1E2024" d="M160 196L832 284L600 540L872 808H172Z"/>'
        proof = '<rect x="560" y="320" width="152" height="152" fill="#C94D43"/>'
        master = write(self.dir, "black-on-buff.svg", svg(paper + ink + proof))
        result = run_audit(AuditInputs(master=master, targets=("ios",)))
        self.assertIn("ios-dark-contrast", {w.code for w in result.warnings},
                      (result.metrics.get("ios"), [a.code for a in result.advisories]))

    def test_C_F03_the_original_ios_migration_changed_no_pixels(self):
        import subprocess

        from iconflow.rasterize import Rasterizer

        # Freeze both sides of the migration. Artwork after 0.10.2 deliberately
        # changes the subject, so HEAD no longer represents the tagging change.
        versions = ("v0.9.0", "v0.10.2")
        for version in versions:
            if subprocess.run(["git", "cat-file", "-e", f"{version}:templates/presets"],
                              cwd=ROOT, capture_output=True).returncode:
                self.skipTest(f"needs the {version} tag (a shallow CI checkout has none)")
        paths = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", versions[1], "--", "templates/presets"],
            cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8").splitlines()
        count = 0
        with Rasterizer() as r:
            for path in paths:
                old, tagged = (
                    subprocess.run(["git", "show", f"{version}:{path}"], cwd=ROOT,
                                   capture_output=True, check=True).stdout.decode("utf-8")
                    for version in versions
                )
                if 'id="iconflow-background"' not in tagged:
                    continue
                count += 1
                with self.subTest(path):
                    self.assertTrue(ios.resolve(tagged).declared)
                    for size in (16, 64, 1024):
                        self.assertEqual(r.render(old, size), r.render(tagged, size))
        self.assertEqual(count, 14)

    def test_C_F03_declaring_each_current_card_is_pixel_neutral(self):
        from iconflow.ladder import RungSource
        from iconflow.rasterize import Rasterizer

        with Rasterizer() as r:
            for path in sorted((ROOT / "templates" / "presets").glob("*.svg")):
                text = path.read_text(encoding="utf-8")
                if 'id="iconflow-background"' not in text:
                    continue
                with self.subTest(path.name):
                    self.assertTrue(ios.resolve(text).declared)
                    plain = RungSource(text.replace('id="iconflow-background"', ""))
                    tagged = RungSource(text)
                    for size in (16, 64, 1024):
                        self.assertEqual(plain.render(r, size), tagged.render(r, size))

    def test_Y02_Y03_a_mark_that_depends_on_its_card_is_refused_by_rendering(self):
        mark = '<circle class="m" cx="512" cy="512" r="200" fill="#ffffff"/>'
        light_card = CARD.replace("#191A20", "#F4EAD8")
        cases = {
            # Each passes every syntactic rule; only rendering shows the dependency.
            "sibling-index() in a stylesheet": svg(
                "<style>.m{opacity:calc(sibling-index() / 4)}</style>" + CARD + mark),
            "sibling-index() inline": svg(CARD + mark.replace(
                'class="m"', 'style="opacity:calc(sibling-index() / 4)"')),
            "blending with the card": svg(light_card + mark.replace(
                'fill="#ffffff"', 'fill="#3366cc" style="mix-blend-mode:multiply"')),
        }
        for label, text in cases.items():
            self.assertTrue(ios.resolve(text).declared, label)
            master = write(self.dir, "master.svg", text)
            with self.subTest(label), self.assertRaises(ios.LayerError) as caught:
                compute_plan(master, ["ios"])
            self.assertIn("depends on the background", str(caught.exception))
        # The same mark without the dependency is proven and ships three appearances.
        plain = write(self.dir, "master.svg", svg(CARD + mark))
        self.assertIn(ios.DARK, compute_plan(plain, ["ios"]).produced)

    def refused(self, text, **kwargs):
        master = write(self.dir, "master.svg", text)
        with self.assertRaises(ios.LayerError) as caught:
            compute_plan(master, ["ios"], **kwargs)
        return str(caught.exception)

    def proven(self, text, **kwargs):
        return compute_plan(write(self.dir, "master.svg", text), ["ios"], **kwargs)

    def test_Z01_the_proof_sees_the_rung_that_ships(self):
        # The blending circle exists only in the 1024 px (plate) rung; a larger
        # plain circle hides it in every other rung and in the unreduced text.
        light_card = CARD.replace("#191A20", "#F4EAD8")
        text = svg(light_card
                   + '<circle data-lod="plate" cx="512" cy="512" r="200" fill="#66ccff" '
                   'style="mix-blend-mode:multiply"/>'
                   + '<circle data-lod="glyph mark" cx="512" cy="512" r="240" fill="#66ccff"/>')
        self.assertIn("depends on the background", self.refused(text))

    def test_Z02_a_small_or_faint_dependency_is_still_a_dependency(self):
        small = svg(CARD + MARK + '<rect x="496" y="176" width="28" height="28" fill="#FFF4E8" '
                    'style="opacity:calc(sibling-index() - 2)"/>')
        faint = svg(CARD + MARK.replace(
            "<circle", '<circle style="opacity:calc(.75 + sibling-index() / 32)"'))
        for label, text in (("a 28 px detail that vanishes", small),
                            ("a 1/32 opacity shift", faint)):
            with self.subTest(label):
                self.assertIn("depends on the background", self.refused(text))

    def test_Z03_Z06_the_proof_follows_what_ships(self):
        light_card = CARD.replace("#191A20", "#F4EAD8")
        blending = svg(light_card + '<circle cx="512" cy="512" r="200" fill="#3366cc" '
                       'style="mix-blend-mode:multiply"/>')
        message = self.refused(blending)
        self.assertIn('ios_variants = "system"', message)
        # The light icon alone never separates mark from card: no proof needed.
        self.assertEqual(self.proven(blending, ios_variants="system").produced,
                         [ios.CONTENTS, ios.LIGHT, ios.README])
        # A linked dark source still ships the master's mark as the Composer
        # layer, so the proof still applies — in the dark scheme too (Z06).
        dark = write(self.dir, "dark.svg", svg('<circle cx="512" cy="512" r="200" fill="#fff"/>'))
        self.refused(blending, ios_dark_svg=dark)
        dark_only = svg('<style>@media (prefers-color-scheme: dark)'
                        '{.m{opacity:calc(sibling-index() / 4)}}</style>'
                        + CARD + MARK.replace("<circle", '<circle class="m"'))
        self.assertIn("dark scheme", self.refused(dark_only, ios_dark_svg=dark))

    def test_AA01_a_foreground_that_changes_but_composites_the_same_is_refused(self):
        white_card = CARD.replace("#191A20", "#FFFFFF")
        grey = "calc(256 - 128 * sibling-index())"
        compensating = svg(white_card + '<circle cx="512" cy="512" r="300" style="fill:rgb('
                           f'{grey} {grey} {grey});opacity:calc(1.5 - sibling-index() / 2)"/>')
        self.assertIn("depends on the background", self.refused(compensating))
        # A half-transparent mark that reads nothing from the document is proven.
        honest = svg(white_card + '<circle cx="512" cy="512" r="300" fill="#000000" '
                     'fill-opacity="0.5"/>')
        dark = ios._rgba(files_of(self.proven(honest))[ios.DARK])
        self.assertLess(dark.getpixel((512, 512))[3], 200)  # the alpha the master has

    def test_AA02_the_full_bleed_card_paints_no_inherited_stroke(self):
        stroked = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" '
                   'stroke="#ff0000" stroke-width="200">'
                   + CARD.replace("/>", ' stroke="none"/>')
                   + MARK.replace("/>", ' stroke="none"/>') + "</svg>")
        light = ios._rgba(files_of(self.proven(stroked))[ios.LIGHT])
        self.assertEqual(light.getpixel((50, 512))[:3], (25, 26, 32))  # the card, not red

    def test_AA03_inherited_paint_server_context_is_kept(self):
        literal = svg(CARD.replace('fill="#191A20"', 'fill="url(#g)"')
                      + '<g><defs><linearGradient id="g"><stop offset="0" stop-color="#204060"/>'
                      '</linearGradient></defs>' + MARK + '</g>')
        current = svg(CARD.replace('fill="#191A20"', 'fill="url(#g)"')
                      + '<g color="#204060"><defs><linearGradient id="g"><stop offset="0" '
                      'stop-color="currentColor"/></linearGradient></defs>' + MARK + '</g>')
        ancestor = svg('<style>g .s{stop-color:#204060}</style>'
                       + CARD.replace('fill="#191A20"', 'fill="url(#g)"')
                       + '<g><defs><linearGradient id="g"><stop class="s" offset="0"/>'
                       '</linearGradient></defs>' + MARK + '</g>')
        expected = ios._rgba(files_of(self.proven(literal))[ios.LIGHT]).tobytes()
        styled = current.replace('<g color="#204060">', '<g style="color:#204060">')
        for label, text in (("currentColor from the group", current),
                            ("currentColor from the group's inline style (AD02)", styled),
                            ("an ancestor selector", ancestor)):
            with self.subTest(label):
                light = files_of(self.proven(text))[ios.LIGHT]
                self.assertEqual(ios._rgba(light).tobytes(), expected)

    def test_AA04_both_schemes_are_proven_when_the_build_renders_dark(self):
        light_only = svg('<style>@media (prefers-color-scheme: light)'
                         '{.m{opacity:calc(sibling-index() / 4)}}</style>'
                         + CARD + MARK.replace("<circle", '<circle class="m"'))
        dark = write(self.dir, "dark.svg", svg('<circle cx="512" cy="512" r="200" fill="#fff"/>'))
        for kwargs in ({}, {"ios_dark_svg": dark}):
            with self.subTest(**{k: str(v) for k, v in kwargs.items()}):
                self.assertIn("light scheme",
                              self.refused(light_only, color_scheme="dark", **kwargs))

    def test_AB01_the_escaped_reference_counterexample_is_refused(self):
        counterexample = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><defs>'
            '<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="1024" height="1024">'
            '<use href="#iconflow%2Dbackground"/></mask><filter id="f" filterUnits="userSpaceOnUse" '
            'x="256" y="256" width="512" height="512" color-interpolation-filters="sRGB">'
            '<feColorMatrix type="matrix" values="0 0 0 -.5 .5 0 0 0 -.5 .5 0 0 0 -.5 .5 0 0 0 -.5 1"/>'
            '</filter></defs><rect id="iconflow-background" width="1024" height="1024" '
            'fill="#ffffff"/><g filter="url(#f)"><rect x="256" y="256" width="512" height="512" '
            'fill="#000000" mask="url(#m)"/></g></svg>')
        with self.assertRaises(ios.LayerError) as caught:
            ios.resolve(counterexample)
        self.assertIn("refers to the background", str(caught.exception))
        # A mask of its own (not the card) is separable and keeps its alpha.
        own = counterexample.replace('<use href="#iconflow%2Dbackground"/>',
                                     '<rect width="1024" height="1024" fill="#ffffff"/>')
        dark = ios._rgba(files_of(self.proven(own))[ios.DARK]).getpixel((512, 512))
        self.assertLess(dark[3], 200)

    def test_AB03_a_card_cut_by_the_marks_own_shape_is_refused_not_misbuilt(self):
        # Recorded dissent: a root mask built from a mark element makes the
        # card's visible shape the mark's; the proof cannot separate them and
        # refuses -- a safe refusal of an entangled master, never a wrong file.
        entangled = svg('<defs><mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="1024" '
                        'height="1024"><use href="#s" transform="translate(-512 -512) scale(2)"/>'
                        '</mask></defs>' + CARD
                        + '<circle id="s" cx="512" cy="512" r="200" fill="#ffffff"/>')
        entangled = entangled.replace('viewBox="0 0 1024 1024">',
                                      'viewBox="0 0 1024 1024" mask="url(#m)">', 1)
        self.refused(entangled)
        # Its "full bleed" is cut to the mark too, so even the light icon alone
        # is refused rather than shipped with background_color around a circle.
        self.assertIn("does not cover the canvas", self.refused(entangled, ios_variants="system"))

    def test_AB04_an_unclosed_comment_in_a_style_does_not_hide_the_override(self):
        white_card = CARD.replace("#191A20", "#FFFFFF")
        commented = svg(white_card + '<circle cx="512" cy="512" r="300" fill="#000000" '
                        'style="opacity:.5;/*"/>')
        plain = svg(white_card + '<circle cx="512" cy="512" r="300" fill="#000000" '
                    'style="opacity:.5"/>')
        first = ios._rgba(files_of(self.proven(commented))[ios.DARK]).tobytes()
        second = ios._rgba(files_of(self.proven(plain))[ios.DARK]).tobytes()
        self.assertEqual(first, second)

    def test_AC_the_full_bleed_card_is_proven_to_be_its_fill(self):
        far = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="10000049 0 1024 1024">'
               '<rect id="iconflow-background" x="10000049" y="0" width="1024" height="1024" '
               'fill="#191A20"/><rect x="10000349" y="300" width="424" height="424" '
               'fill="#FFF4E8"/></svg>')
        for variants in ("auto", "system"):
            with self.subTest(variants=variants):
                light = ios._rgba(files_of(self.proven(far, ios_variants=variants))[ios.LIGHT])
                self.assertEqual(light.getpixel((1000, 512))[:3], (25, 26, 32))
        # Whatever repaints the extension -- here a rule the syntax checks are
        # told to ignore -- the rendered proof refuses it before any file.
        repainted = svg('<style>rect{fill:#ff0000}</style><circle id="iconflow-background" '
                        'cx="512" cy="512" r="500" fill="#191A20"/>' + MARK)
        with mock.patch.object(ios, "_check_stylesheets"):
            for variants in ("auto", "system"):
                with self.subTest(repainted=variants):
                    self.assertIn("is not the card's own paint",
                                  self.refused(repainted, ios_variants=variants))

    def test_AD03_a_root_filter_around_a_full_bleed_card_is_proven(self):
        swapped = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" '
                   'filter="url(#swap)"><defs><filter id="swap" filterUnits="userSpaceOnUse" x="0" '
                   'y="0" width="1024" height="1024" color-interpolation-filters="sRGB">'
                   '<feColorMatrix type="matrix" values="0 0 1 0 0 0 1 0 0 0 1 0 0 0 0 0 0 0 1 0"/>'
                   '</filter></defs><rect id="iconflow-background" width="1024" height="1024" '
                   'fill="#ff0000"/><rect x="300" y="300" width="424" height="424" '
                   'fill="#ffffff"/></svg>')
        control = svg('<rect id="iconflow-background" width="1024" height="1024" fill="#0000ff"/>'
                      '<rect x="300" y="300" width="424" height="424" fill="#ffffff"/>')
        expected = ios._rgba(files_of(self.proven(control))[ios.LIGHT]).tobytes()
        for variants in ("auto", "system"):
            with self.subTest(variants=variants):
                light = files_of(self.proven(swapped, ios_variants=variants))[ios.LIGHT]
                self.assertEqual(ios._rgba(light).tobytes(), expected)

    def test_AE01_a_stroked_card_is_proven_and_its_stroke_not_extended(self):
        stroked = svg(CARD.replace("/>", ' stroke="#8A8FA3" stroke-width="16"/>')
                      + MARK)
        control = svg(CARD.replace('x="40" y="40" width="944" height="944" rx="212"',
                                   'width="1024" height="1024"') + MARK)
        expected = ios._rgba(files_of(self.proven(control))[ios.LIGHT]).tobytes()
        for variants in ("auto", "system"):
            with self.subTest(variants=variants):
                light = files_of(self.proven(stroked, ios_variants=variants))[ios.LIGHT]
                self.assertEqual(ios._rgba(light).tobytes(), expected)

    def test_Z04_Z05_legitimate_paint_servers_are_proven(self):
        styled_stops = svg(
            '<style>.s{stop-color:#e0c080}</style><defs><linearGradient id="g">'
            '<stop class="s" offset="0"/><stop class="s" offset="1"/></linearGradient></defs>'
            + CARD.replace('fill="#191A20"', 'fill="url(#g)"')
            + MARK.replace('fill="#FFF4E8"', 'fill="#202020"'))
        nested = svg(CARD.replace('fill="#191A20"', 'fill="url(#g)"')
                     + '<g><defs><linearGradient id="g"><stop offset="0" stop-color="#204060"/>'
                     '</linearGradient></defs>' + MARK + '</g>')
        top_level = svg('<defs><linearGradient id="g"><stop offset="0" stop-color="#204060"/>'
                        '</linearGradient></defs>'
                        + CARD.replace('fill="#191A20"', 'fill="url(#g)"') + '<g>' + MARK + '</g>')
        for label, text in (("class-styled stops", styled_stops), ("a gradient in a group", nested),
                            ("the same gradient at the top", top_level)):
            with self.subTest(label):
                self.assertIn(ios.DARK, self.proven(text).produced)
        nested_files = files_of(self.proven(nested))
        top_files = files_of(self.proven(top_level))
        self.assertEqual(ios._rgba(nested_files[ios.LIGHT]).tobytes(),
                         ios._rgba(top_files[ios.LIGHT]).tobytes())

    def test_scheme_sibling_shares_the_open_browser(self):
        from iconflow.rasterize import Rasterizer
        from iconflow.session import scheme_sibling

        query = svg('<style>@media (prefers-color-scheme: dark){rect{fill:#fff}}</style>'
                    '<rect width="1024" height="1024" fill="#000"/>')
        with Rasterizer() as light, scheme_sibling(light, "dark") as dark:
            self.assertIsNot(dark, light)
            white = Image.open(io.BytesIO(dark.render(query, 8))).convert("RGB").getpixel((4, 4))
            black = Image.open(io.BytesIO(light.render(query, 8))).convert("RGB").getpixel((4, 4))
        self.assertEqual((white, black), ((255, 255, 255), (0, 0, 0)))


if __name__ == "__main__":
    unittest.main()
