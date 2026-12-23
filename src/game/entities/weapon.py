"""The weapon sprite shown beside the player during an attack."""

from collections.abc import Sequence

import pygame

from game.entities.player import Player


class Weapon(pygame.sprite.Sprite):
    """A directional weapon image placed against the player's current rect.

    The image is supplied by ``AssetManager``; this sprite does not load files.
    """

    def __init__(
        self,
        player: Player,
        groups: pygame.sprite.AbstractGroup | Sequence[pygame.sprite.AbstractGroup],
        image: pygame.Surface,
    ) -> None:
        super().__init__(groups)
        self.image = image
        direction = player.facing.value
        player_rect = player.rect
        assert player_rect is not None
        if direction == "right":
            self.rect = self.image.get_rect(midleft=player_rect.midright + pygame.Vector2(0, 16))
        elif direction == "left":
            self.rect = self.image.get_rect(midright=player_rect.midleft + pygame.Vector2(0, 16))
        elif direction == "down":
            self.rect = self.image.get_rect(midtop=player_rect.midbottom + pygame.Vector2(-10, 0))
        else:
            self.rect = self.image.get_rect(midbottom=player_rect.midtop + pygame.Vector2(-10, 0))
        self.hitbox = self.rect.copy()
        self.hit_ids: set[int] = set()
