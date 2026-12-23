"""Saving and continuing through the real game: title screen, autosave, restore."""

import json

import pygame
import pytest

from game.save import AUTOSAVE_SECONDS, Progress, write_save
from game.scenes.gameplay import GameplayScene
from game.scenes.title import TitleScene


def _gameplay(game) -> GameplayScene:
    scene = game.scenes.top
    assert isinstance(scene, GameplayScene)
    return scene


def _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    monkeypatch.setattr("game.save.save_dir", lambda: tmp_path)
    monkeypatch.setattr("game.settings.save_dir", lambda: tmp_path)
    from game.app import App

    app = App()
    app.clock = fake_clock
    return app


def _confirm(fake_keys, app) -> None:
    """Press Enter on whatever the title screen has selected."""
    fake_keys.press(pygame.K_RETURN)
    app.step()
    fake_keys.release(pygame.K_RETURN)
    app.step()


def _choose(fake_keys, app, label: str) -> None:
    """Select ``label`` on the title screen by name, then confirm it.

    Every key is released and settled while the title is still on top, so no
    movement edge leaks into the gameplay scene that replaces it.
    """
    title = app.scenes.top
    assert isinstance(title, TitleScene)
    while title.choices[title.index] != label:
        fake_keys.press(pygame.K_DOWN)
        app.step()
        fake_keys.release(pygame.K_DOWN)
        app.step()
        assert app.scenes.top is title
    fake_keys.press(pygame.K_RETURN)
    app.step()
    fake_keys.release(pygame.K_RETURN)
    for _ in range(80):
        if not app.running or isinstance(app.scenes.top, GameplayScene):
            break
        app.step()


def test_title_offers_new_game_and_quit_without_a_save(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    assert isinstance(app.scenes.top, TitleScene)
    assert app.scenes.top.choices == ["New Game", "Settings", "Credits", "Quit"]
    assert app.scenes.top.index == 0


def test_title_offers_continue_when_a_save_exists(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    write_save(Progress(exp=120), tmp_path / "save.json")
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    title = app.scenes.top
    assert isinstance(title, TitleScene)
    assert title.choices == ["New Game", "Continue", "Settings", "Credits", "Quit"]
    assert title.index == 1, "Continue should be the default selection"


def test_new_game_starts_fresh(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    write_save(Progress(exp=999, flags={"elder_north": True}), tmp_path / "save.json")
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "New Game")
    scene = _gameplay(app)
    assert scene.flags == {}
    assert scene.level.player.exp == 0


def test_continue_restores_everything(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "New Game")
    scene = _gameplay(app)
    player = scene.level.player

    # Build a state worth restoring: an upgrade, damage, a flag, a different area.
    player.vitals.exp = 500
    assert player.try_upgrade("attack")
    player.vitals.exp = 340
    player.vitals.health.current = 77
    player.vitals.energy.current = 12
    player.weapon_index = 3
    player.spell_index = 1
    scene.mark_defeated("elder_north")
    scene.travel_to("grove", "entry")
    for _ in range(30):
        app.step()
    # Travelling rebuilt the level, so re-fetch the player: the old one is gone.
    player = scene.level.player
    assert player.attack_power == 12, "upgrades must survive the area change"
    assert player.weapon == "rapier", "equipment must survive the area change"
    player.pos.update(321.5, 456.25)
    player.hitbox.center = (round(player.pos.x), round(player.pos.y))
    scene.play_time_s = 125.0
    scene.save_now()

    saved = json.loads((tmp_path / "save.json").read_text(encoding="utf-8"))
    assert saved["area_id"] == "grove"
    assert saved["flags"] == {"elder_north": True}
    assert saved["defeated"] == ["elder_north"]
    assert saved["upgrades"]["attack"] == 12
    assert saved["costs"]["attack"] == 140

    # A brand-new app picks Continue by default.
    app2 = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    assert isinstance(app2.scenes.top, TitleScene)
    _choose(fake_keys, app2, "Continue")
    scene2 = _gameplay(app2)
    player2 = scene2.level.player
    assert scene2.area_id == "grove"
    assert scene2.flags == {"elder_north": True}
    assert scene2.defeated == {"elder_north"}
    assert player2.exp == 340
    assert player2.attack_power == 12
    assert player2.vitals.attack.cost == 140
    assert player2.health == 77
    assert player2.energy == pytest.approx(12, abs=1)
    assert player2.weapon == "rapier"
    assert player2.spell == "heal"
    assert (player2.pos.x, player2.pos.y) == (321.5, 456.25)
    # Play time keeps counting on the frames between saving and reading.
    assert scene2.play_time_s == pytest.approx(125.0, abs=2)


def test_restored_upgrade_costs_keep_growing(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "New Game")
    scene = _gameplay(app)
    player = scene.level.player
    player.vitals.exp = 1000
    assert player.try_upgrade("attack")
    cost_after_one = player.vitals.attack.cost
    scene.save_now()

    app2 = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app2, "Continue")
    player2 = _gameplay(app2).level.player
    assert player2.vitals.attack.cost == cost_after_one
    assert player2.try_upgrade("attack")
    assert player2.vitals.attack.cost > cost_after_one


def test_autosave_writes_at_intervals(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "New Game")
    scene = _gameplay(app)
    scene.level.player.vitals.exp = 55
    assert not (tmp_path / "save.json").exists()
    frames = int(AUTOSAVE_SECONDS * 60) + 600
    for _ in range(frames):
        app.step()
    assert (tmp_path / "save.json").exists()
    saved = json.loads((tmp_path / "save.json").read_text(encoding="utf-8"))
    assert saved["exp"] == 55


def test_autosave_saves_on_area_change(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "New Game")
    scene = _gameplay(app)
    scene.level.player.vitals.exp = 88
    scene.travel_to("grove", "entry")
    for _ in range(30):
        app.step()
    saved = json.loads((tmp_path / "save.json").read_text(encoding="utf-8"))
    assert saved["area_id"] == "grove"
    assert saved["exp"] == 88


def test_autosave_saves_after_an_upgrade(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "New Game")
    scene = _gameplay(app)
    scene.level.player.vitals.exp = 500
    fake_keys.press(pygame.K_TAB)
    app.step()
    fake_keys.release(pygame.K_TAB)
    fake_keys.press(pygame.K_RETURN)
    app.step()
    fake_keys.release(pygame.K_RETURN)
    saved = json.loads((tmp_path / "save.json").read_text(encoding="utf-8"))
    assert saved["upgrades"]["health"] == 120


def test_corrupt_save_shows_a_notice_and_starts_fresh(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    (tmp_path / "save.json").write_text("{broken", encoding="utf-8")
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    title = app.scenes.top
    assert isinstance(title, TitleScene)
    assert title.choices == ["New Game", "Settings", "Credits", "Quit"]
    assert "corrupt save" in title.notice
    assert (tmp_path / "save.corrupt").exists()
    _choose(fake_keys, app, "New Game")
    assert _gameplay(app).level.player.exp == 0


def test_quit_on_the_title_screen_stops_the_game(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    app = _new_app(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    _choose(fake_keys, app, "Quit")
    assert app.running is False
