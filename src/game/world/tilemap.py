"""Load one area's CSV layers and expose the cells the level turns into sprites."""

from csv import reader
from dataclasses import dataclass
from pathlib import Path

from game.config import TILESIZE
from game.data import DataError
from game.world.area import Area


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
    """The CSV layers of one ``Area``.

    ``floor_blocks`` and ``objects`` are required; ``grass`` and ``entities`` are
    optional and read as empty when absent. Every layer must match the area's size.
    The overworld's ``map_floor.csv`` and ``map_details.csv`` are authoring source and
    are not loaded (see ``docs/adr/0001-map-format.md``).
    """

    def __init__(self, area: Area, tilesize: int) -> None:
        self.area = area
        self.layers: dict[str, list[list[str]]] = {}
        for name, path in area.layer_paths.items():
            layout = import_csv_layout(path)
            self._validate(layout, path, area.cols, area.rows)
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
        for row_index, row in enumerate(self.layers.get("entities", [])):
            for col_index, col in enumerate(row):
                if col != "-1":
                    found.append(Spawn(int(col), col_index, row_index))
        return tuple(found)

    def _cells(self, layer: str) -> tuple[MapCell, ...]:
        cells: list[MapCell] = []
        for row_index, row in enumerate(self.layers.get(layer, [])):
            for col_index, col in enumerate(row):
                if col != "-1":
                    cells.append(MapCell(col_index, row_index, int(col)))
        return tuple(cells)

    def _validate(self, layout: list[list[str]], path: Path, cols: int, rows: int) -> None:
        if len(layout) != rows or any(len(row) != cols for row in layout):
            raise DataError(
                f"{path.name} must be {cols} columns by {rows} rows, "
                f"got {len(layout[0]) if layout else 0} by {len(layout)}"
            )
