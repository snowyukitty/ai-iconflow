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
                    page.evaluate("() => document.fonts.ready")
                    title = page.get_by_role("heading", level=1)
                    self.assertEqual(1, title.count())
                    rects = title.evaluate("""el => {
                        const range = document.createRange(); range.selectNodeContents(el);
                        return [...range.getClientRects()].map(r => [r.left, r.right]);
                    }""")
                    self.assertTrue(rects)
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

    def test_starters_work_by_keyboard_and_pointer_without_page_scripts(self):
        from iconflow.styles import PRESETS

        for width, locale in ((320, "/zh-hant"), (1280, "")):
            with self.subTest(width=width), self.browser.new_page(
                viewport={"width": width, "height": 844}, java_script_enabled=False, reduced_motion="reduce",
            ) as page:
                page.goto(self.base + locale + "/how-icons-are-made/#svg")
                page.evaluate("() => document.fonts.ready")
                panel = page.locator(".starter-preview")
                panel.evaluate("node => node.scrollIntoView({block: 'center', behavior: 'instant'})")
                selected = panel.locator(".starter-stage:visible")
                self.assertEqual(selected.locator("strong").inner_text(), "line-mark")
                initial_height = panel.bounding_box()["height"]
                for slug in PRESETS:
                    panel.locator(f'label[for="starter-{slug}"]').click()
                    self.assertEqual(selected.count(), 1)
                    # This is a single command even when the label wraps.
                    self.assertEqual(selected.locator("code").inner_text(), f"iconflow new {slug}")
                    page.wait_for_function("""() => {
                        const images = document.querySelectorAll(".starter-radio:checked ~ div img");
                        return images.length === 3 && [...images].every(i => i.complete && i.naturalWidth);
                    }""")
                    pixels = selected.locator(".starter-proofs img").evaluate_all("""
                        images => images.map(i => [i.naturalWidth, i.naturalHeight, i.width, i.height])
                    """)
                    self.assertEqual(pixels, [[16, 16, 16, 16]] * 2)
                    self.assertEqual(panel.bounding_box()["height"], initial_height)
                panel.locator("input:checked").focus()
                page.keyboard.press("ArrowRight")
                self.assertEqual(selected.locator("strong").inner_text(), PRESETS[0])
                self.assertTrue(panel.evaluate("el => el.scrollWidth <= el.clientWidth"))

    def test_shutter_prints_and_saves_the_actual_five_files(self):
        from urllib.parse import urlparse

        for width, height, motion in ((390, 844, "no-preference"), (1280, 720, "reduce")):
            with self.subTest(width=width), self.browser.new_page(
                viewport={"width": width, "height": height}, reduced_motion=motion,
            ) as page:
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(self.base + "/")
                shutter = page.locator("[data-shutter]")
                shutter.focus()
                page.keyboard.press("Enter")
                if motion == "no-preference":
                    self.assertTrue(page.locator("[data-countdown]").is_visible())
                    page.keyboard.press("Enter")
                    self.assertEqual("true", shutter.get_attribute("aria-disabled"))
                page.locator(".has-print .sheet:not([inert])").wait_for(state="visible")
                page.wait_for_function("""() => {
                    const rect = document.querySelector('.sheet').getBoundingClientRect();
                    return rect.bottom <= innerHeight && rect.top > 76 && !document.querySelector('.sheet').getAnimations().length;
                }""")
                faces = page.locator("[data-face]")
                self.assertEqual(5, faces.count())
                for face in faces.all():
                    who = face.get_attribute("data-face")
                    image = face.locator("img")
                    self.assertEqual([16] * 4, image.evaluate(
                        "(img) => [img.width, img.height, img.naturalWidth, img.naturalHeight]"))
                    self.assertEqual(16, image.bounding_box()["width"])
                    face.click()
                    self.assertTrue(page.locator(f'[data-sitter="{who}"].is-called').count())
                    vector = face.get_attribute("data-vector")
                    pixels = image.get_attribute("src")
                    self.assertEqual(vector, page.locator('link[rel="icon"]').get_attribute("href"))
                    self.assertEqual(vector, page.locator("[data-open-art]").get_attribute("href"))
                    self.assertEqual(pixels, page.locator('[data-wears="16"]').get_attribute("src"))
                    with page.expect_download() as download:
                        page.locator("[data-save-proof]").click()
                    original = ROOT / "website" / urlparse(pixels).path.lstrip("/")
                    self.assertEqual(original.read_bytes(), download.value.path().read_bytes())
                self.assertFalse(errors)

    def test_switch_to_native_keeps_the_first_visible_drawing(self):
        with self.browser.new_page(viewport={"width": 1280, "height": 800}) as page:
            page.goto(self.base + "/gallery/")
            controls = page.locator("[data-gallery-views]")
            controls.wait_for(state="visible")
            target = page.locator(".gallery-card").nth(36)
            target.evaluate("(el) => el.scrollIntoView({block:'start', behavior:'instant'})")
            button = controls.locator('[data-view="native"]')
            self.assertTrue(button.bounding_box()["y"] > 80)
            button.click()
            toolbar = controls.bounding_box()
            self.assertGreaterEqual(target.bounding_box()["y"], toolbar["y"] + toolbar["height"])
            self.assertLess(target.bounding_box()["y"], 400)
            self.assertEqual(target.locator("[data-color]").bounding_box()["width"], 16)

    def test_gallery_can_compare_redraws_and_return_to_stable_case_numbers(self):
        with self.browser.new_page(viewport={"width": 390, "height": 844}) as page:
            page.goto(self.base + "/gallery/")
            page.locator("[data-compare]").click()
            cards = page.locator(".gallery-card")
            visible = page.locator(".gallery-card:visible")
            self.assertEqual(visible.count(), page.locator("[data-original]").count())
            self.assertGreater(visible.count(), 0)
            pair = visible.first.locator(".gallery-art img")
            self.assertEqual(pair.count(), 2)
            pair.first.scroll_into_view_if_needed()
            page.wait_for_function("""() => [...document.querySelectorAll(
                '.gallery-card:not([hidden]) .gallery-art img'
            )].slice(0, 2).every(img => img.complete && img.naturalWidth > 0)""")
            self.assertEqual(pair.first.bounding_box()["width"], pair.last.bounding_box()["width"])
            page.locator("[data-gallery-search]").fill("brayer")
            self.assertEqual(visible.count(), 1)
            page.locator('[data-view="native"]').click()
            self.assertTrue(visible.locator(".gallery-original").is_hidden())
            native = visible.locator("[data-color]")
            page.wait_for_function("""() => {
                const img = document.querySelector('.gallery-card:not([hidden]) [data-color]');
                return img.complete && img.naturalWidth === 16 && img.naturalHeight === 16;
            }""")
            self.assertEqual(native.bounding_box()["width"], 16)
            page.locator("[data-browse]").click()
            self.assertEqual(visible.count(), 100)
            opening = cards.evaluate_all("(nodes) => nodes.map(n => n.id)")
            page.locator("[data-order]").select_option("number")
            self.assertEqual(page.locator(".gallery-number").all_text_contents(), [f"{n:03d}" for n in range(1, 101)])
            page.locator("[data-order]").select_option("curated")
            self.assertEqual(opening, cards.evaluate_all("(nodes) => nodes.map(n => n.id)"))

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
