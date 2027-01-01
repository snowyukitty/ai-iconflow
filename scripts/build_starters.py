# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Publish the technique selector from the very same drawings as 'iconflow new'.

Run before build_i18n.py. Verification checks each source, both sheet copies,
the selector and every image without a browser. Add --pixels for a fresh
Chromium comparison of the native proofs. No approvals are made here.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from iconflow import agentkit, ladder, review  # noqa: E402
from iconflow.rasterize import Rasterizer, load_svg  # noqa: E402
from iconflow.styles import STYLE_CATALOG  # noqa: E402

SITE = ROOT / "website"
ASSETS = SITE / "assets"
PAGE = SITE / "how-icons-are-made" / "index.html"
DOC_SHEET = ROOT / "docs" / "assets" / "style-gallery.png"
START = "<!-- starters:begin -->"
END = "<!-- starters:end -->"


def stamp(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def option(slug: str, art: str, proof: str, selected: bool) -> str:
    """Native radios handle focus, selection and arrow keys without JavaScript."""
    checked = " checked" if selected else ""
    ident = f"starter-{slug}"
    return f'''        <div class="starter-cell">
         <input class="starter-radio" type="radio" id="{ident}" name="starter" value="{slug}"{checked}>
         <label for="{ident}"><img src="{art}" alt="{slug}" loading="lazy" width="64" height="64"></label>
         <div class="starter-stage">
          <img class="starter-large" src="{art}" width="128" height="128" alt="" loading="lazy">
          <div class="starter-detail">
           <code>iconflow new <strong>{slug}</strong></code>
           <div class="starter-proofs">
            <span><img src="{proof}" width="16" height="16" alt="" loading="lazy"></span>
            <span><img src="{proof}" width="16" height="16" alt="" loading="lazy"></span>
            <small>16 px</small>
           </div>
          </div>
         </div>
        </div>'''


def update_page(source: str, cells: list[str], sheet: bytes) -> str:
    if source.count(START) != 1 or source.count(END) != 1:
        raise ValueError("missing or duplicate starter markers")
    prefix, tail = source.split(START)
    _, suffix = tail.split(END)
    href = '/assets/style-gallery.png?v='
    if suffix.count(href) != 1:
        raise ValueError("expected a single link to the contact sheet")
    before, link = suffix.split(href)
    suffix = before + href + stamp(sheet) + '"' + link.split('"', 1)[1]
    return prefix + START + "\n" + "\n".join(cells) + "\n        " + END + suffix


def validate_frame(data: bytes, slug: str) -> bytes:
    with Image.open(io.BytesIO(data)) as im:
        if im.size != (16, 16) or im.format != "PNG":
            raise ValueError(f"{slug} needs a native 16px PNG")
        return im.convert("RGBA").tobytes()


def build(*, verify: bool, pixels: bool) -> None:
    from contextlib import nullcontext

    entries = []
    for item in STYLE_CATALOG:
        file = ROOT / "templates" / "presets" / f"{item.slug}.svg"
        entries.append((item, agentkit.strip_spdx_comment(load_svg(file))))
    outputs: dict[Path, bytes] = {}
    cells = []
    with Rasterizer() if pixels or not verify else nullcontext() as browser:
        for item, svg in entries:
            slug = item.slug
            source = ladder.RungSource(svg)
            # Both 64 and 128 use the mark rung. Resolve it here so even viewers
            # that suppress stylesheets see the same layers as 'styles --gallery'.
            # A reduced ladder drops instruction comments. Omit the empty
            # lines they leave behind and normalise line endings on checkout.
            lines = source.for_size(128).splitlines()
            vector = ("\n".join(line.rstrip() for line in lines if line.strip()) + "\n").encode("utf-8")
            dst = ASSETS / "styles"
            native = dst / f"{slug}-16.png"
            proof = native.read_bytes() if verify else source.render(browser, 16)
            rgba = validate_frame(proof, slug)
            if pixels and verify and rgba != validate_frame(source.render(browser, 16), slug):
                raise ValueError(f"{slug} 16px pixels have changed")
            outputs[native] = proof
            outputs[dst / f"{slug}.svg"] = vector
            art = f"/assets/styles/{slug}.svg?v={stamp(vector)}"
            # Include the full source so a glyph-only change also invalidates the page.
            small = f"/assets/styles/{slug}-16.png?v={stamp(svg.encode() + proof)}"
            cells.append(option(slug, art, small, slug == "line-mark"))

    if verify:
        sheet = DOC_SHEET.read_bytes()
    else:
        with tempfile.TemporaryDirectory() as directory:
            path = review.style_gallery(entries, Path(directory) / "gallery.png")
            sheet = path.read_bytes()
    outputs[DOC_SHEET] = outputs[ASSETS / DOC_SHEET.name] = sheet
    outputs[PAGE] = update_page(PAGE.read_text(encoding="utf-8"), cells, sheet).encode("utf-8")
    stale = []
    for path, data in outputs.items():
        if verify:
            original = path.read_bytes() if path.is_file() else b""
            if path.suffix != ".png":
                original = original.replace(b"\r\n", b"\n")
            if original != data:
                stale.append(path.relative_to(ROOT).as_posix())
        else:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
    if stale:
        raise ValueError("stale starter previews, run scripts/build_starters.py: " + ", ".join(stale))
    print(f"{len(entries)} starters, native proofs and contact sheet {'verified' if verify else 'built'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--pixels", action="store_true", help="re-render native proofs during verification")
    args = parser.parse_args()
    try:
        build(verify=args.verify_only, pixels=args.pixels)
    except (OSError, ValueError) as exc:
        sys.exit(f"starters: {exc}")
