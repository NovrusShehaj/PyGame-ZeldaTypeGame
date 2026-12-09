"""Y-sorted camera that draws the ground and then every visible sprite."""

import random

import pygame

from game.config import CAMERA_LERP, HEIGHT, WIDTH
from game.entities.player import Player


class YSortCameraGroup(pygame.sprite.Group):
    """Draw the world centred on the player, clamped to the map.

    The follow point eases toward the player. A shake offset is added on top
    and dies away, without dragging the resting position with it.
    """

    def __init__(self, ground: pygame.Surface) -> None:
        super().__init__()
        self.ground = ground
        self.ground_rect = ground.get_rect(topleft=(0, 0))
        self.base = pygame.Vector2()
        self.offset = pygame.Vector2()
        self._has_target = False
        self.shake_px = 0.0
        self.allow_shake = True

    def follow(self, player: Player, dt: float, view: tuple[int, int] = (WIDTH, HEIGHT)) -> None:
        """Move the camera toward the player, staying inside the map."""
        player_rect = player.rect
        assert player_rect is not None
        screen_w, screen_h = view
        map_w, map_h = self.ground.get_size()
        target_x = player_rect.centerx - screen_w // 2
        target_y = player_rect.centery - screen_h // 2
        target_x = max(0, min(target_x, max(0, map_w - screen_w)))
        target_y = max(0, min(target_y, max(0, map_h - screen_h)))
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
            shake_x = random.uniform(-self.shake_px, self.shake_px)
            shake_y = random.uniform(-self.shake_px, self.shake_px)
            self.shake_px = max(0.0, self.shake_px - 60 * max(dt, 1 / 60))
        self.offset.update(self.base.x + shake_x, self.base.y + shake_y)

    def shake(self, amount: float) -> None:
        """Kick the camera. Ignored when shake has been turned off."""
        if self.allow_shake:
            self.shake_px = max(self.shake_px, amount)

    def custom_draw(self, player: Player, surface: pygame.Surface) -> None:
        """Blit the ground and the sprites in this group onto ``surface``."""
        floor_offset = self.ground_rect.topleft - self.offset
        surface.blit(self.ground, floor_offset)

        for sprite in sorted(self.sprites(), key=_center_y):
            sprite_rect = sprite.rect
            if sprite_rect is None or sprite.image is None:
                continue
            surface.blit(sprite.image, sprite_rect.topleft - self.offset)


def _center_y(sprite: pygame.sprite.Sprite) -> int:
    rect = sprite.rect
    if rect is None:
        return 0
    return int(rect.centery)
