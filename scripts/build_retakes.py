# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2027 snowyukitty · https://ai-iconflow.com
"""Rebuild later gallery sittings without resurrecting the August candidates.

The editorial inputs are third-sitting.json, the original cases, the new
masters and independently scored receipts. No command here awards a score.
Run --prepare before review, then run with no flags to publish reviewed art.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from iconflow.casebook import AXES  # noqa: E402
from iconflow.config import (  # noqa: E402
    IconFlowConfig, config_text, load_config, load_review_receipt, svg_sha256,
)
from iconflow.ladder import RungSource, with_media_layer  # noqa: E402
from iconflow.rasterize import Rasterizer, load_svg  # noqa: E402
from iconflow.review import visual_silhouette  # noqa: E402
from scripts.site_chrome import PROOFS, write_text  # noqa: E402

GALLERY = ROOT / "gallery"
SITE = ROOT / "website" / "assets" / "gallery"
RECORD = GALLERY / "third-sitting.json"
HEADING = "## Third sitting, "


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def config(item: dict, entry: dict, path: Path) -> str:
    """Keep the August subject, job, and target contract."""
    spec = IconFlowConfig(
        source=path, name=entry["title"], output="build", casebook="../../../casebook",
        app_intent="provide a proofed visual reference for " + entry["world"],
        user_job=entry["user_job"], essence=entry["essence"], personality=item["personality"],
        palette=item["palette"], theme_color=item["palette"][0],
        background_color=item.get("background", "#FFFFFF"),
        maskable_scale=item.get("maskable_scale"),
        cliches=[s.strip() for s in entry["cliche"].split(",")],
        signature_device=item["signature"], device_family=item["device"],
        device_detail=item["cue"], concept_lens=item["lens"],
    )
    return "# Generated from gallery/third-sitting.json by scripts/build_retakes.py.\n" + config_text(spec)


def case_record(previous: str, item: dict, receipt: dict) -> str:
    """Keep the historical account and populate the current drawing's review."""
    before, _, section = previous.partition(HEADING)
    tail = re.search(r"^## .*", section, flags=re.M | re.S)
    scores = " ".join(f"{axis}={receipt['scores'][axis]}" for axis in AXES)
    front, body = before.split("\n---\n", 1)
    for key, value in (
        ("style_family", item["technique"]), ("signature_device", item["signature"]),
        ("device_family", item["device"]), ("device_detail", item["cue"]),
        ("concept_lens", item["lens"]), ("scores_final", scores),
        ("iterations", str(item["iterations"])),
    ):
        front, count = re.subn(rf"^{key}: .*$", lambda _: f"{key}: {value}", front, count=1, flags=re.M)
        if count != 1:
            raise ValueError(f"{item['id']}: missing case field {key}")
    # The original batch template left a placeholder and joined two complete
    # sentences with "while". Keep the original decision in its own sentence.
    body = re.sub(
        r"^(.*) serves the job “(.*)”\. The selected .* direction won because its silhouette "
        r"stays specific while (.*) carries the single signature device\.$",
        lambda m: f"The job was to {m[2].rstrip('.')}. In August the idea was “{m[3].rstrip('.')}.”",
        body, count=1, flags=re.M,
    )
    failure = re.compile(
        r"(## What failed first\n)(?:<!-- What the earlier passes.*?-->|"
        r"<!-- retake:failure -->.*?<!-- /retake:failure -->)", re.S,
    )
    if failure.search(body):
        body = failure.sub(
            lambda m: f"{m[1]}<!-- retake:failure -->\n{item['revision']}\n<!-- /retake:failure -->",
            body, count=1,
        )
        revision = ""
    else:
        revision = f"**What changed.** {item['revision']}\n\n"
    credit = f"Drawing by {item['author']}. Visual review by {item['judge']}."
    if item.get("drawing_contributor"):
        credit += f" Additional artwork by {item['drawing_contributor']}."
    if item.get("concept_contributor"):
        credit += f" Additional concept by {item['concept_contributor']}."
    def sentence(text: str) -> str:
        text = text.strip()
        return text if text.endswith((".", "!", "?")) else text + "."

    why = "\n".join(f"- **{axis.title()}** — {sentence(receipt['rationale'][axis])}" for axis in AXES)
    return (
        f"{front}\n---\n{body.rstrip()}\n\n{HEADING}{item['date']}\n\n"
        f"{item['signature']}. {item['cue']}.\n\n"
        f"{revision}{credit}\n\n"
        f"[August drawing]"
        f"(https://ai-iconflow.com/assets/gallery/{item['id']}/first-sitting.svg).\n\n"
        f"{why}\n" + (f"\n{tail[0]}" if tail else "")
    )


def product(credit: str) -> str:
    """Model names in parentheses do not make a second reviewing product."""
    return credit.partition("(")[0].strip().casefold()


def validate_record(record: dict, entries: dict, previous: set[str]) -> None:
    if record.get("schema") != 1:
        raise ValueError("Unknown sitting schema")
    seen = previous.copy()
    for item in record["cases"]:
        slug = item["id"]
        if slug in seen or slug not in entries or not re.fullmatch(r"[a-z0-9-]+", slug):
            raise ValueError(f"Unknown or repeated retake: {slug}")
        seen.add(slug)
        if item["face"] not in ("none", "natural", "expressive"):
            raise ValueError(f"{slug}: label any visible eyes")
        author, judge = (product(item[field]) for field in ("author", "judge"))
        artists = {author, product(item.get("drawing_contributor", ""))}
        if judge in artists or not author or not judge:
            raise ValueError(f"{slug}: a different product must judge the drawing")
        concepts = {idea.strip().casefold() for idea in item["concepts"]}
        if len(concepts) != 4 or "" in concepts or len(item["concepts"]) != 4:
            raise ValueError(f"{slug}: expected four distinct concepts")
        if not all(item[key].strip() for key in ("signature", "cue", "revision", "technique")):
            raise ValueError(f"{slug}: missing visual decision")
        first = GALLERY / "first-sitting" / f"{slug}.svg"
        if svg_sha256(first) != item["original_sha256"]:
            raise ValueError(f"{slug}: the first sitting changed")
        if svg_sha256(GALLERY / "cases" / slug / "master.svg") == item["original_sha256"]:
            raise ValueError(f"{slug}: the retake is still the original")

    for item in record.get("kept", []):
        slug = item["id"]
        if slug in seen or slug not in entries or not re.fullmatch(r"[a-z0-9-]+", slug):
            raise ValueError(f"Unknown or repeated original: {slug}")
        seen.add(slug)
        if item["face"] not in ("none", "natural", "expressive") or not item["reason"].strip():
            raise ValueError(f"{slug}: describe the decision to keep this drawing")
        author, judge = (product(item[field]) for field in ("author", "judge"))
        if not author or not judge or author == judge:
            raise ValueError(f"{slug}: the original needs an independent reading")
        source = GALLERY / "cases" / slug
        receipt = read(source / "master-review.json")
        for key in ("source_sha256", "contract_sha256"):
            if not item[key] == entries[slug][key] == receipt[key]:
                raise ValueError(f"{slug}: the original no longer matches its receipt")
        if any(svg_sha256(folder / "master.svg") != item["source_sha256"] for folder in (source, SITE / slug)):
            raise ValueError(f"{slug}: kept drawing changed")
        if read(SITE / slug / "review.json") != receipt:
            raise ValueError(f"{slug}: published receipt differs from the original")


def collect(*, prepare: bool = False) -> tuple[dict, dict[Path, str | bytes]]:
    record = read(RECORD)
    catalog = read(GALLERY / "catalog.json")
    entries = {case["id"]: case for case in catalog["cases"]}
    previous = {case["id"] for case in read(GALLERY / "retakes.json")["cases"]}
    validate_record(record, entries, previous)
    outputs: dict[Path, str | bytes] = {}
    for item in record["cases"]:
        slug = item["id"]
        source = GALLERY / "cases" / slug
        target = SITE / slug
        master = source / "master.svg"
        brief = source / "iconflow.toml"
        entry = entries[slug]
        text = config(item, entry, brief)
        if prepare:
            outputs[brief] = text
            outputs[master] = (with_media_layer(load_svg(master)) + "\n").encode("utf-8")
            continue
        if brief.read_text(encoding="utf-8") != text or with_media_layer(load_svg(master)) != load_svg(master):
            raise ValueError(f"{slug}: run build_retakes.py --prepare and review the result")
        review = source / "master-review.json"
        receipt = load_review_receipt(review, load_config(brief))
        data = read(review)
        if not receipt.plan or not receipt.artifacts or not receipt.reviewer:
            raise ValueError(f"{slug}: missing review evidence")
        if receipt.reviewer["name"] != item["judge"] or data.get("signature_device") != item["signature"]:
            raise ValueError(f"{slug}: receipt does not describe this retake")
        if set(data["rationale"]) != set(AXES) or not all(s.strip() for s in data["rationale"].values()):
            raise ValueError(f"{slug}: missing visual rationale")
        case = ROOT / "casebook" / f"2026-08-12-{slug}.md"
        outputs[case] = case_record(case.read_text(encoding="utf-8"), item, data)
        outputs[target / "case.md"] = outputs[case]
        outputs[target / "first-sitting.svg"] = (GALLERY / "first-sitting" / f"{slug}.svg").read_bytes()
        outputs[target / "master.svg"] = master.read_bytes()
        outputs[target / "review.json"] = review.read_bytes()
        entry.update(technique=item["technique"], signature=item["signature"], concepts=item["concepts"],
                     scores=receipt.scores, source_sha256=receipt.source_sha256,
                     contract_sha256=receipt.contract_sha256)
    if not prepare:
        text = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
        outputs[GALLERY / "catalog.json"] = outputs[SITE / "catalog.json"] = text
    return record, outputs


def renders(item: dict, rasterizer: Rasterizer) -> dict[Path, bytes]:
    slug = item["id"]
    source = GALLERY / "cases" / slug
    src = RungSource(load_svg(source / "master.svg"))
    files = {f"{n}.png": src.render(rasterizer, n) for n in (16, 128, 256)}
    verify_native(item, files["16.png"])
    silhouette = io.BytesIO()
    visual_silhouette(files["128.png"]).save(silhouette, format="PNG", optimize=True)
    files["silhouette-128.png"] = silhouette.getvalue()
    outputs = {folder / key: data for folder in (source / "renders", SITE / slug) for key, data in files.items()}
    if slug in PROOFS.values():
        # Static proofs bypass the host redirect function. Reuse the admitted
        # tab icon byte for byte so the footer cannot become a third rendering.
        outputs[SITE.parent / "proof" / f"{slug}-16.png"] = files["16.png"]
        outputs[SITE.parent / "proof" / f"{slug}-32.png"] = src.render(rasterizer, 32)
    return outputs


def verify_native(item: dict, data: bytes) -> None:
    """Compare the drawing against the reviewed ICO frame independent of PNG encoding."""
    with Image.open(io.BytesIO(data)) as image:
        rgba = image.convert("RGBA").tobytes()
        digest = hashlib.sha256(rgba).hexdigest()
        if image.size != (16, 16) or digest != item["reviewed_16_rgba_sha256"]:
            raise ValueError(f"{item['id']}: native pixels differ from the approved favicon")


def check_or_write(outputs: dict[Path, str | bytes], verify: bool) -> None:
    for path, content in outputs.items():
        if verify:
            existing = path.read_bytes() if isinstance(content, bytes) else path.read_text(encoding="utf-8")
            if existing != content:
                raise ValueError(f"Stale retake: {path.relative_to(ROOT)}")
        elif isinstance(content, bytes):
            if not path.exists() or path.read_bytes() != content:
                path.write_bytes(content)
        else:
            write_text(path, content)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", action="store_true", help="emit configs and responsive SVG layers before review")
    mode.add_argument("--verify-only", action="store_true", help="check the edition without writing")
    parser.add_argument("--pixels", action="store_true", help="verify rendered bytes on the original review toolchain")
    args = parser.parse_args()
    record, outputs = collect(prepare=args.prepare)
    if not args.prepare and (not args.verify_only or args.pixels):
        with Rasterizer() as rasterizer:
            # Preserve the original tab-sized proof even for the December redraws.
            for first in sorted((GALLERY / "first-sitting").glob("*.svg")):
                outputs[first.with_suffix(".png")] = RungSource(load_svg(first)).render(rasterizer, 16)
            for item in record["cases"]:
                outputs.update(renders(item, rasterizer))
    elif args.verify_only:
        for item in record["cases"]:
            slug = item["id"]
            native = (GALLERY / "cases" / slug / "renders" / "16.png").read_bytes()
            verify_native(item, native)
            outputs[SITE / slug / "16.png"] = native
            if slug in PROOFS.values():
                outputs[SITE.parent / "proof" / f"{slug}-16.png"] = native
    check_or_write(outputs, args.verify_only)
    print(f"Third sitting: {len(record['cases'])} retakes, {len(outputs)} files")


if __name__ == "__main__":
    main()
