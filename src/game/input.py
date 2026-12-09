"""Action-based keyboard and gamepad input."""

import enum
import re
from collections.abc import Mapping

import pygame

# Left stick must pass this magnitude before it counts as a direction.
STICK_DEADZONE = 0.5

# SDL gamepad layout: A, X, LB, RB, Start.
_BUTTON_ATTACK = 0
_BUTTON_MAGIC = 2
_BUTTON_NEXT_WEAPON = 4
_BUTTON_NEXT_MAGIC = 5
_BUTTON_PAUSE = 7
_BUTTON_UPGRADE = 3


class Action(enum.Enum):
    """A gameplay command, independent of which key or button produced it."""

    MOVE_UP = "move_up"
    MOVE_DOWN = "move_down"
    MOVE_LEFT = "move_left"
    MOVE_RIGHT = "move_right"
    ATTACK = "attack"
    MAGIC = "magic"
    NEXT_WEAPON = "next_weapon"
    NEXT_MAGIC = "next_magic"
    INTERACT = "interact"
    PAUSE = "pause"
    CONFIRM = "confirm"
    BACK = "back"
    DEBUG = "debug"
    UPGRADE = "upgrade"


DEFAULT_BUTTONS = {
    Action.ATTACK: _BUTTON_ATTACK,
    Action.MAGIC: _BUTTON_MAGIC,
    Action.NEXT_WEAPON: _BUTTON_NEXT_WEAPON,
    Action.NEXT_MAGIC: _BUTTON_NEXT_MAGIC,
    Action.PAUSE: _BUTTON_PAUSE,
    Action.UPGRADE: _BUTTON_UPGRADE,
}


def parse_key(name: str) -> int:
    """Return the ``pygame`` key constant for a name such as ``\"space\"`` or ``\"left ctrl\"``."""
    normalized = name.strip().lower()
    special = {
        "space": pygame.K_SPACE,
        "escape": pygame.K_ESCAPE,
        "esc": pygame.K_ESCAPE,
        "return": pygame.K_RETURN,
        "enter": pygame.K_RETURN,
        "left ctrl": pygame.K_LCTRL,
        "leftctrl": pygame.K_LCTRL,
        "lctrl": pygame.K_LCTRL,
        "right ctrl": pygame.K_RCTRL,
        "left shift": pygame.K_LSHIFT,
        "right shift": pygame.K_RSHIFT,
        "up": pygame.K_UP,
        "down": pygame.K_DOWN,
        "left": pygame.K_LEFT,
        "right": pygame.K_RIGHT,
        "tab": pygame.K_TAB,
        "backspace": pygame.K_BACKSPACE,
    }
    if normalized in special:
        return special[normalized]
    compact = normalized.replace(" ", "")
    if re.fullmatch(r"f([1-9]|1[0-2])", compact):
        return int(getattr(pygame, f"K_{compact.upper()}"))
    if len(compact) == 1 and compact.isalnum():
        return int(getattr(pygame, f"K_{compact}"))
    raise ValueError(f"Unknown key name: {name!r}")


class Input:
    """Tracks which actions are held, newly pressed, or newly released.

    Call ``process`` for each pygame event, then ``begin_frame`` after the event
    pump. Keyboard state comes from ``pygame.key.get_pressed`` and from key
    events, so scripted tests can use either. The left stick and D-pad are
    digital past ``STICK_DEADZONE``: opposite directions do not cancel, and a
    horizontal direction wins over a vertical one, matching the keyboard.
    """

    def __init__(
        self,
        bindings: Mapping[Action, tuple[int, ...]],
        buttons: Mapping[Action, int] | None = None,
    ) -> None:
        self._bindings = dict(bindings)
        self._buttons = dict(DEFAULT_BUTTONS if buttons is None else buttons)
        self._held: set[Action] = set()
        self._pressed: set[Action] = set()
        self._released: set[Action] = set()
        self._event_keys: set[int] = set()
        self._joysticks: list[pygame.joystick.JoystickType] = []
        self.device = "keyboard"
        pygame.joystick.init()
        self._refresh_joysticks()

    def rebind(self, bindings: Mapping[Action, tuple[int, ...]]) -> None:
        """Replace the key bindings, for example after the player remaps a key."""
        self._bindings = dict(bindings)

    def rebind_buttons(self, buttons: Mapping[Action, int]) -> None:
        """Replace the gamepad button mapping."""
        self._buttons = dict(buttons)

    def process(self, event: pygame.event.Event) -> None:
        """Record a keyboard edge or a controller being attached or removed."""
        if event.type == pygame.KEYDOWN:
            self._event_keys.add(int(event.key))
            self.device = "keyboard"
        elif event.type == pygame.KEYUP:
            self._event_keys.discard(int(event.key))
        elif event.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
            self._refresh_joysticks()
        elif event.type in (pygame.JOYBUTTONDOWN, pygame.JOYAXISMOTION, pygame.JOYHATMOTION):
            self.device = "gamepad"

    def begin_frame(self) -> None:
        """Sample keyboard and gamepad state and update press edges."""
        current = self._keyboard_actions() | self._gamepad_actions()
        self._pressed = current - self._held
        self._released = self._held - current
        self._held = current

    def held(self, action: Action) -> bool:
        """True while ``action`` is down this frame."""
        return action in self._held

    def just_pressed(self, action: Action) -> bool:
        """True on the first frame ``action`` is down."""
        return action in self._pressed

    def just_released(self, action: Action) -> bool:
        """True on the frame ``action`` goes up."""
        return action in self._released

    def move_vector(self) -> pygame.Vector2:
        """Return the movement axes. Horizontal facing wins, and up beats down."""
        vector = pygame.Vector2()
        if self.held(Action.MOVE_UP):
            vector.y = -1
        elif self.held(Action.MOVE_DOWN):
            vector.y = 1
        if self.held(Action.MOVE_RIGHT):
            vector.x = 1
        elif self.held(Action.MOVE_LEFT):
            vector.x = -1
        return vector

    def _keyboard_actions(self) -> set[Action]:
        keys = pygame.key.get_pressed()
        actions: set[Action] = set()
        for action, codes in self._bindings.items():
            if any(self._key_down(keys, code) for code in codes):
                actions.add(action)
        return actions

    def _key_down(self, keys: pygame.key.ScancodeWrapper, code: int) -> bool:
        return bool(keys[code]) or code in self._event_keys

    def _poll_stick(self, joystick: pygame.joystick.JoystickType, actions: set[Action]) -> None:
        if joystick.get_numaxes() < 2:
            return
        x_axis = joystick.get_axis(0)
        y_axis = joystick.get_axis(1)
        if y_axis <= -STICK_DEADZONE:
            actions.add(Action.MOVE_UP)
        elif y_axis >= STICK_DEADZONE:
            actions.add(Action.MOVE_DOWN)
        if x_axis >= STICK_DEADZONE:
            actions.add(Action.MOVE_RIGHT)
        elif x_axis <= -STICK_DEADZONE:
            actions.add(Action.MOVE_LEFT)

    def _poll_hat(self, joystick: pygame.joystick.JoystickType, actions: set[Action]) -> None:
        if joystick.get_numhats() < 1:
            return
        hat_x, hat_y = joystick.get_hat(0)
        if hat_y > 0:
            actions.add(Action.MOVE_UP)
        elif hat_y < 0:
            actions.add(Action.MOVE_DOWN)
        if hat_x > 0:
            actions.add(Action.MOVE_RIGHT)
        elif hat_x < 0:
            actions.add(Action.MOVE_LEFT)

    def _poll_buttons(self, joystick: pygame.joystick.JoystickType, actions: set[Action]) -> None:
        count = joystick.get_numbuttons()
        for action, index in self._buttons.items():
            if index < count and joystick.get_button(index):
                actions.add(action)
                self.device = "gamepad"

    def _refresh_joysticks(self) -> None:
        """Rebuild the joystick list. A controller that fails is dropped quietly."""
        joysticks: list[pygame.joystick.JoystickType] = []
        for index in range(pygame.joystick.get_count()):
            try:
                joysticks.append(pygame.joystick.Joystick(index))
            except pygame.error:
                continue
        self._joysticks = joysticks

    def _gamepad_actions(self) -> set[Action]:
        actions: set[Action] = set()
        for joystick in list(self._joysticks):
            try:
                self._poll_stick(joystick, actions)
                self._poll_hat(joystick, actions)
                self._poll_buttons(joystick, actions)
            except pygame.error:
                # The controller disappeared mid-frame; drop it and carry on.
                if joystick in self._joysticks:
                    self._joysticks.remove(joystick)
        return actions
