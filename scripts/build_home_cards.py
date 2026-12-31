# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Build the homepage's retakes and badges, and publish the retaken cases.

    .venv\\Scripts\\python.exe scripts/build_home_cards.py                # needs Chromium
    .venv\\Scripts\\python.exe scripts/build_home_cards.py --verify-only

``gallery/retakes.json`` lists the cases that were drawn a second time, with
their captions and scores. Their first drawings stay in ``gallery/first-sitting``.
``website/assets/products/products.json`` lists the products on the badges: only
pages anybody can open without a password belong there. Run
``scripts/build_gallery_page.py`` and ``scripts/build_i18n.py`` afterwards.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.site_chrome import write_text  # noqa: E402

SITE = ROOT / "website"
HOME = SITE / "index.html"
CASES = ROOT / "gallery" / "cases"
FIRST = ROOT / "gallery" / "first-sitting"
DEPLOY = SITE / "assets" / "gallery"
CATALOGS = (ROOT / "gallery" / "catalog.json", DEPLOY / "catalog.json")
CASEBOOK = ROOT / "casebook"
CASE_DATE = "2026-08-12"
HEADING = "## Second sitting, "


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def retakes_html(retakes: list[dict], titles: dict[str, str]) -> str:
    cards = []
    for item in retakes:
        slug, title = item["id"], esc(item.get("title") or titles[item["id"]])
        asset = f"/assets/gallery/{slug}"
        cards.append(
            f'<li class="retake"><button type="button" aria-pressed="false" data-retake aria-describedby="retake-{slug}" '
            f'aria-label="{title}: show the first sitting">'
            f'<img class="retake-new" src="{asset}/master.svg?v=2" width="260" height="260" alt="" loading="lazy">'
            f'<img class="retake-old" src="{asset}/first-sitting.svg" width="260" height="260" alt="" loading="lazy"></button>'
            f'<strong translate="no">{title}</strong><p class="retake-caption" id="retake-{slug}">{esc(item["caption"])}</p>'
            f'<img class="retake-native" src="{asset}/16.png?v=2" width="16" height="16" alt="" loading="lazy"></li>')
    return "\n".join(cards)


def badges_html(products: list[dict]) -> str:
    return "\n".join(
        f'<li><a class="badge" href="{esc(item["url"])}" target="_blank" rel="noopener" data-ground="{esc(item["ground"])}">'
        f'<span class="badge-photo"><img src="/assets/products/{esc(item["icon"])}" width="112" height="112" alt="" loading="lazy"></span>'
        f'<strong translate="no">{esc(item["name"])}</strong><p class="badge-job">{esc(item["job"])}</p></a></li>'
        for item in products)


def badge_css(products: list[dict]) -> str:
    grounds = dict.fromkeys(item["ground"] for item in products)
    return "".join(f'.badge[data-ground="{g}"] {{ --ground: {g}; }}\n' for g in grounds)


def place(text: str, name: str, body: str, comment: str = "<!-- {} -->") -> str:
    start, end = (comment.format(f"home-cards:{name}:{edge}") for edge in ("start", "end"))
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"home-cards:{name} markers are missing")
    head, rest = text.split(start)
    return f"{head}{start}\n{body.rstrip()}\n{end}{rest.split(end)[1]}"


def case_text(item: dict, date: str) -> str:
    """The casebook record: the August text, then what changed."""
    path = CASEBOOK / f"{CASE_DATE}-{item['id']}.md"
    text, _, written = path.read_text(encoding="utf-8").partition(HEADING)
    text, later = text.rstrip(), re.search(r"^## .*", written, flags=re.M | re.S)
    scores = " ".join(f"{axis}={value}" for axis, value in item["scores"].items())
    for key, value in (("style_family", "mascot"), ("signature_device", item["signature"]),
                       ("device_family", "character-silhouette"), ("device_detail", item["signature"]),
                       ("scores_final", scores), ("iterations", "3")):
        text = re.sub(rf"^{key}: .*$", lambda _: f"{key}: {value}", text, count=1, flags=re.M)
    why = "\n".join(f"- **{axis}:** {reason}." for axis, reason in item["rationale"].items())
    return (f"{text}\n\n{HEADING}{date}\nThe August drawing passed its gate and was easy to forget. "
            f"It was redrawn from one sentence: “{item['caption']}” {item['signature']}. "
            f"The first drawing is kept in `gallery/first-sitting/{item['id']}.svg`; the text above describes it.\n\n{why}\n" + (f"\n{later[0]}" if later else ""))


def publish(retakes: list[dict], date: str) -> None:
    from iconflow.config import load_config, load_review_receipt
    from iconflow.rasterize import Rasterizer
    from iconflow.review import visual_silhouette

    catalog = load(CATALOGS[0])
    entries = {entry["id"]: entry for entry in catalog["cases"]}
    with Rasterizer() as rasterizer:
        for item in retakes:
            slug = item["id"]
            source, out = CASES / slug, DEPLOY / slug
            svg = (source / "master.svg").read_text(encoding="utf-8")
            for size in (16, 128, 256):
                (source / "renders" / f"{size}.png").write_bytes(rasterizer.render(svg, size))
            visual_silhouette((source / "renders" / "128.png").read_bytes()).save(
                source / "renders" / "silhouette-128.png", optimize=True)
            receipt = load_review_receipt(source / "master-review.json", load_config(source / "iconflow.toml"))
            if receipt.scores != item["scores"]:
                raise ValueError(f"{slug}: receipt and retakes.json disagree on the scores")
            write_text(CASEBOOK / f"{CASE_DATE}-{slug}.md", case_text(item, date))
            for name in ("16.png", "128.png", "256.png", "silhouette-128.png"):
                shutil.copy2(source / "renders" / name, out / name)
            shutil.copy2(source / "master.svg", out / "master.svg")
            shutil.copy2(source / "master-review.json", out / "review.json")
            shutil.copy2(CASEBOOK / f"{CASE_DATE}-{slug}.md", out / "case.md")
            shutil.copy2(FIRST / f"{slug}.svg", out / "first-sitting.svg")
            entries[slug].update(technique="mascot", signature=item["signature"], scores=receipt.scores,
                                 source_sha256=receipt.source_sha256, contract_sha256=receipt.contract_sha256)
    for path in CATALOGS:
        write_text(path, json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")


def pages() -> dict[Path, str]:
    retakes = load(ROOT / "gallery" / "retakes.json")["cases"]
    products = load(SITE / "assets" / "products" / "products.json")["products"]
    titles = {entry["id"]: entry["title"] for entry in load(CATALOGS[0])["cases"]}
    home = place(HOME.read_text(encoding="utf-8"), "retakes", retakes_html(retakes, titles))
    css = SITE / "home.css"
    return {HOME: place(home, "badges", badges_html(products)),
            css: place(css.read_text(encoding="utf-8"), "grounds", badge_css(products), "/* {} */")}


def verify(retakes: list[dict], date: str) -> None:
    for path, text in pages().items():
        if path.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{path.name} is stale; run scripts/build_home_cards.py")
    for item in retakes:
        slug = item["id"]
        pairs = ((FIRST / f"{slug}.svg", DEPLOY / slug / "first-sitting.svg"),
                 (CASES / slug / "master.svg", DEPLOY / slug / "master.svg"))
        if any(a.read_bytes() != b.read_bytes() for a, b in pairs):
            raise SystemExit(f"{slug}: source and website copies differ")
        if (DEPLOY / slug / "case.md").read_text(encoding="utf-8") != case_text(item, date):
            raise SystemExit(f"{slug}: the case record is stale")
    print(f"Home cards are current: {len(retakes)} retakes")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    record = load(ROOT / "gallery" / "retakes.json")
    if args.verify_only:
        verify(record["cases"], record["retaken_on"])
        return
    pages()  # a missing marker or product must stop the run before anything is written
    publish(record["cases"], record["retaken_on"])
    for path, text in pages().items():
        write_text(path, text)
    print(f"Built {len(record['cases'])} retakes and the badges")


if __name__ == "__main__":
    main()
