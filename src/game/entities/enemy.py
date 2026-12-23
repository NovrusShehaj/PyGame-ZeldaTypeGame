"""Monsters that idle, chase and attack the player."""

from collections.abc import Sequence

import pygame

from game.assets import AssetManager
from game.data import EnemyCatalog, EnemyStats
from game.entities.entity import Action, Entity, Facing
from game.timers import Cooldown


class Enemy(Entity):
    """An ``Entity`` whose animation folders are ``idle``, ``move`` and ``attack``.

    Distance to the player picks the state: idle beyond the notice radius, chase
    inside it, and attack inside the attack radius once the cooldown is ready.
    ``resistance`` is the knockback speed in pixels per second.
    """

    def __init__(
        self,
        pos: tuple[int, int],
        groups: pygame.sprite.AbstractGroup | Sequence[pygame.sprite.AbstractGroup],
        obstacle_sprites: pygame.sprite.Group,
        assets: AssetManager,
        stats: EnemyStats,
        catalog: EnemyCatalog,
        player: Entity,
    ) -> None:
        super().__init__(groups)
        self.name = stats.name
        self.stats = stats
        self.catalog = catalog
        self.player = player
        self.obstacle_sprites = obstacle_sprites
        self.animations = {
            action: assets.animation(f"monsters/{stats.art_folder}/{action}", digits_only=True)
            for action in ("idle", "move", "attack")
        }
        self.image = self.animations["idle"][0]
        self.rect = self.image.get_rect(topleft=pos)
        self.hitbox = self.rect.inflate(-16, -16)
        self.pos = pygame.Vector2(self.hitbox.center)
        self.action = Action.IDLE
        self.speed = stats.speed_px_s
        self.anim_fps = 8
        self.health = float(stats.health)
        self.attacking = False
        self.pending_hit = False
        self._knocking = False
        self.attack_cooldown = Cooldown(stats.attack_cooldown_ms)
        self.hurt = Cooldown(catalog.iframe_ms)
        self.knockback = Cooldown(catalog.knockback_ms)

    @property
    def status(self) -> str:
        """Monster folders are named after the action, not the facing."""
        return self.action.value

    def update(self, dt: float) -> None:
        """Choose a state, animate and move."""
        if self.health <= 0:
            return
        if self.invincible and not self.hurt.active:
            self.invincible = False
        self._update_ai()
        self.animate(dt)
        if self.facing is Facing.LEFT and self.image is not None:
            center = self.rect.center if self.rect is not None else self.hitbox.center
            self.image = pygame.transform.flip(self.image, True, False)
            self.rect = self.image.get_rect(center=center)
        self.move(dt)

    def consume_attack(self) -> bool:
        """True on the single frame an attack begins."""
        if not self.pending_hit:
            return False
        self.pending_hit = False
        return True

    def take_hit(self, amount: float, source: Entity) -> bool:
        """Apply damage and knock the monster away from ``source``."""
        if self.invincible or self.health <= 0:
            return False
        self.health = max(0, self.health - amount)
        self.invincible = True
        self.flash_s = 0.08
        self.hurt.start(self.catalog.iframe_ms)
        away = pygame.Vector2(self.hitbox.center) - pygame.Vector2(source.hitbox.center)
        if away.length_squared() == 0:
            away.update(0, -1)
        self.direction = away.normalize()
        self.speed = self.stats.resistance
        self._knocking = True
        self.knockback.start(self.catalog.knockback_ms)
        return True

    def _update_ai(self) -> None:
        if self._knocking:
            if self.knockback.active:
                self.action = Action.MOVE
                return
            self._knocking = False
            self.speed = self.stats.speed_px_s
        if self.attacking:
            self.direction.update(0, 0)
            self.action = Action.ATTACK
            if self.attack_cooldown.ready:
                self.attacking = False
            return
        offset = pygame.Vector2(self.player.hitbox.center) - pygame.Vector2(self.hitbox.center)
        distance = offset.length()
        if distance <= self.stats.attack_radius and self.attack_cooldown.ready:
            self.attacking = True
            self.pending_hit = True
            self.attack_cooldown.start(self.stats.attack_cooldown_ms)
            self.direction.update(0, 0)
            self.action = Action.ATTACK
            return
        if 0 < distance <= self.stats.notice_radius:
            self.direction = offset.normalize()
            self.action = Action.MOVE
            self.facing = Facing.LEFT if self.direction.x < 0 else Facing.RIGHT
            return
        self.direction.update(0, 0)
        self.action = Action.IDLE
