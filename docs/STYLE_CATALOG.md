<!-- SPDX-License-Identifier: CC-BY-SA-4.0
     SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
     Reusing this prose requires attribution and the same license.
     Applying the methods it describes requires nothing: icons you design
     with IconFlow are entirely yours. See LICENSES.md section 1. -->
# Style catalog

IconFlow has twenty CC0 SVG starters. Pick the one that does something
your subject needs. The frame of a model plane shows through its unfinished
wing. A lamp lights up between the seams of its glass shade. A book makes a
dent in a chair. Each of these teaches a different way to draw.

![Twenty editable subjects at 128px with their own 16px files on white and charcoal](assets/style-gallery.png)

[Try the selector](https://ai-iconflow.com/how-icons-are-made/#svg) or
generate the sheet for the version you have installed.

```bash
iconflow styles
iconflow styles --json
iconflow styles --gallery style-gallery.png
iconflow new stencil-cut --out master.svg
```

`styles --gallery` uses the build's network-isolated renderer. It selects the
appropriate detail level for each size. Each pair at the right of a tile shows
identical native 16px pixels on two backgrounds.

## Take one apart

Open the new SVG. Its first three comments are a brief.

- **Job** gives the user a reason to reach for this object. A locksmith needs a spare key.
- **Keep** names the smallest useful clue. Look for the teeth and the open hole at 16px.
- **Swap** points to a part you can edit. Cut a different tooth in `blade`.
  The spare inside the handle changes at the same time, since both use `pattern`.

Now give the drawing another job. Suppose a print shop cuts guitar picks from
old records. Start with the stencil, replace the key with a disc, and try the
pick in place of the centre hole. Draw one alternative in which a pick-shaped
bite interrupts the rim. Compare both at 16px. Where a viewer sees only a
record, change the cut before adding grooves.

For a comparison that holds the *subject* constant, follow one row of the
[Emoji Matrix](https://ai-iconflow.com/gallery/emoji-matrix/all/) across
twenty techniques. You can compare treatments there without giving every
project the same starting silhouette.

## Choose the construction

| Preset | What happens | Protect at 16px | First swap to try |
|---|---|---|---|
| `flat-geometric` | A quarter of a disc becomes a ball in flight | Air between ball and plank | Balance a semicircle against a square of equal area |
| `gradient-glow` | A burner lights a balloon from inside | Basket below the glowing canopy | Put an arched hearth around the flame |
| `line-mark` | A sock interrupts the wire of a hanger | The open hook | Draw a mitten on the shared path |
| `mascot` | A seed fills one cheek until an eye shuts | Unequal cheeks and two ears | Give a squirrel pointed ears and an acorn |
| `duotone-cut` | A bite breaks the coating on an ice pop | The stepped bite and drip | Dip a brush into wet paint |
| `stencil-cut` | A spare key is cut from the first one | The outer teeth and open bow | Cut a new notch and watch both keys change |
| `pixel-grid` | A claw picks up a pair of cherries | Joined stems and staggered fruit | Tie two coins together with a ribbon |
| `isometric` | A berry slips towards the point of a cake slice | The cream layer between its faces | Replace the berry with an olive for a sandwich |
| `cut-paper` | Wings lift from the fold of a book | The valley at the spine | Fold a fern for a field guide |
| `enamel-pin` | Two claws rise over a brass rim | The forks in both claws | Grow leaves from a planter |
| `blueprint` | The plan shows a plane with one wing still bare | Separate wings and tail | Replace the ribs with a truss |
| `stained-glass` | A lamp pull swings under its lit shade | The gap beside the stem | Fit the shade to a parasol handle |
| `risograph` | Two inks meet in the shadow of a mountain | Unequal summits and a broad overlap | Print pines across the slope |
| `clay` | An open book presses down one arm of a chair | The hollow between the arms | Let a cat sleep on the arm |
| `cel-shaded` | A roller skate tips onto its brake | The space between the wheels | Trade the wheels for an ice skate blade |
| `chrome` | A visor catches the desert horizon | The stripe of sky above the ridge | Reflect rooftops on a city ride |
| `ink-brush` | A diving bird touches its reflection | The dark eye and pointed bill | Fork the tail of a swallow |
| `woodcut` | The tree and the cuts in the field lean with the wind | Two broad furrows | Put a barn on the same hill |
| `glass-stack` | The glasses tilt but the drinks stay level | Both stems and feet | Widen the bowls into teacups |
| `woven` | Ribbons pass over and under to tie a heart | Alternating light and shadow at the crossings | Stretch the tails into straps for a luggage tag |

## Change the destination

Run `iconflow styles --json` to see each preset's `tray_strategy`,
`small_size_rule` and `structural_model`. The solid shape may have to change
for a monochrome tray. Keep the key's hole. Cut a slot in the open wing of the
plane. Draw the kingfisher alone if its reflection merges into a single mass.
When the colour source has a card or depends on light passing through a
material, draw a linked `tray.svg` and inspect the actual tray outputs.

If you add a technique, try the same subject in its nearest existing family.
Hide the colour. Can someone still point to a difference in how the shape is
built? A heavier line belongs inside the line family. A hole repeated at two
scales belongs to a stencil, even when the finished print looks like gold.

## Shared small-size contract

1. Design the semantic object and its critical counter at 16px before adding
   material, facets, offsets, or guides.
2. Keep critical strokes, holes, bridges, and detached gaps at roughly two
   rendered pixels. A one-pixel detail is allowed only when it is non-semantic,
   grid-aligned, and visibly intentional in the pixel zoom.
3. Use explicit level-of-detail decisions. Do not scale store-size decoration
   down and hope antialiasing will simplify it.
4. Adjacent planes must differ in value, not hue alone. The primary object must
   survive with gradients, blend modes, shadows, and highlights removed.
5. Keep every essential feature inside the maskable safe zone. Decorative edge
   pixels are the first thing to delete.
6. Inspect native 16px pixels on white, `#808080`, and `#0b0d12`, plus visual
   negative space and platform crops. A polished 128px source is not evidence.
7. A preset is ready to use only as a starting point. A real icon still needs
   four concepts, a finalist bake-off, `check`, `review`, six scores of at least
   4/5, a source-bound receipt, and a linted case.

## Research and clean-room provenance

The catalog was developed from general principles studied across public icon
systems, then drawn clean-room from IconFlow's own geometry. **No third-party
SVG path, source code, image, font, palette, wording, brand mark, or distinctive
trade dress is included in these presets or the gallery.** Repository licenses
below describe the research sources, not dependencies or relicensing of their
artwork. Recheck each upstream before any future asset use.

Sources were verified from their official repositories on **2026-08-12**:

| Upstream research source | Verified license signal | General lesson studied; no assets copied |
|---|---|---|
| [Google Material Symbols / Icons](https://github.com/google/material-design-icons) | Apache-2.0 | optical-size axes, keyline discipline, and designed 20/24px masters |
| [Microsoft Fluent UI System Icons](https://github.com/microsoft/fluentui-system-icons) | MIT | filled/regular families, platform packaging, and direction metadata |
| [Microsoft Fluent Emoji](https://github.com/microsoft/fluentui-emoji) | MIT | one semantic subject expressed as 3D, color, flat, and high-contrast families |
| [Tabler Icons](https://github.com/tabler/tabler-icons) | MIT | a consistent 24px grid and explicit stroke grammar |
| [Phosphor Icons Core](https://github.com/phosphor-icons/core) | MIT | weight and duotone as controlled axes rather than unrelated styles |
| [Lucide](https://github.com/lucide-icons/lucide) | ISC | community consistency and the deliberate exclusion of brand logos |
| [Iconoir](https://github.com/iconoir-icons/iconoir) | MIT | a broad vocabulary constrained to one 24px construction system |
| [Heroicons](https://github.com/tailwindlabs/heroicons) | MIT | distinct 16, 20, and 24px solid/outline deliverables instead of blind scaling |
| [Pixelarticons](https://github.com/halfmage/pixelarticons) | MIT for the public repository | strict integer-grid paths and no-antialiasing intent; paid assets were not accessed |
| [IconPark](https://github.com/bytedance/IconPark) | Apache-2.0; archived 2025-12-08 | transforming one semantic source into outline, filled, two-tone, and multicolor themes; historical reference only |
| [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) | GPL-3.0 | explicit 16/22/24/32/48/64 masters, color-scheme variants, and tray-specific reality |
| [OpenMoji](https://github.com/hfg-gmuend/openmoji) | graphics CC BY-SA 4.0; code LGPL-3.0 | published palette/templates, family-wide consistency, and attribution boundaries |
| [Noto Emoji](https://github.com/googlefonts/noto-emoji) | emoji fonts OFL-1.1; tools and most images Apache-2.0; flags vary | color and monochrome semantic reduction plus mixed-license provenance |
| [jdecked Twemoji](https://github.com/jdecked/twemoji) | code MIT; graphics CC BY 4.0 | closed color shapes and explicit code/art license separation |
| [Game Icons](https://github.com/game-icons/icons) | CC BY | foreground/background silhouette systems and per-author attribution needs |
| [Simple Icons](https://github.com/simple-icons/simple-icons) | repository CC0; individual marks retain separate trademark/license concerns | monochrome reduction and why repository license alone does not clear brand rights |
| [Remix Icon](https://github.com/Remix-Design/RemixIcon/blob/master/License) | custom Remix Icon License v1.0 (January 2026) | a current licensing warning: its icons may not be used as app identities or competing icon libraries |
| [Apple app-icon guidance](https://developer.apple.com/design/human-interface-guidelines/app-icons) | Apple developer documentation; design resources have separate terms | layered foregrounds, clearly defined edges, opacity, and appearance consistency; `glass-stack` remains a flattened cross-platform scaffold and does not claim to emit Icon Composer files |
| [MoMA woodcut technique](https://www.moma.org/s/ge/curated_ge/techniques/woodcut.html) | museum educational reference | bold flat pattern and rough-hewn effect as relief-language clues; no artwork or paths copied |
| [The Met woodcut technique](https://www.metmuseum.org/perspectives/materials-and-techniques-printmaking-woodcut) | museum educational reference | raised areas receive ink while carved recesses stay blank; this separates `woodcut` from semantic stencil holes |

The Remix Icon and Simple Icons rows are intentionally cautionary. They show
why a remembered license, a repository badge, or a permissive collection-level
license is not enough to clear identity artwork. IconFlow uses neither source's
assets.
