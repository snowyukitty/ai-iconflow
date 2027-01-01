# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Rebuild the 100-case public catalog in its original admission order.

The batch manifests establish membership. The later sittings bind every
decision, including decisions to keep an original. Verify the files and
receipts in place before writing the catalog. Scores are review inputs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from iconflow.config import load_config, load_review_receipt
from iconflow.qa import check
from iconflow.review import contact_sheet
from iconflow.session import RenderSession


ROOT = Path(__file__).resolve().parents[1]
BATCH_ROOT = ROOT / "work" / "gallery-100"
BATCHES = ("batch-grok", "batch-luna", "batch-theme")
SELECTION = ROOT / "gallery" / "selection.json"
SOURCE_ROOT = ROOT / "gallery" / "cases"
DEPLOY_ROOT = ROOT / "website" / "assets" / "gallery"
CATALOG_PATH = ROOT / "gallery" / "catalog.json"
DEPLOY_CATALOG = DEPLOY_ROOT / "catalog.json"
REVIEW_ROOT = BATCH_ROOT / "reviews"
REVIEW_MONTAGE_ROOT = BATCH_ROOT / "review-montages"
FINAL_CONTACT_ROOT = BATCH_ROOT / "final-contacts"
EXISTING_ATLAS = ROOT / "website" / "assets" / "atlas" / "edition-01.json"
CASEBOOK = ROOT / "casebook"
DATE = "2026-08-12"
REQUIRED_FIELDS = {
    "id", "title", "world", "user_job", "essence", "noun", "technique",
    "cliche", "signature", "concepts", "svg",
}


def _read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _font(size: int):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _load_batches() -> list[dict[str, object]]:
    items: list[dict[str, object]] = []
    for batch in BATCHES:
        manifest_path = BATCH_ROOT / batch / "manifest.json"
        manifest = _read_json(manifest_path)
        if isinstance(manifest, dict):
            manifest = manifest.get("items")
        if not isinstance(manifest, list) or len(manifest) != 34:
            raise ValueError(f"{manifest_path}: expected exactly 34 items")
        for raw in manifest:
            if not isinstance(raw, dict) or not REQUIRED_FIELDS <= raw.keys():
                raise ValueError(f"{manifest_path}: malformed item {raw!r}")
            item = dict(raw)
            slug = str(item["id"])
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
                raise ValueError(f"invalid gallery id: {slug}")
            if not isinstance(item["concepts"], list) or len(item["concepts"]) != 4:
                raise ValueError(f"{slug}: concepts must contain exactly four lenses")
            source = manifest_path.parent / str(item["svg"])
            if not source.is_file():
                raise ValueError(f"{slug}: missing SVG {source}")
            item["batch"] = batch
            items.append(item)
    ids = [str(item["id"]) for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError("batch candidate IDs must be globally unique")
    return items


def _existing_items() -> list[dict[str, object]]:
    atlas = _read_json(EXISTING_ATLAS)
    if not isinstance(atlas, dict) or len(atlas.get("admitted", [])) != 9:
        raise ValueError("Edition 01 must contribute exactly nine admitted cases")
    return atlas["admitted"]


def _make_contacts(catalog: list[dict[str, object]]) -> None:
    FINAL_CONTACT_ROOT.mkdir(parents=True, exist_ok=True)
    font = _font(18)
    small = _font(13)
    per_page = 25
    for page_index in range(0, len(catalog), per_page):
        page = catalog[page_index:page_index + per_page]
        cell_w, cell_h = 260, 270
        sheet = Image.new("RGB", (cell_w * 5, cell_h * 5), "#15161B")
        draw = ImageDraw.Draw(sheet)
        for offset, item in enumerate(page):
            x = (offset % 5) * cell_w
            y = (offset // 5) * cell_h
            slug = str(item["id"])
            render_dir = SOURCE_ROOT / slug / "renders"
            icon = Image.open(render_dir / "128.png").convert("RGBA")
            native = Image.open(render_dir / "16.png").convert("RGBA").resize((96, 96), Image.Resampling.NEAREST)
            silhouette = Image.open(render_dir / "silhouette-128.png").convert("RGBA").resize((72, 72))
            draw.rounded_rectangle((x + 10, y + 10, x + 146, y + 154), 12, fill="#FFF4E8")
            draw.rounded_rectangle((x + 146, y + 10, x + 252, y + 112), 12, fill="#FFF4E8")
            draw.rounded_rectangle((x + 154, y + 112, x + 246, y + 204), 10, fill="#FFFFFF")
            sheet.paste(icon, (x + 18, y + 18), icon)
            sheet.paste(native, (x + 150, y + 18), native)
            sheet.paste(silhouette, (x + 164, y + 122), silhouette)
            draw.text((x + 18, y + 211), str(item["title"])[:23], fill="#FFF4E8", font=font)
            draw.text((x + 18, y + 239), f"{item['world']} · {item['technique']}"[:34], fill="#A5A6AD", font=small)
            draw.text((x + 150, y + 116), "16px", fill="#FF766D", font=small)
        number = page_index // per_page + 1
        sheet.save(FINAL_CONTACT_ROOT / f"gallery-{number}.png", optimize=True)


def _make_review_montages(catalog: list[dict[str, object]]) -> None:
    """Make the 100 full review sheets practical to inspect as ten pages."""
    REVIEW_MONTAGE_ROOT.mkdir(parents=True, exist_ok=True)
    font = _font(15)
    per_page = 10
    cell_w, cell_h = 320, 410
    for page_index in range(0, len(catalog), per_page):
        page = catalog[page_index:page_index + per_page]
        sheet = Image.new("RGB", (cell_w * 5, cell_h * 2), "#111216")
        draw = ImageDraw.Draw(sheet)
        for offset, item in enumerate(page):
            x = (offset % 5) * cell_w
            y = (offset // 5) * cell_h
            slug = str(item["id"])
            review = Image.open(REVIEW_ROOT / f"{slug}.png").convert("RGB")
            review.thumbnail((300, 360), Image.Resampling.LANCZOS)
            sheet.paste(review, (x + 10, y + 10))
            draw.text(
                (x + 10, y + 376),
                f"{int(item['number']):03d} · {item['title']}"[:34],
                fill="#FFF4E8",
                font=font,
            )
        number = page_index // per_page + 1
        sheet.save(REVIEW_MONTAGE_ROOT / f"reviews-{number}.png", optimize=True)


def _later_sittings() -> dict[str, dict]:
    """Protect both redraws and decisions to keep the August original."""
    december = json.loads((ROOT / "gallery/retakes.json").read_text(encoding="utf-8"))
    third = json.loads((ROOT / "gallery/third-sitting.json").read_text(encoding="utf-8"))
    current = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))["cases"]
    entries = {case["id"]: case for case in current}
    if len(current) != len(entries):
        raise ValueError("Repeated case ID in the public catalog")
    protected = {}
    for item in [*december["cases"], *third["cases"], *third["kept"]]:
        slug = item["id"]
        if slug not in entries or slug in protected:
            raise ValueError(f"{slug}: unknown or repeated gallery decision")
        protected[slug] = entries[slug]
    for original in third["kept"]:
        slug = original["id"]
        for field in ("source_sha256", "contract_sha256"):
            if protected[slug][field] != original[field]:
                raise ValueError(f"{slug}: kept original differs from its recorded {field}")
    if protected.keys() != entries.keys():
        raise ValueError("Every admitted case must have a recorded gallery decision")
    return protected


def build(*, with_reviews: bool) -> None:
    batch_items = _load_batches()
    existing = _existing_items()
    overlap = {str(item["id"]) for item in existing} & {
        str(item["id"]) for item in batch_items
    }
    if overlap:
        raise ValueError(f"new gallery IDs collide with admitted cases: {sorted(overlap)}")
    selection = _read_json(SELECTION)
    if not isinstance(selection, dict) or not isinstance(selection.get("rejected"), list):
        raise ValueError("gallery/selection.json must contain a rejected array")
    if (
        selection.get("candidate_count") != 111
        or selection.get("admitted_count") != 100
        or selection.get("rejected_count") != 11
    ):
        raise ValueError("selection edition counts must be 111 / 100 / 11")
    rejected = set(selection["rejected"])
    reasons = selection.get("reasons")
    if not isinstance(reasons, dict) or set(reasons) != rejected or not all(
        isinstance(reason, str) and reason.strip() for reason in reasons.values()
    ):
        raise ValueError("every rejected candidate needs one non-empty reason")
    candidate_ids = {str(item["id"]) for item in batch_items}
    if len(rejected) != 11 or not rejected <= candidate_ids:
        raise ValueError("selection must reject exactly 11 known batch candidates")
    selected = [item for item in batch_items if item["id"] not in rejected]
    if len(selected) != 91:
        raise ValueError("selection must yield exactly 91 new cases")
    all_items = existing + selected
    if len(all_items) != 100:
        raise ValueError("public gallery must contain exactly 100 cases")

    later = _later_sittings()
    if {item["id"] for item in all_items} != later.keys():
        raise ValueError("Historical selection differs from the reviewed edition")
    catalog = [later[str(item["id"])] for item in all_items]
    with RenderSession() as session:
        for number, case in enumerate(catalog, start=1):
            _verify_tracked_case(number, case, session)

    record = {
        "schema_version": 1,
        "generated_on": DATE,
        "case_count": len(catalog),
        "selection": {"candidate_count": 111, "admitted": 100, "rejected": 11},
        "cases": catalog,
        "rejected": sorted(rejected),
    }
    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    CATALOG_PATH.write_text(text, encoding="utf-8", newline="\n")
    DEPLOY_CATALOG.write_text(text, encoding="utf-8", newline="\n")
    _make_contacts(catalog)

    if with_reviews:
        reviews_only()

    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    print(f"gallery: {len(catalog)} cases, catalog sha256={digest}")
    print(f"contacts: {FINAL_CONTACT_ROOT}")


def _gallery_config(master: Path):
    config = load_config(master.with_name("iconflow.toml"))
    if config.master_path != master.resolve():
        raise ValueError(f"{master.parent.name}: receipt must cover the published master")
    return config


def _verify_tracked_case(number: int, item: object, session: RenderSession) -> None:
    if not isinstance(item, dict) or item.get("number") != number:
        raise ValueError(f"gallery case {number}: malformed or out of order")
    slug = str(item["id"])
    source_dir = SOURCE_ROOT / slug
    deploy_dir = DEPLOY_ROOT / slug
    master = source_dir / "master.svg"
    receipt_path = source_dir / "master-review.json"
    case_path = CASEBOOK / f"{DATE}-{slug}.md"
    source_assets = {
        "master.svg": master,
        "review.json": receipt_path,
        "16.png": source_dir / "renders" / "16.png",
        "128.png": source_dir / "renders" / "128.png",
        "256.png": source_dir / "renders" / "256.png",
        "silhouette-128.png": source_dir / "renders" / "silhouette-128.png",
        "case.md": case_path,
    }
    for name, source_asset in source_assets.items():
        deploy_asset = deploy_dir / name
        if not source_asset.is_file() or not deploy_asset.is_file():
            raise ValueError(f"{slug}: missing source or deploy evidence for {name}")
        if source_asset.read_bytes() != deploy_asset.read_bytes():
            raise ValueError(f"{slug}: source and deploy evidence differ for {name}")
    config = _gallery_config(master)
    warnings = check(
        master, rasterizer=session.rasterizer(config.color_scheme),
        color_scheme=config.color_scheme, maskable_bg=config.background_color,
        maskable_scale=config.maskable_scale, maskable_svg=config.maskable_svg_path,
    )
    if warnings:
        raise ValueError(f"{slug}: IconFlow check warnings: {warnings}")
    receipt = load_review_receipt(receipt_path, config)
    if item.get("source_sha256") != receipt.source_sha256:
        raise ValueError(f"{slug}: catalog source hash drift")
    if item.get("contract_sha256") != receipt.contract_sha256:
        raise ValueError(f"{slug}: catalog review contract drift")
    if item.get("scores") != receipt.scores:
        raise ValueError(f"{slug}: catalog review scores drift")
    for name, size in {
        "16.png": (16, 16),
        "128.png": (128, 128),
        "256.png": (256, 256),
        "silhouette-128.png": (128, 128),
    }.items():
        with Image.open(source_assets[name]) as image:
            if image.size != size:
                raise ValueError(f"{slug}: {name} must be {size[0]}x{size[1]}")


def verify_tracked() -> None:
    """Verify the tracked public edition without private batch workspaces."""
    catalog_bytes = CATALOG_PATH.read_bytes()
    if catalog_bytes != DEPLOY_CATALOG.read_bytes():
        raise ValueError("source and deployed gallery catalogs differ")
    record = _read_json(CATALOG_PATH)
    if not isinstance(record, dict):
        raise ValueError("gallery catalog must be a JSON object")
    if record.get("case_count") != 100 or record.get("selection") != {
        "candidate_count": 111,
        "admitted": 100,
        "rejected": 11,
    }:
        raise ValueError("tracked gallery edition must preserve the 111 / 100 / 11 contract")
    catalog = record.get("cases")
    rejected = record.get("rejected")
    if not isinstance(catalog, list) or len(catalog) != 100:
        raise ValueError("tracked gallery catalog must contain exactly 100 cases")
    if not isinstance(rejected, list) or len(rejected) != 11:
        raise ValueError("tracked gallery catalog must contain exactly 11 rejected IDs")
    ids = [item.get("id") for item in catalog if isinstance(item, dict)]
    if len(ids) != 100 or len(set(ids)) != 100:
        raise ValueError("tracked gallery case IDs must be complete and unique")
    _later_sittings()

    with RenderSession() as session:
        for number, item in enumerate(catalog, start=1):
            _verify_tracked_case(number, item, session)

    # Report the same digest on LF and CRLF worktrees; byte parity above still
    # ensures the source and deployed copies are exactly identical locally.
    digest = hashlib.sha256(
        CATALOG_PATH.read_text(encoding="utf-8").encode("utf-8")
    ).hexdigest()
    print(f"gallery verify-only: 100 cases, catalog sha256={digest}")


def reviews_only() -> None:
    record = _read_json(CATALOG_PATH)
    if not isinstance(record, dict) or record.get("case_count") != 100:
        raise ValueError("build the exact 100-case catalog before reviews-only")
    catalog = record.get("cases")
    if not isinstance(catalog, list) or len(catalog) != 100:
        raise ValueError("catalog must contain exactly 100 cases")
    REVIEW_ROOT.mkdir(parents=True, exist_ok=True)
    with RenderSession() as session:
        for item in catalog:
            slug = str(item["id"])
            source = SOURCE_ROOT / slug / "master.svg"
            if not source.is_file():
                raise ValueError(f"missing admitted source: {source}")
            config = _gallery_config(source)
            contact_sheet(
                source, REVIEW_ROOT / f"{slug}.png",
                background_color=config.background_color, color_scheme=config.color_scheme,
                maskable_scale=config.maskable_scale, maskable_svg=config.maskable_svg_path,
                rasterizer=session.rasterizer(config.color_scheme),
            )
    _make_review_montages(catalog)
    print(f"reviews: {REVIEW_ROOT}")
    print(f"review montages: {REVIEW_MONTAGE_ROOT}")


def main() -> None:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--reviews", action="store_true",
        help="also generate every full IconFlow review sheet",
    )
    mode.add_argument(
        "--reviews-only", action="store_true",
        help="generate full review sheets from an already validated catalog",
    )
    mode.add_argument(
        "--verify-only", action="store_true",
        help="verify tracked sources, receipts, renders, cases, and deploy copies",
    )
    args = parser.parse_args()
    if args.verify_only:
        verify_tracked()
    elif args.reviews_only:
        reviews_only()
    else:
        build(with_reviews=args.reviews)


if __name__ == "__main__":
    main()
