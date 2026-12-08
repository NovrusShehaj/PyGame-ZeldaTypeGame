"""Load ``data/*.toml`` into frozen dataclasses and reject anything unexpected."""

import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from game.input import Action, parse_key
from game.paths import BASE_DIR

DATA_DIR = BASE_DIR / "data"
GRAPHICS_DIR = BASE_DIR / "assets" / "graphics"

_PLAYER_KEYS = {
    "speed_px_s",
    "attack_ms",
    "anim_fps",
    "switch_ms",
    "spawn_id",
    "hitbox_inflate_y",
}
_WEAPON_KEYS = {"cooldown_ms", "damage", "graphic"}
_DEFAULT_HITBOX_KEYS = {"inflate_x", "inflate_y"}
_STYLE_KEYS = {"anchor", "width_px", "height_px"}
_OBJECT_KEYS = {"default", "styles", "assignments"}
_DIRECTIONS = ("up", "down", "left", "right")
PLAYER_ANIMATION_FOLDERS = (
    "up",
    "down",
    "left",
    "right",
    "up_idle",
    "down_idle",
    "left_idle",
    "right_idle",
    "up_attack",
    "down_attack",
    "left_attack",
    "right_attack",
)
_ID_RANGE = re.compile(r"(\d+)-(\d+)")
_ID_SINGLE = re.compile(r"\d+")


class DataError(Exception):
    """Raised when a data file is missing, malformed, or points at a missing graphic."""


@dataclass(frozen=True)
class PlayerStats:
    """Tunable player numbers loaded from ``data/player.toml``."""

    speed_px_s: float
    attack_ms: int
    anim_fps: float
    switch_ms: int
    spawn_id: int
    hitbox_inflate_y: int


@dataclass(frozen=True)
class WeaponStats:
    """One weapon's combat numbers and icon path, relative to ``assets/graphics``."""

    cooldown_ms: int
    damage: int
    graphic: str

    def sprite_key(self, direction: str) -> str:
        """Path of the directional attack sprite, beside the icon graphic."""
        return str(PurePosixPath(self.graphic).with_name(f"{direction}.png"))


@dataclass(frozen=True)
class HitboxSpec:
    """How a tile's collision box is derived from its image rectangle."""

    kind: str
    inflate_x: int = 0
    inflate_y: int = 0
    width_px: int = 0
    height_px: int = 0


@dataclass(frozen=True)
class ObjectRules:
    """Default tile hitbox plus per-object-id overrides."""

    default: HitboxSpec
    by_id: Mapping[int, HitboxSpec]

    def for_id(self, tile_id: int | None) -> HitboxSpec:
        """Return the hitbox style for ``tile_id``, or the default when it has no rule."""
        if tile_id is None:
            return self.default
        return self.by_id.get(tile_id, self.default)


@dataclass(frozen=True)
class GameData:
    """Everything the game reads from ``data/`` at startup."""

    player: PlayerStats
    weapons: Mapping[str, WeaponStats]
    objects: ObjectRules
    keybinds: Mapping[Action, tuple[int, ...]]


def load_game_data(data_dir: Path | None = None, graphics_dir: Path | None = None) -> GameData:
    """Load and validate every Phase 1 data file.

    Unknown keys, missing required keys, bad key names and missing graphics raise
    ``DataError`` before the first frame runs.
    """
    root = DATA_DIR if data_dir is None else data_dir
    graphics = GRAPHICS_DIR if graphics_dir is None else graphics_dir
    player = _load_player(_read_toml(root / "player.toml", "data/player.toml"))
    weapons = _load_weapons(_read_toml(root / "weapons.toml", "data/weapons.toml"))
    objects = _load_objects(_read_toml(root / "objects.toml", "data/objects.toml"))
    keybinds = _load_keybinds(_read_toml(root / "keybinds.toml", "data/keybinds.toml"))
    _validate_graphics(weapons, graphics)
    return GameData(player=player, weapons=weapons, objects=objects, keybinds=keybinds)


def _read_toml(path: Path, label: str) -> dict[str, object]:
    if not path.is_file():
        raise DataError(f"Missing data file: {path}")
    with path.open("rb") as handle:
        loaded = tomllib.load(handle)
    if not isinstance(loaded, dict):
        raise DataError(f"{label} must be a TOML table")
    return loaded


def _load_player(table: dict[str, object]) -> PlayerStats:
    _check_keys(table, _PLAYER_KEYS, _PLAYER_KEYS, "data/player.toml")
    speed = _as_float(table["speed_px_s"], "data/player.toml speed_px_s")
    anim_fps = _as_float(table["anim_fps"], "data/player.toml anim_fps")
    if speed <= 0 or anim_fps <= 0:
        raise DataError("data/player.toml speed_px_s and anim_fps must be positive")
    return PlayerStats(
        speed_px_s=speed,
        attack_ms=_as_int(table["attack_ms"], "data/player.toml attack_ms"),
        anim_fps=anim_fps,
        switch_ms=_as_int(table["switch_ms"], "data/player.toml switch_ms"),
        spawn_id=_as_int(table["spawn_id"], "data/player.toml spawn_id"),
        hitbox_inflate_y=_as_int(table["hitbox_inflate_y"], "data/player.toml hitbox_inflate_y"),
    )


def _load_weapons(table: dict[str, object]) -> dict[str, WeaponStats]:
    if not table:
        raise DataError("data/weapons.toml does not define any weapons")
    weapons: dict[str, WeaponStats] = {}
    for name, raw in table.items():
        label = f"data/weapons.toml [{name}]"
        entry = _as_table(raw, label)
        _check_keys(entry, _WEAPON_KEYS, _WEAPON_KEYS, label)
        graphic = entry["graphic"]
        if not isinstance(graphic, str) or not graphic:
            raise DataError(f"{label} graphic must be a path relative to assets/graphics")
        weapons[name] = WeaponStats(
            cooldown_ms=_as_int(entry["cooldown_ms"], f"{label} cooldown_ms"),
            damage=_as_int(entry["damage"], f"{label} damage"),
            graphic=graphic,
        )
    return weapons


def _load_objects(table: dict[str, object]) -> ObjectRules:
    _check_keys(table, _OBJECT_KEYS, _OBJECT_KEYS, "data/objects.toml")
    default_table = _as_table(table["default"], "data/objects.toml [default]")
    _check_keys(default_table, _DEFAULT_HITBOX_KEYS, {"inflate_y"}, "data/objects.toml [default]")
    default = HitboxSpec(
        kind="inflate",
        inflate_x=_optional_int(default_table, "inflate_x", 0, "data/objects.toml [default]"),
        inflate_y=_as_int(default_table["inflate_y"], "data/objects.toml [default] inflate_y"),
    )
    styles = _load_styles(_as_table(table["styles"], "data/objects.toml [styles]"))
    assignments = _as_table(table["assignments"], "data/objects.toml [assignments]")
    by_id: dict[int, HitboxSpec] = {}
    for spec, style_name in assignments.items():
        if not isinstance(style_name, str) or style_name not in styles:
            raise DataError(
                f"data/objects.toml assignment {spec!r} must name a style "
                f"({', '.join(sorted(styles)) or 'none defined'})"
            )
        for tile_id in _expand_ids(str(spec)):
            if tile_id in by_id:
                raise DataError(f"data/objects.toml assigns object id {tile_id} more than once")
            by_id[tile_id] = styles[style_name]
    return ObjectRules(default=default, by_id=by_id)


def _load_styles(table: dict[str, object]) -> dict[str, HitboxSpec]:
    styles: dict[str, HitboxSpec] = {}
    for name, raw in table.items():
        label = f"data/objects.toml [styles.{name}]"
        entry = _as_table(raw, label)
        _check_keys(entry, _STYLE_KEYS, _STYLE_KEYS, label)
        anchor = entry["anchor"]
        if anchor != "midbottom":
            raise DataError(f"{label} anchor must be 'midbottom'")
        styles[name] = HitboxSpec(
            kind="trunk",
            width_px=_as_int(entry["width_px"], f"{label} width_px"),
            height_px=_as_int(entry["height_px"], f"{label} height_px"),
        )
    return styles


def _load_keybinds(table: dict[str, object]) -> dict[Action, tuple[int, ...]]:
    _check_keys(table, {"keyboard"}, {"keyboard"}, "data/keybinds.toml")
    keyboard = _as_table(table["keyboard"], "data/keybinds.toml [keyboard]")
    expected = {action.name for action in Action}
    _check_keys(keyboard, expected, expected, "data/keybinds.toml [keyboard]")
    bindings: dict[Action, tuple[int, ...]] = {}
    for action in Action:
        raw_keys = keyboard[action.name]
        if not isinstance(raw_keys, list) or not raw_keys:
            raise DataError(f"data/keybinds.toml {action.name} must be a non-empty list of keys")
        codes: list[int] = []
        for entry in raw_keys:
            if not isinstance(entry, str):
                raise DataError(f"data/keybinds.toml {action.name} entries must be strings")
            try:
                codes.append(parse_key(entry))
            except ValueError as exc:
                raise DataError(f"data/keybinds.toml {action.name}: {exc}") from exc
        bindings[action] = tuple(codes)
    return bindings


def _validate_graphics(weapons: Mapping[str, WeaponStats], graphics: Path) -> None:
    for name, stats in weapons.items():
        _require_graphic(graphics / stats.graphic, f"weapon {name} icon")
        for direction in _DIRECTIONS:
            _require_graphic(graphics / stats.sprite_key(direction), f"weapon {name} {direction}")
    for folder in PLAYER_ANIMATION_FOLDERS:
        path = graphics / "player" / folder
        frames = [file for file in path.glob("*.png") if file.is_file()] if path.is_dir() else []
        if not frames:
            raise DataError(f"Missing player animation: {path}")
    objects = graphics / "objects"
    if not objects.is_dir() or not any(objects.glob("*.png")):
        raise DataError(f"Missing object graphics: {objects}")
    ground = graphics / "tilemap" / "ground.png"
    _require_graphic(ground, "ground")
    icon = graphics / "ui" / "icon.png"
    _require_graphic(icon, "window icon")


def _require_graphic(path: Path, label: str) -> None:
    if not path.is_file():
        raise DataError(f"Missing graphic for {label}: {path}")


def _expand_ids(spec: str) -> tuple[int, ...]:
    if _ID_SINGLE.fullmatch(spec):
        return (int(spec),)
    match = _ID_RANGE.fullmatch(spec)
    if match is None:
        raise DataError(
            f"data/objects.toml assignment {spec!r} must be an id or an inclusive range like '2-7'"
        )
    start = int(match.group(1))
    end = int(match.group(2))
    if end < start:
        raise DataError(f"data/objects.toml range {spec!r} is reversed")
    return tuple(range(start, end + 1))


def _check_keys(
    table: Mapping[str, object],
    allowed: set[str],
    required: set[str],
    label: str,
) -> None:
    unknown = set(table) - allowed
    missing = required - set(table)
    if unknown:
        names = ", ".join(sorted(unknown))
        raise DataError(f"{label} has unknown keys: {names}")
    if missing:
        names = ", ".join(sorted(missing))
        raise DataError(f"{label} is missing keys: {names}")


def _as_table(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise DataError(f"{label} must be a table")
    return value


def _as_int(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise DataError(f"{label} must be an integer")
    return value


def _as_float(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise DataError(f"{label} must be a number")
    return float(value)


def _optional_int(table: Mapping[str, object], key: str, fallback: int, label: str) -> int:
    if key not in table:
        return fallback
    return _as_int(table[key], f"{label} {key}")
