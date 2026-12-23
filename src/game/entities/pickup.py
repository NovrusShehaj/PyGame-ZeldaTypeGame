"""Pickups: health and energy orbs dropped by defeated monsters."""

import math
from collections.abc import Sequence

import pygame

from game.assets import AssetManager
from game.timers import Cooldown

# Pickups vanish after this long so the ground never fills up.
LIFETIME_MS = 15_000
BOB_AMPLITUDE = 3.0
BOB_HZ = 2.0
# The pickup only lands after the death effect has had a moment to play.
SPAWN_DELAY_MS = 350

KINDS = ("health", "energy")
ICONS = {"health": "particles/heal/heal.png", "energy": "particles/flame/fire.png"}
SOUNDS = {"health": "heal", "energy": "fire"}


class Pickup(pygame.sprite.Sprite):
    """A collectible orb. Bobs in place, fades near the end of its life, then vanishes."""

    def __init__(
        self,
        kind: str,
        amount: float,
        pos: tuple[float, float],
        groups: pygame.sprite.AbstractGroup | Sequence[pygame.sprite.AbstractGroup],
        assets: AssetManager,
    ) -> None:
        super().__init__(groups)
        if kind not in KINDS:
            raise ValueError(f"Unknown pickup kind {kind!r}")
        self.kind = kind
        self.amount = amount
        self.base = pygame.Vector2(pos)
        self.icon = assets.image(ICONS[kind])
        self.image = self.icon
        self.rect = self.image.get_rect(center=pos)
        self.life = Cooldown(LIFETIME_MS)
        self.life.start()
        self.age = Cooldown(SPAWN_DELAY_MS)
        self.age.start()
        self.collected = False

    @property
    def collectable(self) -> bool:
        """True once the orb has settled on the ground."""
        return self.age.ready and not self.collected

    def update(self, dt: float) -> None:
        """Bob, fade out near the end, and disappear when the lifetime is over."""
        if self.life.ready:
            self.kill()
            return
        ticks = pygame.time.get_ticks()
        bob = math.sin(ticks / 1000 * BOB_HZ * math.tau) * BOB_AMPLITUDE
        center = (self.base.x, self.base.y + bob)
        if self.life.remaining_ms < 3000:
            # Blink during the last three seconds so the player sees it leaving.
            alpha = 255 if (ticks // 150) % 2 == 0 else 90
            faded = self.icon.copy()
            faded.set_alpha(alpha)
            self.image = faded
        else:
            self.image = self.icon
        self.rect = self.image.get_rect(center=center)
