# PyGame Zelda-Type Game

[![CI](https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame/actions/workflows/ci.yml/badge.svg)](https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame/actions/workflows/ci.yml)

A top-down, Zelda-style action-adventure prototype built with Python and [pygame-ce](https://pyga.me/).
You explore a hand-built overworld drawn in Tiled, walk behind and in front of trees with depth sorting, and swing five different weapons.

> **Status: early prototype.** The overworld, player movement, collision and weapon visuals work.
> Enemies, health and damage, magic, UI, audio and menus are **not implemented yet**, though the art and sound assets for them are already in the repo.
> See [Roadmap](#roadmap) and the full plan in [`.agents/PLAN.md`](.agents/PLAN.md).

---

## Table of Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Running the Game](#running-the-game)
- [Controls](#controls)
- [Weapons](#weapons)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [Map Data](#map-data)
- [Assets](#assets)
- [Configuration](#configuration)
- [Known Issues & Limitations](#known-issues--limitations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [Credits & License](#credits--license)

---

## Features

### Implemented

| Feature | Details |
|---|---|
| **Overworld map** | A 57 × 50 tile world (3648 × 3200 px at 64 px tiles), built from Tiled CSV layers on top of a pre-rendered ground image. |
| **Y-sorted camera** | The camera stays centred on the player. Sprites are drawn in order of their vertical position, so the player appears behind objects above them and in front of objects below them. |
| **Player movement** | 8-directional movement at 300 px/s (keyboard or gamepad). Diagonal speed is normalised, and motion does not depend on the frame rate. |
| **Collision** | Axis-separated hitbox collision against invisible boundary tiles and solid objects. Tree objects (IDs 2–7) use a narrow trunk hitbox so the player can walk behind the canopy. |
| **Animation state machine** | 12 animation states (`up/down/left/right` × `move/idle/attack`) are picked automatically from movement and attack state. |
| **Weapons** | Five weapons (sword, lance, axe, rapier, sai) with per-direction sprites that are placed relative to the player during an attack. |
| **Weapon switching** | Cycle weapons with a 200 ms switch cooldown. |
| **Randomised grass** | Grass tiles pick one of three random variants each time the game starts. |
| **Debug overlay** | `debug()` helper that draws any value on-screen (currently shows the player's animation state). |

### Not yet implemented (assets already present)

- Enemies: four monster types (`bamboo`, `raccoon`, `spirit`, `squid`) with idle, move and attack animations. Spawn points already exist in `map_Entities.csv`.
- Combat damage: each weapon has `damage` and `cooldown_ms` in `data/weapons.toml`, but the game doesn't use them yet.
- Magic: flame and heal particle animations exist. Pressing Left Ctrl only prints `magic` to the console.
- Particles: leaf, smoke, slash, claw, sparkle, thunder, nova, aura and more.
- UI: health and energy bars, weapon and magic selection boxes (the `joystix.ttf` pixel font is included).
- Audio: background music (`main.ogg`) and SFX for sword, hit, death, heal, fire, claw, slash and fireball.

---

## Requirements

- **Python 3.11 or newer.** CI tests 3.12, 3.13 and 3.14.
- **pygame-ce 2.5+** (`pygame-ce>=2.5,<3`). Upstream `pygame` has no prebuilt wheel for Python 3.14, so this project standardises on pygame-ce, a drop-in replacement (`import pygame` works unchanged).

---

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame.git
cd PyGame-ZeldaTypeGame

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 3. Install the game and the development tools
pip install -e ".[dev]"
pre-commit install    # optional: run lint checks on every commit
```

---

## Running the Game

The game can be launched from any working directory once the package is installed. Asset paths are resolved from the repository root (`src/game/paths.py`), not from the current directory.

```bash
python -m game
# or, after installation, the console script:
game
```

The game opens a 1280 × 720 window and caps the frame rate at 60 FPS. Movement is in pixels per second, so a lower frame rate slows the picture without slowing the player.

---

## Controls

| Action | Keyboard | Gamepad | Notes |
|---|---|---|---|
| Move | `W` `A` `S` `D` or Arrow keys | Left stick or D-pad | Diagonal movement is normalised. Up wins over down, and a horizontal direction wins over a vertical one. |
| Attack | `Space` | A | Swings the current weapon once per press. Duration depends on the weapon (450–800 ms). You can't move during an attack. |
| Switch weapon | `Q` | Left bumper | Cycles sword → lance → axe → rapier → sai. 200 ms cooldown. Not available mid-attack. |
| Switch magic | `E` | Right bumper | Binding exists. Magic itself is still a placeholder. |
| Magic | `Left Ctrl` | X | *Placeholder:* plays the attack pose and prints `magic` to the console. |
| Interact | `F` | — | Binding exists for a later dialogue system. |
| Toggle debug overlay | `F3` | — | Shows the player's animation state in the top-left corner. Off by default. |
| Quit | `Esc` or close the window | Start | `Esc` and Start quit immediately until the pause menu arrives (see roadmap). |

---

## Weapons

Defined in `data/weapons.toml`. Each weapon folder in `assets/graphics/weapons/<name>/` contains `up.png`, `down.png`, `left.png`, `right.png` (attack sprites) and `full.png` (an icon for the future UI). The sprites are loaded once by `AssetManager`.

Attack duration is `400 ms + cooldown`. The `damage` value isn't used yet because there are no targets.

| Weapon | Cooldown (ms) | Attack duration (ms) | Damage | Status |
|---|---|---|---|
| Sword | 100 | 500 | 15 | Visual only |
| Lance | 400 | 800 | 30 | Visual only |
| Axe | 300 | 700 | 20 | Visual only |
| Rapier | 50 | 450 | 8 | Visual only |
| Sai | 80 | 480 | 10 | Visual only |

---

## Project Structure

```
PyGame-ZeldaTypeGame/
├── src/game/                 # Importable package (`python -m game`)
│   ├── __main__.py           # Console entry point
│   ├── app.py                # Window, clock, main loop, scene stack
│   ├── config.py             # Resolution, FPS, tile size, layers, colours
│   ├── paths.py              # Working-directory-independent asset paths (PyInstaller-aware)
│   ├── assets.py             # Cached images, animations, sounds and fonts
│   ├── data.py               # Loads data/*.toml into frozen dataclasses
│   ├── input.py              # Keyboard and gamepad actions
│   ├── timers.py             # Cooldown with an injectable clock
│   ├── debug.py              # On-screen debug text (lazy font)
│   ├── scenes/               # Scene base, stack, and GameplayScene
│   ├── world/                # TileMap, camera, level, spawn lookup
│   └── entities/             # Entity, Player, Tile, Weapon
├── data/                     # player.toml, weapons.toml, objects.toml, keybinds.toml
├── assets/
│   ├── graphics/             # Art (player, weapons, objects, grass, tilemap, monsters, particles, ui)
│   ├── audio/                # Music and sound effects — unused
│   ├── maps/                 # Tiled CSV exports (57 columns × 50 rows each)
│   └── fonts/joystix.ttf     # Pixel font — unused, and **not licensed for bundling**
├── tests/                    # Headless pytest suite
├── tools/screenshot.py       # Render a frame to PNG for before/after comparisons
├── pyproject.toml            # Package metadata, pygame-ce, ruff, mypy, pytest
├── .github/workflows/ci.yml  # CI: 3 OSes × Python 3.12–3.14, plus mypy
├── CREDITS.md                # Asset provenance and licensing audit
├── LICENSE                   # MIT (code)
├── .agents/PLAN.md           # Roadmap to a polished, production-ready release
└── README.md
```

---

## How It Works

### Game loop (`app.py`)
`App` initialises Pygame, creates the window and pushes a `GameplayScene`. Each frame it ticks the clock, handles events, samples input, updates the scene stack and draws. The simulated step is `min(elapsed_seconds, 0.05)`.

### Level (`world/level.py`)
`TileMap` loads all six CSV layers and checks that each one is 57 × 50. The level builds sprites from three of them:

- floor blocks → invisible `Tile` in `obstacles`
- grass → visible `Tile` (also kept in `attackables` for later combat) with a random grass image
- objects → visible **and** solid `Tile`, with the image chosen by Tiled tile ID

Floor and Details are validated and then ignored; the ground picture is the pre-rendered `ground.png`. The `Player` is spawned from the `394` marker in `map_Entities.csv` (tile 33, 21 → pixel `(2112, 1344)`), falling back to the map centre if the marker is missing. `Level` passes `create_attack` / `destroy_attack` callbacks to the player so the player can spawn and remove `Weapon` sprites without knowing about sprite groups.

### Camera and depth (`YSortCameraGroup`)
A custom `pygame.sprite.Group` that:
1. Computes an offset that centres the player on screen.
2. Blits the large pre-rendered `ground.png` at that offset.
3. Draws every sprite sorted by `rect.centery`, giving a top-down depth illusion.

### Player (`entities/player.py`)
Each frame: read input → expire cooldowns → choose the action → animate → move.
- **Facing** is `UP`, `DOWN`, `LEFT` or `RIGHT`. **Action** is `IDLE`, `MOVE` or `ATTACK`. The animation folder is the facing name while moving (`right`) and `{facing}_idle` / `{facing}_attack` otherwise.
- **Movement** keeps a float position. The hitbox (the sprite rect shrunk by 26 px vertically) is derived from it and moved one axis at a time. Speed is 300 px/s.
- **Input** asks for actions such as `ATTACK`, never for a raw key. Attack, magic and weapon switch happen once per press. Held directions keep the player moving.
- **Cooldowns** are `Cooldown` objects. Attack duration is `attack_ms + weapon cooldown_ms` (450–800 ms depending on the weapon).

### Tiles (`entities/tile.py`)
`Tile` stores a `sprite_type` (`invisible`, `grass` or `object`). Objects are shifted up one tile so they stand on their grid cell. Hitbox rules come from `data/objects.toml`: the default shrinks the rect by 10 px vertically, and object ids 2–7 use a trunk-only box.

---

## Map Data

The world was designed in [Tiled](https://www.mapeditor.org/) and exported as one CSV per layer. `-1` means an empty cell. All layers are 57 × 50 tiles.

| Layer | Values | Used? |
|---|---|---|
| `FloorBlocks` | `395` = solid | ✅ collision |
| `Grass` | `8`, `9`, `10` | ✅ any non-empty value spawns a random grass sprite |
| `Objects` | `0`–`20` | ✅ maps directly to `assets/graphics/objects/<id>.png` |
| `Entities` | `390`–`393` = enemy spawns (35 total), `394` = player spawn | ✅ player spawn; ❌ enemy spawns (planned) |
| `Floor` / `Details` | Tileset indices | ❌ visual floor comes from pre-rendered `ground.png` |

> **Object image ordering:** `import_folder()` sorts filenames in natural order (`0, 01, 02 … 20`), so list position matches the numeric Tiled ID. It loads only `.png` files directly inside the folder (not subfolders). **Keep this naming scheme** if you add objects, or IDs will map to the wrong images.

---

## Assets

| Folder | Contents | Used in code |
|---|---|---|
| `assets/graphics/player` | 12 animation sets | ✅ |
| `assets/graphics/weapons` | 5 weapons × 5 sprites | ✅ |
| `assets/graphics/objects` | 21 world objects | ✅ |
| `assets/graphics/grass` | 3 variants | ✅ |
| `assets/graphics/tilemap/ground.png` | Full map background | ✅ |
| `assets/graphics/monsters` | 4 enemies × 3 animations | ❌ |
| `assets/graphics/particles` | ~20 effects | ❌ |
| `assets/fonts/joystix.ttf` | Pixel font | ❌ |
| `assets/audio/` | 1 music track, 8 SFX | ❌ |

---

## Configuration

Engine constants live in `src/game/config.py`. Content lives in `data/`:

| Setting | Default | Where |
|---|---|---|
| `WIDTH`, `HEIGHT` | `1280`, `720` | `config.py` — window size in pixels |
| `FPS` | `60` | `config.py` — frame-rate cap. Movement stays at 300 px/s if the cap changes |
| `TILESIZE` | `64` | `config.py` — tile size in pixels. Must match the map and art |
| `speed_px_s` | `300` | `data/player.toml` |
| `attack_ms`, `anim_fps`, `switch_ms` | `400`, `9`, `200` | `data/player.toml` |
| `spawn_id` | `394` | `data/player.toml` — Tiled entity id of the player spawn |
| weapons | see [Weapons](#weapons) | `data/weapons.toml` |
| object hitboxes | trunk for ids 2–7 | `data/objects.toml` |
| key bindings | see [Controls](#controls) | `data/keybinds.toml` |

---

## Known Issues & Limitations

1. **No damage yet.** Weapon `damage` values exist but nothing reads them, because there are no enemies or destructibles.
2. **Camera isn't clamped** to the map edges, so black space appears when you walk near the world border.
3. **No pause menu or title screen.** `Esc` and Start quit immediately; this is temporary until the pause menu is built.
4. **Magic is a placeholder** that prints `magic` to the console.
5. **`joystix.ttf` is not licensed for bundling in a game.** It is unused today and must be replaced before the HUD is built (see [CREDITS.md](CREDITS.md)).
6. **`Zelda.jpg` has an unknown license** and is no longer used. It will be deleted in the rebrand.

---

## Roadmap

The full, phased plan to take this prototype to a polished, production-ready game is in **[`.agents/PLAN.md`](.agents/PLAN.md)**. In short:

1. **Foundation:** dependency manifest, run-from-anywhere asset paths, linting, CI smoke tests, quick bug fixes.
2. **Architecture:** package layout, asset cache, scene stack, delta-time movement, action-based input and a shared `Entity` base class. Done in Phase 1.
3. **Core gameplay:** player stats, enemies and AI, damage with knockback and invincibility frames, destructible grass, magic, particles, UI, audio, upgrade menu.
4. **Content & identity:** original title and branding, map entity spawns, save/load, more areas.
5. **Polish & UX:** title, pause and settings menus, camera clamping, screen scaling and fullscreen, game feel, accessibility.
6. **Quality:** automated tests, profiling and performance budgets, logging and crash reports.
7. **Release:** packaged desktop builds (PyInstaller), optional web build (pygbag), versioning, licensing, itch.io distribution.

---

## Contributing

This is a personal learning project, but suggestions are welcome:

1. Fork the repo and create a feature branch.
2. Install the development tools (`pip install -e ".[dev]"`) and keep the checks green: `ruff check . && ruff format --check .`, `mypy src` and `pytest -q`.
3. Keep the game runnable after every change (`python -m game`).
4. Open a pull request describing what changed and how you tested it.

---

## Credits & License

- **Engine:** [pygame-ce](https://pyga.me/)
- **Map editor:** [Tiled](https://www.mapeditor.org/)
- **Tutorial basis:** the project structure follows Clear Code's *"Creating a Zelda style game in Python"* Pygame tutorial, and the art and audio assets come from that tutorial's bundle (Ninja Adventure Asset Pack by Pixel-boy and AAA, CC0).
- *"Zelda"* is a trademark of Nintendo. This is an unaffiliated fan/learning project. "Zelda-type" describes the genre only.

**License:** the code is released under the [MIT License](LICENSE). Third-party assets keep their own licenses; see [CREDITS.md](CREDITS.md) for the full provenance and licensing audit, including two assets flagged as not redistributable (`joystix.ttf`, `Zelda.jpg`).
