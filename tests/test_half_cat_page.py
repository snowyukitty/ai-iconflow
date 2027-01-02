# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""The Half Cat page is a toy: touch it and something has to answer."""
from __future__ import annotations

import os
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

SITE = Path(__file__).resolve().parents[1] / "website"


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
