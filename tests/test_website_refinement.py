# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Exercise tab state and specimen layout under the shipped CSP."""
import os
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


class CspHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        headers = (ROOT / "website/_headers").read_text(encoding="utf-8")
        csp = headers.split("Content-Security-Policy: ", 1)[1].splitlines()[0]
        self.send_header("Content-Security-Policy", csp)
        super().end_headers()

    def log_message(self, *_args):
        pass


@unittest.skipUnless(
    os.environ.get("ICONFLOW_BROWSER_TESTS") == "1",
    "set ICONFLOW_BROWSER_TESTS=1 after installing Chromium",
)
class WebsiteRefinementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(CspHandler, directory=str(ROOT / "website")),
        )
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def test_worn_icon_has_retina_pixels_updates_and_restores(self):
        with self.browser.new_context(device_scale_factor=2) as context:
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(self.base + "/xray/")
            page.locator("[data-xray-sample]").first.click()
            button = page.locator("[data-xray-tab]")
            button.click()
            self.assertEqual(button.get_attribute("aria-pressed"), "true")
            self.assertIn("Wearing it", button.inner_text())
            links = page.locator('link[rel="icon"]')
            self.assertEqual(links.count(), 2)
            for size in (16, 32):
                self.assertEqual(page.locator(f'link[sizes="{size}x{size}"]').count(), 1)
            favicon = page.locator('link[sizes="32x32"]')
            previous = favicon.get_attribute("href")
            self.assertEqual(page.locator("[data-xray-worn]").get_attribute("srcset"), previous + " 2x")
            self.assertIn("gone on reload", page.locator("[data-xray-status]").inner_text())
            page.locator("[data-xray-sample]").nth(2).click()
            page.wait_for_function("() => document.querySelector('[data-xray-status]').textContent.includes('Dedicated tray mark —')")
            self.assertNotEqual(favicon.get_attribute("href"), previous)
            self.assertEqual(button.get_attribute("aria-pressed"), "true")
            button.click()
            self.assertEqual(button.get_attribute("aria-pressed"), "false")
            self.assertTrue(page.locator("[data-xray-worn]").is_hidden())
            self.assertEqual(page.locator('link[rel="icon"][href="/favicon.svg"]').count(), 1)
            button.click()
            page.reload()
            self.assertEqual(page.locator('link[rel="icon"][href="/favicon.svg"]').count(), 1)
            self.assertFalse(errors)

    def test_phone_headlines_fit_and_favicon_action_matches_device(self):
        with self.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True) as context:
            page = context.new_page()
            for prefix in ("", "/es", "/ja", "/zh-hant", "/zh-hans"):
                with self.subTest(language=prefix or "en"):
                    page.goto(self.base + prefix + "/")
                    rects = page.locator(".hero h1").evaluate("""el => {
                        const range = document.createRange(); range.selectNodeContents(el);
                        return [...range.getClientRects()].map(r => [r.left, r.right]);
                    }""")
                    self.assertTrue(all(left >= 15 and right <= 375 for left, right in rects), rects)
            page.goto(self.base + "/xray/")
            page.locator("[data-xray-sample]").first.click()
            page.locator("[data-xray-results]").wait_for(state="visible")
            self.assertTrue(page.locator("[data-xray-tab]").is_hidden())
        with self.browser.new_context(viewport={"width": 390, "height": 844}) as context:
            page = context.new_page()
            page.goto(self.base + "/xray/")
            page.locator("[data-xray-sample]").first.click()
            page.locator("[data-xray-results]").wait_for(state="visible")
            self.assertTrue(page.locator("[data-xray-tab]").is_visible())

    def test_gallery_proof_and_permalink_stay_inside_every_card(self):
        with self.browser.new_page() as page:
            page.goto(self.base + "/gallery/")
            for width in (1440, 390):
                page.set_viewport_size({"width": width, "height": 1000})
                failures = page.locator(".gallery-card").evaluate_all("""cards => cards.flatMap(card => {
                    const box = card.getBoundingClientRect();
                    const plate = card.querySelector('.gallery-art').getBoundingClientRect();
                    const proof = card.querySelector('.gallery-native').getBoundingClientRect();
                    const number = card.querySelector('.gallery-number').getBoundingClientRect();
                    const link = card.querySelector('.gallery-permalink').getBoundingClientRect();
                    return proof.top < plate.bottom || number.top < proof.bottom || link.bottom > box.bottom
                        || link.left < box.left || link.right > box.right ? [card.id] : [];
                })""")
                self.assertEqual(failures, [], f"{width}px")


if __name__ == "__main__":
    unittest.main()
