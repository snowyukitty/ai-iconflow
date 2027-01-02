# IconFlow launch site

Static, dependency-free promotional site for IconFlow. The product name is
`IconFlow`; the canonical host is `ai-iconflow.com`, served by the `iconflow`
Cloudflare Pages project.

Only the canonical production host serves pages. Other production hosts
redirect page requests permanently, preserving the path and query.

| Host | Project | Behavior |
|---|---|---|
| `ai-iconflow.com` | `iconflow` | serves the site |
| `iconflow.pages.dev` | `iconflow` | 301 via `functions/_middleware.js` |
| `www.ai-iconflow.com` | `iconflow` | 301 via `_redirects` |
| `ai-iconflow.pages.dev` | `ai-iconflow` | 301 via `_redirects` |
| `<hash>.iconflow.pages.dev` | `iconflow` | serves, so previews stay testable |

`iconflow.pages.dev` cannot be redirected by `_redirects`: Cloudflare Pages does
not support domain-level redirects there, and a project cannot host-match its
own default host. Hence the middleware. `rel=canonical` alone was not enough —
it advises crawlers, but every internal link is root-relative, so a visitor who
landed on the old host stayed on it for the whole session.

The film, captions, footer proofs and language globe are static files.
They bypass the redirect function. Page requests still go through the host
check. See [Footer proofs](#footer-proofs) for the source of each drawing.

The site deliberately uses repository-authored, reviewed assets only. The
technique SVGs are labeled as scaffolds rather than finished identities.

The dedicated `/getting-started/` route is the canonical public onboarding
surface. It separates agent-assisted and direct CLI use, provides copyable
Windows and POSIX setup paths, and keeps current product limits beside the
commands they qualify.

## Picture day

The camera catches a whale breaking into a class photo. Four gallery SVGs play
themselves. IconFlow's own cat, the photographer, sits on the camera and runs in. The
absent tapir on the 404 still comes from the archive. Both the wide and
the phone shot keep the whole cast.

Edit `SCENE` and `SEAT` in `scripts/build_picture_day.py` to move the cast.
The props in `assets/picture-day/` are hand-drawn SVGs. The torn paper is two
layers so the whale can come through it. Keep the fold in front of the tail
and the near flipper clear. The generator writes the WebPs, `cast.json`,
`picture-day-cast.css` and the two marked blocks in `index.html`. The manifest
binds each vector and its native 16px PNG to the files on the site.
The first view in the camera uses the same 16px whale as the contact
sheet. Its URL in the generated CSS includes the digest of that PNG.
Keep it at its intrinsic size while sizing the rest of the camera.

```powershell
.venv\Scripts\python.exe scripts/build_picture_day.py                 # sprites, layout and manifest
.venv\Scripts\python.exe scripts/build_picture_day.py --layout-only   # keep the existing WebPs
.venv\Scripts\python.exe scripts/build_picture_day.py --cards         # photograph both share images
.venv\Scripts\python.exe scripts/build_picture_day.py --verify-only
```

The wide photo's digest is part of both preview URLs. Regenerate the language
pages after changing the shot so every link points at the latest card.
Check both share images. The square card has its own camera position.
Press the shutter at desktop and phone widths, select every frame, and check
that each download is identical to its registered PNG. The photographer must
make the empty seat with reduced motion as well as with the timer.

`home.css` and `picture-day.js` hold the studio and its behaviour. After any
heading changes in any language, run `scripts/build_site_fonts.py`: the display
fonts hold only the characters in use, and a test fails when one is missing.

## Technique selector

The selector in `how-icons-are-made/index.html` shares the CC0 SVGs that
`iconflow new` reads. Native radio buttons work with a pointer and the arrow
keys, including without JavaScript. Change a drawing in `templates/presets/`
and its advice in `iconflow/styles.py`. Then run the following from the root.

```bash
python scripts/build_starters.py
python scripts/build_collision_index.py
python scripts/build_i18n.py
python scripts/build_starters.py --verify-only --pixels
```

The first command renders the contact sheet in both `docs/assets/` and
`website/assets/`, the mark-size SVG previews and actual 16px PNGs under
`website/assets/styles/`, and the markup between the two starter comments.
It leaves the surrounding English prose in your hands. Write the translations
in the catalogs and refresh the display fonts after changing a heading.
Check all twenty choices on white and charcoal. Copy a command and confirm it
fits on one line when pasted. Check a narrow phone with scripting disabled.
The caption names the first version that shipped this set of drawings.
Change it in the English source and translations when the set changes.

## Languages

The root opens in Japanese for first-time visitors in Japan and in English
elsewhere. `first-visit.js` uses the country code from the site's own
`/cdn-cgi/trace`. A failed or late lookup leaves the page in English.
Interaction cancels the lookup. No address or country is saved.

One menu in the header holds five ordinary links. A choice there sets
`iconflow-lang` in local storage, including when the reader picks English.
It takes precedence on the next root visit. Explicit language paths and
deep links open directly. The menu carries the query and fragment with it,
so a link to `#case-fox-curl` stays on the fox across editions. Previous
`/zh-hans/` choices migrate to `/zh-hant/`. The site middleware sends
old links to the corresponding Traditional Chinese page with a 301.

When the reader changes languages, `app.js` bookmarks the block two fifths
down the screen and returns keyboard focus to the language button. This
follows the current paragraph or card even after scrolling away from a
fragment. Page scripts attach their controls to the `langswitch` event.
The gallery restores the same search results until the next edit and
signals `langsettled` once the cards are in order. New input stops scroll
corrections. The handoff uses tab-local session storage, is consumed once
and expires after 30 seconds. Without storage the links still work.
Reloads and history navigation keep the browser's own scroll behavior.

English is the source. The five editions cover the homepage, Getting
Started, method, gallery, archive and 404 pages.

| Language | Prefix | `lang` / `hreflang` |
|---|---|---|
| English | *(root)* | `en`, plus `x-default` |
| 日本語 | `/ja/` | `ja` |
| 中文 | `/zh-hant/` | `zh-Hant` |
| Español | `/es/` | `es` |
| Français | `/fr/` | `fr` |

```powershell
.venv\Scripts\python.exe scripts/build_i18n.py              # sync + extract + render
.venv\Scripts\python.exe scripts/build_i18n.py --status     # catalog coverage
.venv\Scripts\python.exe scripts/build_i18n.py --verify-only
```

Run the page builders first, including `scripts/build_archive.py` and
`scripts/build_gallery_page.py`. For a copy change, run
`scripts/build_i18n.py --extract-only`, complete the four translation
catalogs, then run the full language build. Refresh heading fonts last.
When either font changes, use a new matching version on both the CSS font
URLs and the homepage preload. Rebuild the translations to carry it across.

`--status` also prints how closely each catalog follows the terminology table
in `GLOSSARY.md` — the table is parsed out of the Markdown, so the document
stays the single source of truth. Read it as a smell test, not a score:
inflection and compounds count as misses while being correct. A number that
drops sharply means one concept has acquired two renderings, which is the
defect that survives string-by-string review.

The catalogs live in `website/i18n/`. `en.json` is extracted, never edited by
hand; the four translation catalogs are reviewed and owned in-repo, and
`GLOSSARY.md` is the contract they follow. Keys are a slug plus a hash of the
English string, so editing English copy retires its old translations instead of
leaving a stale one in place, and the build then **fails closed** — a language
missing one key is not written at all, rather than serving a page with English
holes in it. `--check-catalog website/i18n/<code>.json` validates a single
draft (completeness, placeholders, runtime tokens) without writing anything.

The route table controls alternate links, the menu, `sitemap.xml` and
the generated revalidation rules in `_headers`. Keep mark names, commands,
file names, hashes, scores and the 149 archive readings intact. Localize
the gallery's subject names, short descriptions, controls and dialogs.
A search can match the local subject or the English name. Keep the
additional collections, tools and reference pages at their English URLs.

## Half Cat

`/half-cat/` has three parts, and all of them come from `brand/master.svg`.

```powershell
.venv\Scripts\python.exe scripts/build_half_cat.py --card       # the toy's crayon and cells, the share card
.venv\Scripts\python.exe scripts/build_half_cat_motion.py --films # the loop: SVG, then GIF, WebP and MP4 (ffmpeg)
.venv\Scripts\python.exe scripts/build_half_cat_print.py --masks  # the print, in two steps
uv run --no-project --with numpy --with pillow python scripts/build_half_cat_print.py
```

Run the print again when the mark or a gallery icon changes; a test compares the
fingerprint in `print.json`. `_routes.json` keeps `/half-cat/media/*` away from
Functions, so the large files never cost an invocation.

## Footer proofs

The signature shows one drawing at 32 and 16 pixels on white and in
reverse order on charcoal. Choose a drawing for each page in `PROOFS`
in `scripts/site_chrome.py`. For gallery marks run `scripts/build_retakes.py`
before the page builders. It copies the approved 16px PNG to `assets/proof/`
and renders the 32px file from the same SVG. The archive and emote pages
use the existing product proofs. Preserve the surrounding license notices.
Below it stands the maker's label: one paw at 64, 32 and 16 pixels, the name, GitHub
and an address written out. `signature()` builds both; the two sentences are
translated like any other.
Run the language build and inspect both backgrounds at native size.

## Retakes and badges

The homepage pairs the twelve December drawings with their August originals,
alongside icons at work on the author's own products. `scripts/build_home_cards.py` writes both
from `gallery/retakes.json` and `website/assets/products/products.json`; run
`build_gallery_page.py`, `build_i18n.py` and `build_site_fonts.py` after it.
A product belongs on a badge only if anybody can open it without a password and
its page allows indexing. Check each address again before a deploy. Do not say
that IconFlow reviewed an icon unless its receipt exists.

## Static gallery

`scripts/templates/gallery.html` owns the gallery layout and copy.
`scripts/build_gallery_page.py` renders it with the 100 admitted cases in
`gallery/catalog.json`, including matching `ItemList` entries. Never hand-edit
`website/gallery/index.html`. Run the page builder after changing the template
or gallery catalog. Use `--verify-only` to check for drift without rendering icons.
The `OPENING` list in the page builder sets the first four rows on a wide
display. The rest follow case number order. The Order menu can restore the
entire numbered collection. Keep admission numbers stable across hangings.

The initial HTML contains every case, its subject, signature, native proof,
case-record link, and stable fragment permalink. JavaScript progressively adds
search, subject and technique filters, proof dialogs and four views. Actual
16px puts the same PNG against white and charcoal. Before & after pairs each
redraw with the August source at equal size. Below each drawing the two
swatches use that edition's native PNG. The original vectors and 16px
files travel inside the HTML so comparisons need no extra requests.
The proof bar stays in view as a reader scrolls a case. The technique
link opens the corresponding radio on the method page. The selector
uses a translated name while the command keeps the original preset.
If scripts or the catalog request fail, all cases remain readable.

The gallery hangs two pulls from the print roller on the wall. Its first
impression and the new sunset are working links. The paper, registration
mark and ink swatches belong to the page. The art on the print and the
tiny proof under it come from the gallery files themselves. See
[the gallery build notes](../docs/GALLERY.md) for the redraw workflow.

## Living archive

`/archive/`, the homepage marquee and finalist strip, and `assets/archive/` are
generated by `scripts/build_archive.py` from the gitignored
`work/iconflow-logo-refresh` exploration. Rebuild after the exploration
changes; `--verify-only` rechecks the tracked outputs without `work/` and is
what the website tests run.

## Film

The homepage `#film` band plays the launch film from this origin. There is no
third-party player, and nothing about it needs a cookie or a CSP exception.
Video never enters git.

| What | Where |
|---|---|
| Web deliverables: AV1 WebM, H.264 MP4, posters and five WebVTT tracks, all named `film-<sha8>.*` | `website/media/film/` (gitignored), plus the Release bundle `website-media-film.zip` |
| Immutable release inventory with sizes and SHA-256 | `docs/promo/film-manifest.json` (committed) |
| French captions for the current player | `website/captions/`, generated from the same cut |
| 4K master and the 720p GitHub cut | GitHub Release `film-vN` |
| Film source, timeline and caption translations | `docs/promo/xray-film/cut5/` |

```powershell
.venv\Scripts\python.exe scripts\film_publish.py build --graded <graded.mp4> --clean <clean.mp4> --cut docs\promo\xray-film\cut5 --release film-v5
.venv\Scripts\python.exe scripts\build_i18n.py
.venv\Scripts\python.exe scripts\film_publish.py verify
pwsh scripts/deploy-site.ps1 -Preview     # https://preview.iconflow.pages.dev/#film
pwsh scripts/deploy-site.ps1              # production
```

To update site languages without replacing the release, run
`python scripts/film_publish.py tracks`, rebuild the languages and run
`python scripts/film_publish.py verify`. The player selects four tracks
from the pinned film plus the French track. The check compares the cues
with the cut, verifies the original files and checks the player on every
homepage. The older release retains its own fifth track.

### How the film is delivered

- **Two encodes.**
  - The AV1 encode starts from the graded master. SVT-AV1 strips the film
    grain and re-synthesises it at decode, so the grain costs almost no bytes.
  - The H.264 file starts from a grain-free render, because coding real grain
    would triple its size.
  - AV1 is listed first in a WebM container with an exact `codecs` string;
    H.264 is always present as the fallback.
- **Content-addressed names, served `immutable`.** An update never needs a
  cache purge. `build` keeps the files the committed manifest still names, so
  a rollback deploy stays whole.
- **`_routes.json` excludes `/media/*` and `/captions/*`.** The root `functions/_middleware.js`
  would otherwise run on every byte-range request a seeking player makes.
  Those requests would count against the Functions request allowance.
- **The deploy refuses missing media.** `deploy-site.ps1` runs
  `film_publish.py verify` first. It then requires `206` with a `Content-Range`
  and the right MIME type on the MP4, the WebM and a caption track.
  - Only the zone in front of `ai-iconflow.com` serves byte ranges.
    `*.pages.dev` answers a Range request with `200` and the whole file, so a
    `-Preview` deploy accepts that. A preview plays the film but cannot seek
    precisely.
  `film_publish.py fetch` restores the media in a fresh checkout from the
  Release.
- **Cover, not autoplay.**
  - The poster and the play button are one button, and `play()` runs inside
    that gesture.
  - Captions follow the page language until the viewer chooses another.
  - The film ends on its last frame with "Watch again" and "Start", never a
    loop.

## Icon Forge

`/forge/` is a 3D workbench: a visitor stacks and cuts six piece types,
presses Stamp, and exports one SVG master. It is English-only, like the
X-ray, and self-contained so it can move to its own site later.

| File | Role |
|---|---|
| `forge/model.js` | the piece list (the single source of truth), SVG output, share-link codec, worked examples |
| `forge/scene.js` | the three.js projection of the model; a cut is a depth-only prism, so it renders as a hole |
| `forge/checks.js` | the six live checks: 16px merge, tray silhouette, framing, `qa.py`'s contrast rule, neighbourhood, piece budget |
| `forge/shapefield.js` | a port of `iconflow/shapefield.py`, constant for constant |
| `forge/collision.js` | **generated** by `scripts/build_forge_collision.py` from the CLI's index; never edit |
| `forge/kit.js` | the project-kit zip: `iconflow.toml`, master, finalists, README (and `tray.svg` for the menu-bar brief) |
| `forge/vendor/three-0.169.0/` | three.js r169, byte-identical to npm except one import line (`THIRD_PARTY_NOTICES.md`) |

The site CSP allows same-origin scripts only, so there is no CDN, no import
map and no `fetch`: the collision set is an ES module, and downloads are
`data:` URLs. Three checks keep the Forge honest:

```powershell
.venv\Scripts\python.exe scripts\build_forge_collision.py --check   # web copy matches the index
.venv\Scripts\python.exe scripts\forge_parity.py                    # browser port == CLI, examples pass iconflow check
$env:ICONFLOW_BROWSER_TESTS = "1"; .venv\Scripts\python.exe tests\test_forge_browser.py -v
```

After a deploy, `python scripts/forge_live_check.py [base-url]` drives the
deployed page in Chromium against the edge's real headers (CSP, MIME types,
the immutable vendor cache) and fails on any console error of the Forge's
own; it defaults to production and takes the preview alias as an argument.

The last two checks above need Chromium and run in CI's Chromium job; the browser test
serves the page under the CSP parsed from `_headers`. Bump the `?v=` on
`forge.js`/`forge.css` in `forge/index.html` when either changes, and
regenerate the social card with `python docs/promo/forge/og_card.py` when the
first-visit design or the panel layout changes.

## Emotes

`/emotes/` and everything under `website/emotes/` — the page, the catalog,
the 128px PNGs, the SVG copies, the family proof sheet and the three packs —
is generated from `emotes/` by one script, through the same `emote` build
target the CLI ships:

```powershell
.venv\Scripts\python.exe scripts\build_emote_packs.py           # render (needs Chromium)
.venv\Scripts\python.exe scripts\build_emote_packs.py --check   # verify, no browser
.venv\Scripts\python.exe scripts\emotes_live_check.py [base-url] # after a deploy
```

Never edit `website/emotes/` by hand: change an SVG in `emotes/` (and
`emotes/catalog.json` for a new member), run `iconflow family "emotes/*.svg"`,
then rebuild. The zips are deterministic, so an unchanged set rebuilds to the
same bytes. The live check downloads every pack and compares it with the
checkout byte for byte. Regenerate the social card with
`python docs/promo/emotes/og_card.py` when the hero changes.

## Regenerated images

`_headers` lets the edge cache every `*.png` for seven days, so a regenerated
image at an unchanged URL can stay stale for visitors and crawlers. When a
tracked PNG is regenerated (proof icons, evidence sheets, the social preview),
bump the `?v=` query on its references in the HTML/JS rather than relying on a
cache purge.

The route-specific SEO cards and social crops are generated from exact,
reviewed project assets:

```powershell
.venv\Scripts\python.exe scripts\render_marketing_assets.py
```

The renderer writes matching copies to `docs/assets/marketing/` and
`website/assets/marketing/`, validates their pixel dimensions, writes a
source-bound `docs/assets/marketing/manifest.json`, and emits a gitignored
review board at `work/marketing/marketing-board.html`. Tests verify every
manifest input and both output copies. Inspect all five rendered PNGs before
changing a route's `og:image`; never replace native 16px pixels, receipts, or
platform outputs with model-generated lookalikes.

## Preview

Serve `website/` with any static server. Do not open `index.html` directly if
you want root-relative assets to resolve.

## Deploy

Use the script. It pins each directory to its own project and verifies the host
contract afterwards:

```powershell
pwsh scripts/deploy-site.ps1
```

On a machine with several Wrangler profiles, set `CLOUDFLARE_ACCOUNT_ID`
in the calling process and pass `-WranglerProfile` to the script. Both
projects use the same account. The script stops on a conflicting token or
a failed upload. Keep profile names and account IDs out of the repository.

A manual deployment also needs `--cwd website`.

```powershell
wrangler pages deploy . --cwd website --project-name iconflow --branch main
wrangler pages deploy website-redirect --project-name ai-iconflow --branch main
```

Pages resolves `functions/` relative to Wrangler's working directory, not to the
asset directory. Deploying `website` from the repository root looks like a
success — it prints no error — but silently ships **no** Functions bundle, and
`iconflow.pages.dev` starts serving content again instead of redirecting. A
correct deploy prints `Compiled Worker successfully` and `Uploading Functions
bundle`; if those two lines are absent, the deploy is wrong.

Never deploy `website-redirect/` to the `iconflow` project. Its catch-all would
then be served from the apex, which would redirect `ai-iconflow.com` to itself
and take the site down with `ERR_TOO_MANY_REDIRECTS`.
