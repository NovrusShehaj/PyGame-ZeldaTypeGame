"""Phase 4: pause, camera clamp, settings conflicts, scaling and the debug gate."""

import pygame

from game.config import HEIGHT, WIDTH
from game.present import integer_scale
from game.settings import assign_button, assign_key, default_settings


def test_integer_scale_letterboxes():
    assert integer_scale((WIDTH, HEIGHT)) == 1
    assert integer_scale((WIDTH * 2, HEIGHT * 2)) == 2
    assert integer_scale((WIDTH * 2 + 100, HEIGHT)) == 1


def test_camera_clamps_to_the_map(game):
    camera = game.level.visible
    player = game.level.player
    player.rect.center = (0, 0)
    player.hitbox.center = (0, 0)
    camera.follow(player, 1)
    assert camera.base.x == 0
    assert camera.base.y == 0
    map_w, map_h = camera.ground.get_size()
    player.rect.center = (map_w + 500, map_h + 500)
    player.hitbox.center = player.rect.center
    camera.follow(player, 1)
    assert camera.base.x == max(0, map_w - WIDTH)
    assert camera.base.y == max(0, map_h - HEIGHT)


def test_escape_pauses_and_freezes_the_player(game, fake_keys):
    player = game.level.player
    start = player.pos.x
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    game.step()
    assert game.scenes.top.__class__.__name__ == "PauseScene"
    fake_keys.press(pygame.K_RIGHT)
    game.step()
    assert player.pos.x == start
    assert game.running is True


def test_key_conflict_is_rejected_and_a_free_key_is_accepted():
    settings = default_settings()
    assert assign_key(settings, "magic", "space") is not None
    assert settings.keybinds["magic"] != ["space"]
    assert assign_key(settings, "magic", "l") is None
    assert settings.keybinds["magic"] == ["l"]


def test_button_conflict_is_rejected():
    settings = default_settings()
    assert assign_button(settings, "magic", settings.buttons["attack"]) is not None
    assert assign_button(settings, "magic", 9) is None
    assert settings.buttons["magic"] == 9


def test_debug_overlay_requires_the_flag(display, fake_keys, fake_clock, tmp_path, monkeypatch):
    from game.app import App

    monkeypatch.setattr("game.save.save_dir", lambda: tmp_path)
    monkeypatch.setattr("game.settings.save_dir", lambda: tmp_path)
    app = App(debug=False)
    app.clock = fake_clock
    fake_keys.press(pygame.K_RETURN)
    app.step()
    fake_keys.release(pygame.K_RETURN)
    for _ in range(80):
        if app.scenes.top.__class__.__name__ == "GameplayScene":
            break
        app.step()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F3))
    app.step()
    assert app.level.debug_visible is False


def test_hit_flash_starts_when_the_player_is_hurt(game):
    player = game.level.player
    assert player.take_damage(5)
    assert player.flash_s > 0
