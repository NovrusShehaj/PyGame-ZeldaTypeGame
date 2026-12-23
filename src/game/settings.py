"""Player settings, saved as JSON beside the save file.

Settings are the things a player configures rather than earns: volumes, how the
window is shown, key bindings and two toggles. Like the save file, this is
written atomically and a corrupt file falls back to the defaults.
"""

import contextlib
import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pygame

from game.input import DEFAULT_BUTTONS, parse_key
from game.logs import logger
from game.save import save_dir

SETTINGS_NAME = "settings.json"
SCHEMA_VERSION = 1

# Window scale choices: the 1280 x 720 logical resolution is multiplied by this.
SCALE_CHOICES = (1, 2, 3)


class SettingsError(Exception):
    """Raised when the settings file cannot be written."""


@dataclass
class Settings:
    """Every player-configurable option and its default."""

    schema_version: int = SCHEMA_VERSION
    master_volume: float = 0.8
    music_volume: float = 0.45
    sfx_volume: float = 0.8
    fullscreen: bool = False
    scale: int = 1
    screen_shake: bool = True
    reduce_flashing: bool = False
    show_fps: bool = False
    seen_controls_hint: bool = False
    # Key names as written in data/keybinds.toml, e.g. {"attack": ["space"]}.
    keybinds: dict[str, list[str]] = field(default_factory=dict)
    # Gamepad button indexes, e.g. {"attack": 0}.
    buttons: dict[str, int] = field(default_factory=dict)


def settings_path() -> Path:
    """Full path of the settings file."""
    return save_dir() / SETTINGS_NAME


def default_settings() -> Settings:
    """The settings a fresh install starts with, including the shipped key bindings."""
    from game.data import load_game_data

    bindings = load_game_data().keybinds
    return Settings(
        keybinds={
            action.value: [key_name(code) for code in codes] for action, codes in bindings.items()
        },
        buttons={action.value: index for action, index in DEFAULT_BUTTONS.items()},
    )


_KEY_NAMES: dict[int, str] | None = None


def key_name(code: int) -> str:
    """Return a key name that ``parse_key`` reads back as ``code``.

    The reverse map is built once from pygame's own ``K_*`` constants, so every
    key pygame knows is covered without a hand-written table.
    """
    global _KEY_NAMES
    if _KEY_NAMES is None:
        names: dict[int, str] = {}
        for attr in dir(pygame):
            if not attr.startswith("K_"):
                continue
            value = getattr(pygame, attr)
            if isinstance(value, int):
                names.setdefault(value, attr[2:].lower())
        # Prefer the friendlier names parse_key already understands.
        for friendly in (
            "space",
            "escape",
            "return",
            "left ctrl",
            "right ctrl",
            "left shift",
            "right shift",
            "up",
            "down",
            "left",
            "right",
            "tab",
            "backspace",
        ):
            names[parse_key(friendly)] = friendly
        _KEY_NAMES = names
    return _KEY_NAMES.get(code, f"key-{code}")


def write_settings(settings: Settings, path: Path | None = None) -> Path:
    """Write ``settings`` atomically to ``path`` (default: the user data dir)."""
    target = settings_path() if path is None else path
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(settings)
    payload["schema_version"] = SCHEMA_VERSION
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
        raise SettingsError(f"Could not write settings file {target}: {error}") from error
    return target


def load_settings(path: Path | None = None) -> Settings:
    """Load the settings at ``path``.

    Never raises for a missing, corrupt or partial file: every unreadable value
    falls back to its default. Only a failure to read the directory raises.
    """
    target = settings_path() if path is None else path
    settings = default_settings()
    if not target.is_file():
        return settings
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("settings are not a JSON object")
    except (OSError, ValueError) as error:
        logger.warning("Settings %s unreadable (%s); using defaults", target, error)
        return settings
    return _merge(settings, data)


def _merge(settings: Settings, data: dict[str, object]) -> Settings:
    """Overlay the readable parts of ``data`` onto ``settings``."""
    settings.master_volume = _unit(data.get("master_volume"), settings.master_volume)
    settings.music_volume = _unit(data.get("music_volume"), settings.music_volume)
    settings.sfx_volume = _unit(data.get("sfx_volume"), settings.sfx_volume)
    settings.fullscreen = _flag(data.get("fullscreen"), settings.fullscreen)
    settings.screen_shake = _flag(data.get("screen_shake"), settings.screen_shake)
    settings.reduce_flashing = _flag(data.get("reduce_flashing"), settings.reduce_flashing)
    settings.show_fps = _flag(data.get("show_fps"), settings.show_fps)
    settings.seen_controls_hint = _flag(data.get("seen_controls_hint"), settings.seen_controls_hint)
    scale = data.get("scale")
    if isinstance(scale, int) and not isinstance(scale, bool) and scale in SCALE_CHOICES:
        settings.scale = scale
    keybinds = data.get("keybinds")
    if isinstance(keybinds, dict):
        merged = dict(settings.keybinds)
        for action, names in keybinds.items():
            if action in merged and isinstance(names, list) and names:
                try:
                    merged[action] = [
                        str(name) for name in names if parse_key(str(name)) is not None
                    ]
                except ValueError:
                    continue
        settings.keybinds = merged
    buttons = data.get("buttons")
    if isinstance(buttons, dict):
        merged_buttons = dict(settings.buttons)
        for action, index in buttons.items():
            if action in merged_buttons and isinstance(index, int) and not isinstance(index, bool):
                merged_buttons[action] = index
        settings.buttons = merged_buttons
    return settings


def assign_key(settings: Settings, action: str, key: str) -> str | None:
    """Bind ``key`` to ``action``. Return an error message when the key is taken."""
    try:
        parse_key(key)
    except ValueError:
        return f"Unknown key {key}"
    for other, names in settings.keybinds.items():
        if other != action and key in names:
            return f"{key} is already bound to {other.replace('_', ' ')}"
    settings.keybinds[action] = [key]
    return None


def assign_button(settings: Settings, action: str, button: int) -> str | None:
    """Bind a gamepad button to ``action``. Return an error when that button is taken."""
    for other, bound in settings.buttons.items():
        if other != action and bound == button:
            return f"Button {button} is already bound to {other.replace('_', ' ')}"
    settings.buttons[action] = button
    return None


def _unit(value: object, default: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(0.0, min(1.0, float(value)))


def _flag(value: object, default: bool) -> bool:
    return value if isinstance(value, bool) else default
