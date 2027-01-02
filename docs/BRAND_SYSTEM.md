<!-- SPDX-License-Identifier: CC-BY-SA-4.0
     SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
     Reusing this prose requires attribution and the same license.
     Applying the methods it describes requires nothing: icons you design
     with IconFlow are entirely yours. See LICENSES.md section 1. -->
# IconFlow brand system

> **Product mark:** `brand/master.svg`, `brand/tray.svg` and `brand/maskable.svg`
> draw **Sixteen**, a flamingo looking down at its own 16px icon. Petal Haypile,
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

## Current mark anatomy: Sixteen

One animal, one leg, one block. It is bending to look at the block, and the
block holds its own 16px icon.

| Part | Product reading |
|---|---|
| Arched neck and lowered head | looking closely at something small |
| One leg, one pixel wide at 16px | everything rests on the small file |
| Blue block, 256 units square | exactly 4 by 4 pixels at 16px |
| One-cell frame above 48px, 288 units | 18 by 18 at 64px: the 16px icon and a blue rim, so its pale cells never cut the edge |
| Pixel flamingo in the block | the real 16px glyph, one cell per pixel |

Source anatomy in `brand/master.svg`, a detail ladder (`docs/DETAIL_LADDER.md`):

```text
iconflow-mark
  iconflow-block       every size
  iconflow-bill        every size
  iconflow-core        every size
  iconflow-signature   above 48px: the 16px icon, with eye, wing and foot
```

What must survive at 16px is the gap between the neck and the leg. `tray.svg`
is the glyph rung alone, so its alpha is already a silhouette and needs no halo.
`maskable.svg` puts the mark on a sun-yellow field for launchers.

If the outline changes, redraw the block: `tests/test_brand_mark.py` compares
its cells with a fresh 16px render.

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
| Flamingo | `#F21A6C` | the bird |
| Plume | `#B30F4E` | wing and foot, above 48px |
| Block Blue | `#2F62E8` | the block |
| Bill Violet | `#7450EE` | the bill |
| Sun | `#FFDB61` | launcher and home-screen field |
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
- **Tray/menu bar:** use `brand/tray.svg`; the arch, the leg and the block
  must survive monochrome template conversion.
- **Review artifacts:** keep evaluation backgrounds white, dark and neutral
  gray. Brand the header, stage rail, typography and decision gate only.
- **Documentation:** lead with the functional flow and actual 16px/review/build
  evidence. Do not use decorative mockups that hide the smallest outputs.

## Clear space and minimum size

- Keep at least one block width of clear space around the standalone mark in
  editorial layouts.
- Do not reproduce the full mark below 16px.
- At 16px, do not add text, shadows, extra nodes or a second accent.
- Do not recolor the bird or the block separately, and do not mirror the mark:
  the pixel icon inside would no longer match.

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
docs/assets/concept-bake.png the flamingo beside the earlier pika and three finalists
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
