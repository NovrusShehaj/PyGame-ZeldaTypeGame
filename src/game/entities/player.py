"""The player character: input, weapons, animation and collision."""

from collections.abc import Callable, Mapping, Sequence

import pygame

from game.assets import AssetManager
from game.data import PLAYER_ANIMATION_FOLDERS, PlayerStats, WeaponStats
from game.entities.entity import Action, Entity, Facing
from game.input import Action as InputAction
from game.input import Input
from game.timers import Cooldown


class Player(Entity):
    """The controlled character.

    Attack, magic and weapon switching are edge-triggered. Movement is not:
    held directions keep the player moving. While an attack (or the magic
    placeholder) is active the player cannot move or switch weapons. The frame
    an attack ends, the animation returns to the walking pose; the idle pose
    waits until the following frame, which is how the previous controller behaved.
    """

    def __init__(
        self,
        pos: tuple[int, int],
        groups: pygame.sprite.AbstractGroup | Sequence[pygame.sprite.AbstractGroup],
        obstacle_sprites: pygame.sprite.Group,
        create_attack: Callable[[], None],
        destroy_attack: Callable[[], None],
        assets: AssetManager,
        stats: PlayerStats,
        weapons: Mapping[str, WeaponStats],
        controls: Input,
    ) -> None:
        super().__init__(groups)
        self.animations = {
            folder: assets.animation(f"player/{folder}") for folder in PLAYER_ANIMATION_FOLDERS
        }
        self.image = self.animations["down_idle"][0]
        self.rect = self.image.get_rect(topleft=pos)
        self.hitbox = self.rect.inflate(0, stats.hitbox_inflate_y)
        self.pos = pygame.Vector2(self.hitbox.center)
        self.facing = Facing.DOWN
        self.action = Action.MOVE
        self.speed = stats.speed_px_s
        self.anim_fps = stats.anim_fps
        self.stats = stats
        self.weapons = weapons
        self.controls = controls
        self.obstacle_sprites = obstacle_sprites
        self.create_attack = create_attack
        self.destroy_attack = destroy_attack

        self.attacking = False
        self.attack_duration_ms = stats.attack_ms
        self.attack_cooldown = Cooldown(stats.attack_ms)
        self.switch_cooldown = Cooldown(stats.switch_ms)
        self.weapon_names = tuple(weapons)
        self.weapon_index = 0

    @property
    def weapon(self) -> str:
        """Name of the equipped weapon."""
        return self.weapon_names[self.weapon_index]

    def update(self, dt: float) -> None:
        """Read input, expire timers, pick an animation and move."""
        self._read_input()
        self._update_cooldowns()
        self._update_action()
        self.animate(dt)
        self.move(dt)

    def _read_input(self) -> None:
        if self.attacking:
            return
        vector = self.controls.move_vector()
        self.direction.update(vector)
        if vector.x > 0:
            self.facing = Facing.RIGHT
            self.action = Action.MOVE
        elif vector.x < 0:
            self.facing = Facing.LEFT
            self.action = Action.MOVE
        elif vector.y < 0:
            self.facing = Facing.UP
            self.action = Action.MOVE
        elif vector.y > 0:
            self.facing = Facing.DOWN
            self.action = Action.MOVE

        if self.controls.just_pressed(InputAction.ATTACK):
            weapon = self.weapons[self.weapon]
            self._begin_attack(self.stats.attack_ms + weapon.cooldown_ms)
            self.create_attack()

        if self.controls.just_pressed(InputAction.MAGIC):
            self._begin_attack(self.stats.attack_ms)
            print("magic")

        if self.controls.just_pressed(InputAction.NEXT_WEAPON) and self.switch_cooldown.ready:
            self.switch_cooldown.start()
            count = len(self.weapon_names)
            self.weapon_index = (self.weapon_index + 1) % count

    def _begin_attack(self, duration_ms: int) -> None:
        self.attacking = True
        self.attack_duration_ms = duration_ms
        self.attack_cooldown.start(duration_ms)

    def _update_cooldowns(self) -> None:
        if self.attacking and self.attack_cooldown.ready:
            self.attacking = False
            self.destroy_attack()

    def _update_action(self) -> None:
        if self.direction.x == 0 and self.direction.y == 0 and self.action is Action.MOVE:
            self.action = Action.IDLE
        if self.attacking:
            self.direction.update(0, 0)
            if self.action is not Action.ATTACK:
                self.action = Action.ATTACK
        elif self.action is Action.ATTACK:
            self.action = Action.MOVE
