<!-- SPDX-License-Identifier: CC-BY-SA-4.0
     SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
     Reusing this prose requires attribution and the same license.
     Applying the methods it describes requires nothing: icons you design
     with IconFlow are entirely yours. See LICENSES.md section 1. -->
# Design direction — quiet precision

IconFlow's own surfaces should behave the way it asks icons to behave: one
idea, nothing that does not earn its pixels, and the truth visible at actual
size. This page is the bar for the website, the Review Lab and the proof
sheets. The toolkit's rules for *icons* stay in
[`DESIGN_PLAYBOOK.md`](DESIGN_PLAYBOOK.md).

## The idea

**The product's proof is the decoration.** Where a page wants movement, depth
or delight, it gets it from real output: real pixels, real rungs, the real tab.
A glow, a float or an orbit says "look at me". A 16px proof resolving into its
source says what the product does.

Three tests decide any change:

1. **Is it real?** Prefer an actual artifact to an illustration of one.
2. **Does it survive removal?** Delete it. If the page says the same thing, it
   stays deleted.
3. **Is it still itself small?** Check at 390px wide and in all five languages,
   not only at a wide English viewport.

## Signature moves

- **The arrival.** The home hero shows the mark where a visitor knows it, at
  its real 16px size in a tab, then climbs every rung at its own native size
  and hands over to the vector at 128 in the same box. Nothing is magnified,
  so nothing is blurry. It starts only when the stage is in view, runs once,
  respects reduced motion, stays silent to screen readers, and any touch of
  the rail ends it.
- **The specimen.** A mark is shown on warm paper, like a plate in a catalogue.
  Dark tile on dark page was hiding the tile.
  Separate the plate from the tile by tone; register its hairline to the
  source's inset and corner radius. Keep native-size proof in a neutral well,
  outside the artwork. A resized image must retain its aspect ratio.
- **The real tab.** The X-ray can wear the visitor's icon on the tab it is open
  in. It stays local and ends on reload.

## System

| Token family | Rule |
|---|---|
| Tracking | `--track-display`, `--track-title`, `--track-head`. The stack falls back to system faces, so tracking is set for those, never tighter than the display token. CJK stays at 0. |
| Leading | Display and titles at 1.02 or more. Descenders must clear the next line's ascenders. |
| Weight | 400 for reading, 600 for labels and UI, 800 for display. |
| Text colour | Three tokens: primary, secondary, tertiary. Tertiary must still meet 4.5:1 on its ground. |
| Radius | Small, medium, large, plus a full pill. |
| Elevation | Separate by surface and hairline. Only the floating header casts a shadow. |
| Colour | Coral is the one signal: one primary action and the current state. Mint means passed and nothing else. |
| Mono | For measurements, hashes and commands. Never below 11px. |
| Motion | Motion explains state. Nothing loops unless the visitor can pause it. |

Primary navigation is the same seven destinations on every page. A page's own
sections belong in the page, not in the header.

## Refusals

No blur glows behind content, no floating or orbiting ornaments, no second
accent introduced for variety, and no webfont (the CSP and
`tests/test_website.py` hold that line).
