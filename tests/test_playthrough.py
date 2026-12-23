"""A complete playthrough: new game, both Elders, the shrine, the Warden, the ending.

This drives the real game loop and the real defeat path. Only two shortcuts are
taken, both of which are marked: the player is moved by setting its position
instead of walking, and each boss is reduced to 1 health before the final blow.
Everything else, including the door check, the flags, the saves and the scene
changes, is the shipped code.
"""

import json

import pygame
from tests.test_progress import _choose, _new_app

from game.scenes.ending import EndingScene
from game.scenes.gameplay import GameplayScene
from game.scenes.title import TitleScene


def _scene(app) -> GameplayScene:
    scene = app.scenes.top
    assert isinstance(scene, GameplayScene)
    return scene


def _teleport(app, col: int, row: int) -> None:
    """Shortcut 1: place the player on a tile instead of walking there."""
    player = _scene(app).level.player
    player.pos.update(col * 64 + 32, row * 64 + 32)
    player.hitbox.center = (round(player.pos.x), round(player.pos.y))
    player.rect.center = player.hitbox.center


def _defeat(app, unique: str) -> None:
    """Shortcut 2: reduce a boss to 1 health, then land one real weapon hit."""
    scene = _scene(app)
    boss = next(enemy for enemy in scene.level.enemies if enemy.stats.unique == unique)
    boss.health = 1
    player = scene.level.player
    boss.pos.update(player.hitbox.centerx + 36, player.hitbox.centery)
    boss.hitbox.center = (round(boss.pos.x), round(boss.pos.y))
    boss.rect.center = boss.hitbox.center
    scene.level._damage_enemy(boss, 9999)


def _settle(app, frames: int = 30) -> None:
    for _ in range(frames):
        app.step()


def test_a_full_playthrough_reaches_the_ending(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    assert isinstance(app.scenes.top, TitleScene)

    # New Game.
    _choose(fake_keys, app, "New Game")
    scene = _scene(app)
    assert scene.area_id == "overworld"
    assert scene.flags == {}

    # The shrine door is shut.
    _teleport(app, 27, 3)
    app.step()
    assert scene.area_id == "overworld"

    # The northern Elder, then the southern Elder.
    _teleport(app, 27, 6)
    _defeat(app, "elder_north")
    assert scene.flags == {"elder_north": True}
    _teleport(app, 42, 43)
    _defeat(app, "elder_south")
    assert scene.flags == {"elder_north": True, "elder_south": True}

    # The door now opens into the shrine.
    _teleport(app, 27, 3)
    app.step()
    _settle(app)
    assert scene.area_id == "shrine"
    assert {enemy.stats.unique for enemy in scene.level.enemies if enemy.stats.unique} == {"warden"}

    # The Warden falls and the ending rolls.
    _defeat(app, "warden")
    assert scene.flags["warden"] is True
    assert isinstance(app.scenes.top, EndingScene)

    # Skip the scroll and return to the title.
    for _ in range(2):
        fake_keys.press(pygame.K_RETURN)
        app.step()
        fake_keys.release(pygame.K_RETURN)
        app.step()
    assert isinstance(app.scenes.top, TitleScene)

    # The finished game was saved.
    saved = json.loads((tmp_path / "save.json").read_text(encoding="utf-8"))
    assert saved["flags"] == {"elder_north": True, "elder_south": True, "warden": True}
    assert sorted(saved["defeated"]) == ["elder_north", "elder_south", "warden"]
    assert saved["exp"] == 300 + 400 + 1000


def test_continuing_a_finished_game_leaves_the_valley_cleared(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "New Game")
    for unique, tile in (("elder_north", (27, 6)), ("elder_south", (42, 43))):
        _teleport(app, *tile)
        _defeat(app, unique)
    _teleport(app, 27, 3)
    app.step()
    _settle(app)
    _defeat(app, "warden")

    app2 = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app2, "Continue")
    scene2 = _scene(app2)
    assert scene2.area_id == "shrine"
    assert not [enemy for enemy in scene2.level.enemies if enemy.stats.unique]
    assert scene2.flags["warden"] is True
