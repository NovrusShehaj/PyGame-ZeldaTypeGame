"""Save files: atomic writes, schema migration, corrupt-save recovery."""

import json

import pytest

from game import save as save_module
from game.save import (
    SCHEMA_VERSION,
    Progress,
    has_save,
    load_save,
    save_dir,
    save_path,
    write_save,
)


def test_save_dir_is_per_user_and_named_after_the_game():
    path = save_dir()
    assert path.name == "hollow-shrine"
    assert path.is_absolute()
    assert save_path().name == "save.json"


def test_round_trip_preserves_every_field(tmp_path):
    path = tmp_path / "save.json"
    progress = Progress(
        area_id="grove",
        spawn_name="entry",
        x=123.5,
        y=678.25,
        health=80,
        energy=12.5,
        exp=340,
        weapon_index=3,
        spell_index=1,
        upgrades={"attack": 2, "health": 1},
        costs={"attack": 196, "health": 140},
        flags={"elder_north": True},
        defeated=["elder_north"],
        play_time_s=321.5,
    )
    write_save(progress, path)
    loaded, reason = load_save(path)
    assert reason == ""
    assert loaded is not None
    for name in Progress.__dataclass_fields__:
        if name != "saved_at":
            assert getattr(loaded, name) == getattr(progress, name), name
    assert loaded.saved_at > 0


def test_write_is_atomic_and_leaves_no_temp_file(tmp_path):
    path = tmp_path / "save.json"
    write_save(Progress(), path)
    assert list(tmp_path.iterdir()) == [path]
    assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == SCHEMA_VERSION


def test_has_save(tmp_path):
    path = tmp_path / "save.json"
    assert not has_save(path)
    path.write_text("", encoding="utf-8")
    assert not has_save(path)
    write_save(Progress(), path)
    assert has_save(path)


def test_missing_save_is_not_an_error(tmp_path):
    loaded, reason = load_save(tmp_path / "nope.json")
    assert loaded is None
    # A first run has nothing to report, so the title screen shows no notice.
    assert reason == ""


def test_corrupt_save_is_backed_up_and_reported(tmp_path):
    path = tmp_path / "save.json"
    path.write_text("{not json at all", encoding="utf-8")
    loaded, reason = load_save(path)
    assert loaded is None
    assert "corrupt save" in reason
    assert not path.exists()
    backup = tmp_path / "save.corrupt"
    assert backup.read_text(encoding="utf-8") == "{not json at all"


def test_non_object_json_is_corrupt(tmp_path):
    path = tmp_path / "save.json"
    path.write_text("[1, 2, 3]", encoding="utf-8")
    loaded, reason = load_save(path)
    assert loaded is None
    assert "not a JSON object" in reason


def test_schema_0_migrates_forward(tmp_path):
    path = tmp_path / "save.json"
    path.write_text(json.dumps({"area_id": "grove", "exp": 50}), encoding="utf-8")
    loaded, reason = load_save(path)
    assert reason == ""
    assert loaded.schema_version == 1
    assert loaded.area_id == "grove"
    assert loaded.exp == 50
    assert loaded.costs == {}


def test_newer_schema_is_rejected_without_losing_the_file(tmp_path):
    path = tmp_path / "save.json"
    path.write_text(json.dumps({"schema_version": SCHEMA_VERSION + 1}), encoding="utf-8")
    loaded, reason = load_save(path)
    assert loaded is None
    assert "newer" in reason


def test_unknown_keys_are_ignored(tmp_path):
    path = tmp_path / "save.json"
    write_save(Progress(exp=7), path)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["a_field_from_a_future_build"] = {"x": 1}
    path.write_text(json.dumps(data), encoding="utf-8")
    loaded, reason = load_save(path)
    assert reason == ""
    assert loaded.exp == 7


def test_hand_edited_values_are_clamped(tmp_path):
    path = tmp_path / "save.json"
    data = {
        "schema_version": 1,
        "health": -50,
        "energy": -1,
        "exp": -99,
        "weapon_index": -4,
        "x": 12.5,
        "flags": {"a": True, "b": False, "c": "yes", "d": 1},
        "area_id": "",
        "spawn_name": None,
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    loaded, reason = load_save(path)
    assert reason == ""
    assert loaded.health == 0
    assert loaded.energy == 0
    assert loaded.exp == 0
    assert loaded.weapon_index == 0
    assert loaded.x == 12.5
    # Non-boolean flag values are dropped, not guessed at.
    assert loaded.flags == {"a": True, "b": False}
    assert loaded.area_id == "overworld"
    assert loaded.spawn_name == "start"


def test_wrong_types_fall_back_to_defaults_instead_of_crashing(tmp_path):
    path = tmp_path / "save.json"
    data = {
        "schema_version": 1,
        "x": "12.5",
        "exp": "lots",
        "health": None,
        "upgrades": {"attack": "high", "magic": 2},
        "flags": {"elder_north": "true"},
        "defeated": "elder_north",
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    loaded, reason = load_save(path)
    assert reason == ""
    assert loaded.x == 0.0
    assert loaded.exp == 0
    assert loaded.health == 100.0
    assert loaded.upgrades == {"magic": 2}
    assert loaded.flags == {}
    assert loaded.defeated == []


def test_write_failure_raises_save_error_and_cleans_up(tmp_path, monkeypatch):
    path = tmp_path / "save.json"

    def boom(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(save_module.os, "replace", boom)
    with pytest.raises(save_module.SaveError, match="Could not write save file"):
        write_save(Progress(), path)
    assert not (tmp_path / "save.tmp").exists()
