# Changelog

All notable changes to The Hollow Shrine are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the game uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html): a patch release fixes
bugs, a minor release adds content or features without breaking saves, and a major
release may change the save format or controls.

The version has one source, `game.__version__` in `src/game/__init__.py`. A release
is the git tag `vX.Y.Z` on a commit whose section below carries a date; the release
workflow refuses a tag that does not match. See [docs/release.md](docs/release.md).

Versions before 1.0.0 were never tagged or published. They record the version string
the code carried at the end of each development phase.

## [Unreleased]

## [1.0.0] - Unreleased

The first public release: packaged builds for Windows, macOS and Linux.

### Added

- **Packaged builds (P6-02).** PyInstaller one-folder builds for Windows, macOS
  (an `.app` bundle) and Linux, with platform icons, the credits and licenses
  inside, and a player README. `hollow-shrine --smoke-test` verifies an install
  headlessly; every build runs it before it is published.
- **Release pipeline (P6-03).** Pushing a `vX.Y.Z` tag builds all three platforms,
  smoke-tests them, and attaches the zips, a web build and `SHA256SUMS.txt` to a
  GitHub Release. An optional step pushes the builds to itch.io with `butler`.
- **Browser build (P6-04).** An optional pygbag build with an async main loop and
  the sound effects converted to OGG.
- **Versioning (P6-01).** The version is shown on the title screen, printed by
  `--version`, and written into every log and crash report together with whether
  the build is packaged or running from source.
- **Credits and notices (P6-05).** The in-game credits now show the player-facing
  roll, the licenses and the trademark notice instead of the raw licensing audit.
  Builds ship `LICENSE`, `CREDITS.md` and `THIRD-PARTY-NOTICES.txt` for the bundled
  Python runtime, pygame-ce, SDL and platformdirs.
- **Store media (P6-06).** Screenshots, a gameplay GIF, a short trailer, a hero
  image and the store description, all captured headlessly by `tools/screenshot.py`.
- **Release and support process (P6-07, P6-08).** Optional Windows and macOS code
  signing and notarisation in the release workflow, triage labels kept in
  `.github/labels.yml`, a crash-report guide for players, and a hotfix procedure.
- **Menus and polish (Phase 4).** Title screen with New Game, Continue, Settings,
  Credits and Quit; a pause menu; a settings menu for volumes, fullscreen, window
  scale, key and button remapping, screen shake, reduced flashing and an FPS
  counter; fades between scenes and areas; hit flash, hit-stop and screen shake;
  a first-time controls hint; and a fixed 1280×720 picture scaled by whole
  multiples onto any window size.
- **Quality work (Phase 5).** Asset-integrity, scripted-playthrough and
  golden-screenshot tests (238 tests, 93.6% coverage of non-rendering code); a
  rotating log and crash reports; `--seed` for reproducible runs;
  `CONTRIBUTING.md` and issue and pull request templates.

### Changed

- `Esc` opens the pause menu instead of quitting (Phase 4).
- The camera is clamped to the map edges, so no black void shows at the border
  (Phase 4).
- Collision checks use a spatial grid and the camera culls off-screen sprites: the
  busiest scene went from 3.69 ms to 2.18 ms per frame (Phase 5).
- Every runtime asset filename is lowercase (Phase 5).
- A crash or startup message now stays on screen until a key is pressed, so the
  player can read where the report was saved (P6-08).

### Fixed

- `platformdirs` is now a declared dependency. A plain `pip install` used to
  crash at launch because only the development tools pulled it in (P6-02).
- A fresh install no longer shows a red "no save" notice on the title screen
  (Phase 5).
- A missing or unreadable image names the file in an `AssetError` instead of a raw
  SDL error, and a controller unplugged mid-frame is dropped instead of crashing
  the game (Phase 5).

## [0.2.0] - 2026-12-08

The game becomes *The Hollow Shrine*, a complete and original quest (Phase 3).

### Added

- An original title, premise, icon and font; no Nintendo names on any player-facing
  surface.
- A goal and an ending: defeat the two Elders to open the shrine, beat the Warden,
  and roll the credits.
- Atomic JSON saves with schema migration and corrupt-save recovery; autosave; a
  Continue option.
- Persistent settings for volumes, display and key bindings.
- Areas defined by `area.toml` sidecars, with two new areas (the Keeper's Grove and
  the Hollow Shrine), transitions, doors and fades.
- Health and energy pickups with per-monster drop tables.
- The Keeper and data-driven dialogue that follows the quest flags.

### Fixed

- Player stats and equipment no longer reset on every area change.
- Defeated bosses no longer respawn after loading a save.
- Retrying after a game over no longer inherits the dead player's resources.

### Removed

- `joystix.ttf` (not licensed for embedding in games), replaced by Wingtip Pixel
  (CC0), and the unused `Zelda.jpg`.

## [0.1.0] - 2026-12-08

The prototype becomes a playable, data-driven game (Phases 0 to 2).

### Added

- A `pyproject.toml` package (`python -m game`), CI on Linux, Windows and macOS,
  linting, type checking and headless tests.
- Data-driven tuning in `data/*.toml`, an asset cache, a scene stack,
  frame-rate-independent movement and action-based keyboard and gamepad input.
- Four monster types with AI, weapon and spell damage, knockback and invincibility
  frames, destructible grass, particles, music and sound effects, a HUD, an upgrade
  menu and a game-over screen.

### Fixed

- The game runs from any working directory.
- The player spawns at the map's spawn marker, weapon cooldowns lengthen the
  attack, and holding `Space` attacks once.

[Unreleased]: https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame/releases/tag/v1.0.0
[0.2.0]: https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame/tree/p3-content-identity-persistence
[0.1.0]: https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame/tree/p2-core-gameplay
