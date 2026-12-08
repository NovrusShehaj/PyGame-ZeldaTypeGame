"""Load every CSV map layer and expose the cells the level turns into sprites."""

from csv import reader
from dataclasses import dataclass
from pathlib import Path

from game.config import MAP_COLS, MAP_ROWS, TILESIZE
from game.data import DataError

LAYER_FILES = {
    "floor_blocks": "map_FloorBlocks.csv",
    "grass": "map_Grass.csv",
    "objects": "map_Objects.csv",
    "entities": "map_Entities.csv",
    "floor": "map_Floor.csv",
    "details": "map_Details.csv",
}


def import_csv_layout(path: str | Path) -> list[list[str]]:
    """Read a Tiled CSV layer. ``-1`` means an empty cell."""
    with Path(path).open(encoding="utf-8", newline="") as level_map:
        return [list(row) for row in reader(level_map, delimiter=",")]


@dataclass(frozen=True)
class MapCell:
    """One non-empty cell of a map layer."""

    col: int
    row: int
    tile_id: int

    @property
    def pixel(self) -> tuple[int, int]:
        """Top-left pixel of this cell."""
        return self.col * TILESIZE, self.row * TILESIZE


@dataclass(frozen=True)
class Spawn:
    """A marker on the Entities layer."""

    tile_id: int
    col: int
    row: int

    @property
    def pixel(self) -> tuple[int, int]:
        """Top-left pixel of the spawn cell."""
        return self.col * TILESIZE, self.row * TILESIZE


class TileMap:
    """All six CSV layers for one map.

    Every layer must be ``MAP_COLS`` by ``MAP_ROWS``. Floor and Details are
    loaded so a bad export fails at startup; the level still draws the
    pre-rendered ground instead of those layers.
    """

    def __init__(self, map_dir: str | Path) -> None:
        root = Path(map_dir)
        self.layers: dict[str, list[list[str]]] = {}
        for name, filename in LAYER_FILES.items():
            path = root / filename
            if not path.is_file():
                raise DataError(f"Missing map layer: {path}")
            layout = import_csv_layout(path)
            self._validate(layout, filename)
            self.layers[name] = layout

    @property
    def solid_tiles(self) -> tuple[MapCell, ...]:
        """Boundary cells the player cannot walk through."""
        return self._cells("floor_blocks")

    @property
    def grass_tiles(self) -> tuple[MapCell, ...]:
        """Grass cells. The tile id is ignored; the level picks a random sprite."""
        return self._cells("grass")

    @property
    def objects(self) -> tuple[MapCell, ...]:
        """Object cells. ``tile_id`` selects the image and the hitbox rule."""
        return self._cells("objects")

    @property
    def spawns(self) -> tuple[Spawn, ...]:
        """Every marker on the Entities layer."""
        found: list[Spawn] = []
        for row_index, row in enumerate(self.layers["entities"]):
            for col_index, col in enumerate(row):
                if col != "-1":
                    found.append(Spawn(int(col), col_index, row_index))
        return tuple(found)

    def _cells(self, layer: str) -> tuple[MapCell, ...]:
        cells: list[MapCell] = []
        for row_index, row in enumerate(self.layers[layer]):
            for col_index, col in enumerate(row):
                if col != "-1":
                    cells.append(MapCell(col_index, row_index, int(col)))
        return tuple(cells)

    def _validate(self, layout: list[list[str]], filename: str) -> None:
        if len(layout) != MAP_ROWS or any(len(row) != MAP_COLS for row in layout):
            raise DataError(
                f"{filename} must be {MAP_COLS} columns by {MAP_ROWS} rows, "
                f"got {len(layout[0]) if layout else 0} by {len(layout)}"
            )
