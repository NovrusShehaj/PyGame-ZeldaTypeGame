"""Shared helpers for the developer tools: a frozen clock and throwaway user dirs.

Both ``tools/profile.py`` and ``tools/visual.py`` need the same two things: a
clock that does not sleep, and save/settings directories that are not the
developer's real ones. Keeping them here means the visual goldens and the
performance numbers are produced the same way in a terminal and in CI.
"""

import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from game.config import FPS


class FakeClock:
    """A deterministic clock: every frame lasts exactly one 60th of a second."""

    def __init__(self, fps: int = FPS) -> None:
        self.frame_ms = 1000 // fps
        self.millis = 0

    def tick(self, fps: int | None = None) -> int:
        self.millis += self.frame_ms
        return self.frame_ms

    def get_ticks(self) -> int:
        return self.millis


@contextmanager
def isolated_user_dirs() -> Iterator[Path]:
    """Point the save and settings directories at a scratch folder for a block.

    A developer's real save must not add a "Continue" row to the title golden,
    and a profiling run must not overwrite anyone's progress. The originals are
    restored on exit, so a long-lived process is left exactly as it was.
    """
    import game.save
    import game.settings

    scratch = Path(tempfile.mkdtemp(prefix="hollow-shrine-tool-"))
    saved = game.save.save_dir, game.settings.save_dir
    game.save.save_dir = lambda: scratch  # type: ignore[assignment]
    game.settings.save_dir = lambda: scratch  # type: ignore[assignment]
    try:
        yield scratch
    finally:
        game.save.save_dir, game.settings.save_dir = saved
        shutil.rmtree(scratch, ignore_errors=True)
