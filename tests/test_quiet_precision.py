# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""The shared surfaces must keep telling the same product truth."""
import base64
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

import iconflow
from iconflow import agentkit
from iconflow.casebook import format_stats, stats
from scripts.site_chrome import primary_nav, product_metadata

ROOT = Path(__file__).resolve().parents[1]


class NavigationParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "nav" and attrs.get("id") == "site-nav":
            self.inside = True
        if tag == "a" and self.inside:
            self.links.append(attrs)

    def handle_endtag(self, tag):
        if tag == "nav":
            self.inside = False


class QuietPrecisionTests(unittest.TestCase):
    def test_all_pages_share_seven_primary_destinations_and_exact_current_page(self):
        expected = ["/xray/", "/forge/", "/emotes/", "/getting-started/", "/gallery/",
                    "/how-icons-are-made/", "https://github.com/snowyukitty/ai-iconflow"]
        for path in (ROOT / "website").rglob("*.html"):
            relative = path.relative_to(ROOT / "website")
            if relative.parts[0] in ("assets", "forge") and relative.name != "index.html":
                continue
            with self.subTest(page=relative):
                parser = NavigationParser()
                parser.feed(path.read_text(encoding="utf-8"))
                prefix = relative.parts[0] if relative.parts[0] in ("es", "ja", "zh-hant", "zh-hans") else ""
                canonical = [re.sub(r"^/(es|ja|zh-hant|zh-hans)(?=/)", "", a["href"])
                             for a in parser.links]
                self.assertEqual(canonical, expected)
                route = "/" + relative.as_posix().removesuffix("index.html")
                if prefix:
                    route = route.removeprefix("/" + prefix)
                for link, href in zip(parser.links, canonical):
                    self.assertEqual(link.get("aria-current"), "page" if href == route else None)

    def test_version_comes_from_package_in_every_homepage(self):
        for prefix in ("", "es", "ja", "zh-hant", "zh-hans"):
            text = (ROOT / "website" / prefix / "index.html").read_text(encoding="utf-8")
            self.assertEqual(re.findall(r'"softwareVersion": "([^"]+)"', text), [iconflow.__version__])
        with patch.object(iconflow, "__version__", "99.1.2"):
            self.assertEqual(product_metadata('{"softwareVersion": "old"}'),
                             '{"softwareVersion": "99.1.2"}')

    def test_stats_limit_is_presentation_only_and_all_restores_full_lists(self):
        aggregate = stats([])
        aggregate["cases"] = 20
        for key in ("devices", "families", "device_families", "concept_lenses", "statuses"):
            aggregate[key] = {f"entry-{n:02d}": 20 - n for n in range(12)}
        before = json.dumps(aggregate, sort_keys=True)
        compact = "\n".join(format_stats(aggregate))
        full = "\n".join(format_stats(aggregate, all_items=True))
        self.assertEqual(compact.count("(+4 more; use --all)"), 5)
        self.assertNotIn("entry-08", compact)
        self.assertIn("entry-07 x13", compact)
        self.assertIn("entry-11 x9", full)
        self.assertNotIn("more; use --all", full)
        self.assertEqual(json.dumps(aggregate, sort_keys=True), before)

    def test_lab_embeds_the_current_packaged_product_mark(self):
        # The demo already carries the identity into wheels: do not add a second
        # logo copy or ask a consumer's browser to fetch the IconFlow website.
        mark = agentkit.resource("demo", "master.svg").read_bytes()
        self.assertEqual(mark, (ROOT / "brand/master.svg").read_bytes())
        from iconflow.review import _data_url
        uri = _data_url(mark, "image/svg+xml")
        self.assertEqual(base64.b64decode(uri.split(",", 1)[1]), mark)
        source = (ROOT / "iconflow/review.py").read_text(encoding="utf-8")
        self.assertIn("_data_url(agentkit.resource('demo', 'master.svg')", source)
        self.assertNotIn("M256 288H640V448", source)

    def test_primary_navigation_marks_only_its_current_destination(self):
        self.assertEqual(primary_nav("/forge/").count('aria-current="page"'), 1)
        self.assertNotIn('aria-current="page"', primary_nav("/archive/"))
