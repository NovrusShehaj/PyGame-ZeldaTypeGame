"""Build a pre-rendered ground image for an area from the ``floor.png`` tileset.

The overworld ships a hand-painted ``ground.png``. New areas are generated here so
their art is reproducible and stays inside the CC0 Ninja Adventure tileset.

Usage: python tools/build_ground.py <area-id> [--wall ID] [--floor ID]
Writes ``assets/maps/<area-id>/ground.png`` at ``cols * 64`` by ``rows * 64``.
"""

import argparse
import os
import sys
import tomllib
from pathlib import Path

# The tool only blits; it never opens a window, so render into a dummy display.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pygame  # noqa: E402

TILE = 64
FLOOR_TILESET = ROOT / "assets" / "graphics" / "tilemap" / "floor.png"

# Dark mossy stone for the outer wall, worn pale stone for the floor.
DEFAULT_WALL = 371
DEFAULT_FLOOR = 499


def tile_at(tileset: pygame.Surface, tile_id: int) -> pygame.Surface:
    """Return the 64 x 64 tile with Tiled id ``tile_id`` (row-major from the top left)."""
    per_row = tileset.get_width() // TILE
    x = (tile_id % per_row) * TILE
    y = (tile_id // per_row) * TILE
    if y + TILE > tileset.get_height():
        raise ValueError(f"tile id {tile_id} is outside {FLOOR_TILESET.name}")
    return tileset.subsurface((x, y, TILE, TILE))


def build(area_dir: Path, wall: int, floor: int) -> pygame.Surface:
    """Return a ground image: a one-tile wall ring around a floor."""
    with (area_dir / "area.toml").open("rb") as handle:
        area = tomllib.load(handle)
    cols, rows = int(area["cols"]), int(area["rows"])
    tileset = pygame.image.load(FLOOR_TILESET).convert_alpha()
    ground = pygame.Surface((cols * TILE, rows * TILE))
    ground.fill((0, 0, 0))
    for row in range(rows):
        for col in range(cols):
            edge = col in (0, cols - 1) or row in (0, rows - 1)
            ground.blit(tile_at(tileset, wall if edge else floor), (col * TILE, row * TILE))
    return ground


def main() -> None:
    """Parse arguments and write the ground image."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("area", help="area id under assets/maps")
    parser.add_argument("--wall", type=int, default=DEFAULT_WALL, help="wall tile id")
    parser.add_argument("--floor", type=int, default=DEFAULT_FLOOR, help="floor tile id")
    args = parser.parse_args()

    pygame.init()
    try:
        pygame.display.set_mode((1, 1))
        area_dir = ROOT / "assets" / "maps" / args.area
        if not (area_dir / "area.toml").is_file():
            raise SystemExit(f"no area.toml in {area_dir}")
        out = area_dir / "ground.png"
        pygame.image.save(build(area_dir, args.wall, args.floor), out)
        print(f"wrote {out}")
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
