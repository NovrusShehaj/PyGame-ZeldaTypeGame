"""Scene stack. Menus push over gameplay without the world underneath updating."""

import random
from collections.abc import Sequence
from typing import Protocol

import pygame

from game.assets import AssetManager
from game.audio import AudioManager
from game.data import GameData
from game.input import Input
from game.settings import Settings


class SceneHost(Protocol):
    """The application services a scene can use."""

    input: Input
    assets: AssetManager
    data: GameData
    audio: AudioManager
    settings: Settings
    scenes: "SceneManager"
    debug_enabled: bool
    fps_value: float
    frame_ms: float
    # Seeded generator shared with every random choice in the game, or None
    # when the run was not given a seed.
    rng: random.Random | None

    def quit(self) -> None:
        """Stop the main loop."""

    def apply_settings(self, settings: Settings) -> None:
        """Apply and save ``settings``."""


class Scene:
    """A screen with events, simulation and drawing.

    ``blocks_update`` keeps scenes underneath from advancing (a pause menu).
    ``draws_below`` lets this scene paint over the scenes under it.
    """

    blocks_update = True
    draws_below = False

    def __init__(self, app: SceneHost) -> None:
        self.app = app

    def handle_event(self, event: pygame.event.Event) -> None:
        """Respond to one pygame event. The default ignores it."""

    def apply_input(self) -> None:
        """Respond to actions sampled for this frame. The default does nothing."""

    def update(self, dt: float) -> None:
        """Advance the scene by ``dt`` seconds."""

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the scene onto ``surface``."""

    def on_enter(self) -> None:
        """Called when the scene becomes part of the stack."""

    def on_exit(self) -> None:
        """Called when the scene leaves the stack."""


class SceneManager:
    """A stack of scenes. The top scene receives events."""

    def __init__(self) -> None:
        self._stack: list[Scene] = []

    def push(self, scene: Scene) -> None:
        """Put ``scene`` on top of the stack."""
        self._stack.append(scene)
        scene.on_enter()

    def pop(self) -> Scene:
        """Remove and return the top scene."""
        if not self._stack:
            raise RuntimeError("Cannot pop an empty scene stack")
        scene = self._stack.pop()
        scene.on_exit()
        return scene

    def replace(self, scene: Scene) -> None:
        """Replace the top scene, or push ``scene`` if the stack is empty."""
        if self._stack:
            previous = self._stack.pop()
            previous.on_exit()
        self._stack.append(scene)
        scene.on_enter()

    @property
    def top(self) -> Scene:
        """The scene that receives events."""
        if not self._stack:
            raise RuntimeError("Scene stack is empty")
        return self._stack[-1]

    def __len__(self) -> int:
        return len(self._stack)

    @property
    def stack(self) -> tuple[Scene, ...]:
        """The scenes from bottom to top."""
        return tuple(self._stack)

    def update(self, dt: float) -> None:
        """Update from the highest scene that blocks updates through the top."""
        for scene in self._active_from(blocks=True):
            scene.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw from the lowest visible scene up to the top."""
        for scene in self._active_from(blocks=False):
            scene.draw(surface)

    def _active_from(self, *, blocks: bool) -> Sequence[Scene]:
        start = 0
        for index in range(len(self._stack) - 1, -1, -1):
            start = index
            scene = self._stack[index]
            if blocks and scene.blocks_update:
                break
            if not blocks and not scene.draws_below:
                break
        return self._stack[start:]
