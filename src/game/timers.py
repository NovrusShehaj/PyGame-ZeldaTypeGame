"""Cooldowns driven by an injectable clock."""

from collections.abc import Callable

import pygame


class Cooldown:
    """A one-shot timer.

    ``ready`` is true before ``start`` and again once ``duration_ms`` has elapsed.
    The clock is read through ``now``, which defaults to ``pygame.time.get_ticks``
    at construction time so tests can patch that function before gameplay objects
    are created. ``start(duration_ms)`` replaces the duration, which attacks need
    because each weapon adds its own cooldown.
    """

    def __init__(self, duration_ms: int, now: Callable[[], int] | None = None) -> None:
        self.duration_ms = duration_ms
        self._now = pygame.time.get_ticks if now is None else now
        self._started: int | None = None

    def start(self, duration_ms: int | None = None) -> None:
        """Begin the cooldown, optionally replacing its duration."""
        if duration_ms is not None:
            self.duration_ms = duration_ms
        self._started = self._now()

    @property
    def active(self) -> bool:
        """True after ``start`` and until the duration has elapsed."""
        return self._started is not None and self._now() - self._started < self.duration_ms

    @property
    def ready(self) -> bool:
        """True when the cooldown has not been started, or its duration has elapsed."""
        return not self.active

    @property
    def remaining_ms(self) -> int:
        """Milliseconds left on the cooldown, or 0 when it is ready."""
        if self._started is None:
            return 0
        return max(0, self.duration_ms - (self._now() - self._started))
