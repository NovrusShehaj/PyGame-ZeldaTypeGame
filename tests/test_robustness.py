"""Failure paths: missing assets, no audio device, a controller that vanishes, prints.

A quality phase is judged by what happens when things go wrong. Each test here
breaks one piece of the environment and asserts the game degrades instead of
crashing.
"""

import ast
from pathlib import Path

import pygame
import pytest

from game.assets import AssetError, AssetManager
from game.audio import AudioManager
from game.config import GAME_TITLE
from game.data import load_game_data
from game.input import Action, Input
from game.paths import BASE_DIR

# --- Missing assets ---------------------------------------------------------


def test_unknown_graphics_key_raises_with_the_path():
    manager = AssetManager()
    with pytest.raises(AssetError) as caught:
        manager.image("does/not/exist.png")
    # The separator is platform-dependent, so compare on path parts.
    assert Path(caught.value.path).parts[-3:] == ("does", "not", "exist.png")


def test_path_traversal_is_refused():
    """A data file cannot point outside ``assets/``."""
    manager = AssetManager()
    with pytest.raises(AssetError):
        manager.image("../../pyproject.toml")


def test_an_unreadable_image_raises_asset_error(tmp_path):
    """``ground`` names the file instead of leaking a raw ``pygame.error``."""
    not_an_image = tmp_path / "ground.png"
    not_an_image.write_bytes(b"this is not a PNG")
    manager = AssetManager()
    with pytest.raises(AssetError) as caught:
        manager.ground(not_an_image)
    assert caught.value.path == str(not_an_image)


def test_an_empty_animation_folder_raises(tmp_path):
    folder = tmp_path / "empty"
    folder.mkdir()
    manager = AssetManager()
    manager._animations.clear()
    with pytest.raises(AssetError):
        manager.animation(str(folder))


def test_a_missing_font_raises():
    manager = AssetManager()
    with pytest.raises(AssetError):
        manager.font("no-such-font.ttf", 16)


def test_startup_preflight_names_the_missing_file(monkeypatch, display):
    """``App`` fails during construction, before the first frame, with the path."""
    from game.app import App

    def broken(self, weapons):
        raise AssetError("/nowhere/objects")

    monkeypatch.setattr(AssetManager, "preload_level", broken)
    with pytest.raises(AssetError) as caught:
        App()
    assert caught.value.path == "/nowhere/objects"


# --- No audio device --------------------------------------------------------


def test_audio_is_silent_without_a_mixer(monkeypatch):
    monkeypatch.setattr("game.audio._mixer_ready", lambda: False)
    manager = AudioManager(AssetManager(), load_game_data().audio)
    assert manager.silent
    manager.play_music()
    manager.play("sword")  # neither call may raise


def test_audio_unknown_effect_is_a_no_op(monkeypatch):
    monkeypatch.setattr("game.audio._mixer_ready", lambda: False)
    manager = AudioManager(AssetManager(), load_game_data().audio)
    manager.play("not-a-sound")


def test_audio_tolerates_a_mixer_that_dies_mid_play(monkeypatch):
    manager = AudioManager(AssetManager(), load_game_data().audio)
    manager.silent = False

    def boom(path):
        raise pygame.error("device lost")

    monkeypatch.setattr(pygame.mixer, "music", type("M", (), {"load": staticmethod(boom)})())
    manager.play_music()
    assert manager.silent, "a dead mixer should latch to silent"


# --- Gamepad ----------------------------------------------------------------


class _FakeJoystick:
    """A controller whose methods can be made to fail."""

    def __init__(self, *, buttons: int = 8, failing: bool = False) -> None:
        self._buttons = buttons
        self._failing = failing

    def get_numaxes(self) -> int:
        if self._failing:
            raise pygame.error("controller removed")
        return 2

    def get_axis(self, index: int) -> float:
        return 0.0

    def get_numhats(self) -> int:
        return 1

    def get_hat(self, index: int) -> tuple[int, int]:
        return (0, 0)

    def get_numbuttons(self) -> int:
        return self._buttons

    def get_button(self, index: int) -> bool:
        return index == 0  # the attack button is held


def test_gamepad_buttons_map_to_actions(display):
    controls = Input({}, {Action.ATTACK: 0})
    controls._joysticks = [_FakeJoystick()]  # type: ignore[list-item]
    controls.begin_frame()
    assert controls.held(Action.ATTACK)
    assert controls.device == "gamepad"


def test_a_controller_that_fails_mid_frame_is_dropped(display):
    controls = Input({}, {Action.ATTACK: 0})
    controls._joysticks = [_FakeJoystick(failing=True)]  # type: ignore[list-item]
    controls.begin_frame()  # must not raise
    assert controls._joysticks == []
    assert not controls.held(Action.ATTACK)


def test_a_controller_added_at_runtime_is_picked_up(display, monkeypatch):
    controls = Input({}, {Action.ATTACK: 0})
    monkeypatch.setattr(pygame.joystick, "get_count", lambda: 1)
    monkeypatch.setattr(pygame.joystick, "Joystick", lambda index: _FakeJoystick(), raising=False)
    controls.process(pygame.event.Event(pygame.JOYDEVICEADDED, device_index=0))
    assert len(controls._joysticks) == 1


# --- No bare prints ---------------------------------------------------------


def test_the_package_never_prints(capsys):
    """P5-06: everything goes through ``logging``, except the crash fallback.

    A bare ``print`` bypasses the log file and the crash report, so the only
    allowed call is the deliberate stderr fallback in ``logs.py``.
    """
    offenders: list[str] = []
    for path in (BASE_DIR / "src" / "game").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, "id", None)
            if name != "print":
                continue
            if path.name == "logs.py" and any(kw.arg == "file" for kw in node.keywords):
                continue
            offenders.append(f"{path.relative_to(BASE_DIR)}:{node.lineno}")
    assert offenders == [], f"bare print() calls: {offenders}"


def test_the_game_title_is_stable():
    assert GAME_TITLE == "The Hollow Shrine"


def test_the_package_ships_a_version():
    import game

    assert Path(BASE_DIR / "src" / "game" / "__init__.py").is_file()
    parts = game.__version__.split(".")
    assert len(parts) == 3 and all(part.isdigit() for part in parts)
