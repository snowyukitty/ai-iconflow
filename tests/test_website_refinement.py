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

    def test_first_visit_keeps_explicit_choices_queries_and_fragments(self):
        scenarios = [
            ("JP", None, "/ja/"), ("TW", None, "/"), ("FR", None, "/"),
            ("JP", "/", "/"), ("JP", "/es/", "/es/"), ("US", "/fr/", "/fr/"),
            ("JP", "/zh-hans/", "/zh-hant/"), ("JP", "bad", "/ja/"),
            ("error", None, "/"), ("after-choice", None, "/"),
        ]
        for location, saved, expected in scenarios:
            with self.subTest(location=location, saved=saved), self.browser.new_page() as page:
                requests = []

                def trace(route):
                    requests.append(route.request.url)
                    if location == "after-choice":
                        page.evaluate("localStorage.setItem('iconflow-lang', '/')")
                    route.fulfill(status=503 if location == "error" else 200,
                                  body="loc=" + ("JP" if location in {"after-choice", "error"} else location) + "\n")

                page.route("**/cdn-cgi/trace", trace)
                if saved:
                    page.goto(self.base + "/fr/")
                    page.evaluate("root => localStorage.setItem('iconflow-lang', root)", saved)
                suffix = "?from=example%2B1#film"
                try:
                    page.goto(self.base + "/" + suffix)
                except Exception as error:
                    # A stored locale can replace the initial navigation before load.
                    if "interrupted by another navigation" not in str(error):
                        raise
                page.wait_for_url(self.base + expected + suffix, timeout=5000)
                self.assertEqual(page.url, self.base + expected + suffix)
                self.assertEqual(len(requests), int(saved in (None, "bad")))
                if saved == "/zh-hans/":
                    self.assertEqual(page.evaluate("localStorage.getItem('iconflow-lang')"), expected)

    def test_language_switch_returns_to_the_reader_and_the_trigger(self):
        for width in (390, 1440):
            with self.subTest(width=width), self.browser.new_page(
                viewport={"width": width, "height": 820}, reduced_motion="reduce",
            ) as page:
                # A fragment can describe where the reader started, several screens back.
                suffix = "?via=demo#choose"
                page.goto(self.base + "/getting-started/" + suffix)
                page.evaluate("document.fonts.ready")
                prompt = page.locator("#agent-prompt")
                prompt.evaluate("e => scrollBy({top: e.getBoundingClientRect().top - 275, behavior: 'instant'})")
                trigger = page.locator(".lang-menu summary")
                trigger.evaluate("e => e.focus({preventScroll: true})")
                for key in ("ArrowDown", "ArrowDown", "ArrowDown"):
                    page.keyboard.press(key)
                self.assertEqual(page.evaluate("document.activeElement.lang"), "zh-Hant")
                page.keyboard.press("Enter")
                page.wait_for_url(self.base + "/zh-hant/getting-started/" + suffix)
                page.evaluate("document.fonts.ready")
                page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                self.assertAlmostEqual(prompt.bounding_box()["y"], 275, delta=2)
                self.assertTrue(trigger.evaluate("e => e === document.activeElement"))
                self.assertIsNone(page.evaluate("sessionStorage.getItem('iconflow-reading')"))
                page.evaluate("window.sameDocument = true")
                trigger.click()
                page.locator(".lang-menu a[aria-current]").click()
                self.assertTrue(page.evaluate("window.sameDocument"))
                self.assertTrue(trigger.evaluate("e => e === document.activeElement && !e.parentNode.open"))
                self.assertAlmostEqual(prompt.bounding_box()["y"], 275, delta=2)

    def test_language_switch_restores_the_gallery_after_catalog_load(self):
        with self.browser.new_page(viewport={"width": 390, "height": 844}) as page:
            page.goto(self.base + "/fr/gallery/")
            page.locator("[data-order]").select_option("number")
            page.locator('[data-view="compare"]').click()
            card = page.locator(".gallery-card:visible").nth(45)
            card.evaluate("e => scrollBy({top: e.getBoundingClientRect().top - 225, behavior: 'instant'})")
            name = card.get_attribute("id")
            page.locator(".lang-menu summary").click()
            page.locator('.lang-menu a[lang="ja"]').click()
            page.wait_for_url(self.base + "/ja/gallery/")
            page.wait_for_selector('[data-gallery-grid][data-view="compare"]')
            page.evaluate("document.fonts.ready")
            self.assertEqual(page.locator("[data-order]").input_value(), "number")
            self.assertEqual(card.get_attribute("id"), name)
            self.assertAlmostEqual(card.bounding_box()["y"], 225, delta=3)
            page.locator("[data-gallery-search]").fill("茶筅")
            page.locator(".lang-menu summary").click()
            page.locator('.lang-menu a[lang="en"]').click()
            page.wait_for_url(self.base + "/gallery/")
            page.wait_for_selector('[data-gallery-grid][data-view="compare"]')
            self.assertEqual(page.locator("[data-gallery-search]").input_value(), "茶筅")
            self.assertEqual(page.locator(".gallery-card:visible").count(), 1)
            self.assertTrue(page.locator("#case-tea-whisk").is_visible())
            page.locator("[data-gallery-search]").fill("curled sleeping fox")
            self.assertTrue(page.locator("#case-fox-curl").is_visible())
            self.assertFalse(page.locator("#case-tea-whisk").is_visible())

    def test_language_switch_keeps_the_photo_and_respects_new_input(self):
        with self.browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce") as page:
            page.goto(self.base + "/ja/")
            page.locator("[data-shutter]").click()
            face = page.locator('[data-face="whale-breach"]')
            face.click()
            trigger = page.locator(".lang-menu summary")
            trigger.click()
            page.locator('.lang-menu a[lang="fr"]').click()
            page.wait_for_url(self.base + "/fr/")
            self.assertTrue(face.is_visible())
            self.assertEqual(face.get_attribute("aria-pressed"), "true")
            self.assertTrue(trigger.evaluate("e => e === document.activeElement"))

            page.goto(self.base + "/gallery/")
            page.locator('[data-view="compare"]').click()
            page.locator(".gallery-card:visible").nth(45).scroll_into_view_if_needed()
            pending = []
            page.route("**/assets/gallery/catalog.json*", lambda route: pending.append(route))
            trigger.click()
            with page.expect_request("**/assets/gallery/catalog.json*"):
                page.locator('.lang-menu a[lang="ja"]').click()
            page.wait_for_url(self.base + "/ja/gallery/")
            page.keyboard.press("Home")
            # Chromium scrolls asynchronously. Wait in the page without unsafe-eval.
            page.evaluate("""async () => {
              for (let i = 0; scrollY && i < 90; i++) await new Promise(requestAnimationFrame);
            }""")
            self.assertEqual(page.evaluate("scrollY"), 0)
            pending.pop().continue_()
            page.wait_for_selector('[data-gallery-grid][data-view="compare"]')
            self.assertEqual(page.evaluate("scrollY"), 0)

    def test_language_menu_and_deep_links(self):
        for width in (320, 1440):
            with self.subTest(width=width), self.browser.new_page(viewport={"width": width, "height": 680}) as page:
                suffix = "?from=guide#case-catnap-focus"
                page.goto(self.base + "/fr/gallery/" + suffix)
                menu = page.locator(".lang-menu")
                trigger = menu.locator("summary")
                self.assertEqual(menu.count(), 1)
                self.assertTrue(trigger.is_visible())
                trigger.focus()
                page.keyboard.press("Enter")
                self.assertTrue(menu.locator("a").first.is_visible())
                row = menu.locator("a").last.bounding_box()
                self.assertLessEqual(row["x"] + row["width"], width)
                self.assertGreaterEqual(row["x"], 0)
                self.assertGreaterEqual(row["height"], 44)
                page.keyboard.press("Tab")
                page.keyboard.press("Escape")
                self.assertTrue(trigger.evaluate("el => el === document.activeElement"))
                self.assertFalse(menu.locator("a").first.is_visible())
                trigger.click()
                menu.locator('a[lang="zh-Hant"]').click()
                page.wait_for_url(self.base + "/zh-hant/gallery/" + suffix)
                self.assertEqual(page.evaluate("localStorage.getItem('iconflow-lang')"), "/zh-hant/")
                menu.locator("summary").click()
                menu.locator('a[lang="en"]').click()
                page.wait_for_url(self.base + "/gallery/" + suffix)
                self.assertEqual(page.evaluate("localStorage.getItem('iconflow-lang')"), "/")

    def test_signature_and_multilingual_gallery_use_the_real_specimens(self):
        for width, prefix, query in [(320, "/zh-hant", "茶筅"), (390, "/ja", "茶筅"),
                                     (1440, "/fr", "fouet"), (390, "/es", "bambú")]:
            with self.subTest(width=width, prefix=prefix), self.browser.new_page(
                viewport={"width": width, "height": 820}, reduced_motion="reduce",
            ) as page:
                page.goto(self.base + prefix + "/gallery/")
                page.evaluate("() => document.fonts.ready")
                field = page.locator("[data-gallery-search]")
                for term in (query, "Tea Whisk"):
                    field.fill(term)
                    self.assertTrue(page.locator("#case-tea-whisk").is_visible())
                self.assertEqual(page.locator(".gallery-card:visible").count(), 1)
                card = page.locator("#case-tea-whisk")
                story = card.locator(".gallery-device").text_content()
                card.locator("[data-open-case]").click()
                self.assertEqual(page.locator("#case-dialog-title").inner_text().lower(), "tea whisk")
                self.assertIn(story.strip(), page.locator("[data-case-detail]").text_content())
                self.assertEqual(page.locator(".case-pixel-proof img").count(), 2)
                detail = page.locator("[data-case-detail]")
                detail.evaluate("el => el.scrollTop = el.scrollHeight")
                bar = page.locator(".case-dialog form").bounding_box()
                self.assertLessEqual(bar["y"] + bar["height"], detail.bounding_box()["y"] + 1)
                self.assertTrue(detail.evaluate("el => el.scrollWidth <= el.clientWidth + 1"))
                page.keyboard.press("Escape")
                footer = page.locator(".site-signature")
                footer.scroll_into_view_if_needed()
                page.wait_for_function("""() => [...document.querySelectorAll('.site-signature img')]
                    .every(i => i.complete && i.naturalWidth > 0)""")
                sizes = footer.locator("img").evaluate_all("""els => els.map(el =>
                    [el.clientWidth, el.clientHeight, el.naturalWidth, el.naturalHeight])""")
                self.assertEqual(sizes, [[size] * 4 for size in [32, 16, 16, 32]])
                link = footer.get_by_role("link", name="GitHub").bounding_box()
                self.assertGreaterEqual(min(link["width"], link["height"]), 44)
                self.assertLessEqual(link["x"] + link["width"], width)
                self.assertGreaterEqual(footer.bounding_box()["x"], 0)

    def test_chinese_redirect_keeps_the_page_and_query_in_one_hop(self):
        with self.browser.new_page() as page:
            page.goto(self.base + "/zh-hant/")
            for host in ("ai-iconflow.com", "iconflow.pages.dev", "preview.iconflow.pages.dev"):
                for alias, target in (("", "/"), ("/archive", "/archive/"),
                                      ("/how-icons-are-made/index.html", "/how-icons-are-made/"),
                                      ("/getting-started/", "/getting-started/"), ("/gallery/", "/gallery/")):
                    with self.subTest(host=host, alias=alias):
                        result = page.evaluate("""async url => {
                            const {onRequest} = await import('/functions/_middleware.js');
                            const r = await onRequest({request: new Request(url)});
                            return [r.status, r.headers.get('location')];
                        }""", f"https://{host}/zh-hans{alias}?a=b%2Bc")
                        canonical = "ai-iconflow.com" if host == "iconflow.pages.dev" else host
                        self.assertEqual(result, [301, f"https://{canonical}/zh-hant{target}?a=b%2Bc"])

    def test_phone_headlines_fit_and_favicon_action_matches_device(self):
        with self.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True) as context:
            page = context.new_page()
            for prefix in ("", "/ja", "/zh-hant", "/es", "/fr"):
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
                    # Keep the selected lazy images in view after a tap on
                    # a distant row scrolls the phone to the swatch.
                    selected.scroll_into_view_if_needed()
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
                viewfinder = shutter.evaluate("el => getComputedStyle(el, '::before').backgroundImage")
                self.assertIn(page.locator('[data-face="whale-breach"] img').get_attribute("src"), viewfinder)
                self.assertTrue(shutter.evaluate("el => el.scrollHeight <= el.clientHeight"))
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
            # Each column has its own native raster on both grounds.
            self.assertTrue(visible.first.evaluate("""async card => {
                const imgs = [...card.querySelectorAll('.gallery-native img')];
                await Promise.all(imgs.map(img => img.decode()));
                const previous = card.dataset.august;
                const current = card.querySelector('[data-color]').dataset.native;
                return imgs.length === 4 && imgs.every((img, i) =>
                    img.naturalWidth === 16 && img.naturalHeight === 16 &&
                    img.width === 16 && img.height === 16 &&
                    img.getAttribute('src') === (i < 2 ? previous : current)) &&
                    imgs[1].getBoundingClientRect().right < imgs[2].getBoundingClientRect().left;
            }"""))
            page.locator("[data-gallery-search]").fill("brayer")
            self.assertEqual(visible.count(), 1)
            page.locator('[data-view="native"]').click()
            self.assertTrue(visible.locator(".gallery-original").is_hidden())
            self.assertTrue(visible.locator(".gallery-august").is_hidden())
            self.assertEqual(visible.locator(".gallery-native img:visible").count(), 1)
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

    def test_case_opens_its_starter_and_keeps_the_new_selection_across_languages(self):
        with self.browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce") as page:
            page.goto(self.base + "/fr/gallery/")
            page.locator("[data-gallery-search]").fill("record sleeve")
            card = page.locator("#case-record-sleeve")
            self.assertEqual(card.locator(".gallery-style").inner_text(), "Aplats géométriques")
            card.locator("[data-open-case]").click()
            link = page.locator(".case-starter")
            self.assertEqual(link.locator("code").inner_text(), "iconflow new flat-geometric")
            link.click()
            page.wait_for_url(self.base + "/fr/how-icons-are-made/#starter-flat-geometric")
            radio = page.locator("#starter-flat-geometric")
            self.assertTrue(radio.is_checked())
            self.assertTrue(radio.evaluate("el => el === document.activeElement"))
            stage = page.locator(".starter-stage:visible")
            self.assertGreater(stage.bounding_box()["y"], 74)
            self.assertIn("flat-geometric", stage.inner_text())
            page.keyboard.press("ArrowRight")
            self.assertTrue(page.locator("#starter-gradient-glow").is_checked())
            page.locator(".lang-menu summary").click()
            page.locator('.lang-list a[lang="zh-Hant"]').click()
            page.wait_for_url(self.base + "/zh-hant/how-icons-are-made/#starter-gradient-glow")
            self.assertTrue(page.locator("#starter-gradient-glow").is_checked())
            self.assertIn("gradient-glow", stage.inner_text())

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
