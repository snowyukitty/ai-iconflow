<!-- SPDX-License-Identifier: CC-BY-SA-4.0
     SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
     Reusing this prose requires attribution and the same license.
     Applying the methods it describes requires nothing: icons you design
     with IconFlow are entirely yours. See LICENSES.md section 1. -->
# IconFlow brand system

> **Product mark:** `brand/master.svg`, `brand/tray.svg` and `brand/maskable.svg`
> draw **Half Cat**, crayon on the left and its own 16px icon on the right. Petal Haypile,
> the mark before it, is frozen in `brand/history/petal-haypile/`, and the
> website darkroom still bends it. The Flow Gate material below remains historical
> design rationale and a controlled technique specimen.

IconFlow is an agent-native icon production system. Its identity is derived
from the product job—turn app intent into a proven, target-ready icon family—
not from generic AI imagery.

## Positioning

**Product name:** IconFlow  
**Package name:** `iconflow`  
**Essence:** proof  
**Personality:** precise, opinionated, calm  
**Primary line:** **Still itself at 16 pixels.**

Use `AI-authored` or `agent-native` as a descriptor when useful. Do not put
`AI` into the mark or represent it with brains, robots, sparkles, magic wands,
neural nodes, or the default blue-purple gradient.

## Current mark anatomy: Half Cat

One face with a straight seam down the middle, at x = 512.

| Part | Product reading |
|---|---|
| Crayon half, tangerine, with an ink outline | the editable drawing |
| Cobalt half, whole 64-unit cells | the 16px icon, one cell per pixel |
| Nose, muzzle and tongue meet at the seam | one animal, not two |
| Two colours, far apart in lightness | the split shows at 16px and in greyscale |
| A wink on the crayon side | the halves still differ in one colour |

Source anatomy in `brand/master.svg`, a detail ladder (`docs/DETAIL_LADDER.md`):

```text
iconflow-outline  every size: the ink shape of the left half
  glyph group     to 48px: flat tangerine, a pixel face with one eye shut
  iconflow-crayon from 49px: the scribble, clipped inside the ink
  iconflow-wink   from 49px: the closed eye, then the smile and muzzle
iconflow-pixels   every size, unchanged
```

`tests/test_brand_mark.py` holds the rule: the right half of every shipped size
is the right half of the 16px icon, colour for colour. `tray.svg` keeps the
wink, the eye and the grin in ink; the one-colour template opens them. `maskable.svg` puts the mark on a butter field for
launchers, where the ink outline and the cobalt both stand clear.

The outline is a filled shape under a smaller one. A stroke that is thinner than
one pixel at 16px is spread over two by the browser, and left a grey row above
the head. It thins towards the seam, so on a dark tab, where ink cannot be seen,
both halves are still one height.

### Past 512 pixels

The ladder ends where an icon ends. Above it there are two editions of the same
drawing, and each gives the larger size something to do.

- **The print.** At 4096px one cell is 192px wide, room for a whole 16px icon.
  The pixel half has 98 cells. The white of the eye holds the cat; the other 97
  and three late pixels hold the gallery's hundred. The crayon follows the mark's
  own strokes, laid as wax on paper.
- **The loop.** The wink is the end of a story: the cat sneezes its pixels off and
  winks when the last one is home. The loop rests on the mark, pixel for pixel.

`tests/test_half_cat_page.py` holds both to `brand/master.svg` and the gallery.

## Historical mark anatomy: Flow Gate

The mark is one controlled transformation:

| Part | Product meaning |
|---|---|
| Warm-paper master rail | one semantic SVG source |
| Off-axis coral proof gate | automated check + human review |
| Two-step terminal | native 16/32px raster proof and target outputs |
| Graphite field | deterministic production surface |

The rail—not the app-card container—is the recognisable shape. Its stepped
lower terminal gives the visual silhouette an asymmetric feature, while the
gate counter stays 128 units wide on the 1024 grid so it remains two deliberate
pixels at 16px.

Historical Flow Gate source anatomy:

```text
iconflow-background
iconflow-mark
  iconflow-rail
  iconflow-signature
```

The historical Flow Gate tray was likewise a linked mark-only composition. Its
case evidence remains in `casebook/2026-07-13-iconflow-brand.md`.

## Color

| Token | Value | Role |
|---|---:|---|
| Graphite | `#191A20` | primary field, text on light surfaces |
| Signal Coral | `#FF5A4F` | proof gate, active selection, primary action |
| Warm Paper | `#FFF4E8` | master rail, light proof surfaces |
| Tangerine, Rust | `#FF8420` `#DB5A00` | the crayon half and its stripes |
| Pixel Cobalt, Deep Cobalt | `#2F5FE8` `#1C3FB5` | the pixel half and its stripes |
| Ink | `#1A1F4D` | outline, eyes, nose and grin |
| Butter | `#FFE08A` | launcher and home-screen field |
| Ear Pink, Tongue, Milk | `#FF9DB8` `#FF3D6E` `#FFF3E0` | ears, tongue, muzzle |
| Lagoon, Petal Gold, Petal Violet | `#59C7C1` `#F2B84B` `#845EC2` | the pika and its petals, in illustrations |

QA colors (`pass`, `warning`, `failure`) are semantic interface states, not
brand colors. Keep neutral review cells genuinely neutral so the product chrome
does not bias color evaluation.

## Typography

- Product/UI: a clear system grotesk (`Inter`, `ui-sans-serif`, `Segoe UI`,
  platform fallback). The offline artifact must never depend on a web font.
- Measurements, hashes, pixel sizes and rubric values: tabular system mono
  (`ui-monospace`, `SFMono-Regular`, `Consolas`, fallback).
- Write the name as `IconFlow`. Use lowercase `iconflow` only for the command.

## Product visual language

- **Proof gate:** square aperture/counter for selected, inspected or approved
  states.
- **Pixel step:** section divider, progress terminal and small-size proof cue.
- **Adaptive frames:** circle, squircle and rounded masks for target contexts.
- **Master rail:** a continuous route through the product stages:
  `Brief → Explore → Compare → Inspect → Ship → Learn`.
- **Living case loop:** reserved for casebook/evolution diagrams. Never turn it
  into a sync/recycle primary mark.

Use these devices structurally. A coral line or rounded card by itself is not
the brand.

## Target use

- **Favicon/app:** use `brand/master.svg`. It has no container; do not add one.
- **Tray/menu bar:** use `brand/tray.svg`; both ears, both eyes and the grin
  must survive monochrome template conversion.
- **Review artifacts:** keep evaluation backgrounds white, dark and neutral
  gray. Brand the header, stage rail, typography and decision gate only.
- **Documentation:** lead with the functional flow and actual 16px/review/build
  evidence. Do not use decorative mockups that hide the smallest outputs.

## Clear space and minimum size

- Keep at least one ear width of clear space around the standalone mark in
  editorial layouts.
- Do not reproduce the full mark below 16px.
- At 16px, do not add text, shadows, extra nodes or a second accent.
- Do not recolor one half alone, and do not mirror the mark: smooth is on the
  left, pixels are on the right.

## Promotion contract

Treat a product-mark promotion as one source-bound transaction, including a
temporary selection. The same reviewable change must update:

- editable master and any geometry-linked target source;
- source/target-bound review receipt and every deterministic build output;
- website favicon, PWA, and visible mark assets;
- current-status documentation, while naming the superseded mark as history.

Do not leave two assets that both claim to be current. A reversible temporary
choice still needs a complete production state; reversibility comes from the
preserved history and coherent commit, not from partially updating surfaces.

## Assets

```text
brand/master.svg          editable app/favicon source of truth
brand/tray.svg            mark-only tray/menu-bar source
brand/maskable.svg        the mark on a full-bleed field for launcher crops
brand/wordmark.svg        outlined Inter Bold wordmark (brand/README.md: font provenance)
brand/tagline.svg         outlined brand line for the social cards
brand/iconflow.toml       portable product brief and build contract
brand/master-review.json  source/target-bound approved decision receipt
brand/build/              deterministic web/Tauri/Electron/tray outputs
docs/assets/hero-flow.svg functional product overview
docs/assets/concept-bake.png Half Cat beside four drawings it beat
docs/assets/review-proof.png review sheet of the current mark
docs/assets/social-preview.svg editable website link-preview source
docs/assets/social-preview.png 1280×640 website link-preview (og:image)
docs/assets/github-social-preview.png the GitHub repository's social preview
```

There are two social images, each with one generator. The **GitHub
repository preview** (`docs/assets/github-social-preview.png`, uploaded
2026-10-19) is the brand kit's card: `iconflow brand build --config
brand/iconflow.toml --review brand/master-review.json`, then copy
`work/brand-kit/social/github-social-1280x640.png`; it is outlined throughout
and byte-identical between builds. The **website's link preview** is the
richer marketing card from `python scripts/render_social_preview.py`. Both
compose the already approved mark; neither modifies the app-icon source.

These brand assets are **not** Apache-2.0. `brand/` is `CC-BY-4.0` —
attribution required, derivatives and commercial use allowed, because this
material ships inside the package and a restrictive term would make the whole
distribution non-free. What actually protects the identity is trademark: the
name, logo, and visual identity carry obligations no copyright license grants.
The wider published corpus (`gallery/`, `showcase/`, `website/assets/`) stays
`CC-BY-NC-ND-4.0`. See [`LICENSES.md`](../LICENSES.md)
for the tier map. (Icons a *user* designs with IconFlow are unaffected: those
are theirs outright, `LICENSES.md` §1.) Follow [`TRADEMARKS.md`](../TRADEMARKS.md) whenever the
mark appears outside the official project.

Every change to the master must repeat the IconFlow procedure: diverge when the
idea changes, compare finalists, check, visually inspect the review, build all
selected targets, and record the case.
