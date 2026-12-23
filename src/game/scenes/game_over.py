"""The screen shown when the player's health reaches zero."""

from typing import Protocol

import pygame

from game.input import Action
from game.scenes.base import Scene, SceneHost
from game.ui import theme


class _Restartable(Protocol):
    """A gameplay scene that can build a fresh level."""

    def restart(self) -> None:
        """Replace the current level with a new one."""


class GameOverScene(Scene):
    """Offers Retry, which rebuilds the level, and Quit, which leaves the game."""

    blocks_update = True
    draws_below = False

    def __init__(self, app: SceneHost, gameplay: _Restartable) -> None:
        super().__init__(app)
        self.gameplay = gameplay
        self.index = 0
        self.font = app.assets.font(theme.FONT_NAME, theme.FONT_MEDIUM)
        self.small = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        self.choices = ("Retry", "Quit")

    def apply_input(self) -> None:
        """Move between Retry and Quit, then confirm the highlighted choice."""
        controls = self.app.input
        if controls.just_pressed(Action.MOVE_UP) or controls.just_pressed(Action.MOVE_LEFT):
            self.index = (self.index - 1) % len(self.choices)
        elif controls.just_pressed(Action.MOVE_DOWN) or controls.just_pressed(Action.MOVE_RIGHT):
            self.index = (self.index + 1) % len(self.choices)
        if controls.just_pressed(Action.CONFIRM) or controls.just_pressed(Action.ATTACK):
            if self.choices[self.index] == "Retry":
                self.gameplay.restart()
                self.app.scenes.pop()
            else:
                self.app.quit()

    def draw(self, surface: pygame.Surface) -> None:
        """Fill the window and draw the two choices."""
        surface.fill(theme.PANEL)
        title = self.font.render("You died", True, theme.HEALTH)
        surface.blit(title, title.get_rect(center=(surface.get_width() // 2, 240)))
        for offset, label in enumerate(self.choices):
            color = theme.HIGHLIGHT if offset == self.index else theme.TEXT
            rendered = self.font.render(label, True, color)
            rect = rendered.get_rect(center=(surface.get_width() // 2, 340 + offset * 64))
            surface.blit(rendered, rect)
        hint = self.small.render("Enter confirms    Esc stays on this screen", True, theme.MUTED)
        surface.blit(hint, hint.get_rect(center=(surface.get_width() // 2, 500)))
