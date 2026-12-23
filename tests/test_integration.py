"""Scripted playthroughs against the real app: seed in, deterministic outcome out.

Every test drives the game the way a player would — key presses and steps
through ``App.step``, with a seeded generator and a frozen clock. The level is
touched directly only to place an actor for the scene to act upon.
"""

import pygame
import pytest
from tests.test_progress import _choose

from game.config import TILESIZE
from game.save import load_save
from game.scenes.game_over import GameOverScene
from game.scenes.gameplay import GameplayScene
from game.scenes.pause import PauseScene

SEED = 11


def _start(display, fake_keys, fake_clock, tmp_path, monkeypatch, seed: int = SEED):
    """A fresh app on a new game with a seeded world, saving to a scratch dir."""
    monkeypatch.setattr("game.save.save_dir", lambda: tmp_path)
    monkeypatch.setattr("game.settings.save_dir", lambda: tmp_path)
    from game.app import App

    app = App(seed=seed)
    app.clock = fake_clock
    _choose(fake_keys, app, "New Game")
    return app


def _gameplay(app) -> GameplayScene:
    scene = app.scenes.top
    assert isinstance(scene, GameplayScene)
    return scene


def _tap(app, fake_keys, key: int, frames: int = 1) -> None:
    """Press ``key`` for one frame, release, then let ``frames`` more pass."""
    fake_keys.press(key)
    app.step()
    fake_keys.release(key)
    for _ in range(frames):
        app.step()


def _walk_to(app, col: int, row: int) -> None:
    """Put the player on a tile centre. Test setup, not gameplay."""
    player = app.level.player
    player.pos.update(col * TILESIZE + TILESIZE // 2, row * TILESIZE + TILESIZE // 2)
    player.hitbox.center = (round(player.pos.x), round(player.pos.y))
    if player.rect is not None:
        player.rect.center = player.hitbox.center


def _nearest(app, name: str):
    """The living enemy of ``name`` closest to the player."""
    player = app.level.player
    enemies = [enemy for enemy in app.level.enemies if enemy.name == name]
    assert enemies, f"no {name} in this area"
    return min(
        enemies,
        key=lambda enemy: (
            (enemy.hitbox.centerx - player.hitbox.centerx) ** 2
            + (enemy.hitbox.centery - player.hitbox.centery) ** 2
        ),
    )


def test_scripted_input_kills_a_monster_and_grants_exp(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    """Stand beside a bamboo, mash attack, and watch its EXP arrive."""
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    level = app.level
    player = level.player
    enemy = _nearest(app, "bamboo")
    # Place it in reach: the sword hangs from the player's mid-height, so the
    # monster shares the player's hitbox centre rather than a tile centre.
    enemy.pos.update(player.hitbox.centerx + 40, player.hitbox.centery)
    enemy.hitbox.center = (round(enemy.pos.x), round(enemy.pos.y))
    assert enemy.rect is not None
    enemy.rect.center = enemy.hitbox.center
    _tap(app, fake_keys, pygame.K_RIGHT, frames=0)  # face right, toward it

    start_exp = player.exp
    for _ in range(200):
        # Release and step first: a KEYDOWN pumped in the same frame as the
        # previous KEYUP is not seen as a new press edge.
        _tap(app, fake_keys, pygame.K_SPACE, frames=1)
        if enemy not in level.enemies:
            break
    assert enemy not in level.enemies, "the bamboo never died"
    assert player.exp == start_exp + enemy.stats.exp


def test_dying_opens_game_over_and_retry_rebuilds(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    """Let a monster finish the player, then retry from the game-over menu."""
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    scene = _gameplay(app)
    enemy = _nearest(app, "squid")
    _walk_to(app, enemy.hitbox.centerx // TILESIZE, enemy.hitbox.centery // TILESIZE + 1)

    for _ in range(900):
        app.step()
        if isinstance(app.scenes.top, GameOverScene):
            break
    assert isinstance(app.scenes.top, GameOverScene)
    assert scene.level.player.health == 0
    dead_level = scene.level

    _tap(app, fake_keys, pygame.K_RETURN, frames=2)
    assert isinstance(app.scenes.top, GameplayScene)
    # Retry rebuilds the level inside the same scene object.
    assert scene.level is not dead_level, "retry should build a fresh level"
    assert scene.level.player.health > 0


def test_pause_freezes_the_world_and_resume_continues_it(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    """Pause, hold a direction, resume: the player moved only after resuming."""
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    player = app.level.player
    frozen_at = player.pos.x

    _tap(app, fake_keys, pygame.K_ESCAPE, frames=0)
    assert isinstance(app.scenes.top, PauseScene)
    fake_keys.press(pygame.K_RIGHT)
    for _ in range(30):
        app.step()
    assert player.pos.x == frozen_at, "the world advanced while paused"

    _tap(app, fake_keys, pygame.K_ESCAPE, frames=0)
    assert isinstance(app.scenes.top, GameplayScene)
    for _ in range(30):
        app.step()
    fake_keys.release(pygame.K_RIGHT)
    assert player.pos.x > frozen_at


def test_save_reload_restores_the_same_state(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    """Change the world, save, rebuild a scene from the file, and compare."""
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    scene = _gameplay(app)
    player = scene.level.player
    player.vitals.exp = 480
    player.vitals.health.current = 61.0
    scene.flags["keeper_met"] = True
    _walk_to(app, 20, 24)
    scene.save_now()
    before = scene.capture()

    progress, reason = load_save()
    assert progress is not None, reason
    fresh = GameplayScene(app, scene.on_save, scene.on_victory)
    fresh.apply(progress)
    after = fresh.capture()

    for field in ("area_id", "spawn_name", "exp", "health", "energy", "weapon_index"):
        assert getattr(after, field) == pytest.approx(getattr(before, field)), field
    assert after.flags == before.flags
    assert (after.x, after.y) == pytest.approx((before.x, before.y))


def test_walking_through_a_transition_changes_area_and_saves(
    display, fake_keys, fake_clock, tmp_path, monkeypatch
):
    """The grove transition fires from movement, fades, and lands the player."""
    app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
    scene = _gameplay(app)
    _walk_to(app, 0, 31)
    for _ in range(80):
        app.step()
    assert isinstance(app.scenes.top, GameplayScene)
    assert scene.area_id == "grove"
    assert scene.level._player_tile() == (9, 4)

    progress, reason = load_save()
    assert progress is not None, reason
    assert progress.area_id == "grove"


def test_one_seed_builds_one_world(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    """Two runs with the same seed place the same grass variants in the same cells."""
    layouts = []
    for _ in range(2):
        app = _start(display, fake_keys, fake_clock, tmp_path, monkeypatch)
        layouts.append(_grass_layout(app.level))
        app.scenes.pop()
    assert layouts[0], "the overworld should have grass"
    assert layouts[0] == layouts[1]


def _grass_layout(level) -> list[tuple[tuple[int, int], int]]:
    """Each grass tile's position and which of the loaded frames it uses."""
    frames = level.assets.animation("grass")
    layout: list[tuple[tuple[int, int], int]] = []
    for sprite in level.visible.sprites():
        if getattr(sprite, "sprite_type", "") != "grass" or sprite.rect is None:
            continue
        variant = next((index for index, frame in enumerate(frames) if frame is sprite.image), -1)
        layout.append((sprite.rect.topleft, variant))
    return sorted(layout)
