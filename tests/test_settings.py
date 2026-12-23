"""Settings: defaults, atomic writes, tolerant loading, key binding round-trips."""

import json

from game.input import Action, parse_key
from game.settings import (
    SCALE_CHOICES,
    Settings,
    default_settings,
    key_name,
    load_settings,
    settings_path,
    write_settings,
)


def test_defaults_match_the_shipped_bindings():
    settings = default_settings()
    assert settings.master_volume == 0.8
    assert settings.music_volume == 0.45
    assert settings.sfx_volume == 0.8
    assert settings.fullscreen is False
    assert settings.scale == 1
    assert settings.screen_shake is True
    assert settings.show_fps is False
    assert settings.keybinds["attack"] == ["space"]
    assert settings.keybinds["move_up"] == ["up", "w"]
    assert set(settings.keybinds) == {action.value for action in Action}


def test_every_default_binding_round_trips():
    for names in default_settings().keybinds.values():
        for name in names:
            assert parse_key(key_name(parse_key(name))) == parse_key(name)


def test_key_name_covers_function_keys_and_modifiers():
    assert key_name(parse_key("f3")) == "f3"
    assert key_name(parse_key("f12")) == "f12"
    assert key_name(parse_key("left ctrl")) == "left ctrl"
    assert key_name(parse_key("q")) == "q"


def test_settings_path_lives_beside_the_save():
    assert settings_path().name == "settings.json"
    assert settings_path().parent.name == "hollow-shrine"


def test_round_trip(tmp_path):
    path = tmp_path / "settings.json"
    settings = Settings(
        master_volume=0.5,
        music_volume=0.1,
        sfx_volume=0.9,
        fullscreen=True,
        scale=2,
        screen_shake=False,
        show_fps=True,
        keybinds={"attack": ["j"]},
    )
    write_settings(settings, path)
    assert list(tmp_path.iterdir()) == [path]
    loaded = load_settings(path)
    # Loading overlays the file onto the defaults, so every action keeps a binding.
    for name in (
        "master_volume",
        "music_volume",
        "sfx_volume",
        "fullscreen",
        "scale",
        "screen_shake",
        "show_fps",
    ):
        assert getattr(loaded, name) == getattr(settings, name), name
    assert loaded.keybinds["attack"] == ["j"]
    assert loaded.keybinds["magic"] == default_settings().keybinds["magic"]


def test_missing_file_gives_defaults(tmp_path):
    assert load_settings(tmp_path / "nope.json") == default_settings()


def test_corrupt_file_gives_defaults(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{not json", encoding="utf-8")
    assert load_settings(path) == default_settings()


def test_partial_file_keeps_defaults_for_missing_keys(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"fullscreen": True}), encoding="utf-8")
    loaded = load_settings(path)
    assert loaded.fullscreen is True
    assert loaded.master_volume == 0.8
    assert loaded.keybinds == default_settings().keybinds


def test_volumes_are_clamped_to_the_unit_interval(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps({"master_volume": 5, "music_volume": -1, "sfx_volume": "loud"}),
        encoding="utf-8",
    )
    loaded = load_settings(path)
    assert loaded.master_volume == 1.0
    assert loaded.music_volume == 0.0
    assert loaded.sfx_volume == 0.8


def test_scale_must_be_a_supported_choice(tmp_path):
    path = tmp_path / "settings.json"
    for bad in (0, 4, -1, "2", True):
        path.write_text(json.dumps({"scale": bad}), encoding="utf-8")
        assert load_settings(path).scale == 1
    for good in SCALE_CHOICES:
        path.write_text(json.dumps({"scale": good}), encoding="utf-8")
        assert load_settings(path).scale == good


def test_wrong_types_keep_defaults(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps({"fullscreen": "yes", "show_fps": 1, "screen_shake": None}),
        encoding="utf-8",
    )
    loaded = load_settings(path)
    assert loaded.fullscreen is False
    assert loaded.show_fps is False
    assert loaded.screen_shake is True


def test_rebinding_an_action_is_loaded(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"keybinds": {"attack": ["j", "k"]}}), encoding="utf-8")
    loaded = load_settings(path)
    assert loaded.keybinds["attack"] == ["j", "k"]
    assert loaded.keybinds["magic"] == default_settings().keybinds["magic"]


def test_unknown_action_and_bad_key_names_are_ignored(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps({"keybinds": {"not_an_action": ["j"], "attack": ["not-a-key"]}}),
        encoding="utf-8",
    )
    loaded = load_settings(path)
    assert "not_an_action" not in loaded.keybinds
    assert loaded.keybinds["attack"] == ["space"]
