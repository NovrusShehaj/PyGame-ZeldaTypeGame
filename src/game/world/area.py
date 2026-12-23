"""Areas: one map folder plus the ``area.toml`` sidecar that describes it.

See ``docs/adr/0001-map-format.md``. An area is a folder under ``assets/maps`` holding
Tiled CSV layers and a TOML file with its size, ground image, named spawn points,
transitions to other areas, doors and NPCs.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from game.paths import BASE_DIR

MAPS_DIR = BASE_DIR / "assets" / "maps"

_AREA_KEYS = {"id", "name", "cols", "rows", "ground", "spawns", "transitions", "doors", "npcs"}
_SPAWN_KEYS = {"tile"}
_TRANSITION_KEYS = {"rect", "to", "spawn"}
_DOOR_KEYS = {"rect", "to", "spawn", "requires"}
_NPC_KEYS = {"rect", "name", "dialogue"}
_RECT_KEYS = {"x", "y", "w", "h"}

# Layers every area must have. The others are optional (see the ADR).
REQUIRED_LAYERS = ("floor_blocks", "objects")
OPTIONAL_LAYERS = ("grass", "entities")


class AreaError(Exception):
    """Raised when an area folder or its ``area.toml`` is missing or malformed."""


@dataclass(frozen=True)
class TileRect:
    """A rectangle in tile coordinates."""

    x: int
    y: int
    w: int
    h: int

    def contains(self, col: int, row: int) -> bool:
        """True when the tile ``(col, row)`` lies inside the rectangle."""
        return self.x <= col < self.x + self.w and self.y <= row < self.y + self.h


@dataclass(frozen=True)
class Transition:
    """A tile rectangle that carries the player to ``spawn`` in the area ``to``."""

    rect: TileRect
    to: str
    spawn: str


@dataclass(frozen=True)
class Door:
    """A transition that only opens once every flag in ``requires`` is set."""

    rect: TileRect
    to: str
    spawn: str
    requires: tuple[str, ...]


@dataclass(frozen=True)
class Npc:
    """A character the player can talk to. ``rect`` is where the player must stand."""

    rect: TileRect
    name: str
    dialogue: str


@dataclass(frozen=True)
class Area:
    """One loaded area."""

    id: str
    name: str
    cols: int
    rows: int
    ground: str
    folder: Path
    spawns: dict[str, tuple[int, int]]
    transitions: tuple[Transition, ...]
    doors: tuple[Door, ...]
    npcs: tuple[Npc, ...]

    @property
    def layer_paths(self) -> dict[str, Path]:
        """Paths of the layer files this area ships, keyed by layer name."""
        return {
            name: self.folder / filename
            for name, filename in LAYER_FILENAMES.items()
            if (self.folder / filename).is_file()
        }


LAYER_FILENAMES = {
    "floor_blocks": "map_floorblocks.csv",
    "grass": "map_grass.csv",
    "objects": "map_objects.csv",
    "entities": "map_entities.csv",
}


def load_area(area_id: str, maps_dir: Path | None = None) -> Area:
    """Load ``<maps_dir>/<area_id>/area.toml`` and validate every reference.

    Raises ``AreaError`` for a missing folder, unknown keys, a bad size, a spawn or
    transition that points outside the map, or a missing ground image.
    """
    root = MAPS_DIR if maps_dir is None else maps_dir
    folder = root / area_id
    path = folder / "area.toml"
    if not path.is_file():
        raise AreaError(f"Missing area: {path}")
    with path.open("rb") as handle:
        try:
            table = tomllib.load(handle)
        except tomllib.TOMLDecodeError as error:
            raise AreaError(f"{path}: {error}") from error
    _check_keys(table, _AREA_KEYS, path)

    cols = _as_int(table.get("cols"), "cols", path)
    rows = _as_int(table.get("rows"), "rows", path)
    if cols <= 0 or rows <= 0:
        raise AreaError(f"{path}: cols and rows must be positive")

    for layer in REQUIRED_LAYERS:
        if not (folder / LAYER_FILENAMES[layer]).is_file():
            raise AreaError(f"Missing map layer: {folder / LAYER_FILENAMES[layer]}")

    ground = _as_str(table.get("ground"), "ground", path)
    ground_path = folder / ground
    if not ground_path.is_file():
        raise AreaError(f"Missing ground image: {ground_path}")

    spawns_raw = _as_table(table.get("spawns", {}), "spawns", path)
    spawns: dict[str, tuple[int, int]] = {}
    for name, value in spawns_raw.items():
        entry = _as_table(value, f"spawns.{name}", path)
        _check_keys(entry, _SPAWN_KEYS, path)
        tile = _as_tile(entry.get("tile"), f"spawns.{name}.tile", path)
        _check_inside(tile, cols, rows, f"spawns.{name}", path)
        spawns[name] = tile

    transitions = tuple(
        _load_transition(item, f"transitions[{index}]", cols, rows, path, root)
        for index, item in enumerate(table.get("transitions", []))
    )
    doors = tuple(
        _load_door(item, f"doors[{index}]", cols, rows, path, root)
        for index, item in enumerate(table.get("doors", []))
    )
    npcs = tuple(
        _load_npc(item, f"npcs[{index}]", cols, rows, path)
        for index, item in enumerate(table.get("npcs", []))
    )

    return Area(
        id=area_id,
        name=_as_str(table.get("name"), "name", path),
        cols=cols,
        rows=rows,
        ground=ground,
        folder=folder,
        spawns=spawns,
        transitions=transitions,
        doors=doors,
        npcs=npcs,
    )


def _load_transition(
    item: object, label: str, cols: int, rows: int, path: Path, root: Path
) -> Transition:
    table = _as_table(item, label, path)
    _check_keys(table, _TRANSITION_KEYS, path)
    rect = _load_rect(table.get("rect"), f"{label}.rect", cols, rows, path)
    to = _as_str(table.get("to"), f"{label}.to", path)
    return Transition(
        rect=rect,
        to=to,
        spawn=_as_spawn_name(table.get("spawn"), f"{label}.spawn", path, to, root),
    )


def _load_door(item: object, label: str, cols: int, rows: int, path: Path, root: Path) -> Door:
    table = _as_table(item, label, path)
    _check_keys(table, _DOOR_KEYS, path)
    rect = _load_rect(table.get("rect"), f"{label}.rect", cols, rows, path)
    requires = table.get("requires", [])
    if not isinstance(requires, list) or not all(isinstance(flag, str) for flag in requires):
        raise AreaError(f"{path}: {label}.requires must be a list of flag names")
    to = _as_str(table.get("to"), f"{label}.to", path)
    return Door(
        rect=rect,
        to=to,
        spawn=_as_spawn_name(table.get("spawn"), f"{label}.spawn", path, to, root),
        requires=tuple(requires),
    )


def _load_npc(item: object, label: str, cols: int, rows: int, path: Path) -> Npc:
    table = _as_table(item, label, path)
    _check_keys(table, _NPC_KEYS, path)
    rect = _load_rect(table.get("rect"), f"{label}.rect", cols, rows, path)
    return Npc(
        rect=rect,
        name=_as_str(table.get("name"), f"{label}.name", path),
        dialogue=_as_str(table.get("dialogue"), f"{label}.dialogue", path),
    )


def _load_rect(value: object, label: str, cols: int, rows: int, path: Path) -> TileRect:
    table = _as_table(value, label, path)
    _check_keys(table, _RECT_KEYS, path)
    rect = TileRect(
        x=_as_int(table.get("x"), f"{label}.x", path),
        y=_as_int(table.get("y"), f"{label}.y", path),
        w=_as_int(table.get("w"), f"{label}.w", path),
        h=_as_int(table.get("h"), f"{label}.h", path),
    )
    if rect.w <= 0 or rect.h <= 0:
        raise AreaError(f"{path}: {label} must have a positive size")
    if rect.x < 0 or rect.y < 0 or rect.x + rect.w > cols or rect.y + rect.h > rows:
        raise AreaError(f"{path}: {label} lies outside the {cols} by {rows} map")
    return rect


def _as_spawn_name(value: object, label: str, path: Path, area_id: str, root: Path) -> str:
    """Check that ``value`` names a spawn in the destination area ``area_id``.

    Only the destination's ``[spawns]`` table is read, so circular transitions
    between two areas cannot recurse.
    """
    name = _as_str(value, label, path)
    target = root / area_id / "area.toml"
    if not target.is_file():
        raise AreaError(f"{path}: {label} points at the unknown area {area_id!r}")
    with target.open("rb") as handle:
        try:
            table = tomllib.load(handle)
        except tomllib.TOMLDecodeError as error:
            raise AreaError(f"{target}: {error}") from error
    spawns = table.get("spawns", {})
    if not isinstance(spawns, dict) or name not in spawns:
        raise AreaError(f"{path}: {label} names an unknown spawn {name!r} in area {area_id!r}")
    return name


def _as_tile(value: object, label: str, path: Path) -> tuple[int, int]:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not all(isinstance(part, int) for part in value)
    ):
        raise AreaError(f"{path}: {label} must be a [col, row] pair")
    return int(value[0]), int(value[1])


def _check_inside(tile: tuple[int, int], cols: int, rows: int, label: str, path: Path) -> None:
    col, row = tile
    if not (0 <= col < cols and 0 <= row < rows):
        raise AreaError(f"{path}: {label} lies outside the {cols} by {rows} map")


def _check_keys(table: dict[str, object], allowed: set[str], path: Path) -> None:
    unknown = sorted(set(table) - allowed)
    if unknown:
        raise AreaError(f"{path}: unknown keys {', '.join(unknown)}")


def _as_table(value: object, label: str, path: Path) -> dict[str, object]:
    if not isinstance(value, dict):
        raise AreaError(f"{path}: {label} must be a table")
    return value


def _as_int(value: object, label: str, path: Path) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise AreaError(f"{path}: {label} must be an integer")
    return value


def _as_str(value: object, label: str, path: Path) -> str:
    if not isinstance(value, str) or not value:
        raise AreaError(f"{path}: {label} must be a non-empty string")
    return value
