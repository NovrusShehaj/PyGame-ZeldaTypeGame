"""The title screen: New Game, Continue, Settings, Credits and Quit."""

import sys

import pygame

from game import __version__
from game.config import GAME_TITLE, HEIGHT, WIDTH
from game.input import Action
from game.paths import asset
from game.save import Progress, load_save
from game.scenes.base import Scene, SceneHost
from game.scenes.fade import FadeTransition
from game.ui import theme


class TitleScene(Scene):
    """Offers New Game, Continue, Settings, Credits and Quit.

    ``Continue`` only appears when a readable save file exists. If the save is
    corrupt, a one-line notice says so and the player starts fresh. Music plays
    and a slice of the world sits behind the menu.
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
        self.choices.extend(["Settings", "Credits"])
        # In the browser build (P6-04) quitting would only freeze the page.
        if sys.platform != "emscripten":
            self.choices.append("Quit")
        self.index = 1 if self.progress is not None else 0

    def on_enter(self) -> None:
        """Start the music when the title becomes visible."""
        self.app.audio.play_music()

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
        if label == "Settings":
            from game.scenes.settings_menu import SettingsScene

            self.app.scenes.push(SettingsScene(self.app))
            return
        if label == "Credits":
            from game.scenes.credits import CreditsScene

            self.app.scenes.push(CreditsScene(self.app))
            return
        progress = self.progress if label == "Continue" else None
        self.app.scenes.push(FadeTransition(self.app, lambda: self._swap_in(progress)))

    def _swap_in(self, progress: Progress | None) -> None:
        """Replace the title with gameplay while the fade stays on top."""
        fade = self.app.scenes.pop()
        self.app.scenes.pop()
        self._start(progress)
        self.app.scenes.push(fade)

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
        """Draw the world behind the title, then the choices and any notice."""
        self._background(surface)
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
        # P6-01: the version a bug report should quote.
        version = self.small.render(version_label(), True, theme.MUTED)
        surface.blit(version, version.get_rect(bottomright=(width - 16, surface.get_height() - 12)))

    def _background(self, surface: pygame.Surface) -> None:
        ground = self.app.assets.ground(asset("assets", "maps", "overworld", "ground.png"))
        view = pygame.Rect(0, 0, min(WIDTH, ground.get_width()), min(HEIGHT, ground.get_height()))
        surface.blit(ground, (0, 0), view)
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill((8, 10, 18, 170))
        surface.blit(shade, (0, 0))


def version_label() -> str:
    """The version text in the title screen's corner, for example ``v1.0.0``."""
    return f"v{__version__}"
