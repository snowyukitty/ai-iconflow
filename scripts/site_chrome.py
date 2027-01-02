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


# Choose a closing proof for the topic of each page. The archive, emote
# and Half Cat pages use the existing product proof, keeping their licence notes unambiguous.
PROOFS = {
    "/": "whale-breach",
    "/getting-started/": "corgi-bound",
    "/how-icons-are-made/": "printmaking-brayer",
    "/gallery/": "folding-ruler",
    "/archive/": None,
    "/half-cat/": None,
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
MAKER = "https://github.com/snowyukitty"
# Cloudflare rewrites an address at the edge and adds a script to undo it. The entity keeps it off
# the text, and the email_off comments in signature() keep it off the link.
ADDRESS = "ethosnowy&#64;gmail.com"


def signature(route: str) -> str:
    """The page's own drawing at 32 and 16 pixels on both grounds, and the maker's label.

    The label passes the test the site sets for icons: one paw at 64, 32 and 16 pixels.
    The name has no year, and the address is written out for readers without a mail program.
    """
    slug = PROOFS[route]

    def specimen(size: int) -> str:
        src = f"proof/{slug or 'icon'}-{size}.png"
        image = Path(__file__).resolve().parents[1] / "website/assets" / src
        digest = hashlib.sha256(image.read_bytes()).hexdigest()[:12]
        return (f'<img src="/assets/{src}?v={digest}" width="{size}" height="{size}"'
                ' alt="" loading="lazy" decoding="async">')

    big, small = specimen(32), specimen(16)
    sizes = "".join(f'<i class="paw-{size}">{size}</i>' for size in (64, 32, 16))
    written = ADDRESS.replace("&", "<wbr>&")
    return (f'{SIGNATURE[0]}<div class="site-signature">'
            f'<span class="signature-proof" aria-hidden="true">'
            f'<span>{big}{small}</span><span>{small}{big}</span></span>'
            f'<div class="signature-label"><div class="signature-sizes" aria-hidden="true">{sizes}</div>'
            '<div class="signature-words"><div class="signature-name" translate="no">© Snowy</div>'
            '<p>Signed at 64, 32 and 16. Still Snowy.</p></div>'
            f'<div class="signature-links"><a href="{MAKER}" rel="me noopener">Snowy on GitHub</a>'
            f'<!--email_off--><a class="signature-mail" href="mailto:{ADDRESS}?subject=IconFlow" translate="no">{written}</a><!--/email_off--></div></div>'
            f'</div>{SIGNATURE[1]}')


def stamp_mark(text: str) -> str:
    """Give every address of the product mark the fingerprint of its file.

    The edge keeps /assets/ for a day. When the mark changed, pages were new and the
    picture beside the name was still the old one.
    """
    def stamped(match: re.Match) -> str:
        path = Path(__file__).resolve().parents[1] / "website" / match[1].lstrip("/")
        data = path.read_bytes()
        if path.suffix == ".svg":
            data = data.replace(b"\r\n", b"\n")
        return f'"{match[1]}?v={hashlib.sha256(data).hexdigest()[:12]}"'

    return re.sub(r'"(/assets/(?:iconflow-mark\.svg|proof/icon-\d+\.png))(?:\?v=\w+)?"', stamped, text)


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
