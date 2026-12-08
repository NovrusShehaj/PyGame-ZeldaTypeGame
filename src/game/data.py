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
    "attack_ms",
    "anim_fps",
    "switch_ms",
    "spawn_id",
    "hitbox_inflate_y",
    "exp",
    "iframe_ms",
    "energy_regen_per_s",
    "upgrade_cost",
    "upgrade_cost_growth",
    "health",
    "energy",
    "attack",
    "magic",
    "speed",
}
_STAT_KEYS = {"base", "max", "step"}
_ENEMY_FILE_KEYS = {"iframe_ms", "knockback_ms"}
_ENEMY_KEYS = {
    "id",
    "health",
    "exp",
    "damage",
    "attack_type",
    "attack_sound",
    "speed_px_s",
    "resistance",
    "attack_radius",
    "notice_radius",
    "attack_cooldown_ms",
    "death_effect",
    "unique",
    "title",
    "sprite",
    "drop",
}
_ENEMY_OPTIONAL = {"unique", "title", "sprite", "drop"}
_DROP_KINDS = {"health", "energy"}
_DROP_KEYS = {"chance", "amount"}
_ENEMY_REQUIRED = _ENEMY_KEYS - _ENEMY_OPTIONAL
_SPELL_COMMON = {"cost", "icon", "frames"}
_AUDIO_KEYS = {"master", "music", "sfx", "files"}
_AUDIO_FILES = {"music", "sword", "hit", "death", "heal", "fire", "claw", "slash", "fireball"}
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
class StatRange:
    """A stat that starts at ``base``, grows by ``step``, and stops at ``max``."""

    base: float
    max: float
    step: float


@dataclass(frozen=True)
class PlayerStats:
    """Tunable player numbers loaded from ``data/player.toml``."""

    speed_px_s: float
    attack_ms: int
    anim_fps: float
    switch_ms: int
    spawn_id: int
    hitbox_inflate_y: int
    exp: int
    iframe_ms: int
    energy_regen_per_s: float
    upgrade_cost: int
    upgrade_cost_growth: float
    health: StatRange
    energy: StatRange
    attack: StatRange
    magic: StatRange
    speed: StatRange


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
class DropChance:
    """The chance (0 to 1) that a monster drops a pickup, and how much it restores."""

    kind: str
    chance: float
    amount: int


@dataclass(frozen=True)
class EnemyStats:
    """One monster archetype loaded from ``data/enemies.toml``."""

    name: str
    tile_id: int
    health: int
    exp: int
    damage: int
    attack_type: str
    attack_sound: str
    speed_px_s: float
    resistance: float
    attack_radius: float
    notice_radius: float
    attack_cooldown_ms: int
    death_effect: str
    # A named, one-of-a-kind enemy. Defeating it sets this flag in the save file.
    unique: str = ""
    # Display name shown by the HUD while the enemy is alive.
    title: str = ""
    # Graphics folder under monsters/ when it differs from the enemy's name.
    sprite: str = ""
    # Pickup drops, at most one of which happens when the monster dies.
    drops: tuple[DropChance, ...] = ()

    @property
    def art_folder(self) -> str:
        """The monsters/ subfolder this enemy's animations are loaded from."""
        return self.sprite or self.name


@dataclass(frozen=True)
class EnemyCatalog:
    """Shared enemy timing plus a lookup by name and by map id."""

    iframe_ms: int
    knockback_ms: int
    by_name: Mapping[str, EnemyStats]
    by_id: Mapping[int, EnemyStats]


@dataclass(frozen=True)
class SpellStats:
    """One spell. ``damage`` is used by flame and ``strength`` by heal."""

    name: str
    cost: int
    icon: str
    frames: str
    damage: int = 0
    strength: int = 0
    aura: str = ""


@dataclass(frozen=True)
class AudioSettings:
    """Volumes and the logical names of music and sound effects."""

    master: float
    music: float
    sfx: float
    files: Mapping[str, str]


@dataclass(frozen=True)
class GameData:
    """Everything the game reads from ``data/`` at startup."""

    player: PlayerStats
    weapons: Mapping[str, WeaponStats]
    objects: ObjectRules
    keybinds: Mapping[Action, tuple[int, ...]]
    enemies: EnemyCatalog
    magic: Mapping[str, SpellStats]
    audio: AudioSettings


def load_game_data(data_dir: Path | None = None, graphics_dir: Path | None = None) -> GameData:
    """Load and validate the game's TOML files.

    Unknown keys, missing required keys, bad key names and missing graphics raise
    ``DataError`` before the first frame runs.
    """
    root = DATA_DIR if data_dir is None else data_dir
    graphics = GRAPHICS_DIR if graphics_dir is None else graphics_dir
    audio_dir = graphics.parent / "audio"
    player = _load_player(_read_toml(root / "player.toml", "data/player.toml"))
    weapons = _load_weapons(_read_toml(root / "weapons.toml", "data/weapons.toml"))
    objects = _load_objects(_read_toml(root / "objects.toml", "data/objects.toml"))
    keybinds = _load_keybinds(_read_toml(root / "keybinds.toml", "data/keybinds.toml"))
    enemies = _load_enemies(_read_toml(root / "enemies.toml", "data/enemies.toml"))
    magic = _load_magic(_read_toml(root / "magic.toml", "data/magic.toml"))
    audio = _load_audio(_read_toml(root / "audio.toml", "data/audio.toml"), audio_dir)
    _validate_graphics(weapons, graphics, enemies, magic)
    return GameData(
        player=player,
        weapons=weapons,
        objects=objects,
        keybinds=keybinds,
        enemies=enemies,
        magic=magic,
        audio=audio,
    )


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
    health = _load_stat(table["health"], "data/player.toml [health]")
    energy = _load_stat(table["energy"], "data/player.toml [energy]")
    attack = _load_stat(table["attack"], "data/player.toml [attack]")
    magic = _load_stat(table["magic"], "data/player.toml [magic]")
    speed = _load_stat(table["speed"], "data/player.toml [speed]")
    anim_fps = _as_float(table["anim_fps"], "data/player.toml anim_fps")
    regen = _as_float(table["energy_regen_per_s"], "data/player.toml energy_regen_per_s")
    growth = _as_float(table["upgrade_cost_growth"], "data/player.toml upgrade_cost_growth")
    if anim_fps <= 0 or speed.base <= 0 or regen < 0 or growth < 1:
        raise DataError("data/player.toml has an out-of-range speed, animation, regen or cost")
    return PlayerStats(
        speed_px_s=speed.base,
        attack_ms=_as_int(table["attack_ms"], "data/player.toml attack_ms"),
        anim_fps=anim_fps,
        switch_ms=_as_int(table["switch_ms"], "data/player.toml switch_ms"),
        spawn_id=_as_int(table["spawn_id"], "data/player.toml spawn_id"),
        hitbox_inflate_y=_as_int(table["hitbox_inflate_y"], "data/player.toml hitbox_inflate_y"),
        exp=_as_int(table["exp"], "data/player.toml exp"),
        iframe_ms=_as_int(table["iframe_ms"], "data/player.toml iframe_ms"),
        energy_regen_per_s=regen,
        upgrade_cost=_as_int(table["upgrade_cost"], "data/player.toml upgrade_cost"),
        upgrade_cost_growth=growth,
        health=health,
        energy=energy,
        attack=attack,
        magic=magic,
        speed=speed,
    )


def _load_stat(value: object, label: str) -> StatRange:
    table = _as_table(value, label)
    _check_keys(table, _STAT_KEYS, _STAT_KEYS, label)
    base = _as_float(table["base"], f"{label} base")
    maximum = _as_float(table["max"], f"{label} max")
    step = _as_float(table["step"], f"{label} step")
    if base <= 0 or step <= 0 or maximum < base:
        raise DataError(f"{label} needs a positive base and step, and max >= base")
    return StatRange(base=base, max=maximum, step=step)


def _load_enemies(table: dict[str, object]) -> EnemyCatalog:
    allowed = _ENEMY_FILE_KEYS | {key for key, value in table.items() if isinstance(value, dict)}
    _check_keys(table, allowed, _ENEMY_FILE_KEYS, "data/enemies.toml")
    by_name: dict[str, EnemyStats] = {}
    by_id: dict[int, EnemyStats] = {}
    for name, raw in table.items():
        if name in _ENEMY_FILE_KEYS:
            continue
        label = f"data/enemies.toml [{name}]"
        entry = _as_table(raw, label)
        _check_keys(entry, _ENEMY_KEYS, _ENEMY_REQUIRED, label)
        stats = EnemyStats(
            name=name,
            tile_id=_as_int(entry["id"], f"{label} id"),
            health=_as_int(entry["health"], f"{label} health"),
            exp=_as_int(entry["exp"], f"{label} exp"),
            damage=_as_int(entry["damage"], f"{label} damage"),
            attack_type=_as_str(entry["attack_type"], f"{label} attack_type"),
            attack_sound=_as_str(entry["attack_sound"], f"{label} attack_sound"),
            speed_px_s=_as_float(entry["speed_px_s"], f"{label} speed_px_s"),
            resistance=_as_float(entry["resistance"], f"{label} resistance"),
            attack_radius=_as_float(entry["attack_radius"], f"{label} attack_radius"),
            notice_radius=_as_float(entry["notice_radius"], f"{label} notice_radius"),
            attack_cooldown_ms=_as_int(entry["attack_cooldown_ms"], f"{label} attack_cooldown_ms"),
            death_effect=_as_str(entry["death_effect"], f"{label} death_effect"),
            unique=_optional_str(entry, "unique", label),
            title=_optional_str(entry, "title", label),
            sprite=_optional_str(entry, "sprite", label),
            drops=_load_drops(entry.get("drop"), label),
        )
        if stats.tile_id in by_id:
            raise DataError(f"{label} reuses spawn id {stats.tile_id}")
        if stats.notice_radius < stats.attack_radius:
            raise DataError(f"{label} notice_radius is smaller than attack_radius")
        by_name[name] = stats
        by_id[stats.tile_id] = stats
    if not by_name:
        raise DataError("data/enemies.toml does not define any enemies")
    return EnemyCatalog(
        iframe_ms=_as_int(table["iframe_ms"], "data/enemies.toml iframe_ms"),
        knockback_ms=_as_int(table["knockback_ms"], "data/enemies.toml knockback_ms"),
        by_name=by_name,
        by_id=by_id,
    )


def _load_magic(table: dict[str, object]) -> dict[str, SpellStats]:
    if not table:
        raise DataError("data/magic.toml does not define any spells")
    spells: dict[str, SpellStats] = {}
    for name, raw in table.items():
        label = f"data/magic.toml [{name}]"
        entry = _as_table(raw, label)
        extra = {"damage"} if "damage" in entry else {"strength", "aura"}
        _check_keys(entry, _SPELL_COMMON | extra, _SPELL_COMMON | extra, label)
        spells[name] = SpellStats(
            name=name,
            cost=_as_int(entry["cost"], f"{label} cost"),
            icon=_as_str(entry["icon"], f"{label} icon"),
            frames=_as_str(entry["frames"], f"{label} frames"),
            damage=_as_int(entry["damage"], f"{label} damage") if "damage" in entry else 0,
            strength=_as_int(entry["strength"], f"{label} strength") if "strength" in entry else 0,
            aura=_as_str(entry["aura"], f"{label} aura") if "aura" in entry else "",
        )
    return spells


def _load_audio(table: dict[str, object], audio_dir: Path) -> AudioSettings:
    _check_keys(table, _AUDIO_KEYS, _AUDIO_KEYS, "data/audio.toml")
    files = _as_table(table["files"], "data/audio.toml [files]")
    _check_keys(files, _AUDIO_FILES, _AUDIO_FILES, "data/audio.toml [files]")
    paths: dict[str, str] = {}
    for name in _AUDIO_FILES:
        relative = _as_str(files[name], f"data/audio.toml {name}")
        path = audio_dir / relative
        if not path.is_file():
            raise DataError(f"Missing audio file for {name}: {path}")
        paths[name] = relative
    master = _as_float(table["master"], "data/audio.toml master")
    music = _as_float(table["music"], "data/audio.toml music")
    sfx = _as_float(table["sfx"], "data/audio.toml sfx")
    if not all(0 <= value <= 1 for value in (master, music, sfx)):
        raise DataError("data/audio.toml volumes must be between 0 and 1")
    return AudioSettings(master=master, music=music, sfx=sfx, files=paths)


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


def _validate_graphics(
    weapons: Mapping[str, WeaponStats],
    graphics: Path,
    enemies: EnemyCatalog,
    magic: Mapping[str, SpellStats],
) -> None:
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
    # Ground images live per area and are checked by load_area().
    icon = graphics / "ui" / "icon.png"
    _require_graphic(icon, "window icon")
    for enemy in enemies.by_name.values():
        for action in ("idle", "move", "attack"):
            monster_dir = graphics / "monsters" / enemy.art_folder / action
            frames = []
            if monster_dir.is_dir():
                frames = [file for file in monster_dir.glob("*.png") if file.stem.isdigit()]
            if not frames:
                raise DataError(f"Missing monster animation: {monster_dir}")
        for effect in (enemy.attack_type, enemy.death_effect):
            _require_animation(graphics / "particles" / effect, effect)
    for spell in magic.values():
        _require_graphic(graphics / spell.icon, f"{spell.name} icon")
        _require_animation(graphics / spell.frames, f"{spell.name} frames")
        if spell.aura:
            _require_animation(graphics / spell.aura, f"{spell.name} aura")
    for leaf in range(1, 7):
        _require_animation(graphics / "particles" / f"leaf{leaf}", f"leaf{leaf}")


def _require_animation(path: Path, label: str) -> None:
    frames = [file for file in path.glob("*.png") if file.is_file()] if path.is_dir() else []
    if not frames:
        raise DataError(f"Missing animation for {label}: {path}")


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


def _as_str(value: object, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise DataError(f"{label} must be a non-empty string")
    return value


def _as_float(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise DataError(f"{label} must be a number")
    return float(value)


def _load_drops(value: object, label: str) -> tuple[DropChance, ...]:
    """Read an enemy's ``[drop.*]`` tables into drop chances, in a fixed order."""
    if value is None:
        return ()
    table = _as_table(value, f"{label} drop")
    _check_keys(table, _DROP_KINDS, set(), f"{label} drop")
    drops: list[DropChance] = []
    for kind in sorted(_DROP_KINDS):
        if kind not in table:
            continue
        entry = _as_table(table[kind], f"{label} drop.{kind}")
        _check_keys(entry, _DROP_KEYS, _DROP_KEYS, f"{label} drop.{kind}")
        chance = _as_float(entry["chance"], f"{label} drop.{kind} chance")
        amount = _as_int(entry["amount"], f"{label} drop.{kind} amount")
        if not 0.0 <= chance <= 1.0:
            raise DataError(f"{label} drop.{kind} chance must be between 0 and 1")
        if amount <= 0:
            raise DataError(f"{label} drop.{kind} amount must be positive")
        drops.append(DropChance(kind=kind, chance=chance, amount=amount))
    return tuple(drops)


def _optional_int(table: Mapping[str, object], key: str, fallback: int, label: str) -> int:
    if key not in table:
        return fallback
    return _as_int(table[key], f"{label} {key}")


def _optional_str(table: Mapping[str, object], key: str, label: str) -> str:
    if key not in table:
        return ""
    return _as_str(table[key], f"{label} {key}")
