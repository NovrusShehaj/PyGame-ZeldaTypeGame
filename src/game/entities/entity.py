"""Shared sprite base: float position, hitbox movement, animation and flicker."""

import math
from collections.abc import Iterable, Sequence
from enum import Enum
from typing import Protocol, cast

import pygame


class Facing(Enum):
    """The four directions a character can face. Values match the animation folder names."""

    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


class Action(Enum):
    """What a character is doing. Combined with ``Facing`` to pick an animation."""

    IDLE = "idle"
    MOVE = "move"
    ATTACK = "attack"


class _HasHitbox(Protocol):
    """A sprite that carries a collision rectangle."""

    hitbox: pygame.Rect


class Entity(pygame.sprite.Sprite):
    """A moving sprite with a float position and a separate collision box.

    ``pos`` is the hitbox centre and keeps sub-pixel movement. ``rect`` and
    ``hitbox`` are integer rectangles derived from it. The animation name for
    walking is the facing value on its own (``up``, not ``up_move``) because
    those are the folder names already on disk. Idle and attack append
    ``_idle`` and ``_attack``.
    """

    def __init__(
        self,
        groups: pygame.sprite.AbstractGroup | Sequence[pygame.sprite.AbstractGroup],
    ) -> None:
        super().__init__(groups)
        self.direction = pygame.Vector2()
        self.speed = 0.0
        self.facing = Facing.DOWN
        self.action = Action.MOVE
        self.frame_index = 0.0
        self.anim_fps = 0.0
        self.animations: dict[str, Sequence[pygame.Surface]] = {}
        self.obstacle_sprites: pygame.sprite.Group = pygame.sprite.Group()
        self.invincible = False
        self.flash_s = 0.0
        self.reduce_flashing = False
        self.image = pygame.Surface((1, 1), pygame.SRCALPHA)
        self.rect = self.image.get_rect()
        self.hitbox = self.rect.copy()
        self.pos = pygame.Vector2(self.hitbox.center)

    @property
    def status(self) -> str:
        """Animation key derived from facing and action, matching the existing folders."""
        if self.action is Action.MOVE:
            return self.facing.value
        return f"{self.facing.value}_{self.action.value}"

    def move(self, dt: float) -> None:
        """Move ``speed`` pixels per second and resolve collisions one axis at a time."""
        if self.direction.magnitude() != 0:
            self.direction = self.direction.normalize()

        self.pos.x += self.direction.x * self.speed * dt
        target_x = round(self.pos.x)
        self.hitbox.centerx = target_x
        self.collide("horizontal")
        if self.hitbox.centerx != target_x:
            self.pos.x = float(self.hitbox.centerx)

        self.pos.y += self.direction.y * self.speed * dt
        target_y = round(self.pos.y)
        self.hitbox.centery = target_y
        self.collide("vertical")
        if self.hitbox.centery != target_y:
            self.pos.y = float(self.hitbox.centery)

        rect = self.rect
        assert rect is not None
        rect.center = self.hitbox.center

    def collide(self, axis: str) -> None:
        """Push the hitbox out of obstacles along ``horizontal`` or ``vertical``."""
        obstacles = self.obstacle_sprites
        near = getattr(obstacles, "near", None)
        candidates: Iterable[pygame.sprite.Sprite] = (
            near(self.hitbox) if callable(near) else obstacles
        )
        for raw in candidates:
            sprite = cast(_HasHitbox, raw)
            if not sprite.hitbox.colliderect(self.hitbox):
                continue
            if axis == "horizontal":
                if self.direction.x > 0:
                    self.hitbox.right = sprite.hitbox.left
                elif self.direction.x < 0:
                    self.hitbox.left = sprite.hitbox.right
            elif axis == "vertical":
                if self.direction.y > 0:
                    self.hitbox.bottom = sprite.hitbox.top
                elif self.direction.y < 0:
                    self.hitbox.top = sprite.hitbox.bottom

    def animate(self, dt: float) -> None:
        """Advance the current animation by ``anim_fps`` frames per second."""
        frames = self.animations[self.status]
        self.frame_index += self.anim_fps * dt
        if self.frame_index >= len(frames):
            self.frame_index = 0
        self.image = frames[int(self.frame_index)]
        self.rect = self.image.get_rect(center=self.hitbox.center)
        self._apply_flash(dt)
        self.flicker()

    def _apply_flash(self, dt: float) -> None:
        if self.flash_s <= 0 or self.image is None:
            return
        self.flash_s = max(0.0, self.flash_s - dt)
        if self.reduce_flashing:
            return
        flashed = self.image.copy()
        flashed.fill((255, 255, 255), special_flags=pygame.BLEND_RGB_ADD)
        self.image = flashed

    def flicker(self) -> None:
        """Pulse a copy of the image while ``invincible`` is set. Shared frames stay untouched."""
        if not self.invincible or self.image is None:
            return
        if self.reduce_flashing:
            dimmed = self.image.copy()
            dimmed.set_alpha(160)
            self.image = dimmed
            return
        visible = math.sin(pygame.time.get_ticks() / 60) >= 0
        flickered = self.image.copy()
        flickered.set_alpha(255 if visible else 0)
        self.image = flickered
