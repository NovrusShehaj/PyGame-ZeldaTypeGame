"""Static map sprites and their hitboxes."""

from collections.abc import Sequence

import pygame

from game.config import TILESIZE
from game.data import HitboxSpec


class Tile(pygame.sprite.Sprite):
    """A boundary, grass tuft or world object.

    Object sprites are one tile taller than the grid, so they are shifted up
    and stand on the cell they were painted in. Hitboxes come from
    ``data/objects.toml``: the default shrinks the rect, and tree ids use the
    trunk style so the player can walk behind the canopy.
    """

    def __init__(
        self,
        pos: tuple[int, int],
        groups: pygame.sprite.AbstractGroup | Sequence[pygame.sprite.AbstractGroup],
        sprite_type: str,
        surface: pygame.Surface | None = None,
        tile_id: int | None = None,
        hitbox: HitboxSpec | None = None,
    ) -> None:
        super().__init__(groups)
        self.sprite_type = sprite_type
        self.tile_id = tile_id
        if surface is None:
            surface = pygame.Surface((TILESIZE, TILESIZE))
        self.image = surface
        if sprite_type == "object":
            self.rect = self.image.get_rect(topleft=(pos[0], pos[1] - TILESIZE))
        else:
            self.rect = self.image.get_rect(topleft=pos)
        spec = hitbox if hitbox is not None else HitboxSpec(kind="inflate", inflate_y=-10)
        self.hitbox = hitbox_from_rect(self.rect, spec)


def hitbox_from_rect(rect: pygame.Rect, spec: HitboxSpec) -> pygame.Rect:
    """Derive a collision rect from ``rect`` using ``spec``."""
    if spec.kind == "trunk":
        hitbox = rect.copy()
        hitbox.height = spec.height_px
        hitbox.midbottom = rect.midbottom
        hitbox.width = spec.width_px
        hitbox.centerx = rect.centerx
        return hitbox
    return rect.inflate(spec.inflate_x, spec.inflate_y)
