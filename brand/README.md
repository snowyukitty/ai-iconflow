# IconFlow identity

IconFlow turns app intent and one semantic SVG source into a reviewed,
target-ready icon family.

**One master. Every surface. Proven at 16px.**

## The mark: Sixteen

A flamingo stands on one small block and bends down to look at it. Inside the
block is its own 16px icon, one cell for each pixel.

Drawn on 2027-01-02. It becomes the product mark when the owner says so.

| Element | Product reading |
|---|---|
| Arched neck, lowered head | looking closely at something small |
| One leg on one block | the whole family stands on its smallest file |
| The pixel flamingo | the proof is the icon itself |

## Source files

- `master.svg` is the canonical source. It is a detail ladder: up to 48px it is
  a bird, a block and a bill; above that it gains an eye, a wing, a foot and the
  drawing in the block.
- `tray.svg` is the small drawing alone, for system bars. Its alpha is already
  the silhouette, so the macOS template needs no halo and no added cut.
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

`maskable.svg` is the same drawing on a full-bleed sun-yellow field, inside the
safe circle, for Android and PWA launchers. The website's `apple-touch-icon.png`
is cropped from it, because the bare mark fills its canvas to the edge.

`python scripts/build_site_mark.py` copies the built files to the website and to
the packaged `demo/` family; `--check` reports any copy left behind. The marks
before this one are in `history/`.

## Palette

| Token | Value | Role |
|---|---:|---|
| Flamingo | `#F21A6C` | the bird |
| Plume | `#B30F4E` | wing and foot |
| Block Blue | `#2F62E8` | the block |
| Bill Violet | `#7450EE` | the bill |
| Eye Indigo | `#2A1A6E` | the eye |
| Small Pink, Small Sky | `#FFB3CD` `#B8D4FF` | the 16px icon in the block |
| Sun | `#FFDB61` | launcher field |
| Graphite, Warm Paper | `#191A20` `#FFF4E8` | grounds for the lockups |

Keep the source geometry editable and rebuild outputs rather than hand-editing
generated PNG, ICO, ICNS, or manifest assets.
