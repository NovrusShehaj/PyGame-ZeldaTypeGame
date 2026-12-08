"""The overworld scene. Menus push on top of it."""

import pygame

from game.audio import AudioManager
from game.input import Action
from game.scenes.base import Scene, SceneHost
from game.scenes.game_over import GameOverScene
from game.scenes.upgrade import UpgradeScene
from game.ui.hud import Hud
from game.world.level import Level


class GameplayScene(Scene):
    """Runs the current level and draws the HUD over it.

    ``PAUSE`` still quits. ``UPGRADE`` opens the upgrade menu. At 0 health a
    game-over scene is pushed and this scene stops updating.
    """

    def __init__(self, app: SceneHost) -> None:
        super().__init__(app)
        self.hud = Hud(app.assets)
        self.level = self._new_level()

    def restart(self) -> None:
        """Rebuild the level after a game over."""
        self.level = self._new_level()

    def apply_input(self) -> None:
        """Quit, open the upgrade menu, or toggle the debug overlay."""
        if self.app.input.just_pressed(Action.PAUSE):
            self.app.quit()
        if self.app.input.just_pressed(Action.UPGRADE):
            self.app.scenes.push(UpgradeScene(self.app, self))
        if self.app.input.just_pressed(Action.DEBUG):
            self.level.toggle_debug()

    def update(self, dt: float) -> None:
        """Advance the level."""
        self.level.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the world, the HUD, then the debug markers when they are on."""
        self.level.draw(surface)
        self.hud.draw(surface, self.level.player)
        if self.level.debug_visible:
            self.level.draw_debug(surface)

    def _new_level(self) -> Level:
        return Level(
            self.app.assets,
            self.app.data,
            self.app.input,
            self._audio(),
            self._on_player_death,
        )

    def _audio(self) -> AudioManager:
        return self.app.audio

    def _on_player_death(self) -> None:
        self.app.scenes.push(GameOverScene(self.app, self))
