"""Build the overworld, run combat and draw the debug spawn markers."""

from collections import Counter
from collections.abc import Callable, Sequence
from random import Random, choice, random
from typing import TypeVar

import pygame

from game.assets import AssetManager
from game.audio import AudioManager
from game.config import HEAVY_HIT, HIT_STOP_FRAMES, TILESIZE
from game.data import DataError, GameData
from game.debug import debug
from game.entities.enemy import Enemy
from game.entities.pickup import SOUNDS as PICKUP_SOUNDS
from game.entities.pickup import Pickup
from game.entities.player import Player
from game.entities.tile import Tile
from game.entities.weapon import Weapon
from game.fx.magic import Flame
from game.fx.particles import LEAF_EFFECTS, AnimationPlayer
from game.input import Input
from game.ui import theme
from game.world.area import Area, Npc
from game.world.camera import YSortCameraGroup
from game.world.grid import ObstacleGrid
from game.world.spawns import find_spawn
from game.world.tilemap import Spawn, TileMap

_FACING_VECTORS = {
    "right": pygame.Vector2(1, 0),
    "left": pygame.Vector2(-1, 0),
    "down": pygame.Vector2(0, 1),
    "up": pygame.Vector2(0, -1),
}

_T = TypeVar("_T")


class Level:
    """One loaded area: sprites, combat, the player and the monsters."""

    def __init__(
        self,
        area: Area,
        spawn_name: str,
        assets: AssetManager,
        data: GameData,
        controls: Input,
        audio: AudioManager,
        on_player_death: Callable[[], None],
        on_transition: Callable[[str, str], None] | None = None,
        on_unique_defeated: Callable[[str], None] | None = None,
        flags: dict[str, bool] | None = None,
        rng: Random | None = None,
    ) -> None:
        self.area = area
        self.assets = assets
        self.data = data
        self.controls = controls
        self.audio = audio
        self.on_player_death = on_player_death
        self.on_transition = on_transition
        self.on_unique_defeated = on_unique_defeated
        # Shared by reference with the gameplay scene, so a flag set anywhere is
        # visible to the door check and to the save file.
        self.flags: dict[str, bool] = flags if flags is not None else {}
        # A seeded generator makes grass variants, leaf effects and drops
        # reproducible; None keeps the module-level ``random`` functions.
        self.rng = rng
        self.visible = YSortCameraGroup(assets.ground(area.folder / area.ground), rng=rng)
        self.obstacles: ObstacleGrid = ObstacleGrid(TILESIZE)
        self.attackables: pygame.sprite.Group = pygame.sprite.Group()
        self.attacks: pygame.sprite.Group = pygame.sprite.Group()
        self.enemies: pygame.sprite.Group = pygame.sprite.Group()
        self.pickups: pygame.sprite.Group = pygame.sprite.Group()
        self.current_attack: Weapon | None = None
        self.debug_visible = False
        self.player_dead = False
        self.hit_stop = 0
        self.reduce_flashing = False
        self.allow_shake = True
        assets.preload_level(data.weapons)
        self.particles = AnimationPlayer(assets, self.visible)
        self.tilemap = TileMap(area, TILESIZE)
        self.spawns: tuple[Spawn, ...] = self.tilemap.spawns
        self._spawn_name = spawn_name
        self._create_map()
        audio.play_music()

    def _create_map(self) -> None:
        object_images = self.assets.animation("objects")
        grass_images = self.assets.animation("grass")
        rules = self.data.objects

        for cell in self.tilemap.solid_tiles:
            Tile(cell.pixel, [self.obstacles], "invisible", hitbox=rules.default)

        for cell in self.tilemap.grass_tiles:
            Tile(
                cell.pixel,
                [self.visible, self.attackables],
                "grass",
                self._pick(grass_images),
                hitbox=rules.default,
            )

        for cell in self.tilemap.objects:
            if cell.tile_id < 0 or cell.tile_id >= len(object_images):
                raise DataError(
                    f"Object id {cell.tile_id} at tile ({cell.col}, {cell.row}) has no graphic"
                )
            Tile(
                cell.pixel,
                [self.visible, self.obstacles],
                "object",
                object_images[cell.tile_id],
                tile_id=cell.tile_id,
                hitbox=rules.for_id(cell.tile_id),
            )

        spawn = self._player_spawn()
        self.player = Player(
            spawn,
            [self.visible],
            self.obstacles,
            self.create_attack,
            self.destroy_attack,
            self.cast_spell,
            self.assets,
            self.data.player,
            self.data.weapons,
            self.data.magic,
            self.controls,
        )
        for marker in self.spawns:
            stats = self.data.enemies.by_id.get(marker.tile_id)
            if stats is None:
                continue
            # A unique enemy the player has already defeated does not come back.
            if stats.unique and self.flags.get(stats.unique, False):
                continue
            Enemy(
                marker.pixel,
                [self.visible, self.attackables, self.enemies],
                self.obstacles,
                self.assets,
                stats,
                self.data.enemies,
                self.player,
            )

    def _pick(self, options: Sequence[_T]) -> _T:
        """One random pick. A seeded level uses its own generator."""
        if self.rng is not None:
            return self.rng.choice(options)
        return choice(options)

    def _roll(self) -> float:
        """One uniform draw in ``[0, 1)``."""
        if self.rng is not None:
            return self.rng.random()
        return random()

    def _player_spawn(self) -> tuple[int, int]:
        """Pixel position of the named spawn, or the map's spawn marker, or its centre."""
        tile = self.area.spawns.get(self._spawn_name)
        if tile is not None:
            return tile[0] * TILESIZE, tile[1] * TILESIZE
        entities = self.tilemap.layers.get("entities")
        if entities:
            return find_spawn(entities, self.data.player.spawn_id, TILESIZE)
        return self.area.cols // 2 * TILESIZE, self.area.rows // 2 * TILESIZE

    def _player_tile(self) -> tuple[int, int]:
        """The tile the player's hitbox centre is in."""
        center = self.player.hitbox.center
        return center[0] // TILESIZE, center[1] // TILESIZE

    def npc_here(self) -> Npc | None:
        """The NPC whose standing area the player is in, if any."""
        col, row = self._player_tile()
        for npc in self.area.npcs:
            if npc.rect.contains(col, row):
                return npc
        return None

    def _check_transitions(self) -> None:
        """Fire the transition or open door under the player, at most once per frame."""
        if self.on_transition is None:
            return
        col, row = self._player_tile()
        for door in self.area.doors:
            if door.rect.contains(col, row) and all(
                self.flags.get(flag, False) for flag in door.requires
            ):
                self.on_transition(door.to, door.spawn)
                return
        for trigger in self.area.transitions:
            if trigger.rect.contains(col, row):
                self.on_transition(trigger.to, trigger.spawn)
                return

    def create_attack(self) -> None:
        """Spawn the equipped weapon and play its swing."""
        direction = self.player.facing.value
        image = self.assets.image(self.player.weapons[self.player.weapon].sprite_key(direction))
        self.current_attack = Weapon(self.player, [self.visible, self.attacks], image)
        self.audio.play("sword")

    def destroy_attack(self) -> None:
        """Remove the current weapon sprite, if one exists."""
        if self.current_attack:
            self.current_attack.kill()
        self.current_attack = None

    def cast_spell(self, name: str) -> None:
        """Cast ``name``. Flame lays damaging tiles; heal restores health."""
        spell = self.data.magic[name]
        center = self.player.hitbox.center
        self.particles.spawn("aura", center)
        if name == "heal":
            self.player.heal(spell.strength + self.player.magic_power)
            self.particles.spawn("heal", center)
            self.audio.play("heal")
            return
        self.audio.play("fire")
        direction = _FACING_VECTORS[self.player.facing.value]
        frames = self.particles.frames["flame"]
        damage = spell.damage + self.player.magic_power
        for step in range(1, 6):
            point = pygame.Vector2(center) + direction * (step * 48)
            Flame((point.x, point.y), frames, damage, [self.visible, self.attacks])

    def toggle_debug(self) -> None:
        """Show or hide the animation-state overlay and spawn markers."""
        self.debug_visible = not self.debug_visible

    def update(self, dt: float) -> None:
        """Advance sprites, then resolve weapon hits and enemy attacks."""
        self._apply_feel()
        self.visible.follow(self.player, dt)
        self.visible.update(dt)
        self._resolve_attacks()
        self._resolve_enemy_attacks()
        self._collect_pickups()
        self._check_transitions()
        if self.player.health > 0:
            self.player.regenerate(dt)
        elif not self.player_dead:
            self.player_dead = True
            self.particles.spawn("nova", self.player.hitbox.center)
            self.audio.play("death")
            self.on_player_death()

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the world. The HUD and debug text are drawn by the scene."""
        self.visible.custom_draw(self.player, surface)

    def draw_debug(self, surface: pygame.Surface, fps: float = 0, frame_ms: float = 0) -> None:
        """Draw FPS, entity count, status, spawn markers and hitbox outlines."""
        counts = Counter(spawn.tile_id for spawn in self.spawns)
        lines = [
            f"FPS {fps:.0f}   {frame_ms:.1f} ms",
            f"entities {len(self.visible)}",
            self.player.status,
        ]
        for tile_id, name in theme.SPAWN_NAMES.items():
            if tile_id == self.data.player.spawn_id:
                continue
            lines.append(f"{tile_id} {name} {counts[tile_id]}")
        for index, line in enumerate(lines):
            debug(line, y=8 + index * 22, surface=surface)
        self._draw_hitboxes(surface)
        for marker in self.spawns:
            color = theme.SPAWN_COLORS.get(marker.tile_id, theme.TEXT)
            pixel = pygame.Vector2(marker.pixel[0] + TILESIZE / 2, marker.pixel[1] + 8)
            point = pixel - self.visible.offset
            pygame.draw.rect(surface, color, pygame.Rect(point.x, point.y, 12, 12))

    def _draw_hitboxes(self, surface: pygame.Surface) -> None:
        for sprite in self.visible.sprites():
            hitbox = getattr(sprite, "hitbox", None)
            if hitbox is None:
                continue
            rect = hitbox.move(-int(self.visible.offset.x), -int(self.visible.offset.y))
            pygame.draw.rect(surface, (80, 220, 120), rect, 1)

    def _feel(self, damage: float) -> None:
        if damage < HEAVY_HIT:
            return
        self.hit_stop = HIT_STOP_FRAMES
        self.visible.shake(12)

    def _apply_feel(self) -> None:
        self.visible.allow_shake = self.allow_shake
        for sprite in self.visible.sprites():
            if hasattr(sprite, "reduce_flashing"):
                sprite.reduce_flashing = self.reduce_flashing

    def _resolve_attacks(self) -> None:
        for attack in list(self.attacks):
            hitbox = getattr(attack, "hitbox", None)
            already = getattr(attack, "hit_ids", None)
            if hitbox is None or already is None:
                continue
            damage = getattr(attack, "damage", None)
            if damage is None:
                damage = self.player.attack_power + self.data.weapons[self.player.weapon].damage
            for target in list(self.attackables):
                if id(target) in already:
                    continue
                other = getattr(target, "hitbox", None)
                if other is None or not hitbox.colliderect(other):
                    continue
                already.add(id(target))
                if isinstance(target, Enemy):
                    self._damage_enemy(target, float(damage))
                elif getattr(target, "sprite_type", "") == "grass":
                    self._cut_grass(target)

    def _resolve_enemy_attacks(self) -> None:
        if self.player.health <= 0:
            return
        for enemy in list(self.enemies):
            if not enemy.consume_attack():
                continue
            offset = pygame.Vector2(self.player.hitbox.center) - pygame.Vector2(enemy.hitbox.center)
            if offset.length() > enemy.stats.attack_radius:
                continue
            if self.player.take_damage(enemy.stats.damage):
                self.particles.spawn(enemy.stats.attack_type, self.player.hitbox.center)
                self.audio.play(enemy.stats.attack_sound)
                self.audio.play("hit")
                self._feel(enemy.stats.damage)

    def _damage_enemy(self, enemy: Enemy, damage: float) -> None:
        if not enemy.take_hit(damage, self.player):
            return
        self.audio.play("hit")
        self._feel(damage)
        if enemy.health <= 0:
            self.particles.spawn(enemy.stats.death_effect, enemy.hitbox.center)
            self.player.gain_exp(enemy.stats.exp)
            self.audio.play("death")
            enemy.kill()
            if enemy.stats.unique and self.on_unique_defeated is not None:
                self.on_unique_defeated(enemy.stats.unique)
            self._drop_loot(enemy)

    def _drop_loot(self, enemy: Enemy) -> None:
        """Roll the monster's drop table. At most one pickup lands where it died."""
        for drop in enemy.stats.drops:
            if self._roll() < drop.chance:
                Pickup(
                    drop.kind,
                    drop.amount,
                    enemy.hitbox.center,
                    [self.visible, self.pickups],
                    self.assets,
                )
                return

    def _collect_pickups(self) -> None:
        """Apply any pickup the player is standing on."""
        for pickup in list(self.pickups):
            if not isinstance(pickup, Pickup) or not pickup.collectable:
                continue
            if not pickup.rect or not pickup.rect.colliderect(self.player.hitbox):
                continue
            if pickup.kind == "health":
                self.player.heal(pickup.amount)
            elif pickup.kind == "energy":
                self.player.vitals.energy.current = min(
                    self.player.vitals.energy.maximum,
                    self.player.vitals.energy.current + pickup.amount,
                )
            else:
                continue
            pickup.collected = True
            pickup.kill()
            self.particles.spawn("sparkle", (pickup.base.x, pickup.base.y))
            self.audio.play(PICKUP_SOUNDS[pickup.kind])

    def living_uniques(self) -> list[Enemy]:
        """The named enemies still alive in this area, for the boss bar."""
        return [enemy for enemy in self.enemies if enemy.stats.unique and enemy.health > 0]

    def _cut_grass(self, tile: Tile) -> None:
        center = tile.rect.center if tile.rect is not None else tile.hitbox.center
        tile.kill()
        self.particles.spawn(self._pick(LEAF_EFFECTS), center, flip=self._roll() < 0.5)
