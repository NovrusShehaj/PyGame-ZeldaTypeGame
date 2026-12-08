import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from game.app import App
from game.config import FPS, HEIGHT, WIDTH


class FakeKeys:
    """Stand-in for the keyboard state returned by pygame.key.get_pressed()."""

    def __init__(self) -> None:
        self.down: set[int] = set()

    def __getitem__(self, key: int) -> bool:
        return key in self.down

    def press(self, *keys: int) -> None:
        self.down.update(keys)

    def release(self, *keys: int) -> None:
        self.down.difference_update(keys)


class FakeClock:
    """Deterministic stand-in for pygame.time.Clock() that also drives get_ticks()."""

    def __init__(self, fps: int) -> None:
        self.fps = fps
        self.millis = 0.0

    def tick(self, fps: int | None = None) -> int:
        frame_ms = 1000 / (fps or self.fps)
        self.millis += frame_ms
        return int(frame_ms)

    def get_ticks(self) -> int:
        return int(self.millis)


@pytest.fixture
def display():
    pygame.init()
    pygame.display.set_mode((WIDTH, HEIGHT))
    return pygame.display.get_surface()


@pytest.fixture
def fake_keys(monkeypatch):
    keys = FakeKeys()
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: keys)
    return keys


@pytest.fixture
def fake_clock(monkeypatch):
    clock = FakeClock(FPS)
    monkeypatch.setattr(pygame.time, "get_ticks", clock.get_ticks)
    return clock


@pytest.fixture
def game(display, fake_keys, fake_clock):
    app = App()
    app.clock = fake_clock
    return app
