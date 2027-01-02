# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""The Half Cat page is a toy: touch it and something has to answer."""
from __future__ import annotations

import io
import json
import os
import re
import sys
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "website"
MEDIA = SITE / "half-cat" / "media"
sys.path.insert(0, str(ROOT))


class HalfCatEditionTests(unittest.TestCase):
    """The print and the loop are the mark. Neither may drift from it."""

    def test_the_print_holds_the_whole_gallery_and_the_cat_once_each(self) -> None:
        from scripts.build_half_cat_print import fingerprint
        sheet = json.loads((MEDIA / "print.json").read_text(encoding="utf-8"))
        cases = json.loads((SITE / "assets/gallery/catalog.json").read_text(encoding="utf-8"))["cases"]
        names = [icon["id"] for icon in sheet["icons"]]
        self.assertEqual(sorted(names), sorted([case["id"] for case in cases] + ["half-cat"]))
        self.assertEqual(sheet["source"], fingerprint(), "run scripts/build_half_cat_print.py again")

    def test_the_loop_is_current_and_carries_no_script(self) -> None:
        from scripts.build_half_cat_motion import HEADERS, LOOP, allowed, loop_svg
        text = LOOP.read_text(encoding="utf-8")
        self.assertEqual(text, loop_svg())
        rules = HEADERS.read_text(encoding="utf-8")
        self.assertEqual(rules, allowed(text, rules), "the style hash in _headers is stale")
        self.assertNotIn("style=", text)
        self.assertNotIn("<script", text)
        self.assertNotRegex(text, r"(?:href|src)=\"(?!#)")
        self.assertIn("prefers-reduced-motion", text)

    def test_the_large_files_never_reach_functions(self) -> None:
        routes = json.loads((SITE / "_routes.json").read_text(encoding="utf-8"))
        self.assertIn("/half-cat/media/*", routes["exclude"])


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass


@unittest.skipUnless(os.environ.get("ICONFLOW_BROWSER_TESTS") == "1", "needs Chromium")
class HalfCatPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from playwright.sync_api import sync_playwright
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(SITE)))
        Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser.close()
        cls.playwright.stop()
        cls.server.shutdown()

    def open(self, route: str = "/half-cat/", **options):
        context = self.browser.new_context(**{"viewport": {"width": 1280, "height": 800}, **options})
        self.addCleanup(context.close)
        page = context.new_page()
        self.errors = []
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.goto(self.base + route)
        return page

    def test_the_loop_rests_on_the_mark_pixel_for_pixel(self) -> None:
        from PIL import Image, ImageChops
        from iconflow import ladder
        from scripts.build_half_cat_motion import LONG, VIEW
        mark = ladder.reduce_svg((ROOT / "brand/master.svg").read_text(encoding="utf-8"), "plate")
        mark = re.sub(r'width="1024" height="1024" viewBox="[^"]+"', 'viewBox="%d %d %d %d"' % VIEW, mark, count=1)
        loop = (MEDIA / "half-cat-loop.svg").read_text(encoding="utf-8")
        page = self.browser.new_page(viewport={"width": VIEW[2], "height": VIEW[3]}, reduced_motion="reduce")
        self.addCleanup(page.close)
        shots = []
        for svg in (loop, mark):
            page.set_content(f"<style>body{{margin:0}}svg{{display:block;width:{VIEW[2]}px;height:{VIEW[3]}px}}</style>{svg}")
            shots.append(Image.open(io.BytesIO(page.screenshot())).convert("RGB"))
        self.assertIsNone(ImageChops.difference(*shots).getbbox())
        moving = self.browser.new_page(viewport={"width": 400, "height": 400})
        self.addCleanup(moving.close)
        moving.set_content(f"<style>body{{margin:0}}svg{{display:block;width:400px;height:400px}}</style>{loop}")
        frames = {}
        # Chromium's very first paint can smooth an edge differently, so compare 0 after the film has moved.
        for second in (2.3, 0, LONG - .02):
            moving.evaluate("""(ms) => { document.getAnimations().forEach((a) => { a.pause(); a.currentTime = ms; });
                return new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))); }""", second * 1000)
            frames[second] = Image.open(io.BytesIO(moving.screenshot())).convert("RGB")
        self.assertIsNone(ImageChops.difference(frames[0], frames[LONG - .02]).getbbox(), "the loop must close")
        self.assertIsNotNone(ImageChops.difference(frames[0], frames[2.3]).getbbox())

    def test_the_glass_names_what_it_finds(self) -> None:
        page = self.open("/ja/half-cat/")
        page.locator("[data-sheet]").scroll_into_view_if_needed()
        page.locator("[data-glass]").wait_for(state="visible")
        found = page.locator("[data-found]")
        self.assertRegex(found.get_attribute("href"), r"^/ja/gallery/#case-[a-z-]+$")
        glass = page.locator("[data-glass]")
        glass.focus()
        for _ in range(3):
            page.keyboard.press("ArrowUp")
        met = {found.inner_text()}
        sheet = json.loads((MEDIA / "print.json").read_text(encoding="utf-8"))
        cat = next(icon for icon in sheet["icons"] if icon["id"] == "half-cat")
        box = page.locator("[data-sheet]").bounding_box()
        at = [(cat[axis] + sheet["cell"] / 2) / sheet["size"] * box["width"] for axis in "xy"]
        page.mouse.move(box["x"] + at[0], box["y"] + at[1])
        self.assertEqual(found.inner_text(), "Half Cat")
        self.assertEqual(len(met | {found.inner_text()}), 2)
        self.assertIn("101", page.locator("[data-tally]").inner_text())
        self.assertEqual(self.errors, [])

    def test_the_loop_can_be_paused_and_rests_in_calm_motion(self) -> None:
        page = self.open()
        stage = page.locator("[data-loop]")
        stage.scroll_into_view_if_needed()
        page.wait_for_function("!document.querySelector('[data-loop] img').src.includes('#still')")
        stage.click()
        self.assertIn("#still", stage.locator("img").get_attribute("src"))
        self.assertEqual(stage.get_attribute("aria-label"), "Play")
        calm = self.open(reduced_motion="reduce")
        self.assertTrue(calm.locator("[data-loop]").is_disabled())
        self.assertIn("#still", calm.locator("[data-loop] img").get_attribute("src"))

    def test_the_first_sneeze_needs_no_visitor_and_everyone_comes_home(self) -> None:
        page = self.open()
        page.wait_for_function("document.querySelector('[data-say]').textContent === 'Achoo!'", timeout=4000)
        page.wait_for_function("+document.querySelector('[data-toy]').dataset.out > 50")
        page.wait_for_function("+document.querySelector('[data-toy]').dataset.out === 1", timeout=8000)
        page.wait_for_function("document.querySelector('[data-say]').textContent === 'All home.'", timeout=12000)
        self.assertEqual(page.locator("[data-toy]").get_attribute("data-out"), "0")
        self.assertEqual(page.locator('link[rel="icon"]').count(), 2, "nobody has played yet")
        self.assertEqual(self.errors, [])

    def test_dragging_the_crayon_changes_the_cat_and_the_tab_icon(self) -> None:
        page = self.open()
        page.wait_for_function("document.querySelector('[data-seam]').getAttribute('aria-valuenow') === '8'")
        box = page.locator("[data-seam]").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 180, y, steps=6)
        page.mouse.up()
        page.wait_for_function("+document.querySelector('[data-seam]').getAttribute('aria-valuenow') > 11")
        page.wait_for_function("document.querySelector('link[rel=\"icon\"]').href.startsWith('data:image/png')")
        self.assertEqual(page.locator('link[rel="icon"]').count(), 1)
        self.assertEqual(self.errors, [])

    def test_keyboard_moves_the_crayon_and_makes_it_sneeze(self) -> None:
        page = self.open()
        page.locator("[data-seam]").focus()
        page.keyboard.press("Home")
        page.wait_for_function("document.querySelector('[data-seam]').getAttribute('aria-valuenow') === '0'")
        page.keyboard.press("End")
        page.wait_for_function("document.querySelector('[data-seam]').getAttribute('aria-valuenow') === '16'")
        page.keyboard.press("Home")
        page.wait_for_function("document.querySelector('[data-seam]').getAttribute('aria-valuenow') === '0'")
        page.wait_for_timeout(900)
        page.keyboard.press("Enter")
        page.wait_for_function("document.querySelector('[data-say]').textContent === 'Achoo!'")
        self.assertEqual(self.errors, [])

    def test_calm_motion_keeps_every_pixel_in_place(self) -> None:
        page = self.open(reduced_motion="reduce")
        page.wait_for_timeout(600)
        seam = page.locator("[data-seam]")
        self.assertEqual(seam.get_attribute("aria-valuenow"), "8")
        seam.focus()
        page.keyboard.press("Enter")
        page.wait_for_function("document.querySelector('[data-say]').textContent === 'Achoo!'")
        self.assertEqual(page.locator("[data-toy]").get_attribute("data-out"), "0")
        self.assertEqual(self.errors, [])

    def test_a_phone_can_still_scroll_past_the_cat(self) -> None:
        page = self.open("/zh-hant/half-cat/", viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('[data-stage]')).touchAction"), "pan-y")
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        self.assertLess(page.evaluate("document.querySelector('[data-toy]').offsetHeight"), 760)
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
