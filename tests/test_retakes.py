# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2027 snowyukitty · https://ai-iconflow.com
"""Public evidence for gallery redraws and the first-sitting comparison."""

from __future__ import annotations

import base64
import hashlib
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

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

    def test_august_subjects_and_drawings_stay_together(self):
        # August admission at f11fa5f. Hash the actual SVG files, including
        # whitespace, alongside the public brief in its original case order.
        # A clean source archive can check the pairing without Git history.
        fields = ("number", "id", "title", "noun", "user_job", "world", "essence")
        rows = []
        for case in build_retakes.read(GALLERY / "catalog.json")["cases"]:
            slug = case["id"]
            original = GALLERY / "first-sitting" / f"{slug}.svg"
            if not original.exists():
                original = GALLERY / "cases" / slug / "master.svg"
            drawing = hashlib.sha256(original.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            rows.append([*(case[key] for key in fields), drawing])
        encoded = json.dumps(rows, separators=(",", ":")).encode("ascii")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(),
                         "67b228307ff892ed2ded135a0cbd9318f67d25d49c0773e84818726f46ac2eb6")

    def test_every_august_drawing_has_one_decision_and_one_current_source(self):
        record = build_retakes.read(build_retakes.RECORD)
        entries = {entry["id"]: entry for entry in build_retakes.read(GALLERY / "catalog.json")["cases"]}
        december = {entry["id"] for entry in build_retakes.read(GALLERY / "retakes.json")["cases"]}
        redraws = {entry["id"] for entry in record["cases"]}
        held = {entry["id"] for entry in record["kept"]}
        self.assertEqual((12, 82, 6), (len(december), len(redraws), len(held)))
        self.assertEqual(set(entries), december | redraws | held)
        self.assertEqual(held, {"catnap-focus", "koi-return", "quiet-hero", "boss-helm",
                                "folded-map-folio", "kalimba-bridge"})
        build_retakes.validate_record(record, entries, december)
        original = record["kept"][0]
        for change in ({"id": next(iter(redraws))}, {"judge": original["author"]}, {"reason": ""},
                       {"source_sha256": "0" * 64}, {"contract_sha256": "0" * 64}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                build_retakes.validate_record({**record, "kept": [{**original, **change}]}, entries, december)
        for slug in held:
            self.assertFalse((GALLERY / "first-sitting" / f"{slug}.svg").exists())
            self.assertFalse((SITE / "assets/gallery" / slug / "first-sitting.svg").exists())

    def test_gallery_contact_sheets_use_each_approved_crop(self):
        with TemporaryDirectory() as folder, patch.object(build_gallery, "REVIEW_ROOT", Path(folder)), \
                patch.object(build_gallery, "_make_review_montages"), \
                patch.object(build_gallery, "contact_sheet") as draw:
            build_gallery.reviews_only()
        self.assertEqual(100, draw.call_count)
        for call in draw.call_args_list:
            master = call.args[0]
            with self.subTest(slug=master.parent.name):
                config = build_retakes.load_config(master.with_name("iconflow.toml"))
                self.assertEqual(config.master_path, master)
                self.assertEqual(config.maskable_scale, call.kwargs["maskable_scale"])
                self.assertEqual(config.background_color, call.kwargs["background_color"])
                self.assertEqual(config.color_scheme, call.kwargs["color_scheme"])
                self.assertEqual(config.color_scheme, call.kwargs["rasterizer"].color_scheme)

    def test_gallery_brief_cannot_point_at_a_different_master(self):
        with TemporaryDirectory() as folder:
            here = Path(folder)
            ref = GALLERY / "cases/record-sleeve/iconflow.toml"
            text = ref.read_text(encoding="utf-8").replace('master = "master.svg"', 'master = "earlier.svg"')
            (here / "iconflow.toml").write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "published master"):
                build_gallery._gallery_config(here / "master.svg")

    def test_historical_importer_protects_a_kept_receipt(self):
        catalog = build_retakes.read(GALLERY / "catalog.json")
        record = build_retakes.read(build_retakes.RECORD)
        held = record["kept"][0]["id"]
        case = next(row for row in catalog["cases"] if row["id"] == held)
        with TemporaryDirectory() as folder:
            copy = Path(folder) / "catalog.json"
            with patch.object(build_gallery, "CATALOG_PATH", copy):
                for field in ("source_sha256", "contract_sha256"):
                    with self.subTest(field=field), patch.dict(case, {field: "0" * 64}):
                        copy.write_text(json.dumps(catalog), encoding="utf-8")
                        with self.assertRaisesRegex(ValueError, "kept original"):
                            build_gallery._later_sittings()
                catalog["cases"].append(case)
                copy.write_text(json.dumps(catalog), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Repeated case ID"):
                    build_gallery._later_sittings()

    def test_gallery_comparisons_cannot_mix_up_the_two_sittings(self):
        page = GalleryCards()
        page.feed((SITE / "gallery/index.html").read_text(encoding="utf-8"))
        record = build_retakes.read(build_retakes.RECORD)
        kept = {item["id"] for item in record["kept"]}
        protected = build_gallery._later_sittings()
        self.assertEqual(len(protected), 100)
        self.assertEqual(len(page.originals), 94)
        self.assertEqual(set(protected) - kept, set(page.originals))
        for item in record["kept"]:
            self.assertEqual(protected[item["id"]]["source_sha256"], item["source_sha256"])
            self.assertEqual(protected[item["id"]]["contract_sha256"], item["contract_sha256"])
        self.assertEqual({p.stem for p in (GALLERY / "first-sitting").glob("*.svg")}, set(page.originals))
        # The original 16px PNGs from the August admission, in slug order.
        august = sorted((GALLERY / "first-sitting").glob("*.png"), key=lambda f: f.stem)
        self.assertEqual({p.stem for p in august}, set(page.originals))
        self.assertEqual(hashlib.sha256(b"".join(p.read_bytes() for p in august)).hexdigest(),
                         "e594932e6e74645601a012925394f86629237bc3499ddae599057a0d3750bc4c")
        for slug, attrs in page.originals.items():
            with self.subTest(case=slug):
                old = (GALLERY / "first-sitting" / f"{slug}.svg").read_bytes()
                self.assertEqual(old, (SITE / attrs["data-original"].lstrip("/")).read_bytes())
                mime, data = attrs["data-thumb"].split(",", 1)
                self.assertEqual("data:image/svg+xml;base64", mime)
                self.assertEqual(old, base64.b64decode(data, validate=True))
                mime, data = attrs["data-august"].split(",", 1)
                self.assertEqual("data:image/png;base64", mime)
                preview = base64.b64decode(data, validate=True)
                self.assertEqual(preview, (GALLERY / "first-sitting" / f"{slug}.png").read_bytes())
                self.assertNotEqual(preview, (GALLERY / "cases" / slug / "renders/16.png").read_bytes())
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
