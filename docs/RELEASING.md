<!-- SPDX-License-Identifier: CC-BY-SA-4.0
     SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
     Reusing this prose requires attribution and the same license.
     Applying the methods it describes requires nothing: icons you design
     with IconFlow are entirely yours. See LICENSES.md section 1. -->
# Releasing IconFlow

This is the maintainer checklist for producing a release. It prepares and
verifies artifacts; no step should be interpreted as permission to publish.

## 0. Between releases

When a command or target lands on `main` after the last PyPI release, every
page that tells a reader to run it says where it can be installed today
(`pip install "git+https://github.com/snowyukitty/ai-iconflow"`), and the skill does not mention it at all — an agent
installed from PyPI must never be sent to a command it does not have. The
release that ships it removes those notes, adds the command to
`skills/iconflow/SKILL.md`, moves `skills/.claude-plugin/plugin.json`'s
version, and regenerates `docs/STATE.md` after publishing.

0.6.0 (2026-10-06) did exactly that for `neighbours`, `ladder`, `family` and the
`emote` target, which had reached `main` after 0.5.0. 0.7.0 (2026-10-19) never
needed the notes: `score`, `budget`, `brand`, `review --evidence` and the
`android` target were built on a branch and reached `main` in the release
commit itself, and the skill tells an agent to upgrade when a command is
missing. 0.8.0 (the same day) did the same for the render plan and
`ship --plan`; 0.9.0 (the same day again) added no command. 0.10.0 added the
`ios` target on `main` first, with an install-from-the-repository note on the
reference page and the README that its release commit removed; the skill
learned it only in that commit.

## 1. Clear owner-controlled gates

- Check the licence expression and eight legal files in `pyproject.toml`
  against `scripts/verify_distribution.py`. The engine, starters, methodology
  and imagery have separate licences. Inspect both built distributions.
- Match the version in `pyproject.toml`, `iconflow/__init__.py`, the skill
  metadata, proof action defaults and examples, and `CHANGELOG.md`. Check
  the plugin version whenever its content changes.
- Run `python scripts/build_reference.py`, `python scripts/build_tray_reference.py`
  and `python scripts/build_i18n.py` to propagate the package version.
  For changed English copy, use `--extract-only` on the last command first
  and update the four translation catalogs before rebuilding.
- Enable GitHub private vulnerability reporting before broad announcement.
- Verify the existing project on PyPI and TestPyPI. Check that neither
  index has the proposed version and that the release tag is unused.

## 2. Verify the checkout

Run from a clean clone or a worktree whose unrelated files are understood:

```bash
python -m pip install -e ".[dev]"
python -m iconflow doctor
python -m unittest discover -s tests
ICONFLOW_BROWSER_TESTS=1 python -m unittest tests.test_browser_security -v
python -m iconflow case lint
python -m iconflow case stats
```

Review `git status --short --branch`, the complete diff, and the commit range
that will be released. Scan for credentials, private paths, personal data,
generated work files, and unreviewed casebook entries.

## 3. Build and inspect distributions

Set a stable archive time to the release commit timestamp before building:

```bash
export SOURCE_DATE_EPOCH="$(git log -1 --format=%ct)"
python -m build
python scripts/verify_distribution.py dist/*
sha256sum dist/*.whl dist/*.tar.gz > dist/SHA256SUMS
```

PowerShell equivalent:

```powershell
$env:SOURCE_DATE_EPOCH = git log -1 --format=%ct
python -m build
python scripts/verify_distribution.py dist/*
Get-FileHash dist\*.whl, dist\*.tar.gz -Algorithm SHA256
```

Build the wheel a second time with the same `SOURCE_DATE_EPOCH` and compare it
byte for byte. Current setuptools sdists have repeatable member contents but
generated member timestamps can differ, so verify the file lists and contents
without claiming byte-identical sdist archives.

Create a fresh temporary venv outside the checkout, install only the built
wheel, and run:

```bash
iconflow --help
iconflow doctor
iconflow styles --json > styles.json
iconflow styles --gallery style-gallery.png
iconflow new flat-geometric --out master.svg
iconflow init --out iconflow.toml --name "Release Smoke" --targets web,tray
iconflow check master.svg
iconflow render master.svg --sizes 16,32 --out "render-{size}.png"
```

Inspect the style gallery plus the 16px and 32px PNGs. Confirm that every style
listed in `styles.json` has a packaged SVG and an actual-size light/dark sample.
Run a full checked-in receipt through `ship` with an output override and inspect
its target assets as well.

## 4. Produce the candidate without publishing

The `Release candidate` workflow runs on manual dispatch and `v*` tag pushes.
It validates tag/version agreement, runs tests, inspects wheel and sdist
contents, proves the wheel reproducible, performs an installed-wheel smoke test,
writes SHA-256 checksums, and uploads a 14-day workflow artifact. It does not
create a GitHub Release or upload to PyPI.

Review the workflow artifact and CI results before any publication decision.

## 5. Verify the publication destination

PyPI has no way to reserve a name. A pending publisher does not claim one.
Keep two-factor authentication enabled on the publishing account and verify
project ownership before starting a release.

The project is `iconflow` on both indexes. The GitHub repository is
`snowyukitty/ai-iconflow`. Check that the release commit is the green
`main` head and inspect the Publish workflow before dispatch. A version
uploaded to either index cannot be replaced on that index.

## 6. Publish only after explicit approval

`.github/workflows/publish.yml` does the upload. It re-runs the whole
release-candidate verification first, authenticates with Trusted Publishing
(OIDC — there is no API token in this repository and there should never be one),
and runs the upload inside a GitHub Environment so a required reviewer can hold
it.

Existing publishers use `publish.yml` with the `testpypi` and `pypi`
environments. Check the current reviewer rules before starting. A release
approval covers only the named release. Leave publisher settings alone.

Then, to release:

1. Confirm the approved license, trademark policy, and GitHub metadata.
2. Merge the release commit and require a green CI run.
3. **Rehearse:** run the Publish workflow manually with `index: testpypi`, then
   install from TestPyPI in a clean environment and run the smoke test. This
   costs nothing and is the only way to find a packaging problem *before* the
   version number is spent — a PyPI version can never be re-uploaded.

   In a fresh environment, install the runtime dependencies from PyPI first,
   then use `pip install --no-deps --index-url https://test.pypi.org/simple/ iconflow==<version>`.
   Check the downloaded wheel hash against the workflow artifact. Run
   `pip check` and the smoke test above.
4. Create and push the signed or annotated `v<version>` tag at the rehearsed
   commit. Wait for CI and Release candidate. Verify the downloaded checksums
   and compare the wheel and sdist members with the rehearsal.
5. Create the GitHub Release with changelog notes and the candidate artifacts;
   publishing the Release triggers the workflow against the real index.
6. Approve the waiting `pypi` environment.
7. Install from PyPI in a new environment and repeat the CLI/browser smoke test.

The Publish workflow rebuilds from the tag. Compare the published wheel
byte for byte with the candidate, and compare sdist member paths and contents.
Keep the signed index hashes separate from the candidate archive checksums.
Never substitute a local upload. After deployment, run
`python scripts/state.py --write` and check that every probe passes.
