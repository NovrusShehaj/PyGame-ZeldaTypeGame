"""Y-sorted camera that draws the ground and then every visible sprite.

Performance notes: sprites that never move (tiles) keep a cached draw order,
only movers are re-sorted each frame, and only sprites intersecting the view
are blitted. The result is pixel-identical to sorting and blitting everything.
"""

import heapq
import random
from collections.abc import Iterator

import pygame

from game.config import CAMERA_LERP, HEIGHT, WIDTH
from game.entities.player import Player


class YSortCameraGroup(pygame.sprite.Group):
    """Draw the world centred on the player, clamped to the map.

    The follow point eases toward the player. A shake offset is added on top
    and dies away, without dragging the resting position with it.
    """

    def __init__(self, ground: pygame.Surface, rng: random.Random | None = None) -> None:
        super().__init__()
        self.ground = ground
        self.ground_rect = ground.get_rect(topleft=(0, 0))
        self.base = pygame.Vector2()
        self.offset = pygame.Vector2()
        self._has_target = False
        self.shake_px = 0.0
        self.allow_shake = True
        # ``rng`` feeds the shake; None keeps the module-level ``random``
        # functions, which tests can pin.
        self.rng = rng
        self._static_order: list[pygame.sprite.Sprite] | None = None

    def add_internal(self, sprite: pygame.sprite.Sprite, layer: int | None = None) -> None:
        self._static_order = None
        super().add_internal(sprite, layer)

    def remove_internal(self, sprite: pygame.sprite.Sprite) -> None:
        self._static_order = None
        super().remove_internal(sprite)

    def empty(self) -> None:
        self._static_order = None
        super().empty()

    def follow(self, player: Player, dt: float, view: tuple[int, int] = (WIDTH, HEIGHT)) -> None:
        """Move the camera toward the player, staying inside the map."""
        player_rect = player.rect
        assert player_rect is not None
        screen_w, screen_h = view
        map_w, map_h = self.ground.get_size()
        target_x = clamp_axis(player_rect.centerx - screen_w // 2, map_w, screen_w)
        target_y = clamp_axis(player_rect.centery - screen_h // 2, map_h, screen_h)
        if not self._has_target:
            self.base.update(target_x, target_y)
            self._has_target = True
        else:
            blend = min(1.0, CAMERA_LERP * dt) if dt > 0 else 1.0
            self.base.x += (target_x - self.base.x) * blend
            self.base.y += (target_y - self.base.y) * blend
        shake_x = 0.0
        shake_y = 0.0
        if self.shake_px > 0 and self.allow_shake:
            shake_x = self._uniform(-self.shake_px, self.shake_px)
            shake_y = self._uniform(-self.shake_px, self.shake_px)
            self.shake_px = max(0.0, self.shake_px - 60 * max(dt, 1 / 60))
        self.offset.update(self.base.x + shake_x, self.base.y + shake_y)

    def _uniform(self, low: float, high: float) -> float:
        if self.rng is not None:
            return self.rng.uniform(low, high)
        return random.uniform(low, high)

    def shake(self, amount: float) -> None:
        """Kick the camera. Ignored when shake has been turned off."""
        if self.allow_shake:
            self.shake_px = max(self.shake_px, amount)

    def custom_draw(self, player: Player, surface: pygame.Surface) -> None:
        """Blit the ground and the sprites in this group onto ``surface``."""
        floor_offset = self.ground_rect.topleft - self.offset
        surface.blit(self.ground, floor_offset)
        view = self._view_rect(surface)
        for sprite in self._draw_order():
            sprite_rect = sprite.rect
            if sprite_rect is None or sprite.image is None:
                continue
            if not view.colliderect(sprite_rect):
                continue
            surface.blit(sprite.image, sprite_rect.topleft - self.offset)

    def _view_rect(self, surface: pygame.Surface) -> pygame.Rect:
        """The on-screen window expressed in world coordinates."""
        return pygame.Rect(
            round(self.offset.x) - 1,
            round(self.offset.y) - 1,
            surface.get_width() + 2,
            surface.get_height() + 2,
        )

    def _draw_order(self) -> Iterator[pygame.sprite.Sprite]:
        """Y-sorted sprites: cached static tiles merged with the moving sprites."""
        if self._static_order is None:
            static = sorted(
                (sprite for sprite in self.sprites() if not self._moves(sprite)),
                key=_center_y,
            )
            self._static_order = static
        movers = sorted(
            (sprite for sprite in self.sprites() if self._moves(sprite)),
            key=_center_y,
        )
        return heapq.merge(self._static_order, movers, key=_center_y)

    @staticmethod
    def _moves(sprite: pygame.sprite.Sprite) -> bool:
        """True for sprites that animate or reposition themselves."""
        return type(sprite).update is not pygame.sprite.Sprite.update


def _center_y(sprite: pygame.sprite.Sprite) -> int:
    rect = sprite.rect
    if rect is None:
        return 0
    return int(rect.centery)


def clamp_axis(target: float, map_size: int, view_size: int) -> float:
    """Keep the view inside the map on one axis, or centre a map smaller than the view.

    Small interiors such as the Keeper's Grove used to sit in the top-left corner
    with black space to the right and below; now they sit in the middle (P6-06).
    """
    if map_size <= view_size:
        return -((view_size - map_size) // 2)
    return max(0, min(target, map_size - view_size))
