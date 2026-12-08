import re
from csv import reader
from pathlib import Path

import pygame


def import_csv_layout(path: str) -> list[list[str]]:
    terrain_map = []

    with open(path) as level_map:
        layout = reader(level_map, delimiter=",")
        for row in layout:
            terrain_map.append(list(row))
        return terrain_map


def _natural_key(path: Path) -> list[int | str]:
    return [
        int(token) if token.isdigit() else token.lower() for token in re.split(r"(\d+)", path.stem)
    ]


def import_folder(folder: str | Path) -> list[pygame.Surface]:
    """Load every PNG directly inside `folder` (non-recursive), in natural order."""
    files = sorted(
        (f for f in Path(folder).iterdir() if f.is_file() and f.suffix.lower() == ".png"),
        key=lambda f: (_natural_key(f), f.name),
    )
    return [pygame.image.load(f).convert_alpha() for f in files]


def find_spawn(layout: list[list[str]], tile_id: int, tilesize: int) -> tuple[int, int]:
    """Pixel position (top-left of the tile) of the first cell holding `tile_id`.

    Falls back to the centre tile of the map when the marker is missing.
    """
    for row_index, row in enumerate(layout):
        for col_index, col in enumerate(row):
            if col == str(tile_id):
                return col_index * tilesize, row_index * tilesize

    cols = len(layout[0]) if layout else 0
    rows = len(layout)
    return cols // 2 * tilesize, rows // 2 * tilesize
