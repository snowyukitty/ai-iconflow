# IconFlow identity

IconFlow turns app intent and one semantic SVG source into a reviewed,
target-ready icon family.

**One master. Every surface. Proven at 16px.**

## The mark: Half Cat

One cat in two halves. The left is smooth. The right is its own 16px icon, drawn
cell for cell. At 16px the two sides match.

Drawn on 2027-01-02, after the owner picked this idea over a finished flamingo
(`history/sixteen/`). It becomes the product mark when the owner publishes it.

| Element | Product reading |
|---|---|
| One face, two halves | one drawing, every size |
| Violet half, 16-cell grid | the proof: these are the real pixels |
| One grin across the seam | it is still itself |

## Source files

- `master.svg` is the canonical source. It is a detail ladder: up to 48px it is
  pixels on both sides; above that the left half gets its curves back. The right
  half is in every rung and never changes.
- `tray.svg` is the same outline with the eyes and the grin cut out, for system
  bars, so the face survives when a menu bar throws the colour away.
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

`maskable.svg` is the same drawing on a full-bleed night field, inside the
safe circle, for Android and PWA launchers. The website's `apple-touch-icon.png`
is cropped from it, because the bare mark fills its canvas to the edge.

`python scripts/build_site_mark.py` copies the built files to the website and to
the packaged `demo/` family; `--check` reports any copy left behind. The marks
before this one are in `history/`.

## Palette

| Token | Value | Role |
|---|---:|---|
| Tabby Orange | `#F4620B` | the smooth half |
| Rust | `#BF3F00` | its stripes |
| Pixel Violet | `#7B4DF0` | the pixel half |
| Deep Violet | `#5527C4` | its stripes |
| Night | `#24123F` | eyes, nose, grin, launcher field |
| Ear Pink, Tongue, Milk | `#FF9DB8` `#FF3D77` `#FFF3E0` | ears, tongue, muzzle |
| Graphite, Warm Paper | `#191A20` `#FFF4E8` | grounds for the lockups |

Keep the source geometry editable and rebuild outputs rather than hand-editing
generated PNG, ICO, ICNS, or manifest assets.
