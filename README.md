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
| **Player movement** | 8-directional movement (arrow keys or WASD) with diagonal speed normalised. |
| **Collision** | Axis-separated hitbox collision against invisible boundary tiles and solid objects. Tree objects (IDs 2–7) use a narrow trunk hitbox so the player can walk behind the canopy. |
| **Animation state machine** | 12 animation states (`up/down/left/right` × `move/idle/attack`) are picked automatically from movement and attack state. |
| **Weapons** | Five weapons (sword, lance, axe, rapier, sai) with per-direction sprites that are placed relative to the player during an attack. |
| **Weapon switching** | Cycle weapons with a 200 ms switch cooldown. |
| **Randomised grass** | Grass tiles pick one of three random variants each time the game starts. |
| **Debug overlay** | `debug()` helper that draws any value on-screen (currently shows the player's animation state). |

### Not yet implemented (assets already present)

- Enemies: four monster types (`bamboo`, `raccoon`, `spirit`, `squid`) with idle, move and attack animations. Spawn points already exist in `map_Entities.csv`.
- Combat damage: each weapon has `damage` and `cooldown` stats in `settings.py`, but the game doesn't use them yet.
- Magic: flame and heal particle animations exist. Pressing Left Ctrl only prints `magic` to the console.
- Particles: leaf, smoke, slash, claw, sparkle, thunder, nova, aura and more.
- UI: health and energy bars, weapon and magic selection boxes (the `joystix.ttf` pixel font is included).
- Audio: background music (`main.ogg`) and SFX for sword, hit, death, heal, fire, claw, slash and fireball.

---

## Requirements

- **Python 3.12, 3.13 or 3.14**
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

# 3. Install dependencies
pip install -r requirements.txt

# For development (tests, linting, pre-commit)
pip install -r requirements-dev.txt
pre-commit install    # optional: run lint checks on every commit
```

---

## Running the Game

The game can be launched from any working directory. Asset paths are resolved from the repository root (`code/paths.py`), not from the current directory.

```bash
python code/main.py        # from the repository root
# or
cd code && python main.py
```

The game opens a 1280 × 720 window and runs at 60 FPS.

---

## Controls

| Action | Keys | Notes |
|---|---|---|
| Move | `W` `A` `S` `D` or Arrow keys | Diagonal movement is normalised. |
| Attack | `Space` | Swings the current weapon once per press. Duration depends on the weapon (450–800 ms). You can't move during an attack. |
| Switch weapon | `Q` | Cycles sword → lance → axe → rapier → sai. 200 ms cooldown. Not available mid-attack. |
| Magic | `Left Ctrl` | *Placeholder:* plays the attack pose and prints `magic` to the console. |
| Toggle debug overlay | `F3` | Shows the player's animation state in the top-left corner. Off by default. |
| Quit | `Esc` or close the window | `Esc` quits immediately until the pause menu arrives (see roadmap). |

---

## Weapons

Defined in `code/settings.py` (`weapon_data`). Each weapon folder in `graphics/weapons/<name>/` contains `up.png`, `down.png`, `left.png`, `right.png` (attack sprites) and `full.png` (an icon for the future UI).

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
├── code/                     # All game source code
│   ├── main.py               # Entry point: window, icon, clock, main loop
│   ├── level.py              # Level (map building, spawn, attack lifecycle) + YSortCameraGroup
│   ├── player.py             # Player sprite: input, status, animation, movement, collision, cooldowns
│   ├── weapon.py             # Weapon sprite placed next to the player while attacking
│   ├── tile.py               # Static map tiles (boundary, grass, objects) and their hitboxes
│   ├── support.py            # Helpers: CSV layout loader, natural-sort image-folder loader, spawn finder
│   ├── settings.py           # Screen size, FPS, tile size, weapon stats
│   ├── paths.py              # Working-directory-independent asset paths (PyInstaller-aware)
│   └── debug.py              # On-screen debug text helper (lazy font)
├── map/                      # Tiled CSV exports (57 columns × 50 rows each)
│   ├── map_FloorBlocks.csv   # Invisible collision boundaries
│   ├── map_Grass.csv         # Grass placement
│   ├── map_Objects.csv       # Trees, rocks, statues, etc. (IDs → graphics/objects/<id>.png)
│   ├── map_Entities.csv      # Player and enemy spawn points (not yet used)
│   ├── map_Floor.csv         # Floor tile layer (source data for ground.png; not used at runtime)
│   └── map_Details.csv       # Detail tile layer (not used at runtime)
├── graphics/
│   ├── player/               # 12 animation folders (up/down/left/right × move/idle/attack)
│   ├── weapons/              # sword, lance, axe, rapier, sai (directional + icon sprites)
│   ├── objects/              # 21 world objects (0.png, 01.png … 20.png)
│   ├── grass/                # 3 grass variants
│   ├── tilemap/              # ground.png (full pre-rendered map), Floor.png, details.png tilesets
│   ├── monsters/             # bamboo, raccoon, spirit, squid (idle/move/attack) — unused
│   ├── particles/            # ~20 particle/effect animations — unused
│   ├── font/joystix.ttf      # Pixel font — unused, and **not licensed for bundling** (see CREDITS.md)
│   └── ui/icon.png           # 32 × 32 window icon
├── audio/                    # Music (main.ogg) and sound effects — unused
├── tests/                    # Headless pytest suite (smoke test + unit tests)
├── tools/screenshot.py       # Render a frame to PNG for before/after comparisons
├── requirements.txt          # Runtime dependency (pygame-ce)
├── requirements-dev.txt      # pytest, ruff, mypy, pre-commit
├── ruff.toml                 # Lint and format rules
├── pytest.ini                # Test discovery and path config
├── .pre-commit-config.yaml   # pre-commit hooks
├── .github/workflows/ci.yml  # CI: 3 OSes × Python 3.12–3.14
├── CREDITS.md                # Asset provenance and licensing audit
├── LICENSE                   # MIT (code)
├── .agents/PLAN.md           # Roadmap to a polished, production-ready release
└── README.md
```

---

## How It Works

### Game loop (`main.py`)
`Game` initialises Pygame, creates the window and a `Level`, then loops forever. Each frame it handles the quit event, clears the screen, runs the level, flips the display and caps the frame rate at 60 FPS.

### Level (`level.py`)
`Level.create_map()` loads three CSV layers and builds sprites from them:

- `boundary` → invisible `Tile` in `obstacle_sprites` only
- `grass` → visible `Tile` with a random grass image
- `object` → visible **and** solid `Tile`, with the image chosen by Tiled tile ID

The `Player` is spawned from the `394` marker in `map_Entities.csv` (tile 33, 21 → pixel `(2112, 1344)`), falling back to the map centre if the marker is missing. `Level` also owns the current attack. It passes `create_attack` / `destroy_attack` callbacks to the player so the player can spawn and remove `Weapon` sprites without knowing about sprite groups.

### Camera and depth (`YSortCameraGroup`)
A custom `pygame.sprite.Group` that:
1. Computes an offset that centres the player on screen.
2. Blits the large pre-rendered `ground.png` at that offset.
3. Draws every sprite sorted by `rect.centery`, giving a top-down depth illusion.

### Player (`player.py`)
Each frame: `input()` → `cooldowns()` → `get_status()` → `animate()` → `move()`.
- **Status** is a string such as `down`, `left_idle` or `up_attack`. It is also the key into the animation dictionary.
- **Movement** moves a separate `hitbox` (the sprite rect shrunk by 26 px vertically) one axis at a time, resolving collisions per axis. The image rect then follows the hitbox.
- **Input** is edge-triggered for attack, magic and weapon switch: a key acts once per press, not continuously while held. Movement is level-triggered (held keys keep moving).
- **Cooldowns** use `pygame.time.get_ticks()` timestamps. Attack duration is `attack_cooldown + weapon cooldown` (450–800 ms depending on the weapon).

### Tiles (`tile.py`)
`Tile` stores a `sprite_type` (`invisible`, `grass` or `object`). Objects are 128 px tall, so they're shifted up one tile to stand on their grid cell. Hitboxes are the rect shrunk by 10 px, except tree objects (IDs 2–7), which get a small trunk-only hitbox.

---

## Map Data

The world was designed in [Tiled](https://www.mapeditor.org/) and exported as one CSV per layer. `-1` means an empty cell. All layers are 57 × 50 tiles.

| Layer | Values | Used? |
|---|---|---|
| `FloorBlocks` | `395` = solid | ✅ collision |
| `Grass` | `8`, `9`, `10` | ✅ any non-empty value spawns a random grass sprite |
| `Objects` | `0`–`20` | ✅ maps directly to `graphics/objects/<id>.png` |
| `Entities` | `390`–`393` = enemy spawns (35 total), `394` = player spawn | ✅ player spawn; ❌ enemy spawns (planned) |
| `Floor` / `Details` | Tileset indices | ❌ visual floor comes from pre-rendered `ground.png` |

> **Object image ordering:** `import_folder()` sorts filenames in natural order (`0, 01, 02 … 20`), so list position matches the numeric Tiled ID. It loads only `.png` files directly inside the folder (not subfolders). **Keep this naming scheme** if you add objects, or IDs will map to the wrong images.

---

## Assets

| Folder | Contents | Used in code |
|---|---|---|
| `graphics/player` | 12 animation sets | ✅ |
| `graphics/weapons` | 5 weapons × 5 sprites | ✅ |
| `graphics/objects` | 21 world objects | ✅ |
| `graphics/grass` | 3 variants | ✅ |
| `graphics/tilemap/ground.png` | Full map background | ✅ |
| `graphics/monsters` | 4 enemies × 3 animations | ❌ |
| `graphics/particles` | ~20 effects | ❌ |
| `graphics/font/joystix.ttf` | Pixel font | ❌ |
| `audio/` | 1 music track, 8 SFX | ❌ |

---

## Configuration

Edit `code/settings.py`:

| Setting | Default | Meaning |
|---|---|---|
| `WIDTH`, `HEIGHT` | `1280`, `720` | Window size in pixels |
| `FPS` | `60` | Frame-rate cap. Movement speed is per frame, so changing this changes game speed |
| `TILESIZE` | `64` | Tile size in pixels. Must match the map and art |
| `PLAYER_SPAWN_ID` | `394` | Tiled entity ID used as the player spawn marker |
| `weapon_data` | see [Weapons](#weapons) | Weapon stats and icon paths |

Player tuning (`speed = 5`, `attack_cooldown = 400`, `animation_speed = 0.15`) currently lives in `Player.__init__` in `player.py`.

---

## Known Issues & Limitations

1. **No damage yet.** Weapon `damage` values exist but nothing reads them, because there are no enemies or destructibles.
2. **Frame-rate-dependent movement.** Speed is in pixels per frame, not per second, so the game slows down if the frame rate drops.
3. **Camera isn't clamped** to the map edges, so black space appears when you walk near the world border.
4. **No pause menu or title screen.** `Esc` quits immediately; this is temporary until the pause menu is built.
5. **Magic is a placeholder** that prints `magic` to the console.
6. **`joystix.ttf` is not licensed for bundling in a game.** It is unused today and must be replaced before the HUD is built (see [CREDITS.md](CREDITS.md)).
7. **`Zelda.jpg` has an unknown license** and is no longer used. It will be deleted in the rebrand.

---

## Roadmap

The full, phased plan to take this prototype to a polished, production-ready game is in **[`.agents/PLAN.md`](.agents/PLAN.md)**. In short:

1. **Foundation:** dependency manifest, run-from-anywhere asset paths, linting, CI smoke tests, quick bug fixes.
2. **Architecture:** package layout, asset cache, scene/state manager, delta-time movement, a shared `Entity` base class.
3. **Core gameplay:** player stats, enemies and AI, damage with knockback and invincibility frames, destructible grass, magic, particles, UI, audio, upgrade menu.
4. **Content & identity:** original title and branding, map entity spawns, save/load, more areas.
5. **Polish & UX:** title, pause and settings menus, camera clamping, screen scaling and fullscreen, game feel, accessibility.
6. **Quality:** automated tests, profiling and performance budgets, logging and crash reports.
7. **Release:** packaged desktop builds (PyInstaller), optional web build (pygbag), versioning, licensing, itch.io distribution.

---

## Contributing

This is a personal learning project, but suggestions are welcome:

1. Fork the repo and create a feature branch.
2. Install the development dependencies (`pip install -r requirements-dev.txt`) and keep the checks green: `ruff check . && ruff format --check .` and `pytest -q`.
3. Keep the game runnable after every change (`python code/main.py`).
4. Open a pull request describing what changed and how you tested it.

---

## Credits & License

- **Engine:** [pygame-ce](https://pyga.me/)
- **Map editor:** [Tiled](https://www.mapeditor.org/)
- **Tutorial basis:** the project structure follows Clear Code's *"Creating a Zelda style game in Python"* Pygame tutorial, and the art and audio assets come from that tutorial's bundle (Ninja Adventure Asset Pack by Pixel-boy and AAA, CC0).
- *"Zelda"* is a trademark of Nintendo. This is an unaffiliated fan/learning project. "Zelda-type" describes the genre only.

**License:** the code is released under the [MIT License](LICENSE). Third-party assets keep their own licenses; see [CREDITS.md](CREDITS.md) for the full provenance and licensing audit, including two assets flagged as not redistributable (`joystix.ttf`, `Zelda.jpg`).
