# Releasing The Hollow Shrine

This is the maintainer's runbook for Phase 6 of [`.agents/PLAN.md`](../.agents/PLAN.md):
versioning (`P6-01`), desktop builds (`P6-02`), the release pipeline (`P6-03`), the
browser build (`P6-04`), legal checks (`P6-05`), platform trust (`P6-07`) and the
hotfix process (`P6-08`). Store copy and media are in [`docs/store/`](store/) and
[`docs/media/`](media/).

---

## 1. How versions work

- **Semantic Versioning.** `MAJOR.MINOR.PATCH`. A patch fixes bugs only. A minor adds
  content or features and must load every older save. A major may change the save
  format or controls (bump `SCHEMA_VERSION` in `game/save.py` and add a migration).
- **One source.** The version lives in `src/game/__init__.py` (`__version__`).
  `pyproject.toml` reads it (`dynamic = ["version"]`), the title screen shows it in
  the bottom-right corner, `hollow-shrine --version` prints it, and every log and
  crash report records it together with `build: packaged` or `build: source`.
- **Tags.** A release is the tag `vX.Y.Z`. `tools/release.py check` refuses a tag that
  does not match `__version__`, or whose `CHANGELOG.md` section is missing, empty or
  still says `Unreleased`.

```bash
python tools/release.py version          # 1.0.0
python tools/release.py check v1.0.0     # exit 1 with the reason, or "v1.0.0 is releasable"
python tools/release.py notes 1.0.0      # the text that becomes the GitHub Release notes
```

---

## 2. Release gates

Do not tag until every box is ticked. These come from the plan's §2 and §6.

**Code and CI**

- [x] The release branch is merged into `main` and CI is green on all nine OS × Python
      jobs, the coverage gate and the frame-time check. Done 2026-12-23: the merge
      commit `49574c8` passed all 14 jobs (12 OS × Python plus the coverage gate and
      the frame-time check), run 51244730467.
- [x] The `Release` workflow's build jobs passed on the pull request (it runs whenever
      packaging changes), so all three desktop builds and the web build are known to
      build and pass `--smoke-test`. Done 2026-12-23: run 51250381173 on tag v1.0.0
      passed all six jobs (three desktop builds, the web build, the release publish
      and the itch.io push), each smoke-tested before publishing.

**Legal (`P6-05`)**

- [x] **Sound effects verified.** Download the Ninja Adventure pack from
      <https://pixel-boy.itch.io/ninja-adventure-asset-pack> (free), extract it, and run
      `python tools/verify_sfx.py <extracted folder>`. Every effect must report `MATCH`.
      Record the result in note 1 of `CREDITS.md`. Replace any effect that does not
      match with a CC0 one, and credit it.
- [x] **LGPL source availability.** Decided 2026-12-23 (issue #9): the channel is
      GitHub Releases, and the builds ship pygame-ce and the other LGPL-2.1 libraries
      as separate, replaceable files (one-folder PyInstaller), which LGPL 2.1 permits.
      To make the written offer explicit, every tagged release now also attaches
      `LGPL-SOURCE-OFFER.txt` and the exact-version pygame-ce source distribution,
      produced by `python tools/package.py sources dist` in the release job.
- [x] `CREDITS.md`, `LICENSE` and `packaging/THIRD-PARTY-NOTICES.txt` are current. A new
      dependency in a build needs a row in the notices. Verified 2026-12-23: both
      runtime dependencies (`pygame-ce`, `platformdirs`) have rows in the notices, and
      all three files were updated with the 1.0.0 release work.
- [x] No "Zelda" or other third-party trademark appears in the store page, the title,
      the icon or any screenshot caption. The only in-game mention is the tutorial
      credit, which carries the trademark notice. Verified 2026-12-23: the repository
      was renamed to `hollow-shrine`, every in-repo URL now uses the new name, and the
      only remaining mentions of the word are the tutorial credit and the Nintendo
      trademark notice itself.

**Clean-machine test (`P6-02`)**, one row per platform, on a machine or VM that has
never had Python or the game installed:

| Step | Windows | macOS | Linux |
|---|---|---|---|
| Download the zip from the draft release (or the workflow artifact) and unzip | [ ] | [ ] | [ ] |
| Launch; accept the unsigned-app prompt if the build is unsigned (see §6) | [ ] | [ ] | [ ] |
| New Game → play to the ending (defeat both Elders and the Warden) | [ ] | [ ] | [ ] |
| Quit, relaunch, choose Continue: the game resumes where it was saved | [ ] | [ ] | [ ] |
| Change a setting, relaunch: it persisted | [ ] | [ ] | [ ] |
| Unplug the gamepad mid-game; start with no audio device: no crash | [ ] | [ ] | [ ] |
| Corrupt `save.json` by hand: the title shows a notice, New Game works | [ ] | [ ] | [ ] |
| `hollow-shrine --smoke-test` from a terminal exits 0 | [ ] | [ ] | [ ] |
| Frame time ≤ 8 ms in the busiest area (`--debug`, F3) | [ ] | [ ] | [ ] |

Automated coverage today: every pull request that touches packaging builds all three
platforms in CI and runs the packaged `--smoke-test` on each. The Linux build has also
been run in fresh Ubuntu 24.04 and Debian 12 containers with no Python installed and no
network:

```bash
podman run --rm --network=none -v "$PWD/hollow-shrine:/game:ro,Z" ubuntu:24.04 \
  sh -c 'cd /game && SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./hollow-shrine --smoke-test'
```

The Windows and macOS rows still need a human on a clean machine before 1.0.

---

## 3. Cutting a release

```bash
git switch main && git pull
# 1. Date the changelog section ("Unreleased" → today) and commit it.
$EDITOR CHANGELOG.md
git commit -am "Release 1.0.0"
python tools/release.py check v1.0.0
git push
# 2. Tag the exact commit CI tested, and push the tag.
git tag -a v1.0.0 -m "The Hollow Shrine 1.0.0"
git push origin v1.0.0
```

The tag starts `.github/workflows/release.yml`:

1. **desktop**: builds Linux (inside Debian 12, so the binary runs on glibc 2.36 and
   newer), Windows and macOS (Apple silicon). Each job checks the tag, signs if signing
   secrets exist, runs the packaged `--smoke-test`, and uploads
   `hollow-shrine-<version>-<platform>.zip`.
2. **web**: the pygbag build, `hollow-shrine-<version>-web.zip`. It is optional: if it
   fails, the desktop release still goes out.
3. **release**: creates the GitHub Release for the tag, with every zip,
   `SHA256SUMS.txt`, and the CHANGELOG section as the notes.
4. **itch**: pushes each zip to its itch.io channel (`windows`, `mac`, `linux`, `html5`)
   with `butler`, if `BUTLER_API_KEY` (secret) and `ITCH_TARGET` (variable, for example
   `yourname/hollow-shrine`) are set. Otherwise it logs a notice and does nothing.

Then start the next cycle: add an empty `## [Unreleased]` section to `CHANGELOG.md` if
it is not there.

**Building locally** (same commands CI runs):

```bash
pip install -e ".[release]"
python tools/package.py all        # build + smoke test + dist/hollow-shrine-<v>-<platform>.zip
pip install -e ".[web]"            # plus ffmpeg on the PATH
python tools/package.py web        # dist/hollow-shrine-<v>-web.zip
```

On Linux PyInstaller needs `objdump` (package `binutils`).

---

## 4. What a build contains

| Platform | Archive root | Run |
|---|---|---|
| Windows x64 | `hollow-shrine/` with `hollow-shrine.exe` | double-click the exe |
| macOS arm64 | `The Hollow Shrine/` with `The Hollow Shrine.app` | open the app |
| Linux x64 | `hollow-shrine/` with `hollow-shrine`, `install-desktop-entry.sh`, an icon | `./hollow-shrine` |
| Web | `index.html`, `hollow-shrine.apk` | any static host, or itch.io HTML5 |

Every desktop archive also has `README.txt` (controls, where saves and logs live, how
to report a bug), `LICENSE.txt`, `CREDITS.md` and `THIRD-PARTY-NOTICES.txt`.

Builds are PyInstaller **one-folder** builds. Assets load from plain files instead of
being unpacked to a temp folder on every launch, antivirus tools flag them far less
than one-file executables, and the LGPL libraries stay replaceable. The recipe is
`packaging/hollow-shrine.spec`. It leaves out OpenSSL, bzip2, xz, zstd and mpdecimal,
which the game never uses. Sizes at 1.0.0: about 15 MiB zipped (Linux) and 2.4 MiB for
the web build.

**Nuitka** was the plan's fallback if PyInstaller misbehaved. It has not been needed:
PyInstaller builds and smoke-tests cleanly on all three platforms.

---

## 5. The browser build (`P6-04`)

- `tools/package.py web` stages `src/`, `assets/`, `data/` and the licenses, converts
  every `.wav` to OGG with ffmpeg (and points `data/audio.toml` at the copies), copies in
  the pure-Python `platformdirs`, and runs pygbag.
- The page's `main.py` runs `game.web.main()`, an async loop that yields to the browser
  after every frame. `main.py` imports `pygame` itself because pygbag picks the
  WebAssembly packages to load from that file's imports.
- There are no file dialogs or other blocking calls. The title screen hides Quit in the
  browser, where it would only freeze the tab.
- **Load size.** The bundle is 1.3 MiB (pygbag re-encodes the music to about 0.75 MiB).
  The overworld `ground.png` is 3648 × 3200 but only 180 KiB as a PNG. Decoded it takes
  about 45 MiB of memory, which desktop browsers handle; low-memory phones may not.
- **Limits.** Saves and settings live in the page's memory and are lost on reload.
  Browsers start audio only after a click, so pygbag shows a "click to start" screen. The
  Python runtime comes from pygbag's CDN, so the page needs an internet connection.
- Verified on 2026-12-09 in headless Chromium: the title renders, New Game starts, and
  walking, attacking and the HUD work.

---

## 6. Platform trust (`P6-07`, optional)

Unsigned builds work. Players see a one-time warning, and the player README explains
it: SmartScreen's "More info → Run anyway" on Windows, "Open Anyway" in Privacy &
Security on macOS. Signing removes those warnings. The release workflow signs
automatically once these repository secrets exist, and skips each step cleanly without
them.

| Secret | Used for |
|---|---|
| `WINDOWS_CERTIFICATE` | Base64 of a code-signing `.pfx` (OV or EV certificate) |
| `WINDOWS_CERTIFICATE_PASSWORD` | Its password |
| `MACOS_CERTIFICATE` | Base64 of a "Developer ID Application" `.p12` exported from Keychain |
| `MACOS_CERTIFICATE_PASSWORD` | Its password |
| `MACOS_CODESIGN_IDENTITY` | The identity name, e.g. `Developer ID Application: Your Name (TEAMID)` |
| `APPLE_ID`, `APPLE_TEAM_ID`, `APPLE_APP_PASSWORD` | Notarisation with `notarytool` (an app-specific password) |

```bash
base64 -i certificate.p12 | gh secret set MACOS_CERTIFICATE
gh secret set MACOS_CERTIFICATE_PASSWORD
```

- **Windows:** `signtool` signs `hollow-shrine.exe` with a SHA-256 timestamp before the
  smoke test, then verifies the signature. A new certificate still builds SmartScreen
  reputation over time; EV certificates start trusted.
- **macOS:** the certificate is imported into a temporary keychain. PyInstaller signs
  every binary in the bundle with the hardened runtime and `packaging/entitlements.plist`
  (executable memory for ctypes, library validation off for the bundled dylibs). The zip
  is notarised, the ticket is stapled to the `.app`, and the zip is rebuilt.
- These steps need paid Apple Developer and code-signing accounts, so they have **not
  been exercised yet**. The first time the secrets are added, run the `Release` workflow
  by hand on `main` (Actions → Release → Run workflow). That builds, signs, notarises and
  smoke-tests all three platforms and keeps the zips as artifacts without publishing
  anything, because only a `v*` tag creates a release.

---

## 7. After launch: hotfixes and patch releases (`P6-08`)

Triage happens on GitHub issues. See [`docs/support/triage.md`](support/triage.md)
for labels and priorities, and [`docs/support/crash-reports.md`](support/crash-reports.md)
for the guide players follow.

**Patch release from `main`** (the usual case, when `main` has nothing unreleased):

1. Branch `fix/<issue>-<slug>` from `main`, fix, add a test that fails without the fix.
2. Bump `__version__` to `X.Y.(Z+1)`, add a dated `## [X.Y.Z+1]` section under `### Fixed`.
3. Pull request, CI green, merge, tag `vX.Y.Z+1` on the merge commit, push the tag.

**Hotfix while `main` has unreleased work** (a `priority: P0` bug: crash, lost save,
unplayable):

```bash
git switch -c hotfix/v1.0.1 v1.0.0        # branch from the released tag, not main
# fix + regression test, bump __version__ to 1.0.1, CHANGELOG "## [1.0.1] - <date>"
git push -u origin hotfix/v1.0.1           # open a PR into main for review and CI
git tag -a v1.0.1 -m "The Hollow Shrine 1.0.1" && git push origin v1.0.1
# then merge the hotfix branch into main (resolve the version and CHANGELOG there)
```

The release workflow builds from whatever commit the tag points at, so a hotfix tag on
the hotfix branch ships only the fix.

**Rollback.** A bad release is never deleted or re-tagged. Mark the GitHub Release as a
pre-release (or edit its notes with a warning), and push the previous good zips to
itch.io with `butler push <zip> <target>:<channel> --userversion <old version>` if
players need them immediately. Then ship a patch release. Saves are forward-migrated
only, so tell players not to load a newer save in an older build.
