# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
from __future__ import annotations

import hashlib
import json
import random
import tempfile
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image

from iconflow.config import load_config, load_review_receipt, svg_sha256


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "website"
CANONICAL_ORIGIN = "https://ai-iconflow.com"
NONCANONICAL_ORIGINS = (
    "https://iconflow.pages.dev",
    "https://iconflow.pages.dev",
    "https://www.ai-iconflow.com",
)
LEGACY_ORIGINS = NONCANONICAL_ORIGINS
# Hosts the site answers on but must never serve content from.
REDIRECT_ONLY_HOSTS = ("iconflow.pages.dev",)
TRANSLATED_ROUTES = (
    "index.html",
    "404.html",
    "getting-started/index.html",
    "how-icons-are-made/index.html",
    "half-cat/index.html",
    "archive/index.html",
    "gallery/index.html",
)
# Deliberately spelled out rather than imported: the contract the site owes its
# visitors must not be defined by the script that generates it.
LANGUAGE_PREFIXES = ("ja", "zh-hant", "es", "fr")
TRANSLATED_PAGES = tuple(
    f"{prefix}/{name}" for prefix in LANGUAGE_PREFIXES for name in TRANSLATED_ROUTES
)
HTML_PAGES = (
    "index.html",
    "404.html",
    "getting-started/index.html",
    "how-icons-are-made/index.html",
    "half-cat/index.html",
    "archive/index.html",
    "gallery/index.html",
    "gallery/social-signals/index.html",
    "gallery/emoji-matrix/index.html",
    "gallery/emoji-matrix/all/index.html",
    "reference/icon-sizes/index.html",
    "reference/tray-icons/index.html",
    "forge/index.html",
    "emotes/index.html",
) + TRANSLATED_PAGES

MATRIX_STYLE_ORDER = (
    "flat-geometric", "gradient-glow", "line-mark", "mascot", "duotone",
    "stencil-cut", "pixel-grid", "isometric", "cut-paper", "enamel",
    "blueprint", "stained-glass", "risograph", "clay", "woven",
    "glass-stack", "cel-shaded", "ink-brush", "chrome", "woodcut",
)
MATRIX_STYLES = set(MATRIX_STYLE_ORDER)


def load_script(name: str, path: Path):
    """Import one of the repository's build scripts by path."""
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    # dataclasses resolves annotations through sys.modules[cls.__module__],
    # so a script that defines one has to be registered before it executes.
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    if len(data) != 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise AssertionError(f"not a PNG: {path}")
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


class _SiteParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.references: list[tuple[str, str]] = []
        self.images_without_alt: list[str] = []
        self.images_without_dimensions: list[str] = []
        self.buttons_without_type: list[str] = []
        self.inline_styles: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if element_id := values.get("id"):
            self.ids.add(element_id)
        for attribute in ("src", "href"):
            if value := values.get(attribute):
                self.references.append((attribute, value))
        if tag == "img" and "alt" not in values:
            self.images_without_alt.append(values.get("src", "<unknown>"))
        if tag == "img" and ("width" not in values or "height" not in values):
            self.images_without_dimensions.append(values.get("src", "<unknown>"))
        if tag == "button" and "type" not in values:
            self.buttons_without_type.append(values.get("class", "<unknown>"))
        if "style" in values:
            self.inline_styles.append(values.get("style") or "")


class WebsiteContractTests(unittest.TestCase):
    def test_starter_selector_matches_packaged_drawings_and_native_proofs(self) -> None:
        from iconflow.styles import PRESETS
        from scripts.build_starters import END, START, build

        build(verify=True, pixels=False)
        for prefix in ("", *LANGUAGE_PREFIXES):
            text = (SITE / prefix / "how-icons-are-made" / "index.html").read_text(encoding="utf-8")
            self.assertEqual((text.count(START), text.count(END)), (1, 1), prefix)
            body = text.split(START)[1].split(END)[0]
            self.assertNotIn("<script", body)
            self.assertEqual(body.count('type="radio"'), 20)
            self.assertEqual(body.count(' checked>'), 1)
            self.assertIn('value="line-mark" checked>', body)
            self.assertEqual(body.count('width="16" height="16"'), 40)
            for slug in PRESETS:
                self.assertEqual(body.count(f'for="starter-{slug}"'), 1)
                self.assertEqual(body.count(f'id="starter-{slug}"'), 1)
                self.assertEqual(body.count(f'/assets/styles/{slug}.svg?v='), 2)
                self.assertEqual(body.count(f'/assets/styles/{slug}-16.png?v='), 2)
                self.assertIn(f'iconflow new <strong>{slug}</strong>', body)

    def test_starter_sheet_contains_the_native_png_on_both_grounds(self) -> None:
        from iconflow.styles import PRESETS

        # Compare just the actual pixels. The sheet's text uses local fonts.
        with Image.open(SITE / "assets/style-gallery.png") as sheet:
            self.assertEqual(sheet.size, (1244, 1048))
            for index, slug in enumerate(PRESETS):
                row, col = divmod(index, 5)
                with Image.open(SITE / f"assets/styles/{slug}-16.png") as icon:
                    for offset, ground in enumerate(("#ffffff", "#141621")):
                        native = Image.new("RGBA", (16, 16), ground)
                        native.alpha_composite(icon.convert("RGBA"))
                        x, y = 213 + col * 236, 144 + row * 225 + offset * 47
                        actual = sheet.crop((x, y, x + 16, y + 16)).convert("RGB")
                        self.assertEqual(native.convert("RGB").tobytes(), actual.tobytes(), slug)

    def test_readme_surfaces_the_reviewed_campaign_story(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        film = "docs/assets/marketing/film-poster-1280.jpg"     # the README cannot play video; the poster links to it
        hero = "docs/assets/marketing/workflow-1200x630.png"
        proof = "docs/assets/marketing/proof-at-16-1200x630.png"
        cases = "docs/assets/marketing/many-worlds-1200x630.png"
        demo = "docs/assets/demo.gif"

        for asset in (film, hero, proof, cases, demo):
            self.assertEqual(readme.count(asset), 1, asset)
        self.assertTrue((ROOT / film).is_file())
        self.assertIn('<a href="https://ai-iconflow.com/#film">', readme[:readme.index(film)])
        self.assertLess(readme.index(film), readme.index(hero))
        self.assertLess(readme.index(hero), readme.index(demo))
        self.assertLess(readme.index(demo), readme.index(proof))
        self.assertLess(readme.index(proof), readme.index(cases))

    def test_first_proof_installs_the_release_before_sending_people_to_source(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        homepage = (SITE / "index.html").read_text(encoding="utf-8")
        guide = (SITE / "getting-started" / "index.html").read_text(encoding="utf-8")

        self.assertNotIn("not on pypi yet", re.sub(r"\s+", " ", readme.lower()))
        for name, document in (("README", readme), ("homepage", homepage), ("guide", guide)):
            with self.subTest(document=name):
                self.assertIn("pip install iconflow", document)
                self.assertIn("iconflow demo --setup", document)
                self.assertIn("--out iconflow-demo", document)

        install = guide.split('<section id="install"', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("git clone", install)
        self.assertNotIn("brand/master-review.json", install)

    def parse(self, name: str) -> _SiteParser:
        parser = _SiteParser()
        parser.feed((SITE / name).read_text(encoding="utf-8"))
        return parser

    def test_picture_day_matches_its_sources_and_answers_the_visitor(self) -> None:
        from scripts import build_picture_day
        self.assertEqual([], build_picture_day.verify())
        home = (SITE / "index.html").read_text(encoding="utf-8")
        sitters = re.findall(r'data-sitter="([^"]+)"', home)
        faces = re.findall(r'data-face="([^"]+)"', home)
        self.assertEqual(sorted(sitters), sorted(faces))       # everybody in the photo is on the proof sheet
        self.assertEqual(len(sitters), len(set(sitters)))
        script = (SITE / "picture-day.js").read_text(encoding="utf-8")
        self.assertIn("prefers-reduced-motion", script)
        self.assertNotRegex(script, r"fetch\(|sendBeacon|localStorage")
        photo = SITE / "assets" / "marketing" / "picture-day-1200x630.png"
        self.assertEqual((1200, 630), png_size(photo))
        stamp = hashlib.sha256(photo.read_bytes()).hexdigest()[:12]
        link = f"{CANONICAL_ORIGIN}/assets/marketing/{photo.name}?v={stamp}"
        for language in ("", *LANGUAGE_PREFIXES):
            page = (SITE / language / "index.html").read_text(encoding="utf-8")
            self.assertIn(f'<meta property="og:image" content="{link}">', page)
            self.assertIn(f'<meta name="twitter:image" content="{link}">', page)
        self.assertEqual(home, build_picture_day.version_share_image(home.replace(stamp, "000000000000")))

    def test_paper_tear_is_scenery_and_every_sitter_keeps_its_own_pixels(self) -> None:
        photo = SITE / "assets/picture-day"
        data = json.loads((photo / "cast.json").read_text(encoding="utf-8"))
        photographer = "iconflow-half-cat"
        actors = ("whale-breach", "shared-umbrella", "sourdough-score", "corgi-bound", photographer)
        self.assertEqual(actors, tuple(data["sitters"]))
        for who, sitter in data["sitters"].items():
            if who == photographer:
                self.assertEqual("/assets/proof/icon-16.png", sitter["proof16"])
                self.assertEqual("/assets/iconflow-mark.svg", sitter["source"])
            else:
                directory = "/assets/gallery/" + who
                self.assertEqual(directory + "/16.png", sitter["proof16"])
                self.assertEqual(directory + "/master.svg", sitter["source"])
                self.assertEqual(sitter["source"], sitter["sprite"])
            proof = SITE / sitter["proof16"].lstrip("/")
            self.assertEqual((16, 16), png_size(proof))
            self.assertEqual(sitter["proof16_sha256"], hashlib.sha256(proof.read_bytes()).hexdigest())
        for folder in ("", *LANGUAGE_PREFIXES):
            home = (SITE / folder / "index.html").read_text(encoding="utf-8")
            self.assertLess(home.index('id="s-tear"'), home.index('data-sitter="whale-breach"'))
            self.assertLess(home.index('data-sitter="whale-breach"'), home.index('id="s-fold"'))
            self.assertEqual(list(actors), re.findall(r'data-face="([^"]+)"', home))
            for who, row in data["sitters"].items():
                button = home.split(f'data-face="{who}"', 1)[1].split("</button>", 1)[0]
                self.assertIn(f'data-vector="{row["source"]}?v={row["source_sha256"][:12]}"', button)
                self.assertIn(f'src="{row["proof16"]}?v={row["proof16_sha256"][:12]}"', button)
            missing = (SITE / folder / "404.html").read_text(encoding="utf-8")
            self.assertIn("hidden-brand-tapir-ford.webp", missing)
        for size in ("1200x630", "1080x1080"):
            name = f"picture-day-{size}.png"
            card = SITE / "assets/marketing" / name
            self.assertEqual(tuple(map(int, size.split("x"))), png_size(card))
            self.assertEqual((ROOT / "docs/assets/marketing" / name).read_bytes(), card.read_bytes())

    def test_signature_mirrors_native_files_and_links_to_the_creator(self) -> None:
        for name in (*HTML_PAGES, "xray/index.html"):
            page = (SITE / name).read_text(encoding="utf-8")
            with self.subTest(page=name):
                self.assertEqual(page.count('class="site-signature"'), 1)
                footer = re.search(r'<footer\b[^>]*>.*?class="site-signature"(.*?)</footer>', page, re.S)
                self.assertIsNotNone(footer)
                signature = footer.group(1)
                self.assertEqual(signature.count("© Snowy"), 1)
                self.assertEqual(re.findall(r'<a href="([^"]+)"', signature), ["https://github.com/snowyukitty"])
                # The one public address. A literal @ would be rewritten by the CDN; see build_reference.text().
                self.assertEqual(signature.count("mailto:"), 1)
                self.assertRegex(signature, r'<!--email_off--><a [^>]*href="mailto:ethosnowy&#64;gmail\.com\?subject=IconFlow"')
                self.assertNotIn("@", signature)
                self.assertEqual(re.findall(r'class="paw-(\d+)"', signature), ["64", "32", "16"])
                samples = re.findall(
                    r'<img src="(/assets/[^"]+)\?v=([a-f0-9]+)" width="(\d+)" height="(\d+)" alt=""',
                    signature,
                )
                self.assertEqual([int(row[2]) for row in samples], [32, 16, 16, 32])
                self.assertEqual(samples[:2], samples[2:][::-1])
                for path, digest, width, height in samples[:2]:
                    source = SITE / path.lstrip("/")
                    self.assertEqual(png_size(source), (int(width), int(height)))
                    self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest()[:12], digest)
                slug = Path(samples[1][0]).stem.removesuffix("-16")
                self.assertEqual(samples[0][0], f"/assets/proof/{slug}-32.png")
                self.assertEqual(samples[1][0], f"/assets/proof/{slug}-16.png")
                if slug != "icon":
                    self.assertEqual((SITE / samples[1][0].lstrip("/")).read_bytes(),
                                     (SITE / "assets/gallery" / slug / "16.png").read_bytes())

    def test_shared_chrome_adds_no_functions_requests(self) -> None:
        routes = json.loads((SITE / "_routes.json").read_text(encoding="utf-8"))
        for path in ("/assets/proof/*", "/assets/language-globe.svg"):
            self.assertIn(path, routes["exclude"])
        self.assertFalse(list((SITE / "assets/proof").rglob("*.html")))

    def test_first_visit_language_runs_on_the_english_root_only(self) -> None:
        script = (SITE / "first-visit.js").read_text(encoding="utf-8")
        self.assertIn("if (location.pathname !== '/') return;", script)
        self.assertIn("loc=JP", script)
        self.assertNotIn("loc=TW", script)
        self.assertIn("lookup.signal.aborted", script)
        self.assertEqual(["/cdn-cgi/trace"], re.findall(r"fetch\('([^']+)'", script))
        pages = [page for page in SITE.rglob("*.html") if "first-visit.js" in page.read_text(encoding="utf-8")]
        self.assertIn(SITE / "index.html", pages)

    def test_no_page_hides_its_content_until_scroll(self) -> None:
        for sheet in SITE.rglob("*.css"):
            with self.subTest(sheet=sheet.name):
                self.assertNotRegex(sheet.read_text(encoding="utf-8"), r"\.reveal[^{]*\{[^}]*opacity: 0")

    def test_required_deploy_files_exist(self) -> None:
        for name in (
            "index.html",
            "404.html",
            "styles.css",
            "home.css",
            "app.js",
            "picture-day.js",
            "picture-day-cast.css",
            "first-visit.js",
            "assets/fonts/display-latin-ja.woff2",
            "assets/fonts/display-zh.woff2",
            "assets/fonts/OFL-DelaGothicOne.txt",
            "assets/fonts/OFL-ChironGoRoundTC.txt",
            "assets/marketing/picture-day-1200x630.png",
            "site.webmanifest",
            "robots.txt",
            "llms.txt",
            "sitemap.xml",
            "_headers",
            "_redirects",
            "getting-started/index.html",
            "getting-started/getting-started.css",
            "how-icons-are-made/index.html",
            "how-icons-are-made/how-icons-are-made.css",
            "half-cat/index.html",
            "half-cat/half-cat.css",
            "half-cat/toy.js",
            "half-cat/crayon-0.svg",
            "half-cat/card-1200x630.png",
            "playground.js",
            "playground.css",
            "archive/index.html",
            "archive.js",
            "archive.css",
            "assets/archive/catalog.json",
            "gallery/index.html",
            "gallery/gallery.css",
            "gallery/gallery.js",
            "assets/gallery/catalog.json",
            "gallery/social-signals/index.html",
            "gallery/social-signals/social-signals.css",
            "gallery/social-signals/social-signals.js",
            "assets/gallery/social-signals/catalog.json",
            "gallery/emoji-matrix/index.html",
            "gallery/emoji-matrix/emoji-matrix.css",
            "gallery/emoji-matrix/emoji-matrix.js",
            "gallery/emoji-matrix/all/index.html",
            "gallery/emoji-matrix/all/matrix-overview.css",
            "gallery/emoji-matrix/all/matrix-overview.js",
            "assets/gallery/emoji-matrix/catalog.json",
            "assets/gallery/emoji-matrix/overview-2560.webp",
            "assets/marketing/proof-at-16-1200x630.png",
            "assets/marketing/workflow-1200x630.png",
            "assets/marketing/many-worlds-1200x630.png",
            "assets/marketing/tray-template-1200x630.png",
            "assets/marketing/proof-at-16-1080x1080.png",
            "assets/marketing/proof-at-16-1080x1920.png",
            "reference/icon-sizes/index.html",
            "reference/tray-icons/index.html",
            "reference/reference.css",
            "assets/reference/tray-icons/full-card.png",
            "assets/reference/tray-icons/full-card-alpha-template.png",
            "assets/reference/tray-icons/full-card-auto-template.png",
            "assets/reference/tray-icons/tray-color.png",
            "assets/reference/tray-icons/tray-auto-template.png",
            "forge/index.html",
            "forge/forge.css",
            "forge/forge.js",
            "forge/model.js",
            "forge/checks.js",
            "forge/scene.js",
            "assets/marketing/forge-1200x630.png",
            "emotes/index.html",
            "emotes/emotes.css",
            "emotes/catalog.json",
            "emotes/LICENSE",
            "emotes/iconflow-emotes-twitch.zip",
            "emotes/iconflow-emotes-discord-slack.zip",
            "emotes/iconflow-emotes-svg.zip",
            "assets/marketing/emotes-1200x630.png",
        ):
            with self.subTest(name=name):
                self.assertTrue((SITE / name).is_file())

    def test_marketing_images_are_exact_size_and_match_documentation_copies(self) -> None:
        expected = {
            "proof-at-16-1200x630.png": (1200, 630),
            "workflow-1200x630.png": (1200, 630),
            "many-worlds-1200x630.png": (1200, 630),
            "tray-template-1200x630.png": (1200, 630),
            "proof-at-16-1080x1080.png": (1080, 1080),
            "proof-at-16-1080x1920.png": (1080, 1920),
        }
        for name, size in expected.items():
            with self.subTest(name=name):
                site_asset = SITE / "assets" / "marketing" / name
                docs_asset = ROOT / "docs" / "assets" / "marketing" / name
                self.assertEqual(size, png_size(site_asset))
                self.assertEqual(
                    hashlib.sha256(docs_asset.read_bytes()).digest(),
                    hashlib.sha256(site_asset.read_bytes()).digest(),
                )

    def test_marketing_manifest_binds_inputs_and_outputs(self) -> None:
        manifest_path = ROOT / "docs" / "assets" / "marketing" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(1, manifest["schema"])
        self.assertEqual(
            "scripts/render_marketing_assets.py",
            manifest["generator"],
        )
        self.assertEqual("blocked", manifest["render_contract"]["network"])
        self.assertFalse(manifest["render_contract"]["javascript"])
        for relative, record in manifest["inputs"].items():
            with self.subTest(input=relative):
                source = ROOT / relative
                if record["mode"] == "utf8-lf":
                    payload = source.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")
                else:
                    self.assertEqual("raw-bytes", record["mode"])
                    payload = source.read_bytes()
                self.assertEqual(
                    record["sha256"],
                    hashlib.sha256(payload).hexdigest(),
                )
        for name, record in manifest["outputs"].items():
            with self.subTest(output=name):
                docs_asset = manifest_path.parent / name
                site_asset = SITE / "assets" / "marketing" / name
                self.assertEqual(
                    (record["width"], record["height"]),
                    png_size(docs_asset),
                )
                self.assertEqual(record["sha256"], hashlib.sha256(docs_asset.read_bytes()).hexdigest())
                self.assertEqual(record["sha256"], hashlib.sha256(site_asset.read_bytes()).hexdigest())

    def test_core_routes_use_specific_social_images(self) -> None:
        expected = {
            "getting-started/index.html": (
                "/getting-started/",
                "workflow-1200x630.png",
            ),
            "how-icons-are-made/index.html": (
                "/how-icons-are-made/",
                "proof-at-16-1200x630.png",
            ),
            "gallery/index.html": ("/gallery/", "many-worlds-1200x630.png"),
            "archive/index.html": ("/archive/", "many-worlds-1200x630.png"),
            "reference/tray-icons/index.html": (
                "/reference/tray-icons/",
                "tray-template-1200x630.png",
            ),
        }
        for page, (route, image_name) in expected.items():
            document = (SITE / page).read_text(encoding="utf-8")
            url = f"{CANONICAL_ORIGIN}/assets/marketing/{image_name}"
            with self.subTest(page=page):
                self.assertIn('<meta property="og:title" content="', document)
                self.assertIn('<meta property="og:description" content="', document)
                self.assertIn(
                    f'<meta property="og:url" content="{CANONICAL_ORIGIN}{route}">',
                    document,
                )
                self.assertIn(
                    f'<link rel="canonical" href="{CANONICAL_ORIGIN}{route}">',
                    document,
                )
                self.assertIn(f'<meta property="og:image" content="{url}', document)
                self.assertIn('<meta name="twitter:card" content="summary_large_image">', document)
                self.assertIn(f'<meta name="twitter:image" content="{url}', document)
                self.assertIn('<meta property="og:image:width" content="1200">', document)
                self.assertIn('<meta property="og:image:height" content="630">', document)
                self.assertIn('<meta property="og:image:alt" content="', document)

    def test_html_local_references_and_fragments_resolve(self) -> None:
        # Film media is not in git: a reference to it resolves against the
        # committed manifest (test_film_is_self_hosted_... checks the files themselves).
        film = set(json.loads((ROOT / "docs" / "promo" / "film-manifest.json").read_text(encoding="utf-8"))["media"])
        for page in HTML_PAGES:
            parser = self.parse(page)
            for _, reference in parser.references:
                parsed = urlparse(reference)
                if parsed.scheme or parsed.netloc:
                    continue
                if reference.startswith("#"):
                    self.assertIn(reference[1:], parser.ids, f"{page}: {reference}")
                    continue
                target = parsed.path.lstrip("/")
                if target.startswith("media/film/"):
                    self.assertIn(target.removeprefix("media/film/"), film, f"{page}: {reference}")
                    continue
                if not target:
                    target = "index.html"
                elif target.endswith("/"):
                    target += "index.html"
                elif (SITE / target).is_dir():
                    target = str(Path(target) / "index.html")
                self.assertTrue((SITE / target).is_file(), f"{page}: {reference}")

    def test_html_accessibility_basics(self) -> None:
        for page in HTML_PAGES:
            parser = self.parse(page)
            self.assertEqual([], parser.images_without_alt, page)
            self.assertEqual([], parser.buttons_without_type, page)
            self.assertEqual([], parser.inline_styles, page)

    def test_metadata_is_parseable_and_local_first(self) -> None:
        manifest = json.loads((SITE / "site.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual("IconFlow", manifest["name"])
        self.assertGreaterEqual(len(manifest["icons"]), 3)
        ET.parse(SITE / "sitemap.xml")

        html = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("fonts.googleapis.com", html)
        self.assertNotIn("cdn.", html)
        self.assertIn(f"{CANONICAL_ORIGIN}/", html)
        self.assertIn("Content-Security-Policy", (SITE / "_headers").read_text(encoding="utf-8"))

    def test_every_page_declares_only_the_canonical_origin(self) -> None:
        for page in HTML_PAGES:
            document = (SITE / page).read_text(encoding="utf-8")
            with self.subTest(page=page):
                for origin in NONCANONICAL_ORIGINS:
                    self.assertNotIn(f"{origin}/", document)
                canonicals = re.findall(
                    r'<link rel="canonical" href="([^"]+)"', document
                )
                open_graph = re.findall(
                    r'<meta property="og:url" content="([^"]+)"', document
                )
                # 404.html is intentionally excluded from indexing and declares neither.
                for url in canonicals + open_graph:
                    self.assertTrue(
                        url.startswith(f"{CANONICAL_ORIGIN}/"),
                        f"{page} points at {url}",
                    )
                self.assertLessEqual(len(canonicals), 1, f"{page} has two canonicals")

    def test_legacy_host_middleware_moves_visitors_to_the_canonical_origin(self) -> None:
        middleware = (SITE / "functions" / "_middleware.js").read_text(encoding="utf-8")
        # rel=canonical only advises crawlers; every internal link is
        # root-relative, so a visitor landing on a redirect-only host stays
        # there for the whole session unless the edge moves them.
        for host in REDIRECT_ONLY_HOSTS:
            self.assertIn(f'"{host}"', middleware)
        self.assertIn('CANONICAL_HOST = "ai-iconflow.com"', middleware)
        self.assertIn("301", middleware)
        self.assertIn("context.next()", middleware)

        redirect_shell = (ROOT / "website-redirect" / "_redirects").read_text(encoding="utf-8")
        self.assertIn(f"{CANONICAL_ORIGIN}/:splat 301", redirect_shell)
        # The shell's catch-all must never be served from the canonical host, or
        # the apex would redirect to itself. Keep the two trees distinguishable.
        self.assertFalse((SITE / "_redirects").read_text(encoding="utf-8").startswith("/*"))

    def test_every_page_asks_for_the_current_mark(self) -> None:
        # The edge keeps /assets/ for a day, so an address without a fingerprint
        # shows the old mark beside the name after a change.
        from scripts.site_chrome import stamp_mark
        for page in sorted(SITE.rglob("*.html")):
            document = page.read_text(encoding="utf-8")
            with self.subTest(page=page.relative_to(SITE).as_posix()):
                self.assertEqual(document, stamp_mark(document))

    def test_csp_needs_no_inline_script_allowance(self) -> None:
        headers = (SITE / "_headers").read_text(encoding="utf-8")
        self.assertNotIn("'unsafe-inline'", headers)
        # Every executable script is an external file, so script-src 'self'
        # covers the site without granting any inline allowance. The two
        # application/ld+json blocks are data, not script: Chromium raises no
        # securitypolicyviolation for them under script-src 'self' and their
        # text stays readable from the DOM, so pinning their hashes bought
        # nothing and broke the CSP every time their URLs changed.
        # One file has a hash: Half Cat's loop, an SVG with its own <style>. Its
        # rule allows that style and no script; test_half_cat_page keeps it current.
        loop = re.search(r"/half-cat/media/\*\.svg\n.*?Content-Security-Policy: ([^\n]+)", headers, re.S)
        self.assertRegex(loop[1], r"^default-src 'none'; style-src 'sha256-[A-Za-z0-9+/=]+'$")
        self.assertNotIn("'sha256-", headers.replace(loop[1], ""))
        self.assertNotIn("'nonce-", headers)

        inline = re.compile(r"<script(?![^>]*\bsrc=)([^>]*)>", re.I)
        for page in HTML_PAGES:
            document = (SITE / page).read_text(encoding="utf-8")
            for attrs in inline.findall(document):
                with self.subTest(page=page):
                    self.assertIn(
                        "application/ld+json",
                        attrs,
                        f"{page} has an executable inline script that CSP now blocks",
                    )

    def test_getting_started_is_the_canonical_agent_and_cli_onboarding(self) -> None:
        home = (SITE / "index.html").read_text(encoding="utf-8")
        guide = (SITE / "getting-started" / "index.html").read_text(encoding="utf-8")
        script = (SITE / "app.js").read_text(encoding="utf-8")
        sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        headers = (SITE / "_headers").read_text(encoding="utf-8")

        self.assertIn('/getting-started/', home)
        self.assertIn(f"{CANONICAL_ORIGIN}/getting-started/", guide)
        self.assertIn(f"{CANONICAL_ORIGIN}/getting-started/", sitemap)
        self.assertIn('/getting-started/index.html', headers)
        self.assertIn('data-copy-target="#install-windows"', guide)
        self.assertIn('data-copy-target="#install-posix"', guide)
        self.assertIn('data-copy-target="#agent-prompt"', guide)
        self.assertIn('pip install iconflow', guide)
        self.assertIn('iconflow demo --setup', guide)
        self.assertIn('--out iconflow-demo', guide)
        self.assertNotIn('scripts\\setup.ps1', guide)
        self.assertNotIn('scripts/setup.sh', guide)
        self.assertIn('AGENTS.md', guide)
        self.assertIn('iconflow review', guide)
        self.assertIn('iconflow ship', guide)
        self.assertIn('iconflow case new', guide)
        # `iconflow` has been on PyPI since 0.5.0 (2026-08-22). The page used to
        # warn that it was not; that warning is now false and must not return.
        self.assertIn('pip install iconflow', guide)
        self.assertNotIn('not published on PyPI yet', guide)
        # The clone lands in a directory named after the repository, not the
        # package; `cd iconflow` after cloning ai-iconflow is a broken command.
        self.assertNotIn("\ncd iconflow\n", guide)
        self.assertIn("querySelectorAll('[data-copy-command]')", script)
        self.assertIn('copyButton.dataset.copyTarget', script)
        structured_data = []
        for document in (home, guide):
            json_ld = document.split('<script type="application/ld+json">', 1)[1].split('</script>', 1)[0]
            structured_data.append(json.loads(json_ld))

        homepage_types = {item["@type"] for item in structured_data[0]["@graph"]}
        self.assertEqual({"SoftwareApplication", "SoftwareSourceCode", "WebSite"},
                         homepage_types)
        self.assertEqual("TechArticle", structured_data[1]["@type"])
        # Free is stated as a fact about access, not dressed up as commerce.
        # Rating and price markup on a tool nobody has rated or sold would be
        # rich-result bait, which is exactly the kind of claim this site does
        # not make anywhere else either.
        self.assertNotIn("aggregateRating", home)
        self.assertNotIn('"offers"', home)
        self.assertIn('"isAccessibleForFree": true', home)
        self.assertNotIn("'unsafe-inline'", headers)

    def test_getting_started_keeps_a_static_performance_budget(self) -> None:
        guide_path = SITE / "getting-started" / "index.html"
        guide_css = SITE / "getting-started" / "getting-started.css"
        shared_css = SITE / "styles.css"
        shared_script = SITE / "app.js"
        guide = guide_path.read_text(encoding="utf-8")
        parser = self.parse("getting-started/index.html")

        self.assertLess(guide_path.stat().st_size, 26_000)   # one language menu and the native-size footer
        self.assertLess(guide_css.stat().st_size + shared_css.stat().st_size, 60_000)
        self.assertLess(shared_script.stat().st_size, 8_000)
        self.assertEqual([], parser.images_without_dimensions)
        self.assertRegex(guide, r'<script src="/app\.js(\?v=[A-Za-z0-9]+)?" defer></script>')
        self.assertNotIn("fonts.googleapis.com", guide)
        self.assertNotIn("cdn.", guide)
        self.assertNotIn("<iframe", guide)

    def test_theme_worlds_are_source_bound(self) -> None:
        worlds = (
            "keepsake-knot",
            "catnap-focus",
            "trail-tail",
            "koi-return",
            "quiet-hero",
            "sky-courier",
            "co-op-lock",
            "forest-familiar",
            "boss-helm",
        )
        for slug in worlds:
            with self.subTest(slug=slug):
                svg = SITE / "assets" / "worlds" / f"{slug}.svg"
                native = SITE / "assets" / "worlds" / f"{slug}-16.png"
                receipt = SITE / "assets" / "worlds" / f"{slug}-review.json"
                self.assertTrue(svg.is_file())
                self.assertTrue(native.is_file())
                self.assertTrue(receipt.is_file())
                review = json.loads(receipt.read_text(encoding="utf-8"))
                self.assertEqual(review["source_sha256"], svg_sha256(svg))
                self.assertEqual("ready", review["status"])
                self.assertEqual([], review["warnings"])
                self.assertTrue(all(score >= 4 for score in review["scores"].values()))

    def test_retakes_show_both_sittings_and_their_receipts(self) -> None:
        html = (SITE / "index.html").read_text(encoding="utf-8")
        record = json.loads((ROOT / "gallery" / "retakes.json").read_text(encoding="utf-8"))
        self.assertEqual(12, len(record["cases"]))
        self.assertEqual(12, html.count("data-retake "))
        for item in record["cases"]:
            slug = item["id"]
            with self.subTest(slug=slug):
                out = SITE / "assets" / "gallery" / slug
                for name in ("master.svg", "first-sitting.svg", "16.png"):
                    self.assertIn(f"/assets/gallery/{slug}/{name}", html)
                self.assertEqual((ROOT / "gallery" / "first-sitting" / f"{slug}.svg").read_bytes(),
                                 (out / "first-sitting.svg").read_bytes())
                self.assertNotEqual((out / "master.svg").read_bytes(), (out / "first-sitting.svg").read_bytes())
                review = json.loads((out / "review.json").read_text(encoding="utf-8"))
                self.assertEqual(item["scores"], review["scores"])
                self.assertIn("## Second sitting", (out / "case.md").read_text(encoding="utf-8"))

    def test_badges_link_to_public_products_with_safe_local_icons(self) -> None:
        html = (SITE / "index.html").read_text(encoding="utf-8")
        folder = SITE / "assets" / "products"
        products = json.loads((folder / "products.json").read_text(encoding="utf-8"))["products"]
        self.assertEqual(24, len(products))
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_home_cards.py"), "--verify-only"],
                       check=True, capture_output=True, timeout=60)
        self.assertEqual(24, html.count('class="badge"'))
        self.assertIn("All rights reserved", (folder / "LICENSE").read_text(encoding="utf-8"))
        self.assertEqual({item["icon"] for item in products} | {"LICENSE", "products.json"},
                         {path.name for path in folder.iterdir()})
        for item in products:
            with self.subTest(product=item["id"]):
                self.assertRegex(item["url"], r"^https://[a-z0-9.-]+/$")
                self.assertIn(f'href="{item["url"]}" target="_blank" rel="noopener"', html)
                self.assertIn(f'/assets/products/{item["icon"]}', html)
                if item["icon"].endswith(".svg"):
                    svg = (folder / item["icon"]).read_text(encoding="utf-8")
                    self.assertNotRegex(svg, r"(?i)<script|<foreignObject|\son\w+=|href=.https?:")

    def test_gallery_100_case_admission_contract(self) -> None:
        record = json.loads(
            (SITE / "assets" / "gallery" / "catalog.json").read_text(encoding="utf-8")
        )
        cases = record["cases"]
        selection = record["selection"]
        self.assertEqual(100, record["case_count"])
        self.assertEqual(100, len(cases))
        self.assertEqual(
            {"candidate_count": 111, "admitted": 100, "rejected": 11},
            selection,
        )
        self.assertEqual(11, len(record["rejected"]))
        self.assertEqual(100, len({item["id"] for item in cases}))
        self.assertEqual(list(range(1, 101)), [item["number"] for item in cases])

        for item in cases:
            slug = item["id"]
            with self.subTest(case=slug):
                deploy = SITE / "assets" / "gallery" / slug
                source_case = ROOT / "gallery" / "cases" / slug
                paths = {
                    "svg": deploy / "master.svg",
                    "native": deploy / "16.png",
                    "proof": deploy / "128.png",
                    "large": deploy / "256.png",
                    "silhouette": deploy / "silhouette-128.png",
                    "receipt": deploy / "review.json",
                    "case": deploy / "case.md",
                    "config": source_case / "iconflow.toml",
                }
                for path in paths.values():
                    self.assertTrue(path.is_file(), path)
                self.assertEqual((16, 16), png_size(paths["native"]))
                self.assertEqual((128, 128), png_size(paths["proof"]))
                self.assertEqual((256, 256), png_size(paths["large"]))
                self.assertEqual((128, 128), png_size(paths["silhouette"]))

                review = json.loads(paths["receipt"].read_text(encoding="utf-8"))
                config = load_config(paths["config"])
                validated = load_review_receipt(paths["receipt"], config)
                source_hash = svg_sha256(paths["svg"])
                self.assertEqual(source_hash, item["source_sha256"])
                self.assertEqual(source_hash, review["source_sha256"])
                self.assertEqual(validated.contract_sha256, item["contract_sha256"])
                self.assertEqual(validated.contract_sha256, review["contract_sha256"])
                self.assertEqual(item["title"], review["project"])
                self.assertEqual(item["user_job"], review["user_job"])
                self.assertEqual(item["essence"], review["essence"])
                self.assertEqual(item["signature"], review["signature_device"])
                self.assertEqual(item["scores"], review["scores"])
                self.assertEqual(["web"], review["targets"])
                self.assertEqual("ready", review["status"])
                self.assertEqual([], review["warnings"])
                self.assertTrue(all(score >= 4 for score in review["scores"].values()))

                for field in ("world", "noun", "technique", "cliche", "signature"):
                    self.assertTrue(str(item[field]).strip())
                self.assertEqual(4, len(item["concepts"]))

        html = (SITE / "gallery" / "index.html").read_text(encoding="utf-8")
        script = (SITE / "gallery" / "gallery.js").read_text(encoding="utf-8")
        css = (SITE / "gallery" / "gallery.css").read_text(encoding="utf-8")
        redirects = (SITE / "_redirects").read_text(encoding="utf-8")
        self.assertIn("100 admitted cases", html)
        for key in ("svg", "proof", "receipt", "case", "native", "silhouette"):
            self.assertIn(f"assetUrl(item, '{key}')", script)
            self.assertNotIn(f"item.assets.{key}", script)
        for asset in ("gallery.css", "gallery.js"):
            payload = (SITE / "gallery" / asset).read_text(encoding="utf-8")
            version = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]
            self.assertIn(f"/gallery/{asset}?v={version}", html)
        self.assertIn('data-label-proof="Actual 16×16"', html)
        self.assertIn(".gallery-native img { width: 16px; height: 16px", css)
        self.assertIn(".case-pixel-proof img { width: 16px; height: 16px", css)
        self.assertIn("/imagination/ /gallery/ 301", redirects)

    def test_gallery_is_readable_without_javascript_and_matches_catalog(self) -> None:
        module = load_script("build_gallery_page", ROOT / "scripts/build_gallery_page.py")
        document = (SITE / "gallery/index.html").read_text(encoding="utf-8")
        self.assertEqual(module.render(), document)
        catalog = json.loads((ROOT / "gallery/catalog.json").read_text(encoding="utf-8"))
        from html import escape
        for item in catalog["cases"]:
            self.assertIn(f'id="case-{item["id"]}"', document)
            version = item["source_sha256"][:12]
            self.assertIn(f'href="{item["assets"]["case"]}?v={version}"', document)
            self.assertIn(escape(item["signature"], quote=True), document)
        graph = json.loads(re.search(
            r'<script type="application/ld\+json">(.*?)</script>', document, re.S,
        ).group(1))["@graph"]
        entries = graph[0]["mainEntity"]["itemListElement"]
        self.assertEqual(len(entries), 100)
        self.assertEqual([entry["name"] for entry in entries],
                         [item["title"] for item in catalog["cases"]])
        self.assertEqual(len(re.findall(r'class="gallery-card"', document)), 100)

    def test_gallery_svg_sources_have_canonical_whitespace(self) -> None:
        for root in (ROOT / "gallery" / "cases", SITE / "assets" / "gallery"):
            for path in root.glob("*/master.svg"):
                with self.subTest(path=path.relative_to(ROOT)):
                    lines = path.read_text(encoding="utf-8").splitlines()
                    self.assertTrue(lines)
                    self.assertTrue(all(line == line.rstrip() for line in lines))

    def test_social_signals_admission_contract(self) -> None:
        record = json.loads(
            (SITE / "assets" / "gallery" / "social-signals" / "catalog.json").read_text(encoding="utf-8")
        )
        cases = record["cases"]
        self.assertEqual(20, record["generated_count"])
        self.assertEqual(20, record["admitted_count"])
        self.assertEqual(0, record["rejected_count"])
        self.assertEqual([], record["rejected"])
        self.assertEqual(20, len(cases))
        self.assertEqual(20, len({item["id"] for item in cases}))
        self.assertEqual(MATRIX_STYLES, {item["style"] for item in cases})
        self.assertEqual(20, len([item["style"] for item in cases]))
        self.assertEqual("iconflow-social-signals-2026-08-12-v1", record["seed"])
        expected_styles = list(MATRIX_STYLE_ORDER)
        random.Random(record["seed"]).shuffle(expected_styles)
        self.assertEqual(expected_styles, [item["style"] for item in cases])
        source_set = "\n".join(f"{item['id']}:{item['source_sha256']}" for item in cases) + "\n"
        self.assertEqual(hashlib.sha256(source_set.encode()).hexdigest(), record["source_set_sha256"])

        rejected = set(record["rejected"])
        for item in cases:
            slug = item["id"]
            with self.subTest(signal=slug):
                self.assertNotIn(slug, rejected)
                self.assertEqual(slug, Path(item["assets"]["svg"]).parent.name)
                deploy = SITE / "assets" / "gallery" / "social-signals" / slug
                source = ROOT / "gallery" / "social-signals" / "cases" / slug
                for name in ("master.svg", "16.png", "128.png", "silhouette-128.png", "review.json", "case.md"):
                    self.assertTrue((deploy / name).is_file(), deploy / name)
                svg_text = (deploy / "master.svg").read_text(encoding="utf-8")
                self.assertIn('viewBox="0 0 1024 1024"', svg_text)
                for forbidden in ("<script", "<image", "<foreignobject", "javascript:"):
                    self.assertNotIn(forbidden, svg_text.lower())
                svg_root = ET.fromstring(svg_text)
                for element in svg_root.iter():
                    for attribute, value in element.attrib.items():
                        if attribute.rsplit("}", 1)[-1] in {"href", "src"}:
                            self.assertFalse(value.lower().startswith(("http://", "https://", "//")))
                self.assertEqual((16, 16), png_size(deploy / "16.png"))
                self.assertEqual((128, 128), png_size(deploy / "128.png"))
                self.assertEqual((128, 128), png_size(deploy / "silhouette-128.png"))
                review = json.loads((deploy / "review.json").read_text(encoding="utf-8"))
                validated = load_review_receipt(deploy / "review.json", load_config(source / "iconflow.toml"))
                digest = svg_sha256(deploy / "master.svg")
                self.assertEqual(digest, item["source_sha256"])
                self.assertEqual(digest, review["source_sha256"])
                self.assertEqual(validated.contract_sha256, item["contract_sha256"])
                self.assertEqual("ready", review["status"])
                self.assertEqual([], review["warnings"])
                self.assertTrue(all(score >= 4 for score in review["scores"].values()))

        html = (SITE / "gallery" / "social-signals" / "index.html").read_text(encoding="utf-8")
        script = (SITE / "gallery" / "social-signals" / "social-signals.js").read_text(encoding="utf-8")
        css = (SITE / "gallery" / "social-signals" / "social-signals.css").read_text(encoding="utf-8")
        self.assertIn("independent clean-room", html.lower())
        self.assertIn("not affiliated with or endorsed", html)
        self.assertIn('loading="lazy"', script)
        self.assertIn('width="360" height="360"', script)
        self.assertIn(".signal-native img { width: 16px; height: 16px", css)
        self.assertIn("@media (max-width: 680px)", css)
        public_text = "\n".join((
            html, script,
            (SITE / "assets" / "gallery" / "social-signals" / "catalog.json").read_text(encoding="utf-8"),
        )).lower()
        for platform in (
            "facebook", "youtube", "instagram", "whatsapp", "tiktok", "wechat",
            "telegram", "messenger", "snapchat", "douyin", "kuaishou", "reddit",
            "pinterest", "linkedin", "discord", "threads", "twitch", "bluesky",
        ):
            self.assertNotIn(platform, public_text)

    def test_emoji_matrix_complete_cross_product_contract(self) -> None:
        root = SITE / "assets" / "gallery" / "emoji-matrix"
        record = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
        cells = record["cells"]
        emoji_ids = {item["id"] for item in record["emoji"]}
        styles = {item["id"] for item in record["styles"]}
        self.assertEqual(20, record["emoji_count"])
        self.assertEqual(20, record["style_count"])
        self.assertEqual(400, record["cell_count"])
        self.assertEqual(400, record["generated_count"])
        self.assertEqual(400, record["admitted_count"])
        self.assertEqual(0, record["rejected_count"])
        self.assertEqual([], record["rejected"])
        self.assertEqual(20, len(emoji_ids))
        self.assertEqual(MATRIX_STYLES, styles)
        self.assertEqual(400, len(cells))
        self.assertEqual(400, len({item["id"] for item in cells}))
        self.assertEqual(
            {(emoji_id, style) for emoji_id in emoji_ids for style in styles},
            {(item["emoji_id"], item["style"]) for item in cells},
        )
        source_set = "\n".join(f"{item['id']}:{item['source_sha256']}" for item in cells) + "\n"
        self.assertEqual(hashlib.sha256(source_set.encode()).hexdigest(), record["source_set_sha256"])
        rejected = set(record["rejected"])

        for item in cells:
            with self.subTest(cell=item["id"]):
                self.assertNotIn(item["id"], rejected)
                self.assertEqual(item["id"], f"{item['emoji_id']}--{item['style']}")
                deploy = root / item["emoji_id"] / item["style"]
                source = ROOT / "gallery" / "emoji-matrix" / "cases" / item["emoji_id"] / item["style"]
                for name in ("master.svg", "16.png", "128.png", "silhouette-128.png", "review.json"):
                    self.assertTrue((deploy / name).is_file(), deploy / name)
                svg_text = (deploy / "master.svg").read_text(encoding="utf-8")
                self.assertIn('viewBox="0 0 1024 1024"', svg_text)
                for forbidden in ("<script", "<image", "<foreignobject", "javascript:"):
                    self.assertNotIn(forbidden, svg_text.lower())
                svg_root = ET.fromstring(svg_text)
                for element in svg_root.iter():
                    for attribute, value in element.attrib.items():
                        if attribute.rsplit("}", 1)[-1] in {"href", "src"}:
                            self.assertFalse(value.lower().startswith(("http://", "https://", "//")))
                self.assertEqual((16, 16), png_size(deploy / "16.png"))
                self.assertEqual((128, 128), png_size(deploy / "128.png"))
                self.assertEqual((128, 128), png_size(deploy / "silhouette-128.png"))
                review = json.loads((deploy / "review.json").read_text(encoding="utf-8"))
                validated = load_review_receipt(deploy / "review.json", load_config(source / "iconflow.toml"))
                digest = svg_sha256(deploy / "master.svg")
                self.assertEqual(digest, item["source_sha256"])
                self.assertEqual(digest, review["source_sha256"])
                self.assertEqual(validated.contract_sha256, item["contract_sha256"])
                self.assertEqual("practice", review["specimen_status"])
                self.assertEqual("ready", review["status"])
                self.assertEqual([], review["warnings"])
                self.assertTrue(all(score >= 4 for score in review["scores"].values()))

        checks = json.loads((root / "check-results.json").read_text(encoding="utf-8"))
        self.assertEqual(400, checks["total"])
        self.assertEqual(400, checks["clean"])
        self.assertEqual(0, checks["failed"])
        self.assertEqual(400, len(checks["results"]))
        self.assertEqual(
            {item["id"]: item["source_sha256"] for item in cells},
            {item["id"]: item["source_sha256"] for item in checks["results"]},
        )
        self.assertTrue(all(item["warnings"] == [] for item in checks["results"]))
        self.assertEqual(record["source_set_sha256"], json.loads(
            (root / "review-decision.json").read_text(encoding="utf-8")
        )["source_set_sha256"])

        html = (SITE / "gallery" / "emoji-matrix" / "index.html").read_text(encoding="utf-8")
        script = (SITE / "gallery" / "emoji-matrix" / "emoji-matrix.js").read_text(encoding="utf-8")
        css = (SITE / "gallery" / "emoji-matrix" / "emoji-matrix.css").read_text(encoding="utf-8")
        self.assertIn("practice specimens", html)
        self.assertIn("history.replaceState", script)
        self.assertIn("hashchange", script)
        self.assertIn('loading="lazy"', script)
        self.assertIn("Pixel zoom · native 16px", script)
        self.assertIn(".matrix-native { width: 16px; height: 16px", css)
        self.assertIn("@media (max-width: 680px)", css)

    def test_emoji_matrix_complete_overview_contract(self) -> None:
        root = SITE / "assets" / "gallery" / "emoji-matrix"
        record = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
        overview = record["overview"]
        poster = SITE / overview["asset"].lstrip("/")
        self.assertEqual(2560, overview["width"])
        self.assertEqual(2560, overview["height"])
        self.assertEqual(128, overview["tile_width"])
        self.assertEqual(128, overview["tile_height"])
        self.assertTrue(poster.is_file())
        self.assertEqual(hashlib.sha256(poster.read_bytes()).hexdigest(), overview["sha256"])
        with Image.open(poster) as image:
            self.assertEqual((2560, 2560), image.size)
            self.assertEqual("WEBP", image.format)
        self.assertLess(poster.stat().st_size, 4 * 1024 * 1024)

        page_root = SITE / "gallery" / "emoji-matrix" / "all"
        html = (page_root / "index.html").read_text(encoding="utf-8")
        script = (page_root / "matrix-overview.js").read_text(encoding="utf-8")
        css = (page_root / "matrix-overview.css").read_text(encoding="utf-8")
        self.assertIn('data-matrix-poster', html)
        self.assertNotIn('class="comparison-frame reveal"', html)
        self.assertIn('width="2560" height="2560"', html)
        self.assertIn("complete field", html.lower())
        self.assertIn("practice specimen", html.lower())
        self.assertIn("role=\"gridcell\"", script)
        self.assertIn("ArrowLeft", script)
        self.assertIn("history.replaceState", script)
        self.assertIn("IntersectionObserver", script)
        self.assertIn('loading="lazy"', script)
        self.assertIn("item.assets.svg", script)
        self.assertIn("item.assets.native", script)
        self.assertIn("grid-template-columns: repeat(20", css)
        self.assertIn(".matrix-board { position: relative; grid-area: 2 / 2", css)
        self.assertIn(".row-axis { display: grid; grid-area: 2 / 1", css)
        self.assertIn(".inspector-native img,.focus-proof img { width: 16px; height: 16px", css)
        self.assertIn("@media (max-width: 760px)", css)
        self.assertIn("overflow-x: hidden", css)

    def test_living_archive_is_source_bound_and_mirrored_on_the_homepage(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location("build_archive", ROOT / "scripts" / "build_archive.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(0, module.verify())
        catalog = json.loads((SITE / "assets" / "archive" / "catalog.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(catalog["counts"]["directions"], 100)
        former = [e for e in catalog["entries"] if e["status"] == "former"]
        self.assertEqual(["expanded-living-petal-haypile"], [e["id"] for e in former])
        # The published copy carries a provenance block the frozen source does
        # not (docs/PROVENANCE.md); the binding is about the drawing, so compare
        # the mark itself.
        published = SITE / former[0]["svg"].lstrip("/")
        self.assertIn(module.PROVENANCE_MARK, published.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            bare = Path(tmp) / "former.svg"
            bare.write_text(
                module.strip_provenance(published.read_text(encoding="utf-8")),
                encoding="utf-8", newline="\n",
            )
            self.assertEqual(svg_sha256(ROOT / "brand/history/petal-haypile/master.svg"), svg_sha256(bare))
        for entry in random.Random(7).sample(catalog["entries"], 12):
            self.assertEqual((16, 16), png_size(SITE / entry["proof16"].lstrip("/")))
        home = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="/archive/"', home)
        sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn(f"{CANONICAL_ORIGIN}/archive/", sitemap)

    def test_every_copy_of_the_product_mark_is_current(self) -> None:
        import importlib.util

        spec = importlib.util.spec_from_file_location("build_site_mark", ROOT / "scripts" / "build_site_mark.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for path, payload in module.copies().items():
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                self.assertTrue(module.same(path, payload))
        # The photographer is the product mark. The darkroom still bends the pika.
        home = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-sheet-caller src="/assets/iconflow-mark.svg?v=', home)
        self.assertIn('data-remix-preview src="/assets/archive/expanded-living/petal-haypile.svg"', home)

    def test_collection_routes_are_in_sitemap_and_gallery_navigation(self) -> None:
        sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        gallery = (SITE / "gallery" / "index.html").read_text(encoding="utf-8")
        for route in ("/gallery/social-signals/", "/gallery/emoji-matrix/", "/gallery/emoji-matrix/all/"):
            self.assertIn(f"{CANONICAL_ORIGIN}{route}", sitemap)
            self.assertIn(route, gallery)
        self.assertIn("100 admitted cases", gallery)

    def test_reference_page_is_generated_from_the_build_code(self) -> None:
        """The published icon-size tables must match what the tool ships.

        The page exists to be quoted — by a developer in a hurry and by an
        answer engine that will not come back to check. So it is generated
        from ``iconflow.build`` rather than written, and a build change that
        has not been re-rendered fails here rather than being published as a
        confident, wrong table.
        """
        reference = load_script("build_reference", ROOT / "scripts" / "build_reference.py")
        published = (SITE / "reference" / "icon-sizes" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(reference.render(), published,
                         "run python scripts/build_reference.py")

        # Three of the filenames here read as email addresses to a CDN.
        # Cloudflare's Email Address Obfuscation rewrote icons/128x128@2x.png,
        # tray/tray@16.png and tray/trayTemplate@2x.png at the edge into
        # "[email protected]" links: the repository was right and the served
        # page was wrong, so a developer copying a filename got one that does
        # not exist. &#64; parses to the same character for a reader, a copy
        # and a crawler, while matching no email pattern in the raw HTML.
        body = re.sub(r'<script type="application/ld\+json">.*?</script>', "",
                      published, flags=re.S)
        self.assertNotIn("@", body,
                         "a literal @ outside the JSON-LD block will be "
                         "rewritten by an email obfuscator at the CDN")
        for name in ("128x128&#64;2x.png", "tray&#64;16.png",
                     "trayTemplate&#64;2x.png"):
            with self.subTest(name=name):
                self.assertIn(name, published)

        # Every target the CLI understands has a section a reader can link to.
        for target in reference.build.TARGETS:
            anchor = "web" if target == "pwa" else target
            with self.subTest(target=target):
                self.assertIn(f'id="{anchor}"', published)

        # The route earns its own crawl surface: sitemap entry, cache header,
        # inbound links, and an exemption from the training-crawler block that
        # covers the licensed corpus.
        self.assertIn(f"{CANONICAL_ORIGIN}/reference/icon-sizes/",
                      (SITE / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertIn("\n/reference/icon-sizes/\n"
                      "  Cache-Control: public, max-age=0, must-revalidate",
                      (SITE / "_headers").read_text(encoding="utf-8"))
        self.assertIn("Allow: /reference/", (SITE / "robots.txt").read_text(encoding="utf-8"))
        for page in ("index.html", "getting-started/index.html", "gallery/index.html"):
            with self.subTest(page=page):
                self.assertIn('href="/reference/icon-sizes/"',
                              (SITE / page).read_text(encoding="utf-8"))

    def test_xray_is_client_side_and_discoverable(self) -> None:
        """The 16px X-ray promises that nothing leaves the visitor's device."""
        page = (SITE / "xray" / "index.html").read_text(encoding="utf-8")
        script = (SITE / "xray" / "xray.js").read_text(encoding="utf-8")
        # No network sink for the dropped file: only same-origin samples are
        # fetched, and the CSP forbids blob: images, so files become data: URLs.
        self.assertNotIn("XMLHttpRequest", script)
        self.assertNotIn("sendBeacon", script)
        self.assertNotIn("createObjectURL", script)
        self.assertEqual(re.findall(r"fetch\(([^)]*)\)", script), ["b.dataset.xraySample"])
        self.assertIn("readAsDataURL", script)
        self.assertNotRegex(page, r"<script(?![^>]*\bsrc=)")
        for sample in re.findall(r'data-xray-sample="(/xray/samples/[^"]+)"', page):
            with self.subTest(sample=sample):
                self.assertTrue((SITE / sample.lstrip("/")).is_file())
        self.assertIn(f"{CANONICAL_ORIGIN}/xray/",
                      (SITE / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertIn("\n/xray/index.html\n"
                      "  Cache-Control: public, max-age=0, must-revalidate",
                      (SITE / "_headers").read_text(encoding="utf-8"))
        self.assertIn('href="/xray/"', (SITE / "index.html").read_text(encoding="utf-8"))
        self.assertIn("/xray/", (SITE / "llms.txt").read_text(encoding="utf-8"))

    def test_forge_is_client_side_self_hosted_and_discoverable(self) -> None:
        """Icon Forge promises that the design never leaves the visitor's device."""
        forge = SITE / "forge"
        page = (forge / "index.html").read_text(encoding="utf-8")
        scripts = {path.name: path.read_text(encoding="utf-8") for path in forge.glob("*.js")}
        self.assertEqual({"forge.js", "model.js", "checks.js", "scene.js", "shapefield.js", "collision.js",
                          "kit.js"},
                         set(scripts))
        for name, script in scripts.items():
            with self.subTest(script=name):
                for sink in ("fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource"):
                    self.assertNotIn(sink, script)
                # Every module import stays on this origin: no CDN, no bare
                # specifier (an import map would need an inline script).
                for spec in re.findall(r"""(?:from|import\()\s*['"]([^'"]+)['"]""", script):
                    self.assertTrue(spec.startswith("./"), f"{name} imports {spec}")
        self.assertNotRegex(page, r"<script(?![^>]*\bsrc=)(?![^>]*application/ld\+json)")
        self.assertNotIn("cdn.", page)
        # Share links carry the design in the fragment, which is never sent.
        self.assertIn("/forge/#d=", scripts["forge.js"])

        # three.js is vendored under its exact version with its licence, the
        # copy is byte-for-byte the published build, and the one patched
        # line in OrbitControls is the import that points at it.
        vendor = forge / "vendor" / "three-0.169.0"
        self.assertIn("MIT License", (vendor / "LICENSE").read_text(encoding="utf-8"))
        self.assertEqual(
            "f7cee3c7533449a1505cc12cb5128b89e3d4fd3d7ea62b05f9f5464a217472ee",
            hashlib.sha256((vendor / "three.module.min.js").read_bytes()).hexdigest(),
        )
        controls = (vendor / "OrbitControls.js").read_text(encoding="utf-8")
        self.assertIn("} from './three.module.min.js';", controls)
        self.assertNotIn("from 'three'", controls)
        self.assertIn("three.js", (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8"))

        headers = (SITE / "_headers").read_text(encoding="utf-8")
        self.assertIn("\n/forge/index.html\n"
                      "  Cache-Control: public, max-age=0, must-revalidate", headers)
        self.assertIn("\n/forge/vendor/*\n"
                      "  Cache-Control: public, max-age=31536000, immutable", headers)
        self.assertIn(f"{CANONICAL_ORIGIN}/forge/", (SITE / "sitemap.xml").read_text(encoding="utf-8"))
        home = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertIn('<a href="/forge/">Icon Forge</a>', home)                  # nav
        self.assertIn('class="tool-forge" href="/forge/"', home)              # darkroom
        self.assertIn('href="/forge/"', (SITE / "xray" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("/forge/", (SITE / "llms.txt").read_text(encoding="utf-8"))
        self.assertEqual((1200, 630), png_size(SITE / "assets" / "marketing" / "forge-1200x630.png"))

    def test_forge_neighbourhood_is_the_clis_instrument(self) -> None:
        """The browser port of shapefield shares every constant with the Python one.

        Constants are compared here, without a browser; scripts/forge_parity.py
        renders the collision set through the port in the Chromium CI job.
        """
        from iconflow import neighbours, shapefield

        port = (SITE / "forge" / "shapefield.js").read_text(encoding="utf-8")
        constant = lambda name: re.search(rf"\b{name} = ([0-9.]+);", port).group(1)
        self.assertEqual(shapefield.GRID, int(constant("GRID")))
        self.assertEqual(shapefield.SAMPLE_SIZE, int(constant("SAMPLE_SIZE")))
        self.assertEqual(shapefield.MIN_HOLE_WIDTH, int(constant("MIN_HOLE_WIDTH")))
        self.assertEqual(shapefield.FOOTPRINT_ALPHA, int(constant("FOOTPRINT_ALPHA")))
        self.assertEqual(shapefield.SOLID_ALPHA, int(constant("SOLID_ALPHA")))
        self.assertEqual(shapefield.MIN_FIGURE_SHARE, float(constant("MIN_FIGURE_SHARE")))
        self.assertEqual(shapefield.MAX_FIGURE_EDGE, float(constant("MAX_FIGURE_EDGE")))
        self.assertEqual(shapefield.CARD_COVERAGE, float(constant("CARD_COVERAGE")))
        self.assertEqual(shapefield.CARD_FIGURE_EDGE, float(constant("CARD_FIGURE_EDGE")))
        self.assertEqual(neighbours.COLLISION_RADIUS, float(constant("COLLISION_RADIUS")))
        self.assertIn(f"const GRID_ALPHABET = '{shapefield.GRID_ALPHABET}';", port)

        # The web copy of the generic forms is derived from the index, never edited.
        builder = load_script("build_forge_collision", ROOT / "scripts" / "build_forge_collision.py")
        self.assertEqual(0, builder.main(["--check"]))

    def test_emotes_page_and_packs_are_generated_from_the_set(self) -> None:
        """/emotes/ is rendered from emotes/catalog.json, and its packs hold the current set."""
        import zipfile

        from PIL import Image

        packs = load_script("build_emote_packs", ROOT / "scripts" / "build_emote_packs.py")
        self.assertEqual(0, packs.check())
        catalog = json.loads((SITE / "emotes" / "catalog.json").read_text(encoding="utf-8"))
        slugs = [e["slug"] for e in catalog["emotes"]]
        self.assertGreaterEqual(len(slugs), 50)
        # What the page shows is the 128px upload, at exactly that size.
        for slug in slugs:
            with self.subTest(slug=slug), Image.open(SITE / "emotes" / "png" / f"{slug}-128.png") as image:
                self.assertEqual((128, 128), image.size)
                self.assertEqual("RGBA", image.mode)
        # Twitch's three sizes are really those sizes, and within its upload limit.
        with zipfile.ZipFile(SITE / "emotes" / "iconflow-emotes-twitch.zip") as archive:
            for size in (28, 56, 112):
                data = archive.read(f"joy/joy-{size}.png")
                self.assertLessEqual(len(data), 25_000)
                with Image.open(__import__("io").BytesIO(data)) as image:
                    self.assertEqual((size, size), image.size)
            self.assertIn("CC0-1.0", archive.read("LICENSE").decode("utf-8"))
        # The family the page claims is the family the build measured.
        self.assertEqual(0, catalog["family"]["twins"])
        page = (SITE / "emotes" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Generated by scripts/build_emote_packs.py", page)
        self.assertNotRegex(page, r"<script(?![^>]*\bsrc=)(?![^>]*application/ld\+json)")
        self.assertIn(f"{CANONICAL_ORIGIN}/emotes/", (SITE / "sitemap.xml").read_text(encoding="utf-8"))
        headers = (SITE / "_headers").read_text(encoding="utf-8")
        self.assertIn("\n/emotes/*.zip\n"
                      "  Cache-Control: public, max-age=0, must-revalidate", headers)
        self.assertIn('<a href="/emotes/">Emotes</a>', (SITE / "index.html").read_text(encoding="utf-8"))
        self.assertIn("/emotes/", (SITE / "llms.txt").read_text(encoding="utf-8"))
        self.assertIn('id="emote"', (SITE / "reference" / "icon-sizes" / "index.html").read_text(encoding="utf-8"))
        self.assertEqual((1200, 630), png_size(SITE / "assets" / "marketing" / "emotes-1200x630.png"))

    def test_film_is_self_hosted_content_addressed_and_out_of_functions(self) -> None:
        """The film plays from our own origin, never enters git, and never wakes Functions."""
        manifest = json.loads((ROOT / "docs" / "promo" / "film-manifest.json").read_text(encoding="utf-8"))
        routes = json.loads((SITE / "_routes.json").read_text(encoding="utf-8"))
        self.assertIn("/media/*", routes["exclude"])
        self.assertIn("website/media/", (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())
        headers = (SITE / "_headers").read_text(encoding="utf-8")
        self.assertIn("/media/film/*\n  Cache-Control: public, max-age=31536000, immutable", headers)
        self.assertIn("/media/film/*.vtt\n  Content-Type: text/vtt; charset=utf-8", headers)
        for name, record in manifest["media"].items():
            with self.subTest(name=name):
                self.assertRegex(name, r"^film-[0-9a-f]{8}\.")
                self.assertLessEqual(record["bytes"], 24 * 1024 * 1024)   # Pages rejects files over 25 MiB
        # A translation can follow the release. Keep its bundle and English timing pinned.
        if manifest["release"] == "film-v5":
            self.assertEqual(list(manifest["captions"]), ["en", "es", "ja", "zh-Hant", "zh-Hans"])
        publish = load_script("film_publish", ROOT / "scripts" / "film_publish.py")
        active = publish.site_tracks(manifest)
        self.assertEqual(publish.LANG_ORDER, ["en", "ja", "zh-Hant", "es", "fr"])
        self.assertIn("/captions/*", routes["exclude"])
        self.assertIn("/captions/*.vtt\n  Cache-Control: public, max-age=31536000, immutable\n"
                      "  Content-Type: text/vtt; charset=utf-8", headers)
        timing = [line for line in active[0][2].splitlines() if b" --> " in line]
        self.assertTrue(timing)
        for tag, path, data in active:
            self.assertEqual(timing, [line for line in data.splitlines() if b" --> " in line])
            self.assertIn("film-" + hashlib.sha256(data).hexdigest()[:8] + ".", tag)
            if path.parent == publish.SITE_CAPTIONS:
                self.assertEqual(data, path.read_bytes())
        for prefix in ("", *LANGUAGE_PREFIXES):
            page = f"{prefix}/index.html" if prefix else "index.html"
            with self.subTest(page=page):
                html = (SITE / page).read_text(encoding="utf-8")
                film = html[html.index('id="film"'):html.index('id="remix"')]
                sources = re.findall(r'<source src="/media/film/([^"]+)" type=', film)
                self.assertEqual(sources, [manifest["files"]["webm"], manifest["files"]["mp4"]])   # AV1 first, H.264 always
                self.assertIn('preload="none"', film)
                self.assertIn("playsinline", film)
                self.assertNotIn("autoplay", film)
                self.assertNotRegex(film, r"<(iframe|script)\b")
                self.assertEqual(film.count(" default>"), 1)
                self.assertEqual(re.findall(r'<track [^>]*>', film), [tag for tag, _, _ in active])
                self.assertNotIn("zh-Hans", film)
                language = "zh-Hant" if prefix == "zh-hant" else prefix or "en"
                self.assertIn(f'srclang="{language}"', film)
                self.assertIn(f'/releases/download/{manifest["release"]}/{manifest["release_master"]}', film)
        media = SITE / "media" / "film"
        if media.is_dir():                     # present in a deploying checkout, absent in CI
            for name, record in manifest["media"].items():
                with self.subTest(local=name):
                    self.assertEqual(hashlib.sha256((media / name).read_bytes()).hexdigest(), record["sha256"])

    def test_tray_reference_is_generated_from_the_template_code(self) -> None:
        """The black-square guide must reproduce the failure it explains."""
        reference = load_script(
            "build_tray_reference",
            ROOT / "scripts" / "build_tray_reference.py",
        )
        files = reference.artifacts()
        published = (SITE / "reference" / "tray-icons" / "index.html").read_text(
            encoding="utf-8"
        )
        self.assertEqual(
            reference.render(files),
            published,
            "run python scripts/build_tray_reference.py",
        )
        self.assertEqual(0, reference.verify())

        self.assertEqual(
            {
                "full-card.png",
                "full-card-alpha-template.png",
                "full-card-auto-template.png",
                "tray-color.png",
                "tray-auto-template.png",
            },
            set(files),
        )
        for name, expected in files.items():
            with self.subTest(asset=name):
                path = SITE / "assets" / "reference" / "tray-icons" / name
                self.assertEqual(expected, path.read_bytes())
                self.assertEqual((32, 32), png_size(path))

        body = re.sub(
            r'<script type="application/ld\+json">.*?</script>',
            "",
            published,
            flags=re.S,
        )
        self.assertNotIn(
            "@",
            body,
            "a literal @ outside JSON-LD can corrupt a retina filename at the CDN",
        )
        for fact in (
            "full-card-alpha-template.png",
            "full-card-auto-template.png",
            "tray-auto-template.png",
            "trayTemplate&#64;2x.png",
            "--tray-template-mode auto",
            "iconflow.assemble.to_template",
        ):
            with self.subTest(fact=fact):
                self.assertIn(fact, published)

        for source in (
            "developer.apple.com/documentation/appkit/nsimage/istemplate",
            "developer.apple.com/documentation/swiftui/menubarextra",
            "electronjs.org/docs/latest/api/tray/",
            "electronjs.org/docs/latest/api/native-image",
        ):
            with self.subTest(source=source):
                self.assertIn(source, published)

        self.assertIn(
            f"{CANONICAL_ORIGIN}/reference/tray-icons/",
            (SITE / "sitemap.xml").read_text(encoding="utf-8"),
        )
        self.assertIn(
            "\n/reference/tray-icons/\n"
            "  Cache-Control: public, max-age=0, must-revalidate",
            (SITE / "_headers").read_text(encoding="utf-8"),
        )
        self.assertIn(
            "https://ai-iconflow.com/reference/tray-icons/",
            (SITE / "llms.txt").read_text(encoding="utf-8"),
        )
        self.assertIn(
            "https://ai-iconflow.com/reference/tray-icons/",
            (ROOT / "README.md").read_text(encoding="utf-8"),
        )
        for page in ("reference/icon-sizes/index.html", "gallery/index.html"):
            with self.subTest(inbound=page):
                self.assertIn(
                    'href="/reference/tray-icons/"',
                    (SITE / page).read_text(encoding="utf-8"),
                )

    def test_structured_data_answers_the_questions_search_engines_ask(self) -> None:
        """Every indexed page carries parseable, self-consistent JSON-LD."""
        blocks = re.compile(
            r'<script type="application/ld\+json">(.*?)</script>', re.S)
        seen: dict[str, set[str]] = {}
        for page in HTML_PAGES:
            if page.endswith("404.html"):
                continue
            document = (SITE / page).read_text(encoding="utf-8")
            found = blocks.findall(document)
            with self.subTest(page=page):
                self.assertTrue(found, f"{page} publishes no structured data")
                types = set()
                for raw in found:
                    payload = json.loads(raw)
                    for node in payload.get("@graph", [payload]):
                        types.add(node["@type"])
                seen[page] = types

        # The homepage has to answer "what is this software" in machine terms:
        # category, platforms, price, where to install it from.
        self.assertLessEqual({"WebSite", "SoftwareSourceCode", "SoftwareApplication"},
                             seen["index.html"])
        # The reference page is written to be quoted, so it says what it is,
        # where it sits, and which questions it answers.
        self.assertLessEqual({"TechArticle", "FAQPage", "BreadcrumbList"},
                             seen["reference/icon-sizes/index.html"])
        self.assertLessEqual({"TechArticle", "FAQPage", "BreadcrumbList"},
                             seen["reference/tray-icons/index.html"])
        for page in ("gallery/index.html", "gallery/social-signals/index.html",
                     "gallery/emoji-matrix/index.html",
                     "gallery/emoji-matrix/all/index.html"):
            with self.subTest(page=page):
                self.assertIn("CollectionPage", seen[page])

    def test_every_indexed_page_has_a_distinct_title_and_description(self) -> None:
        """Duplicate titles across a site are the cheapest ranking loss there is."""
        titles: dict[str, str] = {}
        descriptions: dict[str, str] = {}
        for page in HTML_PAGES:
            if page.endswith("404.html"):
                continue
            document = (SITE / page).read_text(encoding="utf-8")
            title = re.search(r"<title>(.*?)</title>", document, re.S)
            description = re.search(
                r'<meta name="description" content="([^"]*)"', document)
            with self.subTest(page=page):
                self.assertIsNotNone(title, f"{page} has no title")
                self.assertIsNotNone(description, f"{page} has no description")
                text = title.group(1).strip()
                # Long enough to describe the page, short enough to survive the
                # ~60-character truncation a result listing applies.
                self.assertGreater(len(text), 20, f"{page} title is too thin")
                self.assertNotIn(text, titles.values(),
                                 f"{page} repeats the title of {titles}")
                titles[page] = text
                summary = description.group(1).strip()
                self.assertGreater(len(summary), 60, f"{page} description is too thin")
                self.assertNotIn(summary, descriptions.values(),
                                 f"{page} repeats a description")
                descriptions[page] = summary


class InternationalisationContractTests(unittest.TestCase):
    """The five-language build: routes, hreflang, catalogs, and typography.

    The structural assertions read the deployed files directly rather than
    asking the builder, so a bug in ``scripts/build_i18n.py`` cannot certify
    its own output.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.i18n = load_script("build_i18n", ROOT / "scripts" / "build_i18n.py")

    def parse(self, page: str) -> _SiteParser:
        parser = _SiteParser()
        parser.feed((SITE / page).read_text(encoding="utf-8"))
        return parser

    def test_builder_verifies_its_own_output_is_current(self) -> None:
        # Catalogs complete, placeholders sound, every generated page and the
        # sitemap/_headers blocks byte-identical to a fresh render.
        self.assertEqual(0, self.i18n.verify())

    def test_every_language_ships_every_translated_page(self) -> None:
        for language in self.i18n.LANGUAGES:
            for page in self.i18n.PAGES:
                name = f"{language.directory}/{page.source}" if language.directory else page.source
                with self.subTest(language=language.code, page=page.source):
                    self.assertTrue((SITE / name).is_file(), name)

    def test_translated_pages_declare_their_language_and_the_full_hreflang_set(self) -> None:
        codes = [language.code for language in self.i18n.LANGUAGES]
        for language in self.i18n.LANGUAGES:
            for page in self.i18n.PAGES:
                name = f"{language.directory}/{page.source}" if language.directory else page.source
                document = (SITE / name).read_text(encoding="utf-8")
                with self.subTest(language=language.code, page=page.source):
                    self.assertIn(f'<html lang="{language.code}">', document)
                    if not page.changefreq:      # 404 is not indexed
                        continue
                    alternates = dict(re.findall(
                        r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', document))
                    self.assertEqual(codes + ["x-default"], list(alternates))
                    for other in self.i18n.LANGUAGES:
                        self.assertEqual(
                            self.i18n.language_url(other, page.route), alternates[other.code])
                    self.assertEqual(self.i18n.language_url(self.i18n.SOURCE_LANGUAGE, page.route),
                                     alternates["x-default"])
                    canonical = re.findall(r'<link rel="canonical" href="([^"]+)">', document)
                    self.assertEqual([self.i18n.language_url(language, page.route)], canonical)
                    self.assertIn(
                        f'<meta property="og:url" content="{self.i18n.language_url(language, page.route)}">',
                        document)

    def test_translated_pages_carry_no_untranslated_markers_or_placeholders(self) -> None:
        for language in self.i18n.LANGUAGES[1:]:
            for page in self.i18n.PAGES:
                document = (SITE / f"{language.directory}/{page.source}").read_text(encoding="utf-8")
                english = (SITE / page.source).read_text(encoding="utf-8")
                with self.subTest(language=language.code, page=page.source):
                    # The placeholder syntax the catalogs use must never reach HTML.
                    self.assertNotRegex(document, r"<(/?)\d+(/?)>")
                    self.assertNotIn("TODO", document)
                    # Runtime tokens survive exactly as often as in the English.
                    for token in ("{size}", "{count}"):
                        self.assertEqual(english.count(token), document.count(token), token)

    def test_translated_pages_keep_the_english_evidence(self) -> None:
        """Commands, file names, mark names and proofs are the artefact."""
        for language in self.i18n.LANGUAGES[1:]:
            home = (SITE / language.directory / "index.html").read_text(encoding="utf-8")
            archive = (SITE / language.directory / "archive" / "index.html").read_text(encoding="utf-8")
            guide = (SITE / language.directory / "getting-started" / "index.html").read_text(encoding="utf-8")
            with self.subTest(language=language.code):
                self.assertIn('data-face="iconflow-half-cat"', home)
                self.assertIn("<code>check</code>", archive)
                self.assertIn("<code>ship</code>", archive)
                self.assertIn("pip install iconflow", guide)
                self.assertIn("iconflow demo --setup", guide)
                self.assertIn("--out iconflow-demo", guide)
                self.assertIn("iconflow review", guide)
                self.assertIn("favicon.ico", home)
                self.assertIn("/assets/proof/icon-16.png", home)
                # The 149 archive readings stay English until a later phase.
                self.assertIn('id="expanded-living-petal-haypile"', archive)
                # The hedge itself is translated; what must survive verbatim is
                # the command it warns about and the registry it names.
                self.assertIn("PyPI", guide)
                self.assertIn("<code>pip install iconflow</code>", guide)

    def test_translated_pages_link_inside_their_own_language(self) -> None:
        routes = {page.route for page in self.i18n.PAGES if page.linked}
        switcher = re.compile(r'<nav class="lang-switch".*?</nav>', re.S)
        for language in self.i18n.LANGUAGES[1:]:
            for page in self.i18n.PAGES:
                document = (SITE / language.directory / page.source).read_text(encoding="utf-8")
                parser = _SiteParser()
                # The switcher is the one place that must point at other languages.
                parser.feed(switcher.sub("", document))
                with self.subTest(language=language.code, page=page.source):
                    for _, reference in parser.references:
                        if not reference.startswith("/") or reference.startswith("//"):
                            continue
                        path = reference.split("#")[0].split("?")[0]
                        self.assertNotIn(
                            path, routes,
                            f"{language.code}/{page.source} still links at the English {path}")
                    self.assertIn(self.i18n.language_path(language, "/"), document)
                    self.assertIn(f'href="{language.prefix}/gallery/"', document)
                    self.assertNotIn(f'href="{language.prefix}/gallery/emoji-matrix/', document)

    def test_language_switcher_is_on_every_page_and_marks_the_current_one(self) -> None:
        for language in self.i18n.LANGUAGES:
            for page in self.i18n.PAGES:
                name = f"{language.directory}/{page.source}" if language.directory else page.source
                document = (SITE / name).read_text(encoding="utf-8")
                with self.subTest(language=language.code, page=page.source):
                    switchers = re.findall(
                        r'<nav class="lang-switch" data-lang-switch aria-label="[^"]+">(.*?)</nav>',
                        document, re.S)
                    self.assertEqual(len(switchers), 1)
                    self.assertEqual(switchers[0].count("<summary "), 1)
                    self.assertNotIn("<b>", switchers[0])
                    self.assertEqual(re.findall(r"<a [^>]*>([^<]+)</a>", switchers[0]),
                                     [current.endonym for current in self.i18n.LANGUAGES])
                    for switcher in switchers:
                        links = re.findall(r'href="([^"]+)"', switcher)
                        self.assertEqual(
                            [self.i18n.language_path(other, page.route) for other in self.i18n.LANGUAGES],
                            links)
                        self.assertEqual(1, switcher.count('aria-current="true"'))
                        current = re.search(r'href="([^"]+)"[^>]*aria-current="true"', switcher)
                        self.assertEqual(self.i18n.language_path(language, page.route), current.group(1))

    def test_sitemap_covers_every_language_url_with_alternates(self) -> None:
        namespaces = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9",
                      "x": "http://www.w3.org/1999/xhtml"}
        tree = ET.parse(SITE / "sitemap.xml")
        locations = [element.text for element in tree.iter(f"{{{namespaces['s']}}}loc")]
        expected = [self.i18n.language_url(language, page.route)
                    for page in self.i18n.PAGES if page.changefreq
                    for language in self.i18n.LANGUAGES]
        for url in expected:
            self.assertIn(url, locations)
        for route, _, _ in self.i18n.ENGLISH_ONLY:
            self.assertIn(f"{CANONICAL_ORIGIN}{route}", locations)
        self.assertEqual(len(expected) + len(self.i18n.ENGLISH_ONLY), len(locations))
        for url in tree.iter(f"{{{namespaces['s']}}}url"):
            alternates = url.findall(f"{{{namespaces['x']}}}link")
            location = url.find(f"{{{namespaces['s']}}}loc").text
            if any(location == f"{CANONICAL_ORIGIN}{route}" for route, _, _ in self.i18n.ENGLISH_ONLY):
                self.assertEqual([], alternates)
                continue
            self.assertEqual(len(self.i18n.LANGUAGES) + 1, len(alternates))

    def test_headers_revalidate_every_language_route(self) -> None:
        headers = (SITE / "_headers").read_text(encoding="utf-8")
        for language in self.i18n.LANGUAGES[1:]:
            for page in self.i18n.PAGES:
                with self.subTest(language=language.code, page=page.route):
                    self.assertIn(f"\n{self.i18n.language_path(language, page.route)}\n"
                                  "  Cache-Control: public, max-age=0, must-revalidate", headers)
        self.assertNotIn("'unsafe-inline'", headers)

    def test_cjk_reading_text_is_system_only_and_headings_are_self_hosted(self) -> None:
        css = (SITE / "styles.css").read_text(encoding="utf-8")
        for selector, face in ((":lang(ja)", "Hiragino Sans"),
                               (":lang(zh-Hant)", "PingFang TC")):
            with self.subTest(selector=selector):
                self.assertIn(f"{selector} {{ --sans:", css)
                self.assertIn(face, css)
        # Only the two display faces are served, and only from this origin.
        faces = re.findall(r'@font-face \{[^}]*src: url\("([^"]+)"\)', css)
        self.assertEqual(["/assets/fonts/display-latin-ja.woff2", "/assets/fonts/display-zh.woff2"],
                         [face.partition("?")[0] for face in faces])
        for face in faces:
            self.assertRegex(face, r"\?v=[a-z0-9]+$")
            self.assertLess((SITE / face.partition("?")[0].lstrip("/")).stat().st_size, 130_000)
        for language in self.i18n.LANGUAGES:
            home = (SITE / language.directory / "index.html").read_text(encoding="utf-8")
            expected = faces[1 if language.code == "zh-Hant" else 0]
            self.assertIn(f'rel="preload" href="{expected}" as="font"', home)
        from scripts import build_site_fonts
        self.assertEqual([], build_site_fonts.check())   # every heading character is in its subset
        self.assertNotIn("fonts.googleapis.com", css)
        self.assertNotIn("fonts.gstatic.com", css)
        # The display type is tracked tight for Latin; CJK must reset it.
        self.assertIn(":lang(ja) h1", css)
        self.assertIn("letter-spacing: 0", css)

    def test_page_copy_lives_in_the_markup_not_in_the_scripts(self) -> None:
        """Every visitor-facing script string reads a data-label with a fallback."""
        for name, labels in (
            ("app.js", ("labelClose", "labelOpen", "labelCopied", "labelSelected", "labelCopy")),
            ("archive.js", ("labelShown", "labelAxes")),
            ("playground.js", ("labelCardOn", "labelCardOff")),
        ):
            script = (SITE / name).read_text(encoding="utf-8")
            for label in labels:
                with self.subTest(script=name, label=label):
                    self.assertIn(label, script)
        home = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-label-open="Open navigation"', home)

    def test_catalogs_are_complete_reviewed_and_free_of_english_leftovers(self) -> None:
        source = json.loads((SITE / "i18n" / "en.json").read_text(encoding="utf-8"))["strings"]
        for language in self.i18n.LANGUAGES[1:]:
            path = SITE / "i18n" / f"{language.code}.json"
            with self.subTest(language=language.code):
                self.assertTrue(path.is_file(), path)
                catalog = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(language.code, catalog["language"])
                strings = catalog["strings"]
                self.assertEqual(sorted(source), sorted(strings))
                self.assertTrue(all(value.strip() for value in strings.values()))
                # A catalog that simply echoes the English is not a translation.
                echoed = [key for key, value in strings.items()
                          if value == source[key]["text"] and len(source[key]["text"]) > 24]
                self.assertLess(len(echoed), 12, f"{language.code} echoes English: {echoed[:6]}")

    def test_evidence_survives_every_translation(self) -> None:
        """A name the visitor types, clicks, or verifies is not translatable."""
        source = json.loads((SITE / "i18n" / "en.json").read_text(encoding="utf-8"))["strings"]
        for language in self.i18n.LANGUAGES[1:]:
            strings = json.loads(
                (SITE / "i18n" / f"{language.code}.json").read_text(encoding="utf-8"))["strings"]
            for key, entry in source.items():
                lost = [name for name in self.i18n.EVIDENCE
                        if name in entry["text"] and name not in strings[key]]
                with self.subTest(language=language.code, key=key):
                    self.assertEqual([], lost, entry["text"][:70])

    def test_glossary_is_machine_readable_and_mostly_followed(self) -> None:
        """The terminology table in GLOSSARY.md is parsed, not just prose.

        Adherence is reported, never gated: inflection ("revisa" for
        "revisión"), gender agreement and compounds ("カラートレイ") all read as
        misses while being correct, so the number is a smell test, not a score.
        """
        glossary = self.i18n.load_glossary()
        source = self.i18n.extract(write=False)
        self.assertEqual({language.code for language in self.i18n.LANGUAGES[1:]}, set(glossary))
        for code, terms in glossary.items():
            with self.subTest(language=code):
                self.assertGreater(len(terms), 20, "the terminology table did not parse")
                self.assertIn("silhouette", terms)
                hit, total, _ = self.i18n.glossary_report(
                    source, self.i18n.load_catalog(code), terms)
                # Deliberately loose. Spanish inflection alone ("renderizado"
                # for "renderizar") costs ~10 points, so the floor catches a
                # term splitting in two, not a catalog being imperfect.
                self.assertGreater(hit / total, 0.75, f"{code} drifted from the glossary")

    def test_placeholder_contract_round_trips(self) -> None:
        unit = self.i18n.Unit()
        unit.add_text("clean ")
        unit.atomic_slot("<code>check</code>")
        unit.add_text(" and ")
        index = unit.open_slot('<a href="/x">')
        unit.add_text("ship")
        unit.close_slot(index, "</a>")
        self.assertEqual("clean <0/> and <1>ship</1>", unit.message)
        self.assertEqual("", unit.problem("<1>出荷</1>と <0/>"))
        self.assertEqual('<a href="/x">出荷</a>と <code>check</code>',
                         unit.render("<1>出荷</1>と <0/>"))
        self.assertIn("dropped", unit.problem("clean <0/>"))
        self.assertIn("self-closing", unit.problem("<0>x</0><1>y</1>"))
        self.assertIn("never closed", unit.problem("<0/><1>y"))
        self.assertIn("&lt;", unit.render("<0/> a < b <1>c</1>"))


if __name__ == "__main__":
    unittest.main()
