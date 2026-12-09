"""The player character: input, weapons, magic, animation and collision."""

from collections.abc import Callable, Mapping, Sequence

import pygame

from game.assets import AssetManager
from game.config import ATTACK_RECOVERY_MS, ATTACK_WINDUP_MS
from game.data import PLAYER_ANIMATION_FOLDERS, PlayerStats, SpellStats, WeaponStats
from game.entities.entity import Action, Entity, Facing
from game.entities.vitals import STAT_NAMES, Vitals
from game.input import Action as InputAction
from game.input import Input
from game.timers import Cooldown


class Player(Entity):
    """The controlled character.

    Attack, magic and switching are edge-triggered. Movement is not: held
    directions keep the player moving. While an attack or spell is active the
    player cannot move or switch. The frame an attack ends, the animation
    returns to the walking pose; idle waits until the following frame.
    """

    def __init__(
        self,
        pos: tuple[int, int],
        groups: pygame.sprite.AbstractGroup | Sequence[pygame.sprite.AbstractGroup],
        obstacle_sprites: pygame.sprite.Group,
        create_attack: Callable[[], None],
        destroy_attack: Callable[[], None],
        cast_spell: Callable[[str], None],
        assets: AssetManager,
        stats: PlayerStats,
        weapons: Mapping[str, WeaponStats],
        spells: Mapping[str, SpellStats],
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
        self.anim_fps = stats.anim_fps
        self.stats = stats
        self.vitals = Vitals(stats)
        self.speed = self.vitals.speed.value
        self.weapons = weapons
        self.spells = spells
        self.controls = controls
        self.obstacle_sprites = obstacle_sprites
        self.create_attack = create_attack
        self.destroy_attack = destroy_attack
        self.cast_spell = cast_spell

        self.attacking = False
        self._spawn_weapon = False
        self._weapon_shown = False
        self._swing_ms = 0.0
        self.attack_duration_ms = stats.attack_ms
        self.attack_cooldown = Cooldown(stats.attack_ms)
        self.switch_cooldown = Cooldown(stats.switch_ms)
        self.hurt = Cooldown(stats.iframe_ms)
        self.weapon_names = tuple(weapons)
        self.weapon_index = 0
        self.spell_names = tuple(spells)
        self.spell_index = 0
        self.switch_highlight = ""

    @property
    def weapon(self) -> str:
        """Name of the equipped weapon."""
        return self.weapon_names[self.weapon_index]

    @property
    def spell(self) -> str:
        """Name of the selected spell."""
        return self.spell_names[self.spell_index]

    @property
    def health(self) -> float:
        """Current health."""
        return self.vitals.health.current

    @property
    def energy(self) -> float:
        """Current energy."""
        return self.vitals.energy.current

    @property
    def exp(self) -> int:
        """Experience available to spend."""
        return self.vitals.exp

    @property
    def attack_power(self) -> float:
        """The attack stat added to weapon damage."""
        return self.vitals.attack.value

    @property
    def magic_power(self) -> float:
        """The magic stat added to spell strength."""
        return self.vitals.magic.value

    def update(self, dt: float) -> None:
        """Read input, expire timers, pick an animation and move."""
        if self.invincible and not self.hurt.active:
            self.invincible = False
        if self.health <= 0:
            self.direction.update(0, 0)
            self.animate(dt)
            return
        self.speed = self.vitals.speed.value
        self._read_input()
        self._update_cooldowns(dt)
        self._update_action()
        self.animate(dt)
        self.move(dt)

    def regenerate(self, dt: float) -> None:
        """Restore energy over time."""
        self.vitals.regenerate(dt)

    def gain_exp(self, amount: int) -> None:
        """Add experience from a defeated monster."""
        self.vitals.exp += amount

    def heal(self, amount: float) -> None:
        """Restore health up to the current maximum."""
        self.vitals.heal(amount)

    def take_damage(self, amount: float) -> bool:
        """Lose health unless the player is currently invincible."""
        if self.invincible or self.health <= 0:
            return False
        self.vitals.health.current = max(0, self.vitals.health.current - amount)
        self.invincible = True
        self.flash_s = 0.08
        self.hurt.start(self.stats.iframe_ms)
        return True

    def try_upgrade(self, name: str) -> bool:
        """Spend EXP on ``name`` when it is one of the five stats."""
        if name not in STAT_NAMES:
            return False
        upgraded = self.vitals.upgrade(name)
        if upgraded:
            self.speed = self.vitals.speed.value
        return upgraded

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
            self._spawn_weapon = True
            self._begin_attack(self.stats.attack_ms + weapon.cooldown_ms)

        if self.controls.just_pressed(InputAction.MAGIC):
            spell = self.spells[self.spell]
            if self.energy >= spell.cost:
                self.vitals.energy.current -= spell.cost
                self._spawn_weapon = False
                self._begin_attack(self.stats.attack_ms)
                self.cast_spell(self.spell)

        if self.controls.just_pressed(InputAction.NEXT_WEAPON) and self.switch_cooldown.ready:
            self.switch_cooldown.start()
            self.switch_highlight = "weapon"
            self.weapon_index = (self.weapon_index + 1) % len(self.weapon_names)

        if self.controls.just_pressed(InputAction.NEXT_MAGIC) and self.switch_cooldown.ready:
            self.switch_cooldown.start()
            self.switch_highlight = "magic"
            self.spell_index = (self.spell_index + 1) % len(self.spell_names)

    def _begin_attack(self, duration_ms: int) -> None:
        self.attacking = True
        self.attack_duration_ms = duration_ms
        self._swing_ms = 0.0
        self._weapon_shown = False
        self.attack_cooldown.start(duration_ms)

    def _update_cooldowns(self, dt: float) -> None:
        if not self.attacking:
            return
        self._swing_ms += dt * 1000
        if self._spawn_weapon and not self._weapon_shown and self._swing_ms >= ATTACK_WINDUP_MS:
            self.create_attack()
            self._weapon_shown = True
        recovery_at = self.attack_duration_ms - ATTACK_RECOVERY_MS
        if self._weapon_shown and self._swing_ms >= recovery_at:
            self.destroy_attack()
            self._weapon_shown = False
        if self.attack_cooldown.ready:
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
