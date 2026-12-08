"""Build the overworld, run combat and draw the debug spawn markers."""

from collections import Counter
from collections.abc import Callable
from random import choice, random

import pygame

from game.assets import AssetManager
from game.audio import AudioManager
from game.config import TILESIZE
from game.data import DataError, GameData
from game.debug import debug
from game.entities.enemy import Enemy
from game.entities.player import Player
from game.entities.tile import Tile
from game.entities.weapon import Weapon
from game.fx.magic import Flame
from game.fx.particles import LEAF_EFFECTS, AnimationPlayer
from game.input import Input
from game.paths import asset
from game.ui import theme
from game.world.camera import YSortCameraGroup
from game.world.spawns import find_spawn
from game.world.tilemap import Spawn, TileMap

_FACING_VECTORS = {
    "right": pygame.Vector2(1, 0),
    "left": pygame.Vector2(-1, 0),
    "down": pygame.Vector2(0, 1),
    "up": pygame.Vector2(0, -1),
}


class Level:
    """One loaded map: sprites, combat, the player and the monsters."""

    def __init__(
        self,
        assets: AssetManager,
        data: GameData,
        controls: Input,
        audio: AudioManager,
        on_player_death: Callable[[], None],
    ) -> None:
        self.assets = assets
        self.data = data
        self.controls = controls
        self.audio = audio
        self.on_player_death = on_player_death
        self.visible = YSortCameraGroup(assets.ground())
        self.obstacles: pygame.sprite.Group = pygame.sprite.Group()
        self.attackables: pygame.sprite.Group = pygame.sprite.Group()
        self.attacks: pygame.sprite.Group = pygame.sprite.Group()
        self.enemies: pygame.sprite.Group = pygame.sprite.Group()
        self.current_attack: Weapon | None = None
        self.debug_visible = False
        self.player_dead = False
        assets.preload_level(data.weapons)
        self.particles = AnimationPlayer(assets, self.visible)
        self.tilemap = TileMap(asset("assets", "maps"))
        self.spawns: tuple[Spawn, ...] = self.tilemap.spawns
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
                choice(grass_images),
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

        spawn = find_spawn(self.tilemap.layers["entities"], self.data.player.spawn_id, TILESIZE)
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
            Enemy(
                marker.pixel,
                [self.visible, self.attackables, self.enemies],
                self.obstacles,
                self.assets,
                stats,
                self.data.enemies,
                self.player,
            )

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
        self.visible.update(dt)
        self._resolve_attacks()
        self._resolve_enemy_attacks()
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

    def draw_debug(self, surface: pygame.Surface) -> None:
        """Draw the status line and a coloured marker on every spawn."""
        counts = Counter(spawn.tile_id for spawn in self.spawns)
        parts = [self.player.status]
        for tile_id, name in theme.SPAWN_NAMES.items():
            if tile_id == self.data.player.spawn_id:
                continue
            parts.append(f"{tile_id} {name} {counts[tile_id]}")
        debug("  ".join(parts))
        for marker in self.spawns:
            color = theme.SPAWN_COLORS.get(marker.tile_id, theme.TEXT)
            pixel = pygame.Vector2(marker.pixel[0] + TILESIZE / 2, marker.pixel[1] + 8)
            point = pixel - self.visible.offset
            pygame.draw.rect(surface, color, pygame.Rect(point.x, point.y, 12, 12))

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

    def _damage_enemy(self, enemy: Enemy, damage: float) -> None:
        if not enemy.take_hit(damage, self.player):
            return
        self.audio.play("hit")
        if enemy.health <= 0:
            self.particles.spawn(enemy.stats.death_effect, enemy.hitbox.center)
            self.player.gain_exp(enemy.stats.exp)
            self.audio.play("death")
            enemy.kill()

    def _cut_grass(self, tile: Tile) -> None:
        center = tile.rect.center if tile.rect is not None else tile.hitbox.center
        tile.kill()
        self.particles.spawn(choice(LEAF_EFFECTS), center, flip=random() < 0.5)
