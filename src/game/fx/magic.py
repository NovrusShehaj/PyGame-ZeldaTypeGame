"""Flame tiles cast in a line. They damage attackables and then burn out."""

from collections.abc import Sequence

import pygame


class Flame(pygame.sprite.Sprite):
    """One fire tile. ``damage`` is applied by the level when it overlaps a target."""

    def __init__(
        self,
        pos: tuple[float, float],
        frames: Sequence[pygame.Surface],
        damage: float,
        groups: pygame.sprite.AbstractGroup | Sequence[pygame.sprite.AbstractGroup],
    ) -> None:
        super().__init__(groups)
        self.frames = tuple(frames)
        self.damage = damage
        self.hit_ids: set[int] = set()
        self.frame_index = 0.0
        self.anim_fps = 12.0
        self.image = self.frames[0]
        self.rect = self.image.get_rect(center=pos)
        self.hitbox = self.rect.inflate(-8, -8)

    def update(self, dt: float) -> None:
        """Play the fire animation once."""
        self.frame_index += self.anim_fps * dt
        if self.frame_index >= len(self.frames):
            self.kill()
            return
        center = self.rect.center if self.rect is not None else self.hitbox.center
        self.image = self.frames[int(self.frame_index)]
        self.rect = self.image.get_rect(center=center)
        self.hitbox.center = self.rect.center
