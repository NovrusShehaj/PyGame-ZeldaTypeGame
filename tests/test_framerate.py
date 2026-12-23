import pygame
import pytest

from game.assets import AssetError, AssetManager
from game.config import MAX_DT
from game.ui import theme


class SequenceClock:
    """Returns a prepared list of millisecond ticks."""

    def __init__(self, steps: list[int]) -> None:
        self.steps = steps
        self.index = 0

    def tick(self, fps: int | None = None) -> int:
        step = self.steps[self.index]
        self.index += 1
        return step


def frame_millis(fps: int) -> list[int]:
    """Whole-millisecond ticks for one second at ``fps``, summing to 1000."""
    total = 1000
    ticks: list[int] = []
    consumed = 0
    for index in range(1, fps + 1):
        target = round(index * total / fps)
        ticks.append(target - consumed)
        consumed = target
    return ticks


@pytest.mark.parametrize("fps", [30, 60, 144])
def test_player_covers_the_same_distance_at_each_frame_rate(game, fake_keys, fps):
    ticks = frame_millis(fps)
    assert sum(ticks) == 1000
    game.clock = SequenceClock(ticks)
    player = game.level.player
    player.obstacle_sprites.empty()
    start = player.pos.x
    fake_keys.press(pygame.K_RIGHT)
    for _ in ticks:
        game.step()
    fake_keys.release(pygame.K_RIGHT)
    distance = player.pos.x - start
    assert distance == pytest.approx(player.speed, rel=0.02)


def test_a_long_frame_cannot_move_the_player_more_than_the_cap(game, fake_keys):
    game.clock = SequenceClock([1000])
    player = game.level.player
    player.obstacle_sprites.empty()
    start = player.pos.x
    fake_keys.press(pygame.K_RIGHT)
    game.step()
    assert player.pos.x - start == pytest.approx(player.speed * MAX_DT, rel=0.02)


def test_images_animations_and_fonts_are_cached(display):
    assets = AssetManager()
    sword = assets.image("weapons/sword/up.png")
    assert assets.image("weapons/sword/up.png") is sword
    walk = assets.animation("player/down")
    assert assets.animation("player/down") is walk
    assert len(walk) == 4
    font = assets.font(theme.FONT_NAME, 16)
    assert assets.font(theme.FONT_NAME, 16) is font
    assert assets.font(theme.FONT_NAME, 32) is not font
    with pytest.raises(AssetError, match="Missing asset"):
        assets.image("weapons/sword/missing.png")
