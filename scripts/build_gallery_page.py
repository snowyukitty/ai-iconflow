# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Render the public gallery from its admitted catalog, without a browser."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.site_chrome import primary_nav, write_text  # noqa: E402

PAGE = ROOT / "website/gallery/index.html"

# Hang four rows by rhythm and scale, then resume the numbered collection.
# The admission numbers, permanent links and catalog (including JSON-LD)
# stay stable. Neither search nor the number order depends on this selection.
OPENING = (
    "whale-breach", "clockwork-bento", "catnap-focus", "running-shoe",
    "printmaking-brayer", "corgi-bound", "koi-return", "candle-snuffer",
    "data-cassette", "tea-whisk", "balcony-watering-can", "beetle-elytra",
    "cat-bell", "festival-lantern", "dragonfly-side", "fox-curl",
)


def proof_data(path: Path) -> str:
    """Let the whole before/after view share the existing page request."""
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def render() -> str:
    text = (ROOT / "gallery/catalog.json").read_text(encoding="utf-8")
    catalog = json.loads(text)
    edition = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    retakes = {
        item["id"]
        for name in ("retakes.json", "third-sitting.json")
        for item in json.loads((ROOT / "gallery" / name).read_text(encoding="utf-8"))["cases"]
    }
    cases = catalog["cases"]
    if len(cases) != 100 or len({item["id"] for item in cases}) != 100:
        raise ValueError("Expected 100 unique admitted cases")
    cards = {}
    entries = []
    for item in cases:
        value = {key: escape(str(item[key]), quote=True) for key in (
            "id", "title", "world", "technique", "noun", "user_job", "signature",
        )}
        asset = {key: escape(url, quote=True) for key, url in item["assets"].items()}
        for key in ("svg", "native", "silhouette"):
            asset[key] += f"?v={item['source_sha256'][:12]}"
        original = ""
        if item["id"] in retakes:
            url = f"/assets/gallery/{value['id']}/first-sitting.svg"
            if not (ROOT / "website" / url.lstrip("/")).is_file():
                raise ValueError(f"Missing first sitting for {value['id']}")
            thumb = proof_data(ROOT / "website" / url.lstrip("/"))
            original = f' data-original="{url}" data-thumb="{thumb}"'
        source = ET.parse(ROOT / "website" / item["assets"]["svg"].lstrip("/"))
        has_tile = any(
            rect.get("width") == "944" and rect.get("height") == "944"
            for rect in source.getroot().findall("{http://www.w3.org/2000/svg}rect")
        )
        specimen_class = "specimen-tile" if has_tile or item["id"] == "trail-tail" else "gallery-glyph"
        cards[item['id']] = f'''<article id="case-{value['id']}" class="gallery-card" data-world="{value['world']}" data-case-id="{value['id']}" data-technique="{value['technique']}"{original}>
          <a class="gallery-open" href="{asset['case']}" data-open-case="{value['id']}" aria-label="Open {value['title']} case">
            <span class="gallery-art"><span class="{specimen_class}"><img src="{asset['svg']}" data-color="{asset['svg']}" data-silhouette="{asset['silhouette']}" data-native="{asset['native']}" width="112" height="112" loading="lazy" alt="{value['noun']}"></span></span>
            <span class="gallery-native"><img src="{asset['native']}" width="16" height="16" alt=""><img src="{asset['native']}" width="16" height="16" alt="">Actual 16×16</span>
            <span class="gallery-number">{item['number']:03d}</span>
            <span class="gallery-coordinate">{value['world']} · {value['technique']}</span>
            <h3>{value['title']}</h3>
            <span class="gallery-job">{value['user_job']}</span>
          </a>
          <footer class="gallery-footer"><span class="gallery-device">Signature · {value['signature']}</span><a class="gallery-permalink" href="#case-{value['id']}">Link to this case <span aria-hidden="true">#</span></a></footer>
        </article>'''
        entries.append({"@type": "ListItem", "position": item["number"],
                        "name": item["title"],
                        "url": f"https://ai-iconflow.com/gallery/#case-{item['id']}"})
    template = (ROOT / "scripts/templates/gallery.html").read_text(encoding="utf-8")
    template = template.replace("<!-- site:primary-nav -->", primary_nav("/gallery/"))
    template = template.replace("@@EDITION@@", edition).replace("@@REDRAWN@@", str(len(retakes)))
    brayer = next(item for item in cases if item["id"] == "printmaking-brayer")
    template = template.replace("@@PRINT@@", brayer["source_sha256"][:12])
    template = template.replace("@@FIRST_PULL@@", proof_data(ROOT / "gallery/first-sitting/printmaking-brayer.svg"))
    if len(set(OPENING)) != len(OPENING) or not set(OPENING) <= cards.keys():
        raise ValueError("Gallery opening repeats a drawing or names an unknown case")
    ordered = [*OPENING, *(key for key in cards if key not in OPENING)]
    return template.replace("<!-- gallery:cards -->", "\n".join(cards[key] for key in ordered)).replace(
        '"itemListElement": []', '"itemListElement": ' + json.dumps(entries, ensure_ascii=False)
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    document = render()
    if args.verify_only:
        if PAGE.read_text(encoding="utf-8") != document:
            raise SystemExit("Gallery page is stale; run scripts/build_gallery_page.py")
        print("Gallery page is current: 100 static cases")
    else:
        write_text(PAGE, document)
        print("Rendered 100 static gallery cases")


if __name__ == "__main__":
    main()
