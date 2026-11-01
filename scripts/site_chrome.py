# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Shared site navigation and source-derived product metadata."""
from __future__ import annotations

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
