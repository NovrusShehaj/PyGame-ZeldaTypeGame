"""The title screen: New Game, Continue (when a save exists) and Quit."""

import pygame

from game.config import GAME_TITLE
from game.input import Action
from game.save import Progress, load_save
from game.scenes.base import Scene, SceneHost
from game.ui import theme


class TitleScene(Scene):
    """Offers New Game, Continue and Quit.

    ``Continue`` only appears when a readable save file exists. If the save is
    corrupt, a one-line notice says so and the player starts fresh.
    """

    blocks_update = True
    draws_below = False

    def __init__(self, app: SceneHost) -> None:
        super().__init__(app)
        self.font = app.assets.font(theme.FONT_NAME, theme.FONT_LARGE)
        self.medium = app.assets.font(theme.FONT_NAME, theme.FONT_MEDIUM)
        self.small = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        self.progress, self.notice = load_save()
        self.choices = ["New Game"]
        if self.progress is not None:
            self.choices.append("Continue")
        self.choices.append("Quit")
        self.index = 1 if self.progress is not None else 0

    def apply_input(self) -> None:
        """Move between the choices and confirm the highlighted one."""
        controls = self.app.input
        if controls.just_pressed(Action.MOVE_UP) or controls.just_pressed(Action.MOVE_LEFT):
            self.index = (self.index - 1) % len(self.choices)
        elif controls.just_pressed(Action.MOVE_DOWN) or controls.just_pressed(Action.MOVE_RIGHT):
            self.index = (self.index + 1) % len(self.choices)
        if controls.just_pressed(Action.CONFIRM) or controls.just_pressed(Action.ATTACK):
            self._choose(self.choices[self.index])

    def _choose(self, label: str) -> None:
        if label == "Quit":
            self.app.quit()
            return
        self.app.scenes.pop()
        if label == "Continue" and self.progress is not None:
            self._start(self.progress)
        else:
            self._start(None)

    def _start(self, progress: Progress | None) -> None:
        """Replace this scene with gameplay, restoring ``progress`` when given."""
        from game.scenes.gameplay import GameplayScene

        gameplay = GameplayScene(self.app, self._write_save, self._on_victory)
        self.app.scenes.push(gameplay)
        if progress is not None:
            gameplay.apply(progress)

    def _on_victory(self, progress: Progress) -> None:
        """The Warden has fallen: save, then roll the credits."""
        from game.scenes.ending import EndingScene

        self._write_save(progress)
        self.app.scenes.push(EndingScene(self.app))

    def _write_save(self, progress: Progress) -> None:
        """Persist the game. A failed write is shown as a notice, never a crash."""
        from game.save import SaveError, write_save

        try:
            write_save(progress)
        except SaveError as error:
            self.notice = str(error)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the title, the choices and any notice."""
        surface.fill(theme.PANEL)
        width = surface.get_width()
        title = self.font.render(GAME_TITLE, True, theme.HIGHLIGHT)
        surface.blit(title, title.get_rect(center=(width // 2, 200)))
        subtitle = self.small.render("a top-down action-adventure", True, theme.MUTED)
        surface.blit(subtitle, subtitle.get_rect(center=(width // 2, 250)))
        for offset, label in enumerate(self.choices):
            color = theme.HIGHLIGHT if offset == self.index else theme.TEXT
            rendered = self.medium.render(label, True, color)
            surface.blit(rendered, rendered.get_rect(center=(width // 2, 380 + offset * 64)))
        hint = self.small.render("Arrows select    Enter confirms", True, theme.MUTED)
        surface.blit(hint, hint.get_rect(center=(width // 2, surface.get_height() - 80)))
        if self.notice:
            note = self.small.render(self.notice, True, theme.HEALTH)
            surface.blit(note, note.get_rect(center=(width // 2, surface.get_height() - 44)))
