"""The title screen's Credits: the player-facing roll, licenses and version (P6-05).

The text is the ``<!-- credits:roll -->`` block of ``CREDITS.md``, the same block the
ending rolls, so the two can never disagree. The licensing audit below that block
stays a document for maintainers; the game shows what a player needs: who made
it, under which licenses, the trademark notice, and the version to quote in a bug
report.
"""

import pygame

from game import __version__
from game.config import GAME_TITLE, HEIGHT
from game.input import Action
from game.scenes.base import Scene, SceneHost
from game.scenes.ending import load_credit_lines
from game.ui import theme

SCROLL_SPEED = 40.0  # pixels per second
LINE_GAP = 10
STANZA_GAP = 18


def credit_roll() -> list[tuple[str, bool]]:
    """``(text, is_heading)`` lines: the roll from CREDITS.md, then the version."""
    return [*load_credit_lines(), ("", False), ("Version", True), (__version__, False)]


class CreditsScene(Scene):
    """Scrolls the credits in a loop. Back, Pause or Confirm returns to the title."""

    blocks_update = True
    draws_below = False

    def __init__(self, app: SceneHost) -> None:
        super().__init__(app)
        self.font = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        self.medium = app.assets.font(theme.FONT_NAME, theme.FONT_MEDIUM)
        self.lines = credit_roll()
        self.scroll = 0.0
        self._height = self._content_height()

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
        """Scroll upward; start again once the last line has left the screen."""
        self.scroll += SCROLL_SPEED * dt
        if self.scroll > self._height + HEIGHT:
            self.scroll = 0.0

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the roll, centred, from the current scroll position."""
        surface.fill(theme.PANEL)
        width = surface.get_width()
        y = surface.get_height() - self.scroll
        for text, heading in self.lines:
            if not text:
                y += STANZA_GAP
                continue
            font = self.medium if heading else self.font
            color = theme.EXP if heading else theme.TEXT
            rendered = font.render(text, True, color)
            surface.blit(rendered, rendered.get_rect(midtop=(width // 2, int(y))))
            y += rendered.get_height() + LINE_GAP
        header = self.font.render(f"{GAME_TITLE}  credits", True, theme.MUTED)
        surface.blit(header, (48, 24))
        hint = self.font.render("Esc returns", True, theme.HIGHLIGHT)
        surface.blit(hint, hint.get_rect(topright=(width - 48, 24)))

    def _content_height(self) -> int:
        total = 0
        for text, heading in self.lines:
            if not text:
                total += STANZA_GAP
                continue
            font = self.medium if heading else self.font
            total += font.size(text)[1] + LINE_GAP
        return total
