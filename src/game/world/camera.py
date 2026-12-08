"""Y-sorted camera that draws the ground and then every visible sprite."""

import pygame

from game.entities.player import Player


class YSortCameraGroup(pygame.sprite.Group):
    """Draw the world centred on the player, back to front by vertical position.

    The offset is not clamped, so the area outside the map is still black.
    """

    def __init__(self, ground: pygame.Surface) -> None:
        super().__init__()
        self.ground = ground
        self.ground_rect = ground.get_rect(topleft=(0, 0))
        self.offset = pygame.Vector2()

    def custom_draw(self, player: Player, surface: pygame.Surface) -> None:
        """Blit the ground and the sprites in this group onto ``surface``."""
        half_width = surface.get_width() // 2
        half_height = surface.get_height() // 2
        player_rect = player.rect
        assert player_rect is not None
        self.offset.x = player_rect.centerx - half_width
        self.offset.y = player_rect.centery - half_height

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
