import shutil

import pygame
import pytest

from game.data import DATA_DIR, DataError, load_game_data
from game.entities.tile import hitbox_from_rect
from game.paths import BASE_DIR


def copy_data(tmp_path):
    for name in (
        "player.toml",
        "weapons.toml",
        "objects.toml",
        "keybinds.toml",
        "enemies.toml",
        "magic.toml",
        "audio.toml",
    ):
        shutil.copy(DATA_DIR / name, tmp_path / name)


def test_real_data_loads_and_preserves_weapon_order():
    data = load_game_data()
    assert data.player.speed_px_s == 300
    assert data.player.attack_ms == 400
    assert data.player.anim_fps == 9
    assert data.player.switch_ms == 200
    assert data.player.spawn_id == 394
    assert data.player.health.base == 100
    assert data.enemies.by_id[390].name == "bamboo"
    assert data.enemies.by_id[391].name == "spirit"
    assert data.enemies.by_id[392].name == "raccoon"
    assert data.enemies.by_id[393].name == "squid"
    assert tuple(data.magic) == ("flame", "heal")
    assert list(data.weapons) == ["sword", "lance", "axe", "rapier", "sai"]
    assert data.weapons["lance"].cooldown_ms == 400
    assert data.objects.for_id(2).kind == "trunk"
    assert data.objects.for_id(2).width_px == 32
    assert data.objects.for_id(2).height_px == 48
    assert data.objects.for_id(0).kind == "inflate"
    assert data.objects.for_id(0).inflate_y == -10
    assert data.objects.for_id(8) == data.objects.default
    assert (BASE_DIR / "pyproject.toml").is_file()


def test_unknown_player_key_is_rejected(tmp_path):
    copy_data(tmp_path)
    path = tmp_path / "player.toml"
    path.write_text(path.read_text(encoding="utf-8") + "extra = 1\n", encoding="utf-8")
    with pytest.raises(DataError, match="unknown keys"):
        load_game_data(tmp_path)


def test_missing_weapon_graphic_is_rejected(tmp_path):
    copy_data(tmp_path)
    path = tmp_path / "weapons.toml"
    text = path.read_text(encoding="utf-8").replace(
        "weapons/sword/full.png", "weapons/sword/missing.png"
    )
    path.write_text(text, encoding="utf-8")
    with pytest.raises(DataError, match="Missing graphic"):
        load_game_data(tmp_path)


def test_bad_object_range_is_rejected(tmp_path):
    copy_data(tmp_path)
    path = tmp_path / "objects.toml"
    text = path.read_text(encoding="utf-8").replace('"2-7" = "trunk"', '"nope" = "trunk"')
    path.write_text(text, encoding="utf-8")
    with pytest.raises(DataError, match="assignment"):
        load_game_data(tmp_path)


def test_unknown_key_name_is_rejected(tmp_path):
    copy_data(tmp_path)
    path = tmp_path / "keybinds.toml"
    text = path.read_text(encoding="utf-8").replace('["f"]', '["not-a-key"]')
    path.write_text(text, encoding="utf-8")
    with pytest.raises(DataError, match="Unknown key"):
        load_game_data(tmp_path)


def test_trunk_hitbox_matches_the_previous_geometry():
    rules = load_game_data().objects
    rect = pygame.Rect(100, 200, 64, 128)
    trunk = hitbox_from_rect(rect, rules.for_id(4))
    assert trunk.width == 32
    assert trunk.height == 48
    assert trunk.midbottom == rect.midbottom
    assert trunk.centerx == rect.centerx
    assert hitbox_from_rect(rect, rules.for_id(1)) == rect.inflate(0, -10)
