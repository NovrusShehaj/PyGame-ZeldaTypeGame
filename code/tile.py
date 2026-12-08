import pygame

from settings import TILESIZE


class Tile(pygame.sprite.Sprite):
    def __init__(
        self,
        pos,
        groups,
        sprite_type,
        surface: pygame.Surface | None = None,
        tile_id=None,
    ):
        super().__init__(groups)
        self.sprite_type = sprite_type
        if surface is None:
            surface = pygame.Surface((TILESIZE, TILESIZE))
        self.image = surface
        self.tile_id = tile_id

        if sprite_type == "object":
            self.rect = self.image.get_rect(topleft=(pos[0], pos[1] - TILESIZE))
        else:
            self.rect = self.image.get_rect(topleft=pos)
        self.hitbox = self.rect.inflate(0, -10)

        if self.sprite_type == "object" and self.tile_id is not None and 2 <= self.tile_id <= 7:
            self.hitbox = self.rect.copy()
            trunk_height = int(TILESIZE * 1.5)
            self.hitbox.height = trunk_height // 2
            self.hitbox.midbottom = self.rect.midbottom
            self.hitbox.width = TILESIZE // 2
            self.hitbox.centerx = self.rect.centerx
