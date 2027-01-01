# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Shared site navigation and source-derived product metadata."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import iconflow

DESTINATIONS = (
    ("/xray/", "16px X-ray"),
    ("/forge/", "Icon Forge"),
    ("/emotes/", "Emotes"),
    ("/getting-started/", "Get started"),
    ("/gallery/", "Gallery"),
    ("/how-icons-are-made/", "Method"),
    ("https://github.com/snowyukitty/ai-iconflow", 'GitHub <span aria-hidden="true">↗</span>'),
)


# Choose a closing proof for the topic of each page. The archive and emote
# pages use the existing product proof, keeping their licence notes unambiguous.
PROOFS = {
    "/": "whale-breach",
    "/getting-started/": "corgi-bound",
    "/how-icons-are-made/": "printmaking-brayer",
    "/gallery/": "folding-ruler",
    "/archive/": None,
    "/404.html": "forest-familiar",
    "/forge/": "block-plane",
    "/xray/": "dragonfly-side",
    "/emotes/": None,
    "/reference/icon-sizes/": "clockwork-bento",
    "/reference/tray-icons/": "hummingbird-thimble",
    "/gallery/social-signals/": "sky-courier",
    "/gallery/emoji-matrix/": "stage-cue-fan",
    "/gallery/emoji-matrix/all/": "initiative-abacus",
}
SIGNATURE = ("<!-- site:signature -->", "<!-- /site:signature -->")


def signature(route: str) -> str:
    """Mirror actual 32 and 16 pixel specimens across a change of ground."""
    slug = PROOFS[route]

    def specimen(size: int) -> str:
        src = f"proof/{slug or 'icon'}-{size}.png"
        image = Path(__file__).resolve().parents[1] / "website/assets" / src
        digest = hashlib.sha256(image.read_bytes()).hexdigest()[:12]
        return (f'<img src="/assets/{src}?v={digest}" width="{size}" height="{size}"'
                ' alt="" loading="lazy" decoding="async">')

    big, small = specimen(32), specimen(16)
    return (f'{SIGNATURE[0]}<div class="site-signature" translate="no">'
            f'<span class="signature-proof" aria-hidden="true">'
            f'<span>{big}{small}</span><span>{small}{big}</span></span>'
            '<span class="signature-name">© Snowy</span>'
            '<a href="https://github.com/snowyukitty" rel="me noopener">GitHub</a>'
            f'</div>{SIGNATURE[1]}')


def primary_nav(route: str) -> str:
    links = []
    for href, label in DESTINATIONS:
        current = ' aria-current="page"' if route == href else ""
        external = ' target="_blank" rel="noreferrer"' if href.startswith("https:") else ""
        links.append(f'<a href="{href}"{current}{external}>{label}</a>')
    return ('<nav id="site-nav" class="site-nav" aria-label="Primary navigation">'
            + "".join(links) + "</nav>")


def product_metadata(text: str) -> str:
    """The package owns its version; no second version to remember to bump."""
    return re.sub(r'("softwareVersion"\s*:\s*")[^"]+(")',
                  lambda match: match[1] + iconflow.__version__ + match[2], text)


def write_text(path: Path, text: str) -> None:
    """Regeneration preserves the checkout's existing line ending convention."""
    newline = "\r\n" if path.exists() and b"\r\n" in path.read_bytes() else "\n"
    path.write_bytes(text.replace("\r\n", "\n").replace("\n", newline).encode("utf-8"))
