"""The overworld scene. It is the only scene until menus are added."""

import pygame

from game.input import Action
from game.scenes.base import Scene, SceneHost
from game.world.level import Level


class GameplayScene(Scene):
    """Runs the current level.

    ``PAUSE`` still quits. The pause menu replaces that behaviour in a later phase.
    """

    def __init__(self, app: SceneHost) -> None:
        super().__init__(app)
        self.level = Level(app.assets, app.data, app.input)

    def apply_input(self) -> None:
        """Quit on pause and toggle the debug overlay."""
        if self.app.input.just_pressed(Action.PAUSE):
            self.app.quit()
        if self.app.input.just_pressed(Action.DEBUG):
            self.level.toggle_debug()

    def update(self, dt: float) -> None:
        """Advance the level."""
        self.level.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the level onto ``surface``."""
        self.level.draw(surface)
