# ADR 0001: Map format

| | |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-12-08 |
| **Task** | `P3-05` |

## Context

The overworld is authored in [Tiled](https://www.mapeditor.org/) and exported as one CSV
file per layer. `TileMap` loaded six layers for every map and required each to be exactly
57 columns by 50 rows, because the window, the camera and the spawn finder all assumed a
single map of that size.

Phase 3 needs several areas of different sizes, with transitions between them. The plan
offered two routes: switch to Tiled's native TMX format through `pytmx`, or keep CSV and
add a sidecar file for everything the CSV layers cannot express.

## Decision

**Keep Tiled CSV layers and describe each area in a TOML sidecar.** Each area is a folder
under `assets/maps/<area-id>/` holding:

| File | Required | Purpose |
|---|---|---|
| `area.toml` | yes | Size, display name, ground image, spawn points, transitions, doors and NPCs |
| `map_floorblocks.csv` | yes | Solid cells |
| `map_objects.csv` | yes | Object cells (ID selects the image and hitbox rule) |
| `map_grass.csv` | no | Cuttable grass |
| `map_entities.csv` | no | Enemy spawn markers |
| `map_floor.csv`, `map_details.csv` | no | Authoring source only. Not read at runtime |

`TileMap` validates every layer it loads against the size declared in `area.toml`, so an
area can be any size.

## Why not TMX

- **No new runtime dependency.** `pytmx` would be the first non-pygame dependency, and it
  has to be bundled into the PyInstaller builds in Phase 6.
- **The CSV pipeline already works** and the overworld is already in that format. Switching
  would mean converting the existing map with no behaviour to show for it.
- **TMX's main advantage is object layers with properties.** A TOML sidecar gives the same
  typed data (transitions, doors, NPCs) with validation at startup through the existing
  `data.py` loaders, instead of untyped TMX properties.
- **CSV diffs are readable** in pull requests. A TMX file is a large XML or base64 blob.

TMX remains an option later if maps need features the sidecar cannot express, such as
polygon collision or tile animations.

## Floor and Details layers

The overworld's `map_floor.csv` is the source data for the pre-rendered
`ground.png` (116 distinct tile IDs), and `map_details.csv` is 96% empty cells. Neither is
read at runtime: the level blits the ground image directly.

Both layers are therefore **retired from runtime**. They are optional per area and kept in
the overworld folder as authoring source. New areas ship a ground image generated from the
`floor.png` tileset by `tools/build_ground.py`, so the art stays CC0 and reproducible.

## Consequences

- An area's size lives in one place (`area.toml`) and is validated against every layer.
- Transitions, doors and NPCs are data, not code, and are checked when the game starts.
- Adding an area means adding a folder; no engine change is needed.
- The overworld's `map_floor.csv` and `map_details.csv` are no longer loaded. A bad export
  of either will not be caught at startup, which is acceptable because nothing reads them.

## Update (P5-02, 2026-12-09)

Every shipped file under `assets/` and `data/` is now lowercase (`map_floorblocks.csv`
and friends), enforced by an asset-integrity test. Lowercase names avoid case-mismatch
bugs when archives or Windows move files between machines.
