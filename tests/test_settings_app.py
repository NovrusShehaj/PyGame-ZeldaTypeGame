"""Settings reach the running game: volumes, key bindings, window size."""

import json

import pygame
from tests.test_progress import _choose, _new_app

from game.input import Action
from game.settings import Settings, load_settings, write_settings


def test_app_loads_saved_volumes(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    write_settings(
        Settings(master_volume=0.25, music_volume=0.1, sfx_volume=0.5), tmp_path / "settings.json"
    )
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    assert app.audio.master == 0.25
    assert app.audio.music_volume == 0.1
    assert app.audio.sfx_volume == 0.5


def test_app_uses_saved_key_bindings(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    settings = Settings(keybinds={"attack": ["j"]})
    write_settings(settings, tmp_path / "settings.json")
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "New Game")

    fake_keys.press(pygame.K_SPACE)
    app.step()
    fake_keys.release(pygame.K_SPACE)
    app.step()
    assert app.level.current_attack is None, "Space should no longer attack"

    fake_keys.press(pygame.K_j)
    for _ in range(8):
        app.step()
        if app.level.current_attack is not None:
            break
    fake_keys.release(pygame.K_j)
    assert app.level.current_attack is not None, "J should attack after rebinding"


def test_app_opens_at_the_saved_scale(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    write_settings(Settings(scale=2), tmp_path / "settings.json")
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    assert app.window.get_size() == (2560, 1440)
    assert app.screen.get_size() == (1280, 720)


def test_apply_settings_rebinds_keys_and_persists(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    assert app.input._bindings[Action.ATTACK] == (pygame.K_SPACE,)

    settings = app.settings
    settings.keybinds["attack"] = ["k"]
    settings.master_volume = 0.33
    app.apply_settings(settings)

    assert app.input._bindings[Action.ATTACK] == (pygame.K_k,)
    assert app.audio.master == 0.33
    saved = json.loads((tmp_path / "settings.json").read_text(encoding="utf-8"))
    assert saved["keybinds"]["attack"] == ["k"]
    assert saved["master_volume"] == 0.33


def test_apply_settings_resizes_the_window(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    assert app.screen.get_size() == (1280, 720)
    settings = app.settings
    settings.scale = 2
    app.apply_settings(settings)
    assert app.window.get_size() == (2560, 1440)
    assert app.screen.get_size() == (1280, 720)
    settings.scale = 1
    app.apply_settings(settings)
    assert app.window.get_size() == (1280, 720)
    assert app.screen.get_size() == (1280, 720)


def test_settings_survive_a_restart(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    settings = app.settings
    settings.show_fps = True
    settings.screen_shake = False
    app.apply_settings(settings)

    app2 = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    assert app2.settings.show_fps is True
    assert app2.settings.screen_shake is False
    assert load_settings(tmp_path / "settings.json") == app2.settings
