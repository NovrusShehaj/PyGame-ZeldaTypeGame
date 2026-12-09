"""Save and load progress as JSON in the user's data directory.

The file is written atomically (a temp file, then ``os.replace``), carries a
``schema_version`` and is migrated forward on load. A corrupt or unreadable save
is kept as a ``.corrupt`` backup and the game starts fresh instead of crashing.
"""

import contextlib
import json
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from platformdirs import user_data_dir

from game.logs import logger

SCHEMA_VERSION = 1
SAVE_NAME = "save.json"
AUTOSAVE_SECONDS = 60.0


class SaveError(Exception):
    """Raised when a save cannot be written. Loading never raises; it recovers."""


@dataclass
class Progress:
    """Everything the game remembers between sessions."""

    schema_version: int = SCHEMA_VERSION
    area_id: str = "overworld"
    spawn_name: str = "start"
    x: float = 0.0
    y: float = 0.0
    health: float = 100.0
    energy: float = 60.0
    exp: int = 0
    weapon_index: int = 0
    spell_index: int = 0
    # Upgrade levels bought for each of the five stats.
    upgrades: dict[str, int] = field(default_factory=dict)
    # Costs grow with each purchase, so they are saved too.
    costs: dict[str, int] = field(default_factory=dict)
    flags: dict[str, bool] = field(default_factory=dict)
    defeated: list[str] = field(default_factory=list)
    play_time_s: float = 0.0
    saved_at: float = 0.0


DATA_DIR_ENV = "HOLLOW_SHRINE_DATA_DIR"


def save_dir(app_name: str = "hollow-shrine") -> Path:
    """The per-user directory the save and settings files live in.

    ``HOLLOW_SHRINE_DATA_DIR`` overrides it, so the packaged self-test (P6-02) and
    a portable install never touch the player's real save.
    """
    override = os.environ.get(DATA_DIR_ENV)
    if override:
        return Path(override)
    return Path(user_data_dir(app_name, appauthor=False))


def save_path() -> Path:
    """Full path of the save file."""
    return save_dir() / SAVE_NAME


def write_save(progress: Progress, path: Path | None = None) -> Path:
    """Write ``progress`` atomically to ``path`` (default: the user data dir)."""
    target = save_path() if path is None else path
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(progress)
    payload["schema_version"] = SCHEMA_VERSION
    payload["saved_at"] = time.time()
    temp = target.with_suffix(".tmp")
    try:
        with temp.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, target)
    except OSError as error:
        with contextlib.suppress(OSError):
            temp.unlink(missing_ok=True)
        raise SaveError(f"Could not write save file {target}: {error}") from error
    return target


def has_save(path: Path | None = None) -> bool:
    """True when a save file exists and is not empty."""
    target = save_path() if path is None else path
    return target.is_file() and target.stat().st_size > 0


def load_save(path: Path | None = None) -> tuple[Progress | None, str]:
    """Load the save at ``path``.

    Returns ``(progress, "")`` on success. With no file at all it returns
    ``(None, "")``: a first run is not a problem to report. A corrupt or
    unreadable file returns ``(None, reason)`` and is renamed to
    ``<name>.corrupt`` so the player can send it with a bug report.
    """
    target = save_path() if path is None else path
    if not target.is_file():
        # No file is the normal first run, not a problem to report.
        return None, ""
    try:
        raw = target.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("save is not a JSON object")
        progress = _migrate(data)
    except (OSError, ValueError, TypeError, KeyError) as error:
        backup = target.with_suffix(".corrupt")
        try:
            os.replace(target, backup)
        except OSError:
            backup = target  # could not move it; leave it in place
        logger.warning("Save %s unreadable (%s); backed up as %s", target, error, backup.name)
        return None, f"corrupt save moved to {backup.name}: {error}"
    return progress, ""


def _migrate(data: dict[str, object]) -> Progress:
    """Bring a save of any older schema up to the current one, then build it.

    Every field is coerced from untyped JSON with a default for anything missing
    or malformed, so a hand-edited or partial save cannot crash the game.
    """
    version = data.get("schema_version", 0)
    if not isinstance(version, int) or isinstance(version, bool) or version < 0:
        raise ValueError(f"bad schema_version {version!r}")
    if version > SCHEMA_VERSION:
        raise ValueError(f"save schema {version} is newer than this build's {SCHEMA_VERSION}")
    if version < 1:
        # Schema 0 (pre-release) had no schema_version and no costs.
        data = {**data, "schema_version": 1, "costs": data.get("costs", {})}

    return Progress(
        schema_version=SCHEMA_VERSION,
        area_id=_text(data.get("area_id"), "overworld"),
        spawn_name=_text(data.get("spawn_name"), "start"),
        x=_number(data.get("x"), 0.0),
        y=_number(data.get("y"), 0.0),
        health=max(0.0, _number(data.get("health"), 100.0)),
        energy=max(0.0, _number(data.get("energy"), 60.0)),
        exp=max(0, _integer(data.get("exp"), 0)),
        weapon_index=max(0, _integer(data.get("weapon_index"), 0)),
        spell_index=max(0, _integer(data.get("spell_index"), 0)),
        upgrades=_int_map(data.get("upgrades")),
        costs=_int_map(data.get("costs")),
        flags=_flag_map(data.get("flags")),
        defeated=_string_list(data.get("defeated")),
        play_time_s=max(0.0, _number(data.get("play_time_s"), 0.0)),
        saved_at=max(0.0, _number(data.get("saved_at"), 0.0)),
    )


def _text(value: object, default: str) -> str:
    return value if isinstance(value, str) and value else default


def _number(value: object, default: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return float(value)


def _integer(value: object, default: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return value


def _int_map(value: object) -> dict[str, int]:
    """Return ``value`` as a string-keyed map of ints, dropping unreadable entries."""
    if not isinstance(value, dict):
        return {}
    return {
        str(key): item
        for key, item in value.items()
        if isinstance(item, int) and not isinstance(item, bool)
    }


def _flag_map(value: object) -> dict[str, bool]:
    """Return ``value`` as a string-keyed map of booleans, dropping unreadable entries."""
    if not isinstance(value, dict):
        return {}
    return {str(key): item for key, item in value.items() if isinstance(item, bool)}


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value]
