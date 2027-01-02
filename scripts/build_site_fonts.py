# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Subset the two display faces to the characters the site's headings use.

Body text stays on system fonts. Headings, the shutter and the countdown use
Dela Gothic One (en, es, fr, ja) and Chiron GoRound TC Black (zh), both under the
SIL Open Font License 1.1. Give it the folder holding the two upstream files:

    uv run --no-project --with fonttools --with brotli \\
        python scripts/build_site_fonts.py <folder>   # dela.ttf, goround.ttf

``--check`` needs no fonts: it reports heading characters missing from the
committed subsets' character lists.
"""
from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "website"
OUT = SITE / "assets" / "fonts"
FACES = {"display-latin-ja": ("dela.ttf", ("en", "es", "fr", "ja")),
         "display-zh": ("goround.ttf", ("zh-Hant",))}
ROOTS = {"en": "", "es": "es/", "ja": "ja/", "zh-Hant": "zh-hant/", "fr": "fr/"}
ALWAYS = "".join(map(chr, range(0x20, 0x7F))) + "áéíóúüñÁÉÍÓÚÑ¿¡’‘“”–…×·　、。，！？：「」"


class Headings(HTMLParser):
    """Text of h1, h2, .shutter and .darkroom-doors strong."""

    def __init__(self) -> None:
        super().__init__()
        self.depth, self.text = 0, []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if self.depth and tag not in ("br", "img", "wbr"):
            self.depth += 1
        elif tag in ("h1", "h2", "strong") or "shutter" in (attrs.get("class") or "").split():
            self.depth = 1
        # Words a script puts into a heading later need the same face.
        later = "data-label-" if tag in ("h1", "h2") else "data-label-again"
        self.text += [value or "" for name, value in attrs.items() if name.startswith(later)]

    def handle_endtag(self, tag):
        self.depth = max(0, self.depth - 1)

    def handle_data(self, data):
        if self.depth:
            self.text.append(data)


def wanted(languages) -> set[str]:
    found = set(ALWAYS)
    for code in languages:
        for page in sorted((SITE / ROOTS[code]).rglob("*.html")):
            if code == "en" and page.relative_to(SITE).parts[0] in ("es", "fr", "ja", "zh-hant"):
                continue
            parser = Headings()
            parser.feed(page.read_text(encoding="utf-8"))
            found |= set("".join(parser.text))
    return {c for c in found if c.isprintable()}


def check() -> list[str]:
    held = json.loads((OUT / "characters.json").read_text(encoding="utf-8"))
    problems = []
    for face, (_, languages) in FACES.items():
        missing = wanted(languages) - set(held[face]["has"]) - set(held[face]["upstream_lacks"])
        if missing:
            problems.append(f"{face} lacks {''.join(sorted(missing))}")
    return problems


def build(folder: Path) -> None:
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    OUT.mkdir(parents=True, exist_ok=True)
    held = {}
    for face, (name, languages) in FACES.items():
        need = wanted(languages)
        # Preserve the source date. A local clock tick must not change shipped bytes.
        font = TTFont(folder / name, recalcTimestamp=False)
        has = need & {chr(c) for c in font.getBestCmap()}
        options = subset.Options(flavor="woff2", layout_features=["kern", "liga", "palt", "ccmp", "locl"], hinting=False)
        tool = subset.Subsetter(options)
        tool.populate(text="".join(sorted(has)))
        tool.subset(font)
        if "fvar" in font:
            font = instantiateVariableFont(font, {"wght": 900})
        font.flavor = "woff2"
        font.save(OUT / f"{face}.woff2")
        held[face] = {"has": "".join(sorted(has)), "upstream_lacks": "".join(sorted(need - has))}
        print(face, len(has), "characters", (OUT / f"{face}.woff2").stat().st_size, "bytes; upstream lacks",
              held[face]["upstream_lacks"] or "nothing")
    (OUT / "characters.json").write_text(json.dumps(held, ensure_ascii=False, indent=1) + "\n",
                                         encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        found = check()
        print("\n".join(found) or "display fonts cover every heading")
        raise SystemExit(bool(found))
    build(Path(sys.argv[1]))
