"""The goal: defeat both Elders, open the shrine, beat the Warden, see the ending."""

import pygame
from tests.test_progress import _choose, _new_app

from game.scenes.ending import EndingScene, load_credit_lines
from game.scenes.gameplay import GameplayScene
from game.scenes.title import TitleScene


def _gameplay(game) -> GameplayScene:
    scene = game.scenes.top
    assert isinstance(scene, GameplayScene)
    return scene


def _unique(game, name: str):
    return next(enemy for enemy in game.level.enemies if enemy.stats.unique == name)


def _kill(game, name: str) -> None:
    """Defeat the unique enemy ``name`` with a single weapon hit."""
    enemy = _unique(game, name)
    enemy.health = 1
    enemy.invincible = False
    player = game.level.player
    enemy.pos.update(player.hitbox.centerx + 36, player.hitbox.centery)
    enemy.hitbox.center = (round(enemy.pos.x), round(enemy.pos.y))
    enemy.rect.center = enemy.hitbox.center
    game.level._damage_enemy(enemy, 9999)


def _start(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "New Game")
    return app


def test_elders_are_unique_and_the_warden_waits_in_the_shrine(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    scene = _gameplay(app)
    uniques = {enemy.stats.unique: enemy for enemy in scene.level.enemies if enemy.stats.unique}
    assert set(uniques) == {"elder_north", "elder_south"}
    assert uniques["elder_north"].stats.title == "Elder of the North"
    assert uniques["elder_south"].stats.title == "Elder of the South"

    scene.flags.update(elder_north=True, elder_south=True)
    scene.travel_to("shrine", "entrance")
    for _ in range(30):
        app.step()
    shrine = {enemy.stats.unique for enemy in scene.level.enemies if enemy.stats.unique}
    assert shrine == {"warden"}


def test_defeating_an_elder_sets_its_flag_and_saves(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    scene = _gameplay(app)
    assert scene.flags == {}
    _kill(app, "elder_north")
    assert scene.flags == {"elder_north": True}
    assert scene.defeated == {"elder_north"}
    assert (tmp_path / "save.json").exists(), "defeating a unique enemy must save"


def test_the_door_opens_only_after_both_elders(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    scene = _gameplay(app)
    _kill(app, "elder_north")
    assert scene.flags == {"elder_north": True}
    _kill(app, "elder_south")
    assert scene.flags == {"elder_north": True, "elder_south": True}
    assert scene.defeated == {"elder_north", "elder_south"}


def test_defeated_elders_stay_defeated_after_reloading(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _kill(app, "elder_north")
    _kill(app, "elder_south")

    app2 = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app2, "Continue")
    scene2 = _gameplay(app2)
    assert scene2.flags == {"elder_north": True, "elder_south": True}
    assert scene2.defeated == {"elder_north", "elder_south"}
    # The Elders must not come back to life in the restored world.
    assert not [enemy for enemy in scene2.level.enemies if enemy.stats.unique]


def test_defeating_the_warden_shows_the_ending(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    scene = _gameplay(app)
    scene.flags.update(elder_north=True, elder_south=True)
    scene.travel_to("shrine", "entrance")
    for _ in range(30):
        app.step()
    _kill(app, "warden")
    assert scene.flags["warden"] is True
    assert isinstance(app.scenes.top, EndingScene)


def test_ending_rolls_and_returns_to_the_title(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    scene = _gameplay(app)
    scene.flags.update(elder_north=True, elder_south=True)
    scene.travel_to("shrine", "entrance")
    for _ in range(30):
        app.step()
    _kill(app, "warden")
    ending = app.scenes.top
    assert isinstance(ending, EndingScene)
    assert ending.offset == 0

    # Confirm skips the scroll; a second confirm returns to the title.
    fake_keys.press(pygame.K_RETURN)
    app.step()
    fake_keys.release(pygame.K_RETURN)
    app.step()
    assert ending.finished

    fake_keys.press(pygame.K_RETURN)
    app.step()
    fake_keys.release(pygame.K_RETURN)
    assert isinstance(app.scenes.top, TitleScene)


def test_credits_come_from_the_marked_block_only():
    lines = load_credit_lines()
    texts = [text for text, _ in lines]
    assert texts[0] == "The Hollow Shrine"
    assert "Ninja Adventure Asset Pack" in texts
    assert "Wingtip Pixel" in texts
    # The licensing audit must not scroll past at the end of the game.
    assert not any("FLAGGED" in text or "do not ship" in text for text in texts)
    assert all(text == "" or "P0-08" not in text for text in texts)


def test_credits_fall_back_when_the_file_is_missing(tmp_path):
    lines = load_credit_lines(tmp_path / "nope.md")
    assert lines[0] == ("The Hollow Shrine", True)


def test_credits_fall_back_when_the_markers_are_missing(tmp_path):
    path = tmp_path / "CREDITS.md"
    path.write_text("# Credits\n\nNo markers here.\n", encoding="utf-8")
    assert load_credit_lines(path)[0] == ("The Hollow Shrine", True)
