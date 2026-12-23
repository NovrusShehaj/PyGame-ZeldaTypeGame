"""Unit tests for the Phase 4/5 support modules: menus, grid, logging, culling.

These exercise small pieces directly rather than through a whole playthrough,
so a failure points at one module.
"""

import logging
import sys

import pygame
import pytest

from game.config import HEIGHT, WIDTH
from game.scenes.credits import CreditsScene, credit_roll
from game.scenes.pause import PauseScene, _find_gameplay
from game.scenes.settings_menu import SettingsScene
from game.world.camera import YSortCameraGroup, _center_y
from game.world.grid import ObstacleGrid


class _Sprite(pygame.sprite.Sprite):
    """A sprite with a hitbox and an optional update method."""

    def __init__(self, rect: pygame.Rect) -> None:
        super().__init__()
        self.image = pygame.Surface(rect.size)
        self.rect = rect
        self.hitbox = rect.copy()


class _Mover(_Sprite):
    """A sprite whose ``update`` is overridden, so the camera treats it as dynamic."""

    def update(self, dt: float) -> None:
        self.rect.x += 0


# --- Obstacle grid ----------------------------------------------------------


def test_grid_returns_only_nearby_sprites():
    grid = ObstacleGrid(64)
    near = _Sprite(pygame.Rect(0, 0, 64, 64))
    far = _Sprite(pygame.Rect(2000, 2000, 64, 64))
    grid.add(near, far)
    found = grid.near(pygame.Rect(0, 0, 32, 32))
    assert near in found
    assert far not in found


def test_grid_tracks_sprites_added_and_removed():
    grid = ObstacleGrid(64)
    sprite = _Sprite(pygame.Rect(0, 0, 64, 64))
    grid.add(sprite)
    assert grid.near(pygame.Rect(0, 0, 10, 10)) == [sprite]
    sprite.kill()
    assert grid.near(pygame.Rect(0, 0, 10, 10)) == []
    again = _Sprite(pygame.Rect(0, 0, 64, 64))
    grid.add(again)
    assert grid.near(pygame.Rect(0, 0, 10, 10)) == [again]


def test_grid_skips_sprites_without_a_hitbox():
    grid = ObstacleGrid(64)
    plain = pygame.sprite.Sprite()
    plain.image = pygame.Surface((8, 8))
    plain.rect = pygame.Rect(0, 0, 8, 8)
    grid.add(plain)
    assert grid.near(pygame.Rect(0, 0, 8, 8)) == []


def test_grid_deduplicates_a_sprite_spanning_cells():
    grid = ObstacleGrid(64)
    big = _Sprite(pygame.Rect(0, 0, 200, 200))
    grid.add(big)
    found = grid.near(pygame.Rect(0, 0, 200, 200))
    assert found == [big]


# --- Camera -----------------------------------------------------------------


class _Recorder:
    """Stands in for the draw surface and records every blit."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.size = (width, height)
        self.blits: list[pygame.Rect] = []

    def get_width(self) -> int:
        return self.size[0]

    def get_height(self) -> int:
        return self.size[1]

    def blit(self, source: pygame.Surface, dest: tuple[int, int]) -> pygame.Rect:
        rect = pygame.Rect(dest, source.get_size())
        self.blits.append(rect)
        return rect


def test_camera_culls_sprites_outside_the_view():
    ground = pygame.Surface((4000, 4000))
    camera = YSortCameraGroup(ground)
    onscreen = _Sprite(pygame.Rect(100, 100, 32, 32))
    offscreen = _Sprite(pygame.Rect(3000, 3000, 32, 32))
    camera.add(onscreen, offscreen)
    camera.offset.update(0, 0)

    view = camera._view_rect(_Recorder())
    assert view.colliderect(onscreen.rect)
    assert not view.colliderect(offscreen.rect)

    # The off-screen sprite stays in the sort order but is never blitted.
    surface = _Recorder()
    camera.custom_draw(None, surface)
    drawn = [rect.topleft for rect in surface.blits]
    assert onscreen.rect.topleft in drawn
    assert offscreen.rect.topleft not in drawn


def test_camera_caches_static_order_and_resorts_when_it_changes():
    ground = pygame.Surface((2000, 2000))
    camera = YSortCameraGroup(ground)
    static = _Sprite(pygame.Rect(0, 50, 10, 10))
    mover = _Mover(pygame.Rect(0, 10, 10, 10))
    camera.add(static, mover)
    list(camera._draw_order())  # builds the cache
    first = camera._static_order
    assert first is not None and static in first
    list(camera._draw_order())
    assert camera._static_order is first, "static order should be cached between draws"
    camera.add(_Sprite(pygame.Rect(0, 90, 10, 10)))
    list(camera._draw_order())
    assert camera._static_order is not first, "adding a sprite should invalidate the cache"


def test_draw_order_is_sorted_by_vertical_centre():
    ground = pygame.Surface((500, 500))
    camera = YSortCameraGroup(ground)
    low = _Sprite(pygame.Rect(0, 300, 10, 10))
    high = _Sprite(pygame.Rect(0, 10, 10, 10))
    camera.add(low, high)
    assert [_center_y(s) for s in camera._draw_order()] == sorted([_center_y(low), _center_y(high)])


def test_camera_lerp_moves_toward_the_target_without_jumping():
    ground = pygame.Surface((4000, 4000))

    class _Player:
        def __init__(self, rect: pygame.Rect) -> None:
            self.rect = rect

    player = _Player(pygame.Rect(2000, 2000, 64, 64))
    camera = YSortCameraGroup(ground)
    camera.follow(player, 0.0)
    start = camera.base.x
    assert start == pytest.approx(2000 + 32 - WIDTH // 2), "the first follow snaps"

    # Teleport the player: the camera now has a gap to close.
    player.rect.x += 600
    camera.follow(player, 1 / 60)
    step = camera.base.x - start
    assert 0 < step < 600, f"one 16 ms frame should ease, not snap (moved {step})"

    # A long frame blends fully and lands on the new clamped target.
    camera.follow(player, 1.0)
    assert camera.base.x == pytest.approx(2600 + 32 - WIDTH // 2)


def test_camera_shake_can_be_disabled():
    ground = pygame.Surface((2000, 2000))
    camera = YSortCameraGroup(ground)
    camera.allow_shake = False
    camera.shake(50)
    assert camera.shake_px == 0


# --- Pause ------------------------------------------------------------------


def test_pause_finds_the_gameplay_scene(game):
    assert _find_gameplay(game) is game.scenes.stack[0]


def test_pause_has_the_three_choices(game):
    scene = PauseScene(game)
    assert scene.choices == ("Resume", "Settings", "Quit to Title")
    assert scene.blocks_update and scene.draws_below


def test_quit_to_title_saves_and_replaces_the_stack(game):
    scene = game.scenes.stack[0]
    scene.save_now = lambda: None  # type: ignore[method-assign]
    pause = PauseScene(game)
    game.scenes.push(pause)
    pause._quit_to_title()
    assert len(game.scenes) == 1
    assert game.scenes.top.__class__.__name__ == "TitleScene"


# --- Settings menu ----------------------------------------------------------


def test_settings_sliders_move_by_five_percent(game):
    menu = SettingsScene(game)
    menu.index = menu.rows.index("master")
    before = game.settings.master_volume
    menu._adjust(1)
    assert game.settings.master_volume == pytest.approx(min(1.0, before + 0.05))
    menu._adjust(-1)
    menu._adjust(-1)
    assert game.settings.master_volume == pytest.approx(max(0.0, before - 0.05))


def test_settings_toggles_flip(game):
    menu = SettingsScene(game)
    for row, attribute in (
        ("fullscreen", "fullscreen"),
        ("shake", "screen_shake"),
        ("flash", "reduce_flashing"),
        ("fps", "show_fps"),
    ):
        menu.index = menu.rows.index(row)
        before = getattr(game.settings, attribute)
        menu._adjust(1)
        assert getattr(game.settings, attribute) is not before


def test_settings_scale_cycles_through_the_choices(game):
    menu = SettingsScene(game)
    menu.index = menu.rows.index("scale")
    seen = set()
    for _ in range(3):
        menu._adjust(1)
        seen.add(game.settings.scale)
    assert seen == {1, 2, 3}


def test_settings_remap_rejects_a_taken_key(game):
    menu = SettingsScene(game)
    menu.capturing = "magic"
    menu._bind_key("space")  # attack already owns space
    assert "already bound" in menu.message
    assert game.settings.keybinds["magic"] != ["space"]
    assert menu.capturing is None


def test_settings_remap_accepts_a_free_key(game):
    menu = SettingsScene(game)
    menu.capturing = "magic"
    menu._bind_key("l")
    assert game.settings.keybinds["magic"] == ["l"]
    assert "is l" in menu.message


def test_settings_button_remap_sets_a_button(game):
    menu = SettingsScene(game)
    menu.capturing = "magic"
    menu._bind_button(9)
    assert game.settings.buttons["magic"] == 9


# --- Credits ----------------------------------------------------------------


def test_credits_show_the_roll_licenses_trademark_and_version():
    """P6-05: the in-game credits are the player-facing roll, never the audit tables."""
    import game

    texts = [text for text, _ in credit_roll()]
    assert texts[0] == "The Hollow Shrine"
    assert "Licenses" in texts and "Trademarks" in texts
    assert '"Zelda" is a trademark of Nintendo.' in texts
    assert texts[-2:] == ["Version", game.__version__]
    assert not any("|" in text or "FLAGGED" in text or "P0-08" in text for text in texts)
    assert all(len(text) <= 60 for text in texts), "every line must fit on screen"


def test_credits_draw_scroll_and_loop(game):
    scene = CreditsScene(game)
    surface = pygame.Surface((WIDTH, HEIGHT))
    before = scene.scroll
    scene.update(0.5)
    assert scene.scroll > before
    scene.draw(surface)
    scene.update(1000.0)  # far past the last line
    assert scene.scroll == 0.0, "the roll starts again after it has scrolled away"


# --- Logging ----------------------------------------------------------------


def test_logging_writes_a_rotating_file(tmp_path):
    from game import logs

    for handler in list(logs.logger.handlers):
        logs.logger.removeHandler(handler)
    try:
        logger = logs.setup_logging(tmp_path)
        logger.info("hello from the test")
        for handler in logger.handlers:
            handler.flush()
        text = (tmp_path / logs.LOG_NAME).read_text(encoding="utf-8")
        assert "hello from the test" in text
        assert f"The Hollow Shrine {__import__('game').__version__}" in text
    finally:
        for handler in list(logs.logger.handlers):
            logs.logger.removeHandler(handler)
            handler.close()


def test_crash_hook_writes_a_report(tmp_path):
    from game import logs

    logger = logging.getLogger("game")
    hook_saved = sys.excepthook
    try:
        logs.install_crash_hook(tmp_path)
        try:
            raise RuntimeError("boom")
        except RuntimeError:
            kind, value, tb = sys.exc_info()
            assert kind is not None and tb is not None
            sys.excepthook(kind, value, tb)
        reports = list(tmp_path.glob("crash-*.log"))
        assert len(reports) == 1
        body = reports[0].read_text(encoding="utf-8")
        assert "RuntimeError: boom" in body
        assert "game: The Hollow Shrine" in body
        assert "os:" in body
    finally:
        sys.excepthook = hook_saved
        logger.handlers.clear()


def test_logging_survives_an_unwritable_directory(tmp_path):
    """A read-only log location must not stop the game from starting."""
    from game import logs

    blocker = tmp_path / "not-a-directory"
    blocker.write_text("x", encoding="utf-8")
    for handler in list(logs.logger.handlers):
        logs.logger.removeHandler(handler)
    try:
        logger = logs.setup_logging(blocker / "logs")
        logger.warning("still alive")
    finally:
        for handler in list(logs.logger.handlers):
            logs.logger.removeHandler(handler)
