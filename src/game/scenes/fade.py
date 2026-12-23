"""A short fade to black and back, used when the player moves between areas."""

from collections.abc import Callable

import pygame

from game.scenes.base import Scene, SceneHost
from game.ui import theme

FADE_SECONDS = 0.18


class FadeTransition(Scene):
    """Fades out, calls ``midpoint``, then fades back in.

    Gameplay underneath stops updating while the fade runs, so nothing moves during
    the swap. ``midpoint`` runs exactly once, when the screen is fully black.
    """

    blocks_update = True
    draws_below = True

    def __init__(self, app: SceneHost, midpoint: Callable[[], None]) -> None:
        super().__init__(app)
        self.midpoint = midpoint
        self.elapsed = 0.0
        self.done = False

    def update(self, dt: float) -> None:
        """Advance the fade and pop this scene when it finishes."""
        self.elapsed += dt
        if self.elapsed >= FADE_SECONDS and not self.done:
            self.done = True
            self.midpoint()
        if self.elapsed >= 2 * FADE_SECONDS:
            self.app.scenes.pop()

    def draw(self, surface: pygame.Surface) -> None:
        """Cover the window with black at the current fade strength."""
        progress = self.elapsed / FADE_SECONDS
        alpha = 255 * (progress if not self.done else 2 - progress)
        alpha = max(0, min(255, int(alpha)))
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill((*theme.FADE, alpha))
        surface.blit(shade, (0, 0))
