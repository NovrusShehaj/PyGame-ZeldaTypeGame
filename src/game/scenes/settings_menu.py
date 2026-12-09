"""Change volumes, the window, and the controls."""

import pygame

from game.input import Action
from game.scenes.base import Scene, SceneHost
from game.settings import SCALE_CHOICES, assign_button, assign_key, key_name
from game.ui import theme

_SLIDERS = {
    "master": "master_volume",
    "music": "music_volume",
    "sfx": "sfx_volume",
}


class SettingsScene(Scene):
    """The settings menu. Changes are saved as soon as they are made.

    Choosing a control waits for the next key or button. A binding that another
    action already uses is rejected and explained.
    """

    blocks_update = True
    draws_below = True

    def __init__(self, app: SceneHost) -> None:
        super().__init__(app)
        self.font = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        self.title_font = app.assets.font(theme.FONT_NAME, theme.FONT_MEDIUM)
        self.rows = (
            "master",
            "music",
            "sfx",
            "fullscreen",
            "scale",
            "shake",
            "flash",
            "fps",
            "controls",
            "back",
        )
        self.labels = {
            "master": "Master volume",
            "music": "Music",
            "sfx": "Effects",
            "fullscreen": "Fullscreen",
            "scale": "Window scale",
            "shake": "Screen shake",
            "flash": "Reduce flashing",
            "fps": "Show FPS",
            "controls": "Controls",
            "back": "Back",
        }
        self.index = 0
        self.message = ""
        self.capturing: str | None = None
        self._ate_event = False
        self._control_actions = [
            action for action in Action if action.value in app.settings.keybinds
        ]
        self._control_index = 0

    def handle_event(self, event: pygame.event.Event) -> None:
        """Take the next key or button while a control is being remapped."""
        if self.capturing is None:
            return
        if event.type == pygame.KEYDOWN:
            self._bind_key(key_name(int(event.key)))
            self._ate_event = True
        elif event.type == pygame.JOYBUTTONDOWN:
            self._bind_button(int(event.button))
            self._ate_event = True

    def apply_input(self) -> None:
        """Move, change the highlighted row, or go back."""
        if self._ate_event:
            self._ate_event = False
            return
        if self.capturing is not None:
            if self.app.input.just_pressed(Action.PAUSE):
                self.capturing = None
                self.message = "Remap cancelled"
            return
        controls = self.app.input
        if self.rows[self.index] == "controls" and self._browsing_controls(controls):
            return
        if controls.just_pressed(Action.MOVE_UP):
            self.index = (self.index - 1) % len(self.rows)
        elif controls.just_pressed(Action.MOVE_DOWN):
            self.index = (self.index + 1) % len(self.rows)
        elif controls.just_pressed(Action.MOVE_LEFT):
            self._adjust(-1)
        elif controls.just_pressed(Action.MOVE_RIGHT):
            self._adjust(1)
        elif controls.just_pressed(Action.CONFIRM) or controls.just_pressed(Action.ATTACK):
            self._confirm()
        elif controls.just_pressed(Action.BACK) or controls.just_pressed(Action.PAUSE):
            self.app.scenes.pop()

    def _browsing_controls(self, controls: object) -> bool:
        """Return True when the controls list consumed the input.

        On this row Up and Down pick an action and Confirm starts listening for
        its new key or button; Cancel goes back to the row list.
        """
        if not hasattr(controls, "just_pressed"):
            return False
        if controls.just_pressed(Action.CONFIRM) or controls.just_pressed(Action.ATTACK):
            action = self._control_actions[self._control_index]
            self.capturing = action.value
            self.message = f"Press a key or button for {action.value.replace('_', ' ')}"
            return True
        if controls.just_pressed(Action.MOVE_UP):
            self._control_index = (self._control_index - 1) % len(self._control_actions)
            return True
        if controls.just_pressed(Action.MOVE_DOWN):
            self._control_index = (self._control_index + 1) % len(self._control_actions)
            return True
        if controls.just_pressed(Action.BACK) or controls.just_pressed(Action.PAUSE):
            self.index = self.rows.index("back")
            return True
        return False

    def _confirm(self) -> None:
        row = self.rows[self.index]
        if row == "back":
            self.app.scenes.pop()
        elif row in ("fullscreen", "shake", "flash", "fps", "scale"):
            self._adjust(1)

    def _adjust(self, direction: int) -> None:
        settings = self.app.settings
        row = self.rows[self.index]
        if row in _SLIDERS:
            current = float(getattr(settings, _SLIDERS[row]))
            setattr(settings, _SLIDERS[row], max(0.0, min(1.0, current + 0.05 * direction)))
        elif row == "fullscreen":
            settings.fullscreen = not settings.fullscreen
        elif row == "shake":
            settings.screen_shake = not settings.screen_shake
        elif row == "flash":
            settings.reduce_flashing = not settings.reduce_flashing
        elif row == "fps":
            settings.show_fps = not settings.show_fps
        elif row == "scale":
            choices = list(SCALE_CHOICES)
            index = choices.index(settings.scale) if settings.scale in choices else 0
            settings.scale = choices[(index + direction) % len(choices)]
        else:
            return
        self.message = ""
        self.app.apply_settings(settings)

    def _bind_key(self, name: str) -> None:
        if self.capturing is None:
            return
        message = assign_key(self.app.settings, self.capturing, name)
        self.message = message or f"{self.capturing.replace('_', ' ')} is {name}"
        if message is None:
            self.app.apply_settings(self.app.settings)
        self.capturing = None

    def _bind_button(self, button: int) -> None:
        if self.capturing is None:
            return
        message = assign_button(self.app.settings, self.capturing, button)
        self.message = message or f"{self.capturing.replace('_', ' ')} is button {button}"
        if message is None:
            self.app.apply_settings(self.app.settings)
        self.capturing = None

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the rows and, on the controls row, the binding list."""
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill(theme.DIM)
        surface.blit(shade, (0, 0))
        panel = pygame.Rect(280, 60, surface.get_width() - 560, surface.get_height() - 120)
        pygame.draw.rect(surface, theme.PANEL, panel)
        pygame.draw.rect(surface, theme.PANEL_EDGE, panel, 2)
        title = self.title_font.render("Settings", True, theme.HIGHLIGHT)
        surface.blit(title, (panel.x + 24, panel.y + 16))
        for offset, row in enumerate(self.rows):
            color = theme.HIGHLIGHT if offset == self.index else theme.TEXT
            rendered = self.font.render(f"{self.labels[row]}    {self._value(row)}", True, color)
            surface.blit(rendered, (panel.x + 24, panel.y + 70 + offset * 36))
        if self.message:
            note = self.font.render(self.message, True, theme.EXP)
            surface.blit(note, (panel.x + 24, panel.bottom - 36))

    def _value(self, row: str) -> str:
        settings = self.app.settings
        if row in _SLIDERS:
            return f"{int(float(getattr(settings, _SLIDERS[row])) * 100)}%"
        if row == "fullscreen":
            return "on" if settings.fullscreen else "off"
        if row == "shake":
            return "on" if settings.screen_shake else "off"
        if row == "flash":
            return "on" if settings.reduce_flashing else "off"
        if row == "fps":
            return "on" if settings.show_fps else "off"
        if row == "scale":
            return f"{settings.scale}x"
        if row == "controls":
            action = self._control_actions[self._control_index]
            names = ", ".join(settings.keybinds.get(action.value, []))
            button = settings.buttons.get(action.value)
            button_text = f"  btn {button}" if button is not None else ""
            return f"{action.value.replace('_', ' ')}: {names}{button_text}"
        return ""
