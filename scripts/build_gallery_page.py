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

from iconflow.styles import STYLE_CATALOG  # noqa: E402
from scripts.build_i18n import sync_page  # noqa: E402
from scripts.site_chrome import primary_nav, write_text  # noqa: E402

PAGE = ROOT / "website/gallery/index.html"

# Hang four rows by rhythm and scale, then resume the numbered collection.
# The admission numbers, permanent links and catalog (including JSON-LD)
# stay stable. Neither search nor the number order depends on this selection.
OPENING = (
    "whale-breach", "clockwork-bento", "catnap-focus", "gathering-hand-bell",
    "picnic-basket", "digital-caliper", "data-cassette", "citrus-wedge",
    "octopus-curl", "family-rolling-pin", "chapter-lantern", "running-shoe",
    "record-sleeve", "fox-curl", "field-compass", "tea-whisk",
)


def proof_data(path: Path) -> str:
    """Let the whole before/after view share the existing page request."""
    mime = {".svg": "svg+xml", ".png": "png"}[path.suffix]
    return f"data:image/{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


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
    styles = {style.slug: escape(style.name) for style in STYLE_CATALOG}
    cards = {}
    entries = []
    for item in cases:
        value = {key: escape(str(item[key]), quote=True) for key in (
            "id", "title", "world", "technique", "noun", "user_job", "signature", "essence", "cliche",
        )}
        asset = {key: escape(url, quote=True) for key, url in item["assets"].items()}
        for key in ("svg", "native", "silhouette", "case"):
            asset[key] += f"?v={item['source_sha256'][:12]}"
        original = ""
        if item["id"] in retakes:
            url = f"/assets/gallery/{value['id']}/first-sitting.svg"
            if not (ROOT / "website" / url.lstrip("/")).is_file():
                raise ValueError(f"Missing first sitting for {value['id']}")
            thumb = proof_data(ROOT / "website" / url.lstrip("/"))
            tab = proof_data(ROOT / "gallery/first-sitting" / f"{value['id']}.png")
            original = f' data-original="{url}" data-thumb="{thumb}" data-august="{tab}"'
        source = ET.parse(ROOT / "website" / item["assets"]["svg"].lstrip("/"))
        has_tile = any(
            rect.get("width") == "944" and rect.get("height") == "944"
            for rect in source.getroot().findall("{http://www.w3.org/2000/svg}rect")
        )
        specimen_class = "specimen-tile" if has_tile else "gallery-glyph"
        cards[item['id']] = f'''<article id="case-{value['id']}" class="gallery-card" data-world="{value['world']}" data-case-id="{value['id']}" data-technique="{value['technique']}"{original}
          data-label-essence="{value['essence']}" data-label-avoided="{value['cliche']}">
          <a class="gallery-open" href="{asset['case']}" data-open-case="{value['id']}" aria-labelledby="open-case title-{value['id']}">
            <div class="gallery-art" data-label-first="August" data-label-current="Now"><span class="{specimen_class}"><img src="{asset['svg']}" data-color="{asset['svg']}" data-silhouette="{asset['silhouette']}" data-native="{asset['native']}" width="112" height="112" loading="lazy" alt="{value['noun']}"></span></div>
            <div class="gallery-native"><div class="gallery-today"><img src="{asset['native']}" width="16" height="16" alt=""><img src="{asset['native']}" width="16" height="16" alt=""></div><div class="gallery-size">Actual 16×16</div></div>
            <span class="gallery-number" translate="no">{item['number']:03d}</span>
            <div class="gallery-coordinate"><span>{value['world']}</span> · <div class="gallery-style">{styles[item['technique']]}</div></div>
            <h3 id="title-{value['id']}" translate="no" lang="en">{value['title']}</h3>
            <span class="gallery-job">{value['user_job']}</span>
          </a>
          <footer class="gallery-footer"><span class="gallery-device" data-label-device="Signature">{value['signature']}</span><a class="gallery-permalink" href="#case-{value['id']}">Link to this case <span aria-hidden="true">#</span></a></footer>
        </article>'''
        entries.append({"@type": "ListItem", "position": item["number"],
                        "name": item["title"],
                        "url": f"https://ai-iconflow.com/gallery/#case-{item['id']}"})
    template = (ROOT / "scripts/templates/gallery.html").read_text(encoding="utf-8")
    template = template.replace("<!-- site:primary-nav -->", primary_nav("/gallery/"))
    for extension in ("css", "js"):
        asset_file = PAGE.with_name(f"gallery.{extension}")
        payload = asset_file.read_text(encoding="utf-8").encode("utf-8")
        version = hashlib.sha256(payload).hexdigest()[:12]
        template = template.replace(f"@@GALLERY_{extension.upper()}@@", version)
    template = template.replace("@@EDITION@@", edition).replace("@@REDRAWN@@", str(len(retakes)))
    brayer = next(item for item in cases if item["id"] == "printmaking-brayer")
    template = template.replace("@@PRINT@@", brayer["source_sha256"][:12])
    template = template.replace("@@FIRST_PULL@@", proof_data(ROOT / "gallery/first-sitting/printmaking-brayer.svg"))
    if len(set(OPENING)) != len(OPENING) or not set(OPENING) <= cards.keys():
        raise ValueError("Gallery opening repeats a drawing or names an unknown case")
    ordered = [*OPENING, *(key for key in cards if key not in OPENING)]
    return sync_page("/gallery/", template).replace("<!-- gallery:cards -->", "\n".join(cards[key] for key in ordered)).replace(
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
