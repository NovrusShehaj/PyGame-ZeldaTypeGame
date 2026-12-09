# The Hollow Shrine

[![CI](https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame/actions/workflows/ci.yml/badge.svg)](https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame/actions/workflows/ci.yml)

A complete, original top-down action-adventure game built with Python and
[pygame-ce](https://pyga.me/). Explore a forest valley, defeat the two Elders who
have sealed its shrine, and face what waits inside.

> **Status: beta.** The game plays start to finish: a title screen, a quest, a final
> encounter and an ending. Progress and settings persist between sessions. See
> [Roadmap](#roadmap) and the full plan in [`.agents/PLAN.md`](.agents/PLAN.md).

---

## Table of Contents

- [Story](#story)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Running the Game](#running-the-game)
- [Controls](#controls)
- [Combat](#combat)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [Maps and Areas](#maps-and-areas)
- [Save Data and Settings](#save-data-and-settings)
- [Configuration](#configuration)
- [Known Limitations](#known-limitations)
- [Roadmap](#roadmap)
- [Testing and Tools](#testing-and-tools)
- [Contributing](#contributing)
- [Credits & License](#credits--license)

---

## Story

A lone wanderer returns to the Verdant Reach, a forest valley whose shrine has gone
silent. Two masked guardians, the Raccoon Elders, have turned feral and sealed the
shrine's inner door. Defeat both Elders to open it. The Keeper, who lives in the grove
to the west, will tell you more. The full premise is in [`docs/design.md`](docs/design.md).

---

## Features

| Feature | Details |
|---|---|
| **A complete quest** | Defeat the two Elders, open the shrine, beat the Warden, see the ending. |
| **Three areas** | The Verdant Reach (overworld), the Keeper's Grove and the Hollow Shrine, joined by transitions with a fade. |
| **Combat** | Five weapons, two spells, four monster types and three unique bosses with a boss bar. |
| **Progression** | Monsters grant EXP. Spend it on five stats in the upgrade menu. |
| **Pickups** | Monsters drop health and energy orbs, with drop tables per monster. |
| **Dialogue** | Talk to the Keeper with `F`. What they say changes as the quest advances. |
| **Saving** | Autosaves at intervals, on area changes, after upgrades and after boss fights. Continue from the title screen. |
| **Settings** | Volumes, fullscreen, window scale, key bindings and two toggles, saved between sessions. |
| **Input** | Keyboard and gamepad, with action-based bindings you can remap. |

---

## Requirements

- **Python 3.11 or newer** (tested on 3.12, 3.13 and 3.14)
- **pygame-ce 2.5 or newer**. Upstream `pygame` has no prebuilt wheel for Python 3.14,
  so this project uses pygame-ce, a drop-in replacement (`import pygame` works unchanged).

---

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame.git
cd PyGame-ZeldaTypeGame

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install the game and the development tools
pip install -e ".[dev]"

# 4. Optional: run the lint checks on every commit
pre-commit install
```

---

## Running the Game

The game can be launched from any working directory. Asset paths are resolved from the
repository root, not from the current directory.

```bash
python -m game        # after installation
# or
game                  # the console script
```

The game draws at 1280 × 720 and scales that picture to the window. `python -m game --debug`
turns on the F3 overlay, and `--seed 7` makes grass, drops and sound variety reproducible
for a bug report. Press Quit on the title screen, or close the window, to leave.

---

## Controls

| Action | Keyboard | Gamepad |
|---|---|---|
| Move | `W` `A` `S` `D` or arrow keys | Left stick or D-pad |
| Attack | `Space` | A |
| Cast magic | `Left Ctrl` | X |
| Next weapon | `Q` | Left bumper |
| Next spell | `E` | Right bumper |
| Talk / interact | `F` | |
| Upgrade menu | `Tab` or `M` | Y |
| Debug overlay | `F3` with `--debug` | |
| Pause | `Esc` | Start |
| Confirm | `Enter` | A |

The title screen has New Game, Continue, Settings, Credits and Quit. Settings changes
volumes, the window, screen shake, flashing and the controls. A binding already used
by another action is rejected. Pause freezes the game. Key bindings are also stored
in `settings.json`.

---

## Combat

Attack duration is `400 ms + weapon cooldown`. Damage is the player's attack stat plus
the weapon's damage.

| Weapon | Cooldown (ms) | Attack duration (ms) | Damage |
|---|---|---|---|
| Sword | 100 | 500 | 15 |
| Lance | 400 | 800 | 30 |
| Axe | 300 | 700 | 20 |
| Rapier | 50 | 450 | 8 |
| Sai | 80 | 480 | 10 |

| Spell | Cost (energy) | Effect |
|---|---|---|
| Flame | 20 | A line of five damaging fire tiles in the facing direction. |
| Heal | 10 | Restores health. |

Energy regenerates at 1% of its maximum per second. Numbers live in
`data/weapons.toml`, `data/magic.toml` and `data/player.toml`, and the reasoning
behind them is in [`docs/balance.md`](docs/balance.md).

---

## Project Structure

```
PyGame-ZeldaTypeGame/
├── src/game/                 # The game package
│   ├── __main__.py           # Entry point for `python -m game`
│   ├── app.py                # Window, clock, main loop, settings
│   ├── config.py             # Engine constants: resolution, FPS, tile size, title
│   ├── paths.py              # Asset paths that work from any directory
│   ├── data.py               # Loads data/*.toml into validated dataclasses
│   ├── save.py               # Atomic JSON saves with schema migration
│   ├── settings.py           # Player settings
│   ├── logs.py               # Rotating log and crash reports
│   ├── dialogue.py           # Data-driven conversations
│   ├── assets.py             # Cached images, animations, sounds and fonts
│   ├── audio.py              # Music and sound effects
│   ├── input.py              # Action-based keyboard and gamepad input
│   ├── timers.py             # Cooldowns with an injectable clock
│   ├── present.py            # Integer-scaled 1280x720 frame onto the window
│   ├── scenes/               # title, gameplay, pause, settings, credits, upgrade, ...
│   ├── entities/             # player, enemy, weapon, tile, pickup, vitals
│   ├── world/                # area, tilemap, level, camera, obstacle grid, spawns
│   ├── fx/                   # particles and magic
│   └── ui/                   # HUD and theme
├── assets/
│   ├── graphics/             # Player, weapons, monsters, objects, particles, UI
│   ├── audio/                # Music and sound effects
│   ├── fonts/                # Wingtip Pixel (CC0)
│   └── maps/                 # One folder per area: CSV layers, ground image, area.toml
├── data/                     # Weapons, magic, enemies, player, keybinds, objects, dialogue
├── docs/                     # design.md, balance.md, adr/0001-map-format.md
├── tests/                    # pytest suite and golden screenshots
├── tools/                    # screenshot, make_icon, build_ground, profile, visual, coverage
├── pyproject.toml            # Package metadata and tool configuration
├── CREDITS.md                # Credits and the asset licensing audit
└── LICENSE                   # MIT
```

---

## How It Works

### Main loop (`app.py`)
`App` loads settings, opens the window, builds the asset, audio and input services,
then runs a scene stack. Each frame it pumps events, lets the top scene respond,
updates the visible scenes with a frame-rate-independent `dt`, and draws them.

### Scenes (`scenes/`)
A `SceneManager` holds a stack. The title screen replaces itself with gameplay. Menus
and dialogue push on top and freeze the world beneath them. Area changes push a short
fade that swaps the level while the screen is black.

### Level (`world/level.py`)
A `Level` is one loaded area. It builds tiles from the CSV layers, spawns the player
and monsters, resolves weapon hits and enemy attacks, handles pickups and checks
whether the player has stepped onto a transition or an open door.

### Player and stats (`entities/`)
The player keeps a float position and a hitbox separate from its image. `Vitals`
holds health, energy, EXP and the five upgradeable stats, and can be captured to and
restored from a save.

---

## Maps and Areas

Each area is a folder under `assets/maps/` with an `area.toml` sidecar and one CSV
layer per Tiled layer. The sidecar declares the area's size, its ground image, named
spawn points, transitions, doors and NPCs. Every layer is validated against the
declared size, so areas can be any shape.

The decision to keep Tiled CSV with a TOML sidecar, rather than switch to TMX, is
recorded in [`docs/adr/0001-map-format.md`](docs/adr/0001-map-format.md).

| Area | Size (tiles) | Contents |
|---|---|---|
| `overworld` | 57 × 50 | The Verdant Reach. 33 monsters, the two Elders, the grove entrance and the shrine door. |
| `grove` | 11 × 9 | The Keeper's Grove. The Keeper lives here. |
| `shrine` | 15 × 13 | The Hollow Shrine. Two guards and the Warden. |

The overworld's `map_floor.csv` and `map_details.csv` are authoring source for its
ground image and are not loaded at runtime.

---

## Save Data and Settings

Both files live in the user data directory that `platformdirs` resolves for your
operating system, under the name `hollow-shrine`.

**`save.json`** holds the player's stats, EXP, position, current area, equipment,
upgrade costs, quest flags, defeated bosses and play time. It is written atomically: a
temporary file is written first and then moved into place, so a crash cannot leave a
half-written save. A save from an older schema is migrated on load. A corrupt save is
renamed to `save.corrupt` and the game starts fresh with a notice on the title screen.

**`settings.json`** holds volumes, fullscreen, window scale, key bindings, and the
screen shake, reduce-flashing and show-FPS toggles. Unreadable values fall back to
their defaults. Key bindings are written as key names, for example
`"attack": ["space"]`.

**`hollow-shrine.log`** and any `crash-<timestamp>.log` live in the user log
directory. The runtime log rotates at 1 MB with three backups. An uncaught error
writes a report with the version, OS and traceback, and the game shows a short
message naming that file instead of a raw stack dump. In a source checkout (not a
packaged build) the exception is re-raised instead, so the traceback stays visible.

---

## Configuration

| File | Contents |
|---|---|
| `data/player.toml` | Movement and attack timing, starting stats, stat maximums and upgrade costs. |
| `data/weapons.toml` | Weapon order, cooldowns, damage and icons. |
| `data/magic.toml` | Spell order, costs, strength and icons. |
| `data/enemies.toml` | Every monster's stats, drop table, and for bosses the `unique` flag and `title`. |
| `data/objects.toml` | Tile hitbox rules. |
| `data/keybinds.toml` | Default key bindings. |
| `data/audio.toml` | Volumes and the names of music and sound files. |
| `data/dialogue/*.toml` | Conversations, with pages chosen by quest flags. |

Unknown keys, missing graphics and bad values are rejected when the game starts, with
a message naming the file and the key.

---

## Known Limitations

1. **The Warden and the Elders reuse existing monster art.** Original boss art is
   still to come.
2. **Eight sound effects are attributed but not hash-verified.** See note 1 in
   [CREDITS.md](CREDITS.md).
3. **No packaged builds yet.** The game runs from source. Desktop builds are planned
   for the release phase.

---

## Roadmap

The full, phased plan is in [`.agents/PLAN.md`](.agents/PLAN.md). Phases 0 to 5 are
complete:

1. **Foundation** (done): dependencies, asset paths, linting, CI, headless tests.
2. **Architecture** (done): package layout, data-driven config, scene stack,
   frame-rate-independent movement, action-based input.
3. **Core gameplay** (done): combat, monsters, magic, HUD, audio, upgrades.
4. **Content and persistence** (done): original identity, quest and ending, saving,
   settings, multiple areas, pickups, dialogue.
5. **Polish** (done): title, pause and settings menus, camera clamping, game feel,
   accessibility.
6. **Quality** (done): broader tests, asset integrity and visual regression checks,
   performance work, logging and crash reports.
7. **Release**: packaged desktop builds, versioning, store pages.

---

## Testing and Tools

The suite runs headless in CI across Linux, Windows and macOS (Python 3.12–3.14).

| Command | What it covers |
|---|---|
| `pytest -q` | Unit, integration and scripted-playthrough tests. |
| `pytest -q --cov=game --cov-report=term-missing` | Coverage. Non-rendering modules sit near 94%, against a 70% target enforced by `tools/coverage_gate.py`. |
| `python tools/visual.py` | Compares the title, gameplay and pause frames against the committed goldens. `--update` regenerates them. |
| `python tools/profile.py --check` | Frame time with all 35 monsters awake. Prints `WARN` if the average exceeds 8 ms without failing the build. |

The regression tests cover four things in particular:

- **Asset integrity.** Every path in `data/*.toml` resolves, every leaf animation
  folder has a frame, every object id used by a map has a graphic, every spawn marker
  names a known monster, map layers match their `area.toml` size, and every shipped
  filename is lowercase.
- **Scripted playthroughs.** Killing a monster grants EXP, dying opens the game-over
  screen, pause freezes the world, save/reload restores the same state, and walking
  through a transition changes area.
- **Determinism.** Two runs with `--seed 7` build the same world; a different seed
  builds a different one.
- **Failure paths.** A missing or unreadable asset raises `AssetError` naming the
  path, a dead audio device goes silent, and a controller that disappears mid-frame
  is dropped instead of crashing.

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, conventions and the review checklist.

---

## Contributing

1. Read [CONTRIBUTING.md](CONTRIBUTING.md) for setup, conventions and task IDs.
2. Fork the repository and create a feature branch.
3. Install the development dependencies and keep the checks green:
   `ruff check . && ruff format --check .`, `mypy src` and `pytest -q`.
4. Keep the game runnable after every change.
5. Open a pull request using the template, describing what changed and how you tested it.

---

## Credits & License

- **Engine:** [pygame-ce](https://pyga.me/)
- **Art and music:** Ninja Adventure Asset Pack by Pixel-boy and AAA, CC0
- **Font:** Wingtip Pixel by SpritePilot, CC0
- **Tutorial basis:** the project began from Clear Code's *"Creating a Zelda style
  game in Python"* tutorial, CC0

"Zelda" is a trademark of Nintendo. This is an unaffiliated, original game. The word
appears only as the name of the tutorial the project started from.

**License:** the code is released under the [MIT License](LICENSE). Third-party assets
keep their own licenses. See [CREDITS.md](CREDITS.md) for the full provenance and
licensing audit.
