# IconFlow identity

IconFlow turns app intent and one semantic SVG source into a reviewed,
target-ready icon family.

**One master. Every surface. Proven at 16px.**

## The mark: Half Cat

One cat in two halves. The left is scribbled crayon. The right is its own 16px
icon, drawn cell for cell. The crayon side winks, at every size.

Drawn on 2027-01-02, after the owner picked this idea over a finished flamingo
(`history/sixteen/`). The first version was flat orange and violet
(`history/half-cat-flat/`); the owner asked whether the colours and the two
drawing styles were different enough, and they were not. The owner made
it the product mark the same day.

| Element | Product reading |
|---|---|
| One face, two halves | one drawing, every size |
| Cobalt half, 16-cell grid | the proof: these are the real pixels |
| Crayon half | a hand drew it |
| One grin across the seam | it is still itself |

## Source files

- `master.svg` is the canonical source. It is a detail ladder: up to 48px the
  left half is flat colour with a pixel face; above that it is crayon. The ink
  outline and the right half are in every rung and never change.
- `tray.svg` is the same face in flat colour, for system bars. The `knockout` template
  opens its ink, so the wink survives when a menu bar throws the colour away.
- `iconflow.toml` is the complete brief and target build contract.
- `master-review.json` is the source/target-bound review receipt.
- `build/` contains deterministic web, Tauri, Electron, and tray outputs.

Reproduce the checked-in family through the same quality gate used by consuming
projects:

```powershell
.venv\Scripts\python.exe -m iconflow ship --config brand\iconflow.toml --review brand\master-review.json
```

## Wordmark and kit (2026-10-19)

`wordmark.svg` is **IconFlow** in Inter Bold, outlined at −0.02em by
`iconflow brand outline`; `tagline.svg` is the brand line in Inter Medium at
0em. Both are paths only — no live text, no font on the machine that renders
them — and each records its font and licence in a comment.

| | |
|---|---|
| Font | Inter 4.1 (font version 4.001), [rsms/inter release v4.1](https://github.com/rsms/inter/releases/tag/v4.1) |
| Licence | SIL Open Font License 1.1 (`LICENSE.txt` in the release) |
| `Inter-4.1.zip` | SHA-256 `9883fdd4a49d4fb66bd8177ba6625ef9a64aa45899767dde3d36aa425756b11e` |
| `extras/ttf/Inter-Bold.ttf` | SHA-256 `288316099b1e0a47a4716d159098005eef7c0066921f34e3200393dbdb01947f` |
| `extras/ttf/Inter-Medium.ttf` | SHA-256 `97ad806f526e41546d46365bb3a393145f75b7b1568913db74549ad8b8dba872` |

`iconflow brand build --config brand/iconflow.toml --review brand/master-review.json`
writes the kit (lockups, tiles, Open Graph, GitHub and banner cards) to
`work/brand-kit/`, which is not committed: it is rebuilt from these sources.
Two builds give byte-identical PNGs. The GitHub repository's social preview is
the kit's `social/github-social-1280x640.png`, committed as
`docs/assets/github-social-preview.png`. The website's link-preview image is
a separate, richer card (`scripts/render_social_preview.py`).

`maskable.svg` is the same drawing on a full-bleed butter field, inside the
safe circle, for Android and PWA launchers. `apple-touch-icon.png` is
cropped from it, because the bare mark fills its canvas to the edge.

`python scripts/build_site_mark.py` copies the built files to the website and to
the packaged `demo/` family; `--check` reports any copy left behind. The marks
before this one are in `history/`.

## Large and moving

| File in `website/half-cat/media/` | What it is |
|---|---|
| `print-4096.webp` | the mark as real wax and a hundred gallery icons, one in each pixel |
| `half-cat-loop.svg` | the sneeze, 50 KB, no script; `#still` or reduced motion shows the mark |
| `half-cat-loop.gif`, `.webp`, `.mp4`, `half-cat-128.gif` | films of that SVG |

Both are drawn from `master.svg` by `scripts/build_half_cat_print.py` and
`scripts/build_half_cat_motion.py`. They are editions, not replacements: icons,
lockups and anything under 512px use the files in `build/`.

## Palette

| Token | Value | Role |
|---|---:|---|
| Tangerine | `#FF8420` | the crayon half; strokes run from `#F26A0C` to `#FFBC7C` |
| Rust | `#DB5A00` | its stripes |
| Pixel Cobalt | `#2F5FE8` | the pixel half; light edge `#5C8CFF`, shaded edge `#2650CC` |
| Deep Cobalt | `#1C3FB5` | its stripes |
| Ink | `#1A1F4D` | outline, eyes, nose, grin |
| Butter | `#FFE08A` | launcher field |
| Ear Pink, Tongue, Milk | `#FF9DB8` `#FF3D6E` `#FFF3E0` | ears, tongue, muzzle |
| Graphite, Warm Paper | `#191A20` `#FFF4E8` | grounds for the lockups |

Keep the source geometry editable and rebuild outputs rather than hand-editing
generated PNG, ICO, ICNS, or manifest assets.
