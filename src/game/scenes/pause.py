"""The pause menu. Gameplay underneath does not advance."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from game.scenes.gameplay import GameplayScene

from game.input import Action
from game.scenes.base import Scene, SceneHost
from game.ui import theme


class PauseScene(Scene):
    """Resume, open settings, or leave the current game for the title screen."""

    blocks_update = True
    draws_below = True

    def __init__(self, app: SceneHost) -> None:
        super().__init__(app)
        self.font = app.assets.font(theme.FONT_NAME, theme.FONT_MEDIUM)
        self.small = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        self.choices = ("Resume", "Settings", "Quit to Title")
        self.index = 0

    def apply_input(self) -> None:
        """Move through the menu. Pause or Back resumes."""
        controls = self.app.input
        if controls.just_pressed(Action.PAUSE) or controls.just_pressed(Action.BACK):
            self.app.scenes.pop()
            return
        if controls.just_pressed(Action.MOVE_UP):
            self.index = (self.index - 1) % len(self.choices)
        elif controls.just_pressed(Action.MOVE_DOWN):
            self.index = (self.index + 1) % len(self.choices)
        if controls.just_pressed(Action.CONFIRM) or controls.just_pressed(Action.ATTACK):
            self._choose(self.choices[self.index])

    def _choose(self, label: str) -> None:
        if label == "Resume":
            self.app.scenes.pop()
            return
        if label == "Settings":
            from game.scenes.settings_menu import SettingsScene

            self.app.scenes.push(SettingsScene(self.app))
            return
        self._quit_to_title()

    def _quit_to_title(self) -> None:
        gameplay = _find_gameplay(self.app)
        if gameplay is not None:
            gameplay.save_now()
        while len(self.app.scenes) > 0:
            self.app.scenes.pop()
        from game.scenes.title import TitleScene

        self.app.scenes.push(TitleScene(self.app))

    def draw(self, surface: pygame.Surface) -> None:
        """Dim the frozen game and draw the three choices."""
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill(theme.DIM)
        surface.blit(shade, (0, 0))
        title = self.font.render("Paused", True, theme.HIGHLIGHT)
        surface.blit(title, title.get_rect(center=(surface.get_width() // 2, 220)))
        for offset, label in enumerate(self.choices):
            color = theme.HIGHLIGHT if offset == self.index else theme.TEXT
            rendered = self.font.render(label, True, color)
            point = rendered.get_rect(center=(surface.get_width() // 2, 320 + offset * 56))
            surface.blit(rendered, point)
        hint = self.small.render("Enter confirms    Esc resumes", True, theme.MUTED)
        surface.blit(hint, hint.get_rect(center=(surface.get_width() // 2, 520)))


def _find_gameplay(app: SceneHost) -> GameplayScene | None:
    # GameplayScene imports this module, so the class is imported at the call site.
    from game.scenes.gameplay import GameplayScene

    for scene in app.scenes.stack:
        if isinstance(scene, GameplayScene):
            return scene
    return None
