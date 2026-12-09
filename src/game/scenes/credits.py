"""A scrolling view of CREDITS.md."""

from pathlib import Path

import pygame

from game.input import Action
from game.paths import BASE_DIR
from game.scenes.base import Scene, SceneHost
from game.ui import theme


class CreditsScene(Scene):
    """Scrolls the credits. Back or Pause returns to the previous screen."""

    blocks_update = True
    draws_below = False

    def __init__(self, app: SceneHost) -> None:
        super().__init__(app)
        self.font = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        self.lines = _credit_lines()
        self.scroll = 0.0

    def apply_input(self) -> None:
        """Leave the credits."""
        controls = self.app.input
        if (
            controls.just_pressed(Action.BACK)
            or controls.just_pressed(Action.PAUSE)
            or controls.just_pressed(Action.CONFIRM)
        ):
            self.app.scenes.pop()

    def update(self, dt: float) -> None:
        """Scroll the text upward."""
        self.scroll += 28 * dt

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the credits from the current scroll position."""
        surface.fill(theme.PANEL)
        y = int(surface.get_height() - self.scroll)
        for line in self.lines:
            rendered = self.font.render(line, True, theme.TEXT)
            surface.blit(rendered, (48, y))
            y += 24
        hint = self.font.render("Esc returns", True, theme.HIGHLIGHT)
        surface.blit(hint, (48, 24))


def _credit_lines() -> list[str]:
    path = Path(BASE_DIR) / "CREDITS.md"
    if not path.is_file():
        return ["Credits could not be loaded."]
    lines: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        text = raw.replace("#", "").replace("|", " ").strip()
        if text:
            lines.append(text[:90])
    return lines
