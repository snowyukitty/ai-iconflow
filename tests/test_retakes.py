# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2027 snowyukitty · https://ai-iconflow.com
"""Public evidence for gallery redraws and the first-sitting comparison."""

from __future__ import annotations

import base64
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path

from scripts import build_gallery, build_retakes

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / "gallery"
SITE = ROOT / "website"


class GalleryCards(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.originals: dict[str, dict] = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "article" and "data-original" in attributes:
            self.originals[attributes["data-case-id"]] = attributes


class TestSittings(unittest.TestCase):
    def test_current_drawing_keeps_its_first_sitting_and_its_own_receipt(self):
        record, expected = build_retakes.collect()
        build_retakes.check_or_write(expected, verify=True)
        self.assertTrue(record["cases"])
        for item in record["cases"]:
            slug = item["id"]
            with self.subTest(case=slug):
                published = SITE / "assets" / "gallery" / slug
                build_retakes.verify_native(item, (published / "16.png").read_bytes())
                text = (published / "case.md").read_text(encoding="utf-8")
                self.assertEqual(1, text.count("## Third sitting, "))
                self.assertIn(item["revision"], text)
                self.assertIn(item["cue"], text)
                self.assertIn(f"Drawing by {item['author']}. Visual review by {item['judge']}.", text)
                receipt = json.loads((published / "review.json").read_text(encoding="utf-8"))
                self.assertEqual(receipt["reviewer"]["name"], item["judge"])
                self.assertTrue(receipt["review_surface"]["audited_plan"])
                self.assertTrue(receipt["artifacts"]["contact_sheet_sha256"])
                self.assertTrue(receipt["artifacts"]["targets_sha256"])
                self.assertTrue(receipt["plan"]["files"]["favicon.ico"]["sha256"])
                self.assertEqual(text, build_retakes.case_record(text, item, receipt))

    def test_gallery_comparisons_cannot_mix_up_the_two_sittings(self):
        page = GalleryCards()
        page.feed((SITE / "gallery/index.html").read_text(encoding="utf-8"))
        self.assertEqual(set(build_gallery._later_sittings()), set(page.originals))
        self.assertEqual({p.stem for p in (GALLERY / "first-sitting").glob("*.svg")}, set(page.originals))
        for slug, attrs in page.originals.items():
            with self.subTest(case=slug):
                old = (GALLERY / "first-sitting" / f"{slug}.svg").read_bytes()
                self.assertEqual(old, (SITE / attrs["data-original"].lstrip("/")).read_bytes())
                mime, data = attrs["data-thumb"].split(",", 1)
                self.assertEqual("data:image/svg+xml;base64", mime)
                self.assertEqual(old, base64.b64decode(data, validate=True))
                self.assertNotEqual(old, (GALLERY / "cases" / slug / "master.svg").read_bytes())

    def test_invalid_replacement_cannot_erase_another_case_or_approve_itself(self):
        record = build_retakes.read(build_retakes.RECORD)
        original = record["cases"][0]
        slug = original["id"]
        for change in ({"judge": original["author"]}, {"author": "Studio (A)", "judge": "studio (B)"},
                       {"drawing_contributor": original["judge"]},
                       {"concepts": ["one", "Two", "three", " two "]}, {"original_sha256": "0" * 64},
                       {"concepts": ["one draft"] * 4}, {"face": "?"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                build_retakes.validate_record({"schema": 1, "cases": [{**original, **change}]}, {slug: {}}, set())
        with self.assertRaises(ValueError):
            build_retakes.validate_record(record, {slug: {}}, {slug})
        wrong_frame = (GALLERY / "cases" / slug / "renders/128.png").read_bytes()
        with self.assertRaises(ValueError):
            build_retakes.verify_native(original, wrong_frame)
