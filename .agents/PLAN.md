# Production Plan: PyGame Zelda-Type Game

| | |
|---|---|
| **Created** | 2026-12-07 |
| **Baseline commit** | `ce0adea` ("Weapons graphics added"), branch `main` |
| **Baseline size** | 8 Python modules, 439 lines; 302 tracked files (284 PNG/WAV/OGG assets) |
| **Audience** | Coding agents and the project maintainer |
| **Goal** | Take the current prototype to a polished, original, distributable 1.0 action-adventure game |

---

## 0. How to Use This Plan

1. **Work phase by phase, top to bottom.** Within a phase, tasks are ordered by dependency. Phases 0 and 1 are prerequisites for everything else.
2. **Every task has an ID** (`P2-04`). Cite it in commit messages, pull requests and comments that explain a decision. In practice each phase lives on one branch stacked on the previous one (`p0-foundation`, `p1-architecture-refactor`, … `p6-packaging-release`), each with its own pull request; a single-task branch such as `p2-04-combat` is fine for follow-up work.
3. **Keep the game runnable after every task.** Before you call a task done, run the verification commands in [Appendix C](#appendix-c-verification-commands).
4. **Don't change gameplay feel during refactors** (Phase 1). Movement speed, attack timing and camera behaviour must match the baseline unless a task explicitly changes them.
5. **Tick the checkbox** in this file when a task is done, and update `README.md` whenever user-facing behaviour, controls, setup or structure change.
6. **Don't modify art, audio or map files** unless the task says so. Rename or move them with `git mv`.
7. **Originality guardrail:** this is an *original* game in the action-adventure genre. Never add Nintendo names, characters, logos, music, sound effects or recognisable level layouts. "Zelda-like" may describe the genre in docs; it must not appear in the shipped title, caption, icon or store page (see `P3-01`).

---

## 1. Baseline Audit (as of `ce0adea`)

### 1.1 Verdict

The project is an **early but healthy prototype**. Everything it implements works: it launched and ran through every input path in a headless test with no exceptions. The module split is sensible, collision is done the right way (axis-separated hitboxes), and the Y-sorted camera gives correct depth. The code closely follows Clear Code's Zelda-style Pygame tutorial up to roughly the weapons chapter. It adds one meaningful custom improvement: trunk-only hitboxes for trees so the player can walk behind canopies.

It is **far from production-ready**:

- Combat is visual only.
- There are no enemies, UI, audio, menus or win/lose state.
- About 70% of the shipped assets are unused.
- There is no dependency manifest, test, lint, CI or packaging.
- Asset licensing and naming are unresolved.

**Rough position:** ~25% of a playable vertical slice, ~10–15% of a shippable 1.0.

### 1.2 Verified Behaviour

These results come from a headless run with `SDL_VIDEODRIVER=dummy` on Python 3.14.10 and pygame-ce 2.5.8, with scripted keyboard input and real-time frame pacing.

| Check | Result |
|---|---|
| `pip install pygame` on Python 3.14 | ❌ No wheel, so it builds from source and fails |
| `pip install pygame-ce` on Python 3.14 | ✅ 2.5.8 installs and runs the game unchanged |
| Launch via `cd code && python main.py` | ✅ Starts in ~0.12 s |
| Launch via `python code/main.py` (repo root) | ❌ `FileNotFoundError: '../Zelda.jpg'` |
| World build | ✅ 229 visible sprites, 416 obstacle sprites |
| Frame cost (idle / walking) | ✅ ~2.6 / ~2.9 ms per frame (budget 16.7 ms at 60 FPS) |
| Movement | ✅ 5 px/frame (300 px/s at 60 FPS), diagonals normalised |
| Collision vs. world edges | ✅ Player is stopped by `FloorBlocks` in all 4 directions |
| Attack (`Space`) | ✅ Weapon sprite spawns, status goes `right → right_attack → right_idle`, sprite is destroyed after 400 ms |
| All 5 weapons × 4 directions | ✅ Every sprite path resolves, no errors |
| Weapon cycle (`Q`) | ✅ sword → lance → axe → rapier → sai → sword |
| Magic (`Left Ctrl`) | ⚠️ Prints `magic` to stdout and locks the player for 400 ms |
| Lint (`ruff` E,F,W,B,UP,N) | ⚠️ 85 findings (44 auto-fixable). Mostly whitespace, wildcard imports and line length; no logic errors |
| Rendered frame | ✅ Correct Y-sorting; debug text `down_attack` visible top-left |

### 1.3 Scorecard

| Area | Score /5 | Notes |
|---|---|---|
| Stability of implemented features | 4.0 | No crashes when launched from `code/`; fails from any other working directory |
| Rendering & camera | 3.5 | Y-sort works; no viewport culling; camera not clamped to map edges |
| Player controller | 3.0 | Responsive; string-based state is fragile; frame-rate dependent; attack repeats while key held |
| Collision | 3.5 | Correct axis-separated approach; custom trunk hitboxes; uses magic numbers |
| Combat | 1.0 | Weapons are cosmetic; `damage` and `cooldown` stats are never read |
| World / map pipeline | 2.5 | Tiled CSV pipeline works; 3 of 6 layers used; player spawn hardcoded |
| Feature completeness (vs. vertical slice) | 1.5 | No enemies, HUD, magic, audio, menus, saves or end state |
| Code quality & architecture | 2.5 | Small, readable modules; wildcard imports, relative paths, magic numbers, no types or docstrings |
| Tooling (deps, lint, tests, CI) | 0.0 | None |
| Packaging & distribution | 0.0 | None |
| Documentation | 1 → 4 | README was one line; rewritten during this audit |
| Performance (current scale) | 5.0 | ~3 ms per frame, plenty of headroom |
| Legal / licensing readiness | 1.0 | "Zelda" in title, caption and icon file; third-party assets with no credits; no LICENSE |

### 1.4 Defect & Risk Register

Severity: **H** = blocks other people from running the game or blocks release · **M** = wrong behaviour or a significant gap · **L** = code health or minor issue.

| ID | Sev | Location | Issue | Fixed in |
|---|---|---|---|---|
| D-01 | H | `main.py:12`, `level.py:28-36,92`, `player.py:9,38`, `weapon.py:9`, `settings.py:9-13` | Every asset path is relative to the working directory (`../graphics/...`), so the game only runs from `code/`. This also blocks packaging. | P0-02 |
| D-02 | H | repo root | No `requirements.txt` or `pyproject.toml`. Upstream `pygame` can't install on Python 3.14. | P0-01 |
| D-03 | H | `README`, title, `Zelda.jpg`, `main.py:11` | Nintendo trademark used in the user-facing name. Third-party assets have no license or credits. No LICENSE file. | P0-08, P3-01, P6-05 |
| D-04 | M | `player.py:23,154` | Attack duration is a fixed 400 ms. `weapon_data[*]['cooldown']` and `['damage']` are never used. | P0-03, P2-04 |
| D-05 | M | `level.py:62` | Player spawn is hardcoded to `(2000, 1430)`. The map's `394` marker is at tile (33, 21), i.e. `(2112, 1344)`. | P0-03 |
| D-06 | M | `player.py:17,21`, `main.py:28` | Movement and animation are per frame, not per second, so the game slows down when FPS drops. | P1-05 |
| D-07 | M | `level.py:98-99` | Camera isn't clamped. Black void is visible near the world edge (e.g. ~96 px at the east boundary). | P4-05 |
| D-08 | M | `main.py:19-23` | Only `QUIT` is handled. No `Esc`, pause, title or game-over flow. | P0-03, P1-04, P4-01/02 |
| D-09 | L | `level.py:77` | Debug overlay is always drawn. | P0-03 |
| D-10 | L | `player.py:75-78` | Attack input is level-triggered, so holding `Space` auto-attacks forever. | P0-03, P1-08 |
| D-11 | L | `level.py:75-76` | Level draws *before* it updates, which adds one frame of visual latency. | P0-03 |
| D-12 | L | `player.py:9` | Placeholder `graphics/test/player.png` is loaded and immediately overwritten. | P0-03 |
| D-13 | L | `settings.py:3` | `HEIGTH` typo. | P0-03 |
| D-14 | L | `settings.py:16-37`, `level.py:58-61` | Dead code: `WORLD_MAP` and commented-out tile spawning. | P0-03 |
| D-15 | L (latent) | `support.py:17-21` | `import_folder` uses `os.walk`, which recurses into subfolders but builds paths from the top folder. It will crash on `particles/flame` and `particles/heal` (nested `frames/`). Ordering depends on zero-padded names (`0.png, 01.png…`). | P0-03 |
| D-16 | L | `debug.py:2`, `tile.py:6` | Import-time side effects: `pygame.init()` and font creation on import; `pygame.Surface(...)` as a default argument (ruff B008). | P0-03 |
| D-17 | L | `tile.py:18` | Tree hitbox rule is hardcoded as `2 <= tile_id <= 7`. | P1-09 |
| D-18 | L | `weapon.py:10` | The weapon image is loaded from disk on every attack. | P1-03 |
| D-19 | L | all modules | `from settings import *` everywhere; 85 lint findings; no type hints. | P0-04, P1-10 |
| D-20 | L | `player.py:103-117` | Status is built by string concatenation and substring checks (`'idle' in self.status`). | P1-07 |
| D-21 | L | `player.py:85` | Magic is a `print()` placeholder. | P2-06 |
| D-22 | L | `main.py:12` | Window icon is a 518×612 greyscale JPEG with no alpha. | P0-03, P3-01 |
| D-23 | L | `audio/Fire.wav` | Inconsistent filename casing (breaks on case-sensitive filesystems if referenced as `fire.wav`). | P2-08 |
| D-24 | H | `pyproject.toml`, `save.py:15`, `logs.py` | *(found 2026-12-09)* `platformdirs` has been imported since P3-03 but was never declared. Dev/CI installs got it through `pre-commit` → `virtualenv`; a plain `pip install .` crashed at launch. Blocks packaging. | P6-02 |
| D-25 | M | `logs.py` `_show_on_window` | *(found 2026-12-09)* The crash and startup messages were drawn, flipped once, and the process exited, so the player never saw the report path P5-06 promised. | P6-08 |
| D-26 | M | `ui/hud.py` `_boss_bar` | *(found 2026-12-09)* The boss name was drawn above the top edge of the screen (bar at y=16, name above it) since P3-02; HUD labels were unreadable on the shrine's pale floor. | P6-06 |
| D-27 | L | `world/camera.py` `follow` | *(found 2026-12-09)* Areas smaller than the screen (grove 11×9, shrine 15 wide) were pinned to the top-left with black space right and below. | P6-06 |
| D-28 | L | `scenes/credits.py` | *(found 2026-12-09)* The title's Credits screen dumped the whole `CREDITS.md`, licensing-audit tables included, as flattened markdown. | P6-05 |
| D-29 | L | `README.md` Features | *(found 2026-12-09)* "Four monster types": the maps place three (bamboo, spirit, squid) plus three unique bosses; `raccoon` only lends the Elders its art (P5-02 note). | P6-06 |
| D-30 | L | `audio.py` `variants` | *(found 2026-12-09)* Variant lookup hard-coded `*.wav`, so the browser build's OGG copies would lose their variants. | P6-04 |

### 1.5 Asset Utilisation

| Asset group | Present | Used | Planned in |
|---|---|---|---|
| Player animations (12 sets) | ✅ | ✅ | — |
| Weapons (5 × 5 sprites) | ✅ | ✅ directional; ❌ `full.png` icons | P2-02 |
| World objects (21), grass (3), ground | ✅ | ✅ | — |
| Monsters: bamboo, raccoon, spirit, squid | ✅ | ❌ | P2-03 |
| Particles (~20 effects) | ✅ | ❌ | P2-05/06/07 |
| `joystix.ttf` font | ✅ | ❌ | P2-02 |
| Audio: `main.ogg` + 8 SFX | ✅ | ❌ | P2-08 |
| Map layers `Entities`, `Details`, `Floor` | ✅ | ❌ | P0-03, P3-05 |
| `graphics/test/*` | ✅ | ⚠️ wasted load | P0-03 (delete) |

### 1.6 Strengths to Preserve

- **Callback decoupling:** `Player` receives `create_attack` / `destroy_attack` instead of touching sprite groups directly. Keep this pattern (or evolve it into events).
- **Axis-separated hitbox collision** with a hitbox separate from the image rect.
- **Pre-rendered ground + Y-sorted sprites:** cheap and visually correct.
- **Trunk hitboxes for trees:** good level-feel thinking. Make it data-driven rather than removing it.
- **Tiled-based authoring pipeline** is already in place.
- **Full asset kit for the vertical slice** is already in the repo.

### 1.7 Plan Review (2026-12-09, before Phase 6)

An audit of this document against the code on `p5-quality-engineering` (238 tests green, CI green on PR #6):

- **Phases 0–5 hold up.** Every ticked task has its deliverable in the code, and the phase notes match what the tests and git history show.
- **Defects the plan had not recorded** were added as D-24 to D-30 above and fixed in Phase 6. The most serious is D-24: `platformdirs` was never a declared dependency, which would have broken every packaged or plain-pip install.
- **Guidance that had drifted from practice**, now corrected: §0 suggested one branch per task, but work ran as one stacked branch per phase. Appendix C still showed Phase 0 commands (`requirements.txt`, `code/main.py`). §3.1 still listed `joystix.ttf`. Milestone M5 promised signed builds, although signing (P6-07) is optional.
- **Phase 6 wording that was incomplete:** P6-02 named only `assets/` and `data/` for the bundle, but the credits screens read `CREDITS.md` at runtime, so the spec bundles it and `LICENSE`. `.gitignore` (P0-07) ignored `*.spec`, which would have hidden the PyInstaller recipe, and its unanchored `screenshots/` rule would have silently dropped `docs/media/screenshots/` (the README gallery); the first now has an exception and the second is anchored to the root (`/screenshots/`).
- **§2 and §6 checklists** are release-time gates, not phase tasks, so they stay unticked here. §6 carries a dated status note instead.

---

## 2. Definition of "Production Ready"

The 1.0 release is done when **all** of the following are true:

- [ ] A player with no Python installed can download one build for Windows, macOS or Linux, run it and play start to finish.
- [ ] The game has an original title and branding, a clear goal, a win state and a lose state.
- [ ] Core loop: explore → fight 4 enemy types → gain EXP → upgrade → face a final encounter → ending.
- [ ] Title, pause, settings, upgrade and game-over screens exist. Every screen works with keyboard **and** gamepad.
- [ ] Progress and settings persist between sessions. Corrupt or missing save files never crash the game.
- [ ] Holds 60 FPS on a modest laptop. Frame time stays ≤ 8 ms at 1280×720 in the busiest area.
- [ ] Movement and timers are frame-rate independent.
- [ ] No unhandled exceptions reach the player. Crashes write a log the player can attach to a bug report.
- [ ] Lint, type check and automated tests (unit + headless integration) pass in CI on all three OSes.
- [ ] Code license chosen. Every third-party asset is credited with a license that allows the intended distribution.
- [ ] README, CHANGELOG, CREDITS and store-page materials are complete.

**Non-goals for 1.0** (to prevent scope creep): multiplayer, procedural generation, mobile builds, mod support, localisation beyond English (but keep strings centralised so it's possible later).

---

## 3. Target Architecture

### 3.1 Layout (end of Phase 1)

> Historical target. Since then `fonts/joystix.ttf` was replaced by `wingtip-pixel.ttf` (P3-01), and Phase 6 added `packaging/` (PyInstaller spec, launcher, icons, player README, third-party notices), `CHANGELOG.md`, `docs/release.md`, `docs/support/`, `docs/store/`, `docs/media/`, `src/game/selftest.py`, `src/game/web.py`, `tools/package.py`, `tools/release.py`, `tools/sync_labels.py`, `tools/verify_sfx.py`, `.github/labels.yml` and the `release.yml` / `labels.yml` workflows. The README's Project Structure section is the current map.

```
<repo>/
├── pyproject.toml              # metadata, deps (pygame-ce), tool config (ruff, mypy, pytest)
├── README.md  CHANGELOG.md  CREDITS.md  LICENSE
├── assets/                     # moved from graphics/, audio/, map/ via `git mv`
│   ├── graphics/ …
│   ├── audio/ …
│   ├── maps/ …
│   └── fonts/joystix.ttf
├── data/                       # data-driven content (TOML)
│   ├── player.toml  weapons.toml  magic.toml  enemies.toml  objects.toml  keybinds.toml
├── src/<pkg>/                  # package name chosen in P3-01; use `game` until then
│   ├── __main__.py             # `python -m game` entry point
│   ├── app.py                  # Game: window, clock, main loop, SceneManager
│   ├── config.py               # engine constants (resolution, FPS, TILESIZE, layers)
│   ├── paths.py                # asset path resolution (dev + PyInstaller)
│   ├── assets.py               # AssetManager: cached images, animations, sounds, fonts
│   ├── input.py                # action mapping, just_pressed/held, keyboard + gamepad
│   ├── timers.py               # Cooldown / Timer with injectable clock
│   ├── data.py                 # typed loaders for data/*.toml (dataclasses)
│   ├── scenes/                 # base.py, title.py, gameplay.py, pause.py, upgrade.py, settings.py, game_over.py
│   ├── world/                  # tilemap.py, camera.py, level.py, spawns.py
│   ├── entities/               # entity.py, player.py, enemy.py, weapon.py, magic.py, tile.py
│   ├── fx/                     # particles.py, screen_shake.py, transitions.py
│   ├── ui/                     # hud.py, widgets.py, menu.py, theme.py
│   ├── audio.py                # AudioManager (music, sfx, volumes, safe init)
│   ├── save.py                 # save/load, schema versioning, atomic writes
│   └── debug.py                # F3 overlay: FPS, frame time, hitboxes, entity count
├── tests/                      # pytest; headless SDL
├── tools/                      # screenshot.py, asset_check.py, profile.py
└── .github/workflows/          # ci.yml, release.yml
```

### 3.2 Key Patterns

| Pattern | Purpose |
|---|---|
| **Scene stack** (`SceneManager.push/pop/replace`) | Title → Gameplay; Pause and Upgrade push on top and draw over the paused gameplay scene |
| **Entity base class** | Shared position (float `Vector2`), hitbox, move + collide, animation, invincibility flicker for Player and Enemy |
| **Data-driven content** | Weapons, magic, enemies, player stats, object hitboxes and keybinds live in TOML, loaded into frozen dataclasses and validated at startup |
| **AssetManager** | Every image, animation, sound and font is loaded once, `convert_alpha()` once, then looked up by key |
| **Action-based input** | Gameplay code asks `input.just_pressed(Action.ATTACK)`, never `pygame.K_SPACE` |
| **Injectable clock** | `Cooldown` / `Timer` take a `now()` callable, which makes timing logic unit-testable |
| **Event callbacks** | Keep `create_attack` style callbacks, or use a tiny pub/sub (`on_enemy_killed`, `on_player_hit`) for audio, particles and UI |

---

## 4. Phases

Effort sizes (solo developer or agent): **S** ≤ ½ day · **M** 1–2 days · **L** 3–5 days · **XL** 1–2 weeks.

---

### Phase 0: Foundation & Quick Wins

**Goal:** anyone can clone, install and run the game from anywhere, and CI catches regressions. No structural moves yet.

- [x] **P0-01 Dependency manifest** (S)
  - Add `requirements.txt` (`pygame-ce>=2.5,<3`) and `requirements-dev.txt` (`pytest`, `ruff`, `mypy`, `pre-commit`).
  - *Accept:* fresh venv on Python 3.12, 3.13 and 3.14 → `pip install -r requirements.txt` → game runs.

- [x] **P0-02 Working-directory-independent asset paths** (S) · fixes D-01
  - Create `code/paths.py` with `BASE_DIR` (repo root, PyInstaller-aware) and `asset(*parts)` ([Appendix A.1](#a1-pathspy)).
  - Replace every `'../…'` literal listed in D-01 (including the `graphics` paths inside `weapon_data`).
  - *Accept:* `python code/main.py` from the repo root **and** `cd code && python main.py` both run. `grep -rn "\.\./" code/` returns nothing.

- [x] **P0-03 Quick bug-fix sweep** (M) · fixes D-04, D-05, D-08–D-16, D-22
  - [x] Rename `HEIGTH` → `HEIGHT` everywhere.
  - [x] Delete `WORLD_MAP` and the commented-out spawn block in `level.py`.
  - [x] Remove the `graphics/test/player.png` load. Start with `self.animations['down_idle'][0]`. Delete `graphics/test/`.
  - [x] Spawn the player from the `394` cell in `map_Entities.csv` (pixel = col/row × TILESIZE). Fall back to the map centre if missing.
  - [x] Attack duration = `attack_cooldown + weapon_data[weapon]['cooldown']`.
  - [x] Edge-trigger attack, magic and switch: act on `KEYDOWN`, or compare with the previous frame's key state.
  - [x] `Level.run`: call `update()` **before** `custom_draw()`.
  - [x] Debug overlay off by default. Toggle with `F3`.
  - [x] `Esc` quits (temporary until the pause menu in P4-02).
  - [x] `debug.py`: create the font lazily on first call; no `pygame.init()` at import.
  - [x] `tile.py`: `surface: pygame.Surface | None = None`, create the surface inside `__init__`.
  - [x] `support.import_folder`: non-recursive, `.png` only, natural sort ([Appendix A.2](#a2-import_folder-with-natural-sort)). Object ordering must stay identical. Add a test for it.
  - [x] Window icon: export a 32×32 RGBA PNG (`graphics/ui/icon.png`) and use it. The final art arrives in P3-01.
  - *Accept:* smoke test passes. Spawn position is `(2112, 1344)` area. Lance attack visibly lasts longer than rapier. Holding `Space` attacks once.

- [x] **P0-04 Linting & formatting** (S) · fixes D-19 (part)
  - Configure `ruff` (rules `E,F,W,B,UP,N,I,SIM`; line length 100) and `ruff format`. Add a `pre-commit` config.
  - Replace every `from settings import *` with explicit imports.
  - *Accept:* `ruff check . && ruff format --check .` reports 0 findings.

- [x] **P0-05 Headless smoke test & screenshot tool** (M)
  - `tests/conftest.py`: set `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy` before importing pygame; provide a `FakeKeys` fixture for scripted input.
  - `tests/test_smoke.py`: build `Game`, run ~300 frames with scripted input (walk 4 directions, attack in each direction with every weapon, cycle weapons, cast magic). Assert there are no exceptions, the player moved, the weapon sprite appears and disappears, and the weapon cycle order is correct. Real-time cooldowns need either `clock.tick(FPS)` per frame or an injected clock (see P1-06).
  - `tools/screenshot.py`: render frame N with a fixed RNG seed to `screenshots/<name>.png` for before/after comparisons.
  - *Accept:* `pytest -q` passes locally in under 30 s.

- [x] **P0-06 Continuous integration** (S)
  - `.github/workflows/ci.yml`: matrix {ubuntu, windows, macos} × {3.12, 3.13, 3.14} → install → ruff → pytest (headless).
  - *Accept:* green CI badge in README.

- [x] **P0-07 Repo hygiene** (S)
  - Extend `.gitignore`: `.venv/`, `*.pyc`, `build/`, `dist/`, `*.spec` output, `.mypy_cache/`, `.ruff_cache/`, `.pytest_cache/`, `screenshots/`, `.DS_Store`.
  - Add `.editorconfig` (LF, 4-space Python, final newline).

- [x] **P0-08 Asset provenance & licensing audit** (S, **start early**: it can block release)
  - Create `CREDITS.md` listing every asset folder with its source, author, license and URL. The tutorial bundle's art, audio, `joystix.ttf` and `Zelda.jpg` must each be traced to an original license.
  - Flag any asset whose license doesn't allow redistribution or commercial use. Add replacements to the P3-01 backlog.
  - Choose a code license (MIT recommended) and add `LICENSE`.
  - *Accept:* no asset is marked "unknown" in `CREDITS.md`, or each unknown has a replacement task.

**Phase 0 exit criteria:** runs from any directory on 3 OSes; CI green; lint clean; smoke test exists; licensing status known.

---

### Phase 1: Architecture Refactor (no gameplay change)

**Goal:** a structure that can carry 10× more features. Behaviour must be identical to the end of Phase 0, confirmed by the smoke test and screenshot comparison.

- [x] **P1-01 Package layout + `pyproject.toml`** (M)
  - `git mv code/ src/game/`; `git mv graphics audio map → assets/…`; `fonts` → `assets/fonts/`. Update `paths.py` (`BASE_DIR` depth changes).
  - `pyproject.toml`: `requires-python = ">=3.11"` (for `tomllib`), dependency `pygame-ce`, `[project.scripts] game = "game.__main__:main"`, and the ruff, mypy and pytest config moved there. Delete the `requirements*.txt` files or keep them generated.
  - *Accept:* `pip install -e .[dev]` then `python -m game` works. History preserved (`git log --follow`).

- [x] **P1-02 Config & data split** (M)
  - `config.py`: engine constants only (resolution, FPS, TILESIZE, render layers, colours).
  - `data/weapons.toml`, `data/player.toml` (`speed_px_s = 300`, `attack_ms = 400`, `anim_fps = 9`, `switch_ms = 200`), `data/objects.toml` (per-object-ID hitbox rules, replacing D-17).
  - `data.py`: load TOML into frozen dataclasses and validate (unknown keys, missing graphics → clear error at startup).

- [x] **P1-03 AssetManager** (S) · fixes D-18
  - `assets.image(key)`, `assets.animation(folder)`, `assets.sound(key)`, `assets.font(name, size)`, all cached.
  - Preload weapon sprites, player animations and object images at level load.

- [x] **P1-04 Scene manager & app loop** (M)
  - `Scene` base (`handle_event`, `update(dt)`, `draw(surface)`) and a stack-based `SceneManager` ([Appendix A.4](#a4-scene-stack--main-loop)).
  - Move the current level into `GameplayScene`. `app.py` owns the window, clock and loop. Events go to the top scene.

- [x] **P1-05 Frame-rate independence** (M) · fixes D-06
  - `dt = min(clock.tick(FPS) / 1000, 0.05)` passed through every `update`.
  - Entities keep a float `pos: Vector2`. Hitbox and rect are derived from it, so sub-pixel motion isn't truncated.
  - Speeds in px/s (player 300). Animation in frames/s (player 9 = 0.15 × 60).
  - *Accept:* at 30, 60 and 144 FPS caps, the player covers the same distance per second (±2%). Add a test for this.

- [x] **P1-06 Timers** (S)
  - `Cooldown(duration_ms, now=pygame.time.get_ticks)` with `start()`, `active`, `ready` ([Appendix A.3](#a3-cooldown-with-injectable-clock)). Replace all hand-rolled tick comparisons.
  - Unit-test it with a fake clock.

- [x] **P1-07 Entity base class & typed state** (M) · fixes D-20
  - `Entity(Sprite)`: `pos`, `direction`, `speed`, `hitbox`, `move(dt)`, `collide(axis)`, `animate(dt)`, `flicker()`.
  - Replace status strings with `Facing` (Enum: UP, DOWN, LEFT, RIGHT) and `Action` (Enum: IDLE, MOVE, ATTACK). The animation key is derived as `f"{facing}_{action}"` to keep the existing folder names.
  - `Player` and (later) `Enemy` subclass `Entity`.

- [x] **P1-08 Input abstraction** (M) · fixes D-10 properly
  - `Action` enum: MOVE_UP/DOWN/LEFT/RIGHT, ATTACK, MAGIC, NEXT_WEAPON, NEXT_MAGIC, INTERACT, PAUSE, CONFIRM, BACK, DEBUG.
  - Bindings come from `data/keybinds.toml` (keyboard), plus gamepad via `pygame.joystick` (left stick / D-pad, A = attack, X = magic, bumpers = cycle, Start = pause).
  - API: `held(action)`, `just_pressed(action)`, `just_released(action)`, `move_vector()`.

- [x] **P1-09 Tile map module** (M) · fixes D-17
  - `TileMap` loads all CSV layers, validates that dimensions match (57×50) and exposes `spawns` (from `Entities`), `solid_tiles`, `grass_tiles` and `objects`.
  - Object hitboxes come from `data/objects.toml`, e.g. `[2-7] hitbox = "trunk"`, `default = { inflate_y = -10 }`.
  - Sprite groups: `visible`, `obstacles`, `attackables`, `attacks`, `enemies`.

- [x] **P1-10 Typing & docs** (S)
  - Type hints on all public functions. Add `mypy` to CI (start with `--check-untyped-defs`, tighten later). Docstrings on every class.

**Phase 1 exit criteria:** identical gameplay, plus a modular package, data-driven config, dt-based motion, scene stack and action-based input. Tests and CI green.

**Implementation notes:**

- Walking clips live in `up`, `down`, `left` and `right`, so `Action.MOVE` uses the facing name alone. Idle and attack use `{facing}_{action}`.
- `Esc` is bound to `PAUSE` and still quits. The pause menu arrives in `P4-02`.
- Input is sampled after the event pump, because that is when `get_pressed()` updates.
- The distance test feeds a one-second sequence of whole-millisecond ticks that sums to 1000 ms. A constant `int(1000/fps)` would undershoot a real capped clock.

---

### Phase 2: Core Gameplay (Playable Vertical Slice → Alpha)

**Goal:** a complete combat-and-progression loop using the assets already in the repo.

- [x] **P2-01 Player stats & resources** (S)
  - `data/player.toml`: base and max values for `health`, `energy`, `attack`, `magic`, `speed`, plus starting `exp`.
  - Energy regenerates over time (e.g. 1% of max per second, tunable).

- [x] **P2-02 HUD** (M)
  - Health and energy bars (top-left), EXP counter (bottom-right), current weapon box (`weapons/*/full.png`), current magic box. Highlight the box during the switch cooldown.
  - Use `joystix.ttf`. Centralise colours and sizes in `ui/theme.py`. Draw in screen space after the world.

- [x] **P2-03 Enemies & AI** (L)
  - `Enemy(Entity)` with stats from `data/enemies.toml`: `health`, `exp`, `damage`, `attack_type`, `speed_px_s`, `resistance`, `attack_radius`, `notice_radius`, `attack_cooldown_ms`.
  - Spawn from `Entities` IDs `390–393`. The likely mapping, based on spawn counts, is 390 = bamboo (17, common/weak), 391 = spirit (4, fast), 392 = raccoon (2, mini-boss), 393 = squid (12, standard). **Verify** by drawing spawn markers in the debug overlay before committing.
  - AI state from distance to player: `idle` (> notice radius) → `move` (chase) → `attack` (≤ attack radius, when the cooldown is ready).
  - Archetype guidance (initial values; tune in P2-11):

    | Enemy | Role | Feel |
    |---|---|---|
    | bamboo | Fodder | Low HP, slow, short reach, small EXP |
    | squid | Standard melee | Medium HP and speed |
    | spirit | Skirmisher | Fast, fragile, long notice radius |
    | raccoon | Mini-boss | High HP and damage, slow, large reach, big EXP |

- [x] **P2-04 Combat resolution** (M) · completes D-04
  - Weapon hits: collide the attack sprite with `attackables`. Damage = `player.attack + weapon.damage`.
  - Enemy hits: when the enemy attacks within radius, damage the player and play the `attack_type` particle.
  - Invincibility frames: player ~500 ms, enemy ~300 ms, shown with sine-based alpha flicker.
  - Knockback: enemy pushed opposite the player by `resistance`. Collision is respected during knockback.
  - Enemy death: death particles, EXP to the player, removal.

- [x] **P2-05 Destructible grass** (S)
  - Grass goes in `attackables`. On hit: remove it and spawn a random `leaf1–leaf6` particle (randomly mirrored).

- [x] **P2-06 Magic system** (M) · fixes D-21
  - `data/magic.toml`: `flame` (damage, cost, icon `particles/flame/fire.png`, frames `particles/flame/frames`) and `heal` (strength, cost, icon `particles/heal/heal.png`, frames `particles/heal/frames` + `aura`).
  - Cycle magic with `NEXT_MAGIC` (e.g. `E`). Cast with `MAGIC` when energy is at least the cost.
  - Flame: a line of damaging fire tiles in the facing direction (with collision against attackables). Heal: restores health, capped at max.

- [x] **P2-07 Particle system** (M)
  - `AnimationPlayer` preloads all particle animations. `ParticleEffect(Sprite)` plays once and kills itself.
  - Effect mapping (example): attack types `slash`, `claw`, `thunder`, `leaf_attack`; deaths `smoke`, `smoke2`, `smoke_orange`, `nova`, `raccoon`, `bamboo`; magic `flame`, `heal`, `aura`; pickups `sparkle`.

- [x] **P2-08 Audio** (M) · fixes D-23
  - `AudioManager`: looping music (`main.ogg`) plus named SFX (`sword`, `hit`, `death`, `heal`, `fire`, `claw`, `slash`, `fireball`). Master, music and SFX volumes.
  - Normalise filenames to lowercase (`git mv audio/Fire.wav audio/fire.wav`).
  - **Safe init:** if `pygame.mixer.init()` fails (no audio device or CI), switch to a silent no-op mode. Never crash.

- [x] **P2-09 Upgrade menu** (M)
  - `UpgradeScene` pushed over gameplay (e.g. `Tab` or `M`). One column per stat with current value, cost and a bar.
  - Spending EXP raises the stat by a step and increases the next cost. Values are capped at max. Usable by keyboard and gamepad.

- [x] **P2-10 Death & game over** (S)
  - At 0 HP: death effect + sound, then push `GameOverScene` (Retry / Quit to title). Retry rebuilds the level (later: reloads the last save).

- [x] **P2-11 Balance pass & playtest** (M)
  - Write `docs/balance.md` with a table of all tuning values and the reasoning. Run 3+ full playtests and record time-to-kill, damage taken and EXP curve. Adjust the data files only, not the code.

**Phase 2 exit criteria (Alpha):** explore, fight all 4 enemy types, use both magics, level up, die and retry, all with sound and HUD. No placeholders such as `print()`.

**Implementation notes:**

- Spawn counts on `map_Entities.csv` match the plan: 390 bamboo ×17, 391 spirit ×4, 392 raccoon ×2, 393 squid ×12. The debug overlay draws those markers.
- `joystix.ttf` is still the HUD font named by P2-02. It remains flagged in `CREDITS.md` and is replaced in P3-01 before release.
- Notice radii are inside the 362 px gap between the player spawn and the nearest monster, so a new game does not start in combat.

---

### Phase 3: Content, Identity & Persistence (→ Beta)

**Goal:** turn the slice into a small, complete, *original* game.

- [x] **P3-01 Original identity & rebrand** (M) · fixes D-03
  - Choose an original title, setting and protagonist name. Write a one-paragraph premise in `docs/design.md`.
  - Update the window caption, icon (new 32×32 / 256×256 art; `.ico` and `.icns` in P6), package name, README title and repository description.
  - Remove "Zelda" from every user-facing surface. Keep "Zelda-like" only as a genre descriptor in docs, if at all.
  - Replace any asset flagged in P0-08 as non-redistributable. Backlog from the P0-08 audit:
    - [x] `graphics/font/joystix.ttf` (Typodermic Desktop EULA, no game embedding): replace with a CC0 or OFL pixel font. Do this **before** `P2-02` builds the HUD, then `git rm` the old font.
    - [x] `Zelda.jpg` (unknown license, Nintendo trademark): `git rm` it. It is already unused since `P0-03`.
    - [x] `audio/*.wav` SFX: confirm the 8 sound effects come from the Ninja Adventure pack (CC0) before the first public release; otherwise replace them.
      - *Outcome (2026-12-08):* **not confirmed.** The pack's public mirror (`pixel-boy/NinjaAdventure`) contains no `.wav` files, so the effects could not be matched by hash. They remain CC0 on the tutorial's attribution. Confirm against the itch.io download, or replace them, in `P6-05`.

- [x] **P3-02 Goal, win condition & ending** (M)
  - Concrete objective (example: defeat both raccoon guardians to unlock a final shrine/encounter). Add an ending scene with credits that roll from `CREDITS.md`.

- [x] **P3-03 Save / load** (M)
  - JSON save in the user data dir (`platformdirs`): player stats, EXP, position, map ID, defeated unique enemies, flags, `schema_version`.
  - Atomic write (write a temp file, then `os.replace`). On load, run version migrations. If the save is corrupt, keep a backup and start fresh with a notice instead of crashing.
  - Autosave on area change, upgrade purchase and at intervals. Add "Continue" on the title screen.

- [x] **P3-04 Settings persistence** (S)
  - `settings.json` for volumes, fullscreen, scale, keybinds, screen shake on/off and show FPS.

- [x] **P3-05 Map pipeline upgrade & world expansion** (L)
  - Switch from CSV codes to TMX with `pytmx`, using **object layers with properties** (spawns, triggers, doors, NPCs), or keep CSV plus a sidecar JSON for triggers. Record the choice in an ADR at `docs/adr/0001-map-format.md`.
  - Multiple areas with transition triggers and fades. Use or retire the `Details` / `Floor` layers deliberately.
  - Add 1–2 new areas (e.g. a dungeon interior) built from the existing tilesets.

- [x] **P3-06 Pickups & drops** (S)
  - Health and energy pickups dropped by enemies (`sparkle` effect + sound), with drop tables in `enemies.toml`.

- [x] **P3-07 NPCs & dialogue (optional for 1.0)** (L)
  - Data-driven dialogue (`data/dialogue/*.toml`), `INTERACT` action, a typewriter text box and quest flags stored in the save.

**Phase 3 exit criteria (Beta):** original branding; a start-to-finish playthrough with an ending; saves and settings persist; all assets licensed.

**Phase 3 audit notes (2026-12-08):**

- `P3-01`: the font backlog said to replace `joystix.ttf` *before* `P2-02`, but the HUD was built on it. It is replaced here with Wingtip Pixel (CC0). The Ninja Adventure pack's own font was rejected as a replacement: its embedded license reads "FontStruct Non-Commercial License". The import package stays `game`; the distribution name is now `hollow-shrine`. The repository was not renamed.
- `P3-05`: the CSV-plus-sidecar option was chosen over TMX. Map size is now per area. `map_Floor.csv` and `map_Details.csv` are retired from runtime. See `docs/adr/0001-map-format.md`.
- `P3-02`: the two raccoon spawns became the unique Elders (`elder_north`, `elder_south`). A third unique enemy, the Warden, waits in the new shrine area.
- `P3-07` was marked optional and was built anyway.
- Bugs found and fixed while implementing: player stats and equipment reset on every area change; defeated bosses respawned after a reload; the game-over retry inherited the dead player's resources.

---

### Phase 4: Polish & UX

- [x] **P4-01 Title screen** (S): New Game / Continue / Settings / Credits / Quit, with background art and music.
- [x] **P4-02 Pause menu** (S): `Esc` or Start opens Resume / Settings / Quit to Title. Gameplay is frozen (dt not applied). Replaces the temporary `Esc`-quits from P0-03.
- [x] **P4-03 Settings menu** (M): volume sliders, fullscreen toggle, window scale, key and button remapping with conflict detection, screen shake toggle, show FPS.
- [x] **P4-04 Resolution independence** (M): render to a fixed logical surface (1280×720), scale to the window with letterboxing (`pygame.SCALED` or manual integer scaling), and handle HiDPI and window resizing.
- [x] **P4-05 Camera** (S) · fixes D-07: clamp the offset to `[0, map_size − screen_size]`; optional lerp smoothing; screen shake on heavy hits ([Appendix A.5](#a5-camera-clamp)).
- [x] **P4-06 Game feel** (M): white hit flash, 2–4 frame hit-stop on heavy hits, knockback tuning, attack wind-up/recovery timing, SFX variety (random choice among variants).
- [x] **P4-07 Transitions** (S): fades between scenes and areas.
- [x] **P4-08 Accessibility** (M): full remapping, gamepad parity, toggles to reduce flashing and shake, readable UI contrast (health/energy distinguishable by more than colour), pause anywhere.
- [x] **P4-09 Onboarding** (S): a first-time contextual controls hint that adapts to keyboard or gamepad.
- [x] **P4-10 Debug tools** (S): the F3 overlay shows FPS, frame ms, entity count and hitbox outlines. Gated behind a `--debug` CLI flag in release builds.

**Phase 4 notes:**

- The picture is always drawn at 1280×720 and scaled by an integer onto the window, with black bars if the window is not an exact multiple.
- `Esc` opens the pause menu during play, dialogue and the upgrade screen. It no longer quits.
- Attack swings wait 48 ms before the weapon appears and put it away 64 ms before the player can move again.
- Health and energy bars are labelled HP and EN. Energy is striped, so the two meters are not told apart by colour alone.

---

### Phase 5: Quality Engineering (→ Release Candidate)

- [x] **P5-01 Unit tests** (M): natural-sort loader, CSV/TMX parsing, `Cooldown`, damage formula, knockback, upgrade costs, energy regen, save round-trip and migrations, settings defaults, input mapping. Target ≥ 70% coverage of non-rendering modules.
- [x] **P5-02 Asset integrity tests** (S): every path in `data/*.toml` exists; every animation folder is non-empty; every object ID used in the map has an image; all map layers share dimensions; filenames are lowercase.
- [x] **P5-03 Headless integration tests** (M): scripted-input playthroughs with a seeded RNG (kill an enemy and gain EXP; die and see game over; pause and resume; save, reload and get the same state; scene transitions).
- [x] **P5-04 Visual regression (optional)** (S): golden screenshots of the title, HUD and gameplay with a fixed seed, compared with a tolerance.
- [x] **P5-05 Performance** (M)
  - Viewport culling in the camera draw (only blit sprites that intersect the screen rect).
  - Spatial grid for static obstacles (they never move: bucket by tile), so collision checks touch about 9 cells instead of 416 sprites.
  - Sort only what needs sorting; cache static sprite order.
  - `tools/profile.py` runs a scripted heavy scene under cProfile.
  - Budget: ≤ 8 ms per frame with all 35 enemies awake plus particles. Add a perf regression check in CI as a warning, not a failure.
- [x] **P5-06 Logging & crash handling** (S): `logging` to a rotating file in the user log dir. A top-level `sys.excepthook` writes `crash-<timestamp>.log` with the version, OS and traceback, then shows a friendly message. No bare `print()`.
- [x] **P5-07 Robust error handling** (S): a missing asset raises a clear `AssetError(path)` at startup (fail fast in dev; in release, log it and show a message); audio and gamepad failures degrade gracefully.
- [x] **P5-08 Determinism** (S): one seeded `random.Random` passed to grass variants, AI jitter and drops. `--seed` CLI flag.
- [x] **P5-09 Contributor docs** (S): `CONTRIBUTING.md` (setup, conventions, task IDs), PR template, issue templates (bug with crash log, feature).

**Phase 5 audit notes:**

- `P5-01`: the suite went from 159 to 238 tests. Non-rendering coverage is 93.6% (3,080 of 3,292 statements), enforced by `tools/coverage_gate.py --min 70` in a CI job. The gate counts scenes (they hold real logic) and excludes only `ui/`, `fx/`, `present.py` and `debug.py`, whose job is pixels and which the golden screenshots cover. The lowest module is `logs.py` at 79%; `settings_menu.py` rose from 40% to 95% once its capture flow was driven through real key events.
- `P5-02`: this task forced a real change. "Filenames are lowercase" did not hold: the runtime layers were `map_FloorBlocks.csv` and friends, `Floor.png`, and the font licence. All 17 were renamed with `git mv` and every reference updated (loader, ADR, README, CREDITS, tools, tests). The integrity test also checks spawn markers, cross-area links and that object ids resolve to a graphic.
- `P5-02` also found two things worth recording: `raccoon` (392) is defined in `enemies.toml` but no map places it, because Phase 3 turned its two spawns into the unique Elders. It is kept deliberately as the measured mini-boss in `docs/balance.md` and the Elders' art source, so the test asserts it is the *only* unplaced archetype rather than deleting it.
- `P5-03`: the playthrough tests drive `App.step`. One real behaviour surfaced while writing them: a `KEYDOWN` posted in the same event pump as the previous `KEYUP` is not a new press edge, so a "mash" has to release and step before pressing again. That is correct for a human but easy to get wrong in a test helper; it is documented in the helper.
- `P5-04`: three goldens (`title`, `gameplay`, `pause`) at a fixed seed and frozen clock, compared with a per-channel tolerance of 32 and a 3% differing-pixel allowance. Writing them immediately caught a UX bug: a fresh install showed a red "no save" notice on the title, because `load_save` returned a reason string for "file absent". Absence is now `(None, "")`; only a corrupt file reports. Regenerate with `python tools/visual.py --update`.
- `P5-05`: measured 3.69 ms → 2.18 ms average in the all-monsters-awake scene (41% faster), well inside the 8 ms budget. The camera caches the sorted static tiles and merges them with the movers each frame instead of re-sorting everything, and skips sprites outside the view. `ObstacleGrid` buckets obstacles by tile so `Entity.collide` checks the handful under the hitbox rather than all 416. CI runs `tools/profile.py --check`, which prints `WARN` over budget but exits 0; it no longer uses `continue-on-error`, so a crash still fails the job.
- `P5-06`: `pygame-ce` has no `pygame.messagebox`, so the "friendly message" is drawn onto the window (skipped for the dummy driver) with a stderr fallback. A test walks the package's AST and fails on any bare `print()` except that one deliberate stderr line.
- `P5-07`: `AssetManager.image` and `ground` now wrap `pygame.error` in `AssetError` with the path; previously an unreadable image leaked a raw SDL error during `App()` construction. Gamepad polling catches a controller that vanishes mid-frame and drops it; a failed joystick open is skipped.
- `P5-08`: `App.rng` is `None` unless `--seed` is passed, so normal play keeps the old module-level behaviour and the existing tests that pin `random` in `level`/`audio`/`camera` still work. With a seed, grass variants, leaf effects, drops, shake and sound variety all draw from it; verified two runs at seed 5 are identical and seed 6 differs.
- `P5-09`: `CONTRIBUTING.md`, a pull request template with the checkboxes that CI enforces, and bug/feature issue templates. The bug template asks for the crash log by exact per-OS path.

---

### Phase 6: Packaging & Release (→ 1.0)

- [x] **P6-01 Versioning** (S): SemVer; `__version__` in the package, shown on the title screen and in crash logs; `CHANGELOG.md` (Keep a Changelog); tags `vX.Y.Z`.
- [x] **P6-02 Desktop builds** (L)
  - PyInstaller in **one-folder** mode (more reliable asset loading and fewer antivirus false positives than one-file) for Windows, macOS and Linux. `paths.py` resolves through `sys._MEIPASS` when frozen. Bundle `assets/` and `data/`. Platform icons (`.ico`, `.icns`).
  - Test each build on a clean machine or VM with no Python installed.
  - Fallback option: Nuitka if PyInstaller has problems.
- [x] **P6-03 Release pipeline** (M): `.github/workflows/release.yml` triggers on `v*` tags, builds all 3 OSes, zips them, attaches them to a GitHub Release, and optionally runs `butler push` to itch.io channels (`windows`, `mac`, `linux`).
- [x] **P6-04 Web build (optional)** (M): `pygbag`, which needs an `async` main loop (`await asyncio.sleep(0)` each frame), OGG audio and no blocking file dialogs. Check load size (`ground.png` is 3648×3200).
- [x] **P6-05 Legal finalisation** (S): `LICENSE` for code, complete `CREDITS.md`, an in-game credits screen, and a trademark disclaimer if any genre reference remains.
- [x] **P6-06 Store & README media** (S): 5+ screenshots, a gameplay GIF, a short trailer, a store description and README hero image. Capture them with `tools/screenshot.py`.
- [x] **P6-07 Platform trust (optional)** (M): Windows code signing (avoids SmartScreen warnings), macOS signing and notarisation.
- [x] **P6-08 Post-launch process** (S): bug triage labels, a crash-log attachment guide, a hotfix branch and patch release procedure.

**Phase 6 implementation notes (2026-12-09):**

- `P6-01`: `game.__version__` is now **1.0.0** and the only version string; `pyproject.toml` reads it (`dynamic = ["version"]`). It shows in the title screen's bottom-right corner, `--version`, the startup log and every crash report, which now also records `build: packaged` or `build: source`. `CHANGELOG.md` reconstructs 0.1.0 (Phases 0–2) and 0.2.0 (Phase 3) from history and puts Phases 4–6 under 1.0.0, dated `Unreleased`. `tools/release.py check vX.Y.Z` refuses a tag that does not match the version or whose section is undated, so dating the changelog is the deliberate last step before tagging. No tag was pushed.
- `P6-02`: `packaging/hollow-shrine.spec` + `packaging/launcher.py`, driven by `tools/package.py build|smoke|archive|all`. The plan said to bundle `assets/` and `data/`; `CREDITS.md` and `LICENSE` are needed too, because the credits screens read `CREDITS.md` at runtime. A new `hollow-shrine --smoke-test` plays title → new game → walk/attack/cast/pause → every area headlessly against a throwaway data folder (`HOLLOW_SHRINE_DATA_DIR`) and exits 0/1; every build runs it. The spec excludes `ssl`, `_hashlib`, `_bz2`, `_lzma`, `_zstd` and `_decimal` (the rotating log handler pulled OpenSSL in through `logging.handlers`), which keeps OpenSSL, bzip2, xz, zstd and mpdecimal out of the bundle and out of the notices (the same Python 3.14 host build went from 19.7 to 16.8 MiB; the CI-equivalent Python 3.13 build is 14.4 MiB). **Clean-machine test:** the Linux build, made inside Debian 12 (glibc 2.36) like CI, passed `--version` and `--smoke-test` in fresh `ubuntu:24.04` and `debian:bookworm-slim` containers with no Python and no network. Windows and macOS are built and smoke-tested on fresh CI runners by the `Release` workflow on every packaging pull request; a human playthrough on clean Windows and macOS machines remains a release gate in `docs/release.md` §2. Nuitka was not needed. Icons: `tools/make_icon.py` now also writes `packaging/icons/hollow-shrine.ico` (16–256 px) and `.icns` (16–1024 px) as nearest-neighbour frames of the same 16 px emblem. Fixed D-24 (`platformdirs` undeclared).
- `P6-03`: `.github/workflows/release.yml`: Linux builds in a `python:3.13-slim-bookworm` container (portable glibc baseline, independent of runner images), Windows and macOS on the latest runners, Python 3.13. Tags publish a GitHub Release with every zip, `SHA256SUMS.txt` and the CHANGELOG section as notes; `butler` pushes `windows`/`mac`/`linux`/`html5` channels only when `BUTLER_API_KEY` and `ITCH_TARGET` exist. Pull requests that touch packaging run the build jobs without publishing. Linux archives are zips that keep exec bits and symlinks; macOS uses `ditto` so the bundle and its signature survive.
- `P6-04`: `game/web.py` holds the async loop (`await asyncio.sleep(0)` per frame), kept out of `app.py` so desktop builds never collect `asyncio`. `tools/package.py web` stages the app, converts WAV → OGG with ffmpeg and rewrites `audio.toml`, vendors the pure-Python `platformdirs`, and runs pygbag 0.9.3. Testing in headless Chromium found that pygbag only loads its pygame-ce wasm when `main.py` itself imports `pygame`, so the generated entry does. Verified: title renders, New Game starts, walking, attacking and the HUD work. Load size: 1.3 MiB bundle; the overworld `ground.png` is 180 KiB on disk and about 45 MiB decoded. Quit is hidden in the browser. Saves are not persistent there (documented). Fixed D-30.
- `P6-05`: `LICENSE` (MIT) was already present. The credits roll gained **Licenses** and **Trademarks** stanzas, and the title's Credits screen now shows that roll plus the version instead of the raw audit (D-28). `packaging/THIRD-PARTY-NOTICES.txt` lists all 26 bundled components (Python, pygame-ce, SDL2 family, FreeType, HarfBuzz, libpng, libjpeg-turbo, libtiff, libwebp, Xiph codecs, FLAC, WavPack, mpg123, libsndfile, FluidSynth, alsa-lib, libffi, Expat, GCC runtime, PyInstaller bootloader, …) with the full license texts; builds append the PSF license of the bundled interpreter. **Not closed:** the 8 sound effects still cannot be hash-matched because the pack must be downloaded by a person (an automated download from itch.io was attempted and blocked by the session's permission policy). `tools/verify_sfx.py <pack>` does the comparison (bytes, then decoded audio) and is a release gate. Whether the LGPL source pointers suffice for a given storefront is flagged as a publisher decision in `docs/release.md`.
- `P6-06`: `tools/screenshot.py --media docs/media` plays one seeded, frozen-clock session and writes 7 screenshots, `gameplay.gif` (640 px, 15 fps), a 20 s captioned `trailer.mp4` with the game's music (H.264 via x264 or OpenH264, VP9/WebM fallback), and a HUD-free `hero.png`; `docs/store/itch-page.md` has the store copy, tags, requirements and an announcement template. Reviewing the frames exposed D-26 and D-27, both fixed; the visual goldens were regenerated for the moved boss bar.
- `P6-07`: implemented as optional workflow steps gated on secrets (Windows `signtool` with a timestamp; macOS keychain import, hardened-runtime signing through the spec, `notarytool` + `stapler`). **Not exercised**: it needs paid certificates. `docs/release.md` §6 lists the secrets and how to dry-run it with `workflow_dispatch`.
- `P6-08`: `.github/labels.yml` (28 labels: type, status, priority P0–P3, platform, area) with `tools/sync_labels.py` and a `Labels` workflow; issue templates add `needs-triage`. `docs/support/crash-reports.md` (player guide, including the privacy note that tracebacks contain paths), `docs/support/triage.md`, and the patch, hotfix and rollback procedures in `docs/release.md` §7. Fixed D-25: crash and startup messages now wait for a key (120 s cap).

---

## 5. Milestones & Sequencing

| Milestone | Phases | Outcome | Est. effort |
|---|---|---|---|
| **M0 · Runs anywhere** | P0 | Installable, CI-guarded, lint-clean, licensing known | ~1 week |
| **M1 · Clean core** | P1 | Modular package, dt-based, scene stack, data-driven | ~1.5–2 weeks |
| **M2 · Alpha** | P2 | Full combat and progression loop with HUD and audio | ~3–4 weeks |
| **M3 · Beta** | P3 + P4 | Original, complete, persistent, polished game | ~4–6 weeks |
| **M4 · Release candidate** | P5 | Tested, profiled, crash-safe | ~1.5–2 weeks |
| **M5 · 1.0** | P6 | Packaged builds on GitHub Releases / itch.io (signed once certificates exist, P6-07) | ~1–2 weeks |

**Dependencies:**

- P0-02 → P1-01 → P6-02 (path handling must be correct before packaging).
- P1-04 → P2-09, P2-10, P4-01/02/03 (menus need scenes).
- P1-05 / P1-06 / P1-07 → P2-03 / P2-04 (enemies build on Entity, dt and timers).
- P1-08 → P4-03 (remapping needs action-based input).
- P0-08 → P3-01 → P6-05 (licensing drives rebranding and legal work).

**Parallelisable:** P0-08 (licensing) alongside any engineering work. P2-07 (particles) and P2-08 (audio) alongside P2-03/P2-04. P5-02 any time after P1-02.

---

## 6. Release Checklist (1.0)

> These are release-time gates and stay unticked until a person checks them for a specific tag. The step-by-step version, with the clean-machine table per OS, is [`docs/release.md`](../docs/release.md) §2. Status on 2026-12-09: the automatable parts pass (CI, packaged smoke tests, Linux clean containers, web build boot); open human items are the Windows and macOS clean-machine playthroughs, the sound-effect hash check (`tools/verify_sfx.py`), dating the CHANGELOG and pushing the tag.

- [ ] All Phase 0–6 required tasks checked (optional tasks marked as cut or done).
- [ ] CI green on all OS × Python combinations. Release workflow produced 3 artifacts.
- [ ] Clean-machine test passed on Windows, macOS and Linux (install → play to the ending → quit → relaunch → Continue works).
- [ ] 60 FPS in the busiest area; frame time ≤ 8 ms on the reference machine.
- [ ] Unplug the gamepad mid-game, start with no audio device, delete or corrupt the save: no crash in any case.
- [ ] No "Zelda" or other third-party trademarks in shipped builds. `CREDITS.md` complete; `LICENSE` present.
- [ ] README, CHANGELOG and store page updated. Version tag pushed.

---

## 7. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Tutorial-bundle assets can't be legally redistributed | Medium | High | P0-08 early; budget asset replacement in P3-01; prefer CC0 sources |
| Trademark complaint over "Zelda" naming | Medium (if published) | High | P3-01 rebrand before any public build |
| Game too close to the tutorial to stand out | High | Medium | P3-01/02/05: original premise, goal, areas and mechanics; P4-06 game feel |
| `pygame` vs `pygame-ce` API drift | Low | Medium | Standardise on pygame-ce; pin `<3`; CI on latest Python |
| Python performance with many entities and particles | Medium | Medium | P5-05 culling and spatial grid; particle caps; profile in CI |
| PyInstaller builds flagged by antivirus or failing to find assets | Medium | Medium | One-folder mode, `paths.py` frozen handling, clean-VM tests, optional code signing |
| Scope creep (NPCs, quests, extra areas) | High | Medium | Non-goals list (§2); P3-07 optional; ship M5 before adding content |
| Refactor regressions in Phase 1 | Medium | Medium | Smoke test + screenshot diff before and after each P1 task |

---

## Appendix A: Reference Snippets

### A.1 `paths.py`

```python
"""Resolve asset paths independent of the working directory (dev + PyInstaller)."""

import sys
from pathlib import Path


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):  # PyInstaller bundle
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    # Phase 0: code/paths.py -> repo root is parents[1]
    # Phase 1: src/game/paths.py -> repo root is parents[2]
    return Path(__file__).resolve().parents[1]


BASE_DIR = _base_dir()


def asset(*parts: str) -> str:
    return str(BASE_DIR.joinpath(*parts))


# usage: pygame.image.load(asset("graphics", "tilemap", "ground.png"))
```

### A.2 `import_folder` with natural sort

```python
import re
from pathlib import Path

import pygame


def _natural_key(path: Path) -> list[int | str]:
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", path.stem)]


def import_folder(folder: str | Path) -> list[pygame.Surface]:
    """Load every PNG directly inside `folder` (non-recursive), in natural order."""
    files = sorted(
        (f for f in Path(folder).iterdir() if f.is_file() and f.suffix.lower() == ".png"),
        key=_natural_key,
    )
    return [pygame.image.load(f).convert_alpha() for f in files]
```

> Test: `graphics/objects` must still load in the order `0, 01, 02, …, 20` (IDs 0–20).

### A.3 Cooldown with injectable clock

```python
from collections.abc import Callable

import pygame


class Cooldown:
    def __init__(self, duration_ms: int, now: Callable[[], int] = pygame.time.get_ticks) -> None:
        self.duration_ms = duration_ms
        self._now = now
        self._started: int | None = None

    def start(self) -> None:
        self._started = self._now()

    @property
    def active(self) -> bool:
        return self._started is not None and self._now() - self._started < self.duration_ms

    @property
    def ready(self) -> bool:
        return not self.active
```

### A.4 Scene stack & main loop

```python
class Scene:
    blocks_update = True  # scenes below do not update while this is on top
    draws_below = False  # e.g. Pause draws gameplay underneath

    def __init__(self, app: "App") -> None:
        self.app = app

    def handle_event(self, event: pygame.event.Event) -> None: ...
    def update(self, dt: float) -> None: ...
    def draw(self, surface: pygame.Surface) -> None: ...


# App.run()
while self.running:
    dt = min(self.clock.tick(FPS) / 1000, 0.05)
    self.input.begin_frame()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            self.running = False
        self.input.process(event)
        self.scenes.top.handle_event(event)
    self.scenes.top.update(dt)
    self.scenes.draw(self.screen)  # draws from the lowest visible scene upward
    pygame.display.flip()
```

### A.5 Camera clamp

```python
target = pygame.Vector2(player.rect.center) - (self.half_w, self.half_h)
target.x = max(0, min(target.x, map_w - screen_w))
target.y = max(0, min(target.y, map_h - screen_h))
self.offset += (target - self.offset) * min(1, CAMERA_LERP * dt)  # or self.offset = target
```

---

## Appendix B: Defect → Task Map

| Defect | Task(s) | | Defect | Task(s) |
|---|---|---|---|---|
| D-01 | P0-02 | | D-13 | P0-03 |
| D-02 | P0-01, P1-01 | | D-14 | P0-03 |
| D-03 | P0-08, P3-01, P6-05 | | D-15 | P0-03 |
| D-04 | P0-03, P2-04 | | D-16 | P0-03 |
| D-05 | P0-03 | | D-17 | P1-02, P1-09 |
| D-06 | P1-05 | | D-18 | P1-03 |
| D-07 | P4-05 | | D-19 | P0-04, P1-10 |
| D-08 | P0-03, P1-04, P4-01, P4-02 | | D-20 | P1-07 |
| D-09 | P0-03, P4-10 | | D-21 | P2-06 |
| D-10 | P0-03, P1-08 | | D-22 | P0-03, P3-01 |
| D-11 | P0-03 | | D-23 | P2-08 |
| D-12 | P0-03 | | D-24 | P6-02 |
| D-25 | P6-08 | | D-26 | P6-06 |
| D-27 | P6-06 | | D-28 | P6-05 |
| D-29 | P6-06 | | D-30 | P6-04 |

---

## Appendix C: Verification Commands

```bash
# environment
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"                 # add ,release for desktop builds; ,web for the browser build

# run the game
python -m game                          # or: hollow-shrine
python -m game --version
hollow-shrine --smoke-test              # headless check of an install; exit 0 = OK

# static checks
ruff check . && ruff format --check .
mypy src

# tests (headless; conftest selects the dummy SDL drivers)
pytest -q
pytest -q --cov=game --cov-report=json:coverage.json && python tools/coverage_gate.py coverage.json --min 70

# visual goldens and profiling
python tools/visual.py                  # --update after an intentional visual change
python tools/profile.py --frames 120 --check

# packaging and release (Phase 6)
python tools/package.py all             # build + smoke + dist/hollow-shrine-<v>-<platform>.zip
python tools/package.py web             # dist/hollow-shrine-<v>-web.zip (needs ffmpeg)
python tools/release.py check vX.Y.Z    # what the release workflow runs before publishing
python tools/screenshot.py --media docs/media
python tools/verify_sfx.py <extracted Ninja Adventure pack>
```

**Per-task Definition of Done:** acceptance criteria met · lint, type check and tests green · game launched and manually checked for 60 s · README and this checklist updated · one focused commit referencing the task ID.
