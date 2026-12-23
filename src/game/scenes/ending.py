"""The ending: a closing line, then the credits from CREDITS.md rolling up the screen."""

from pathlib import Path

import pygame

from game.config import GAME_TITLE
from game.input import Action
from game.paths import BASE_DIR
from game.scenes.base import Scene, SceneHost
from game.ui import theme

SCROLL_SPEED = 40.0  # pixels per second
CREDITS_PATH = BASE_DIR / "CREDITS.md"


ROLL_START = "<!-- credits:roll -->"
ROLL_END = "<!-- /credits:roll -->"


def load_credit_lines(path: Path = CREDITS_PATH) -> list[tuple[str, bool]]:
    """Return the ``(text, is_heading)`` lines between the roll markers in ``CREDITS.md``.

    Only the player-facing block is read, so the licensing audit below it never
    scrolls past at the end of the game. Blank lines become spacing. An unreadable
    or unmarked file yields a short fallback so the ending can always draw.
    """
    try:
        raw = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        raw = []
    try:
        start = raw.index(ROLL_START) + 1
        end = raw.index(ROLL_END, start)
    except ValueError:
        return [("The Hollow Shrine", True), ("", False), ("Made with pygame-ce", False)]
    lines: list[tuple[str, bool]] = []
    for index, row in enumerate(raw[start:end]):
        text = _plain(row.strip())
        if not text:
            lines.append(("", False))
            continue
        # The first line of each stanza is a heading; the lines under it are details.
        heading = index == 0 or raw[start + index - 1].strip() == ""
        lines.append((text, heading))
    while lines and lines[0][0] == "":
        lines.pop(0)
    while lines and lines[-1][0] == "":
        lines.pop()
    return lines


def _plain(text: str) -> str:
    """Reduce markdown to readable plain text: links keep their label, emphasis is dropped."""
    while "[" in text and "](" in text:
        start = text.index("[")
        middle = text.index("](", start)
        end = text.index(")", middle)
        text = text[:start] + text[start + 1 : middle] + text[end + 1 :]
    return text.replace("**", "").replace("`", "").strip()


class EndingScene(Scene):
    """Rolls the credits after the Warden falls. Confirm returns to the title."""

    blocks_update = True
    draws_below = False

    def __init__(self, app: SceneHost) -> None:
        super().__init__(app)
        self.font = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        self.medium = app.assets.font(theme.FONT_NAME, theme.FONT_MEDIUM)
        self.large = app.assets.font(theme.FONT_NAME, theme.FONT_LARGE)
        self.lines = load_credit_lines()
        self.offset = 0.0
        self.finished = False

    def apply_input(self) -> None:
        """Return to the title once the credits have finished, or skip ahead."""
        controls = self.app.input
        if controls.just_pressed(Action.CONFIRM) or controls.just_pressed(Action.ATTACK):
            if self.finished:
                self._to_title()
            else:
                self.offset = float(self.content_height())

    def update(self, dt: float) -> None:
        """Scroll the credits and stop at the end."""
        limit = float(self.content_height())
        if self.offset < limit:
            self.offset = min(limit, self.offset + SCROLL_SPEED * dt)
        else:
            self.finished = True

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the closing line and the credits below it, moving upward."""
        surface.fill(theme.PANEL)
        width = surface.get_width()
        title = self.large.render("The shrine is open.", True, theme.HIGHLIGHT)
        surface.blit(title, title.get_rect(center=(width // 2, 120)))
        subtitle = self.medium.render(f"{GAME_TITLE}  —  an ending", True, theme.MUTED)
        surface.blit(subtitle, subtitle.get_rect(center=(width // 2, 180)))

        y = surface.get_height() + 40 - self.offset
        for text, heading in self.lines:
            if not text:
                y += 18
                continue
            font = self.medium if heading else self.font
            color = theme.EXP if heading else theme.TEXT
            rendered = font.render(text, True, color)
            surface.blit(rendered, rendered.get_rect(center=(width // 2, int(y))))
            y += rendered.get_height() + 10

        if self.finished:
            hint = self.font.render("Enter returns to the title", True, theme.HIGHLIGHT)
            surface.blit(hint, hint.get_rect(center=(width // 2, surface.get_height() - 60)))

    def content_height(self) -> int:
        """Total height of the credit lines, which is how far they must scroll."""
        total = 0
        for text, heading in self.lines:
            if not text:
                total += 18
                continue
            font = self.medium if heading else self.font
            total += font.render(text, True, theme.TEXT).get_height() + 10
        return total

    def _to_title(self) -> None:
        from game.scenes.title import TitleScene

        self.app.scenes.replace(TitleScene(self.app))
