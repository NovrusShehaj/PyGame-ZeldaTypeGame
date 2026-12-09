"""A dialogue box that types its text out and waits for the player."""

import pygame

from game.dialogue import Page, wrap
from game.input import Action
from game.scenes.base import Scene, SceneHost
from game.ui import theme

CHARS_PER_SECOND = 45.0
PROMPT = "Enter"
BOX_MARGIN = 40
BOX_HEIGHT = 150


class DialogueScene(Scene):
    """Shows one ``Page`` of dialogue over a frozen world.

    The text types itself out. Confirm completes the line if it is still being
    typed, and closes the box once the whole page is visible.
    """

    blocks_update = True
    draws_below = True

    def __init__(self, app: SceneHost, speaker: str, page: Page) -> None:
        super().__init__(app)
        self.speaker = speaker
        self.page = page
        self.font = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        self.name_font = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        self.shown = 0.0
        self.closed = False

    @property
    def finished_typing(self) -> bool:
        """True once every character of the page is on screen."""
        return self.shown >= len(self.page.text)

    def apply_input(self) -> None:
        """Complete the line, or close the box."""
        controls = self.app.input
        if controls.just_pressed(Action.PAUSE):
            from game.scenes.pause import PauseScene

            self.app.scenes.push(PauseScene(self.app))
            return
        if not (
            controls.just_pressed(Action.CONFIRM)
            or controls.just_pressed(Action.ATTACK)
            or controls.just_pressed(Action.INTERACT)
        ):
            return
        if not self.finished_typing:
            self.shown = float(len(self.page.text))
        else:
            self.closed = True
            self.app.scenes.pop()

    def update(self, dt: float) -> None:
        """Reveal more of the text."""
        self.shown = min(float(len(self.page.text)), self.shown + CHARS_PER_SECOND * dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Dim the world and draw the box, the speaker and the text so far."""
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill(theme.DIM)
        surface.blit(shade, (0, 0))

        width = surface.get_width() - 2 * BOX_MARGIN
        box = pygame.Rect(
            BOX_MARGIN, surface.get_height() - BOX_HEIGHT - BOX_MARGIN, width, BOX_HEIGHT
        )
        pygame.draw.rect(surface, theme.PANEL, box)
        pygame.draw.rect(surface, theme.PANEL_EDGE, box, 2)

        name = self.name_font.render(self.speaker, True, theme.HIGHLIGHT)
        tag = name.get_rect(bottomleft=(box.left + 16, box.top))
        pygame.draw.rect(surface, theme.PANEL, tag.inflate(16, 8))
        pygame.draw.rect(surface, theme.PANEL_EDGE, tag.inflate(16, 8), 2)
        surface.blit(name, tag)

        visible = self.page.text[: int(self.shown)]
        lines = wrap(visible, self.font, width - 32)
        y = box.top + 20
        for line in lines[:4]:
            rendered = self.font.render(line, True, theme.TEXT)
            surface.blit(rendered, (box.left + 16, y))
            y += rendered.get_height() + 4

        if self.finished_typing:
            prompt = self.font.render(PROMPT, True, theme.MUTED)
            surface.blit(prompt, prompt.get_rect(bottomright=(box.right - 16, box.bottom - 8)))
