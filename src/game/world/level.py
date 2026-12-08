"""Build the overworld and run its sprites."""

from random import choice

import pygame

from game.assets import AssetManager
from game.config import TILESIZE
from game.data import DataError, GameData
from game.debug import debug
from game.entities.player import Player
from game.entities.tile import Tile
from game.entities.weapon import Weapon
from game.input import Input
from game.paths import asset
from game.world.camera import YSortCameraGroup
from game.world.spawns import find_spawn
from game.world.tilemap import TileMap


class Level:
    """One loaded map: sprite groups, the player, and the current attack."""

    def __init__(self, assets: AssetManager, data: GameData, controls: Input) -> None:
        self.assets = assets
        self.data = data
        self.controls = controls
        self.visible = YSortCameraGroup(assets.ground())
        self.obstacles: pygame.sprite.Group = pygame.sprite.Group()
        self.attackables: pygame.sprite.Group = pygame.sprite.Group()
        self.attacks: pygame.sprite.Group = pygame.sprite.Group()
        self.enemies: pygame.sprite.Group = pygame.sprite.Group()
        self.current_attack: Weapon | None = None
        self.debug_visible = False
        assets.preload_level(data.weapons)
        self.tilemap = TileMap(asset("assets", "maps"))
        self._create_map()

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

        spawn = find_spawn(
            self.tilemap.layers["entities"],
            self.data.player.spawn_id,
            TILESIZE,
        )
        self.player = Player(
            spawn,
            [self.visible],
            self.obstacles,
            self.create_attack,
            self.destroy_attack,
            self.assets,
            self.data.player,
            self.data.weapons,
            self.controls,
        )

    def create_attack(self) -> None:
        """Spawn the equipped weapon's directional sprite."""
        direction = self.player.facing.value
        image = self.assets.image(self.player.weapons[self.player.weapon].sprite_key(direction))
        self.current_attack = Weapon(self.player, [self.visible, self.attacks], image)

    def destroy_attack(self) -> None:
        """Remove the current weapon sprite, if one exists."""
        if self.current_attack:
            self.current_attack.kill()
        self.current_attack = None

    def toggle_debug(self) -> None:
        """Show or hide the animation-state overlay."""
        self.debug_visible = not self.debug_visible

    def update(self, dt: float) -> None:
        """Advance every visible sprite by ``dt`` seconds."""
        self.visible.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the world, then the debug overlay when it is enabled."""
        self.visible.custom_draw(self.player, surface)
        if self.debug_visible:
            debug(self.player.status)
