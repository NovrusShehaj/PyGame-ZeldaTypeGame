"""A headless self-check for installed and packaged builds: ``hollow-shrine --smoke-test``.

P6-02 asks for every desktop build to be proven on a machine without Python. The
release workflow and the clean-container check run this against the frozen
binary: it boots the real game with SDL's dummy drivers, starts a new game, walks,
swings, casts, pauses and resumes, then travels to every area through the normal
fade. Any missing file or broken import raises, and the exit code is non-zero.

The player's real save and settings are never touched: the data directory is
redirected to a temporary folder for the duration of the run.
"""

import os
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager

import pygame

from game import __version__
from game.app import App
from game.logs import build_kind, logger
from game.save import DATA_DIR_ENV
from game.scenes.gameplay import GameplayScene
from game.world.area import MAPS_DIR, load_area

DEFAULT_FRAMES = 240
# Generous upper bound for a scene change (title fade, area fade) in frames.
SCENE_CHANGE_FRAMES = 180


class SmokeTestError(RuntimeError):
    """The scripted session did not reach a state it expected."""


@contextmanager
def headless_scratch() -> Iterator[str]:
    """Dummy SDL drivers and a throwaway data directory, restored afterwards.

    Drivers the caller already chose (for example a real display) are kept.
    """
    keys = ("SDL_VIDEODRIVER", "SDL_AUDIODRIVER", DATA_DIR_ENV)
    previous = {key: os.environ.get(key) for key in keys}
    with tempfile.TemporaryDirectory(prefix="hollow-shrine-smoke-") as scratch:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        os.environ[DATA_DIR_ENV] = scratch
        try:
            yield scratch
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


def tap(app: App, key: int) -> None:
    """Press and release ``key`` across two frames, the way a player would."""
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    app.step()
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=key))
    app.step()


def hold(app: App, key: int, frames: int) -> None:
    """Hold ``key`` down for ``frames`` frames, then let go."""
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    for _ in range(frames):
        app.step()
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=key))
    app.step()


def play_session(app: App, frames: int = DEFAULT_FRAMES) -> list[str]:
    """Drive ``app`` from the title through every area. Returns the areas visited.

    Raises ``SmokeTestError`` if a scene change never happens, and lets any other
    error (a missing asset, a broken import) propagate.
    """
    for _ in range(5):
        app.step()
    tap(app, pygame.K_RETURN)  # New Game is selected on a fresh install
    for _ in range(SCENE_CHANGE_FRAMES):
        if isinstance(app.scenes.top, GameplayScene):
            break
        app.step()
    gameplay = app.scenes.top
    if not isinstance(gameplay, GameplayScene):
        raise SmokeTestError("New Game did not reach the gameplay scene")

    per_move = max(1, frames // 8)
    for key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_LEFT, pygame.K_UP):
        hold(app, key, per_move)
    for key in (pygame.K_SPACE, pygame.K_q, pygame.K_LCTRL):  # swing, next weapon, cast
        tap(app, key)
    tap(app, pygame.K_ESCAPE)  # pause
    tap(app, pygame.K_ESCAPE)  # resume
    for _ in range(per_move):
        app.step()

    visited: list[str] = []
    areas = sorted(path.parent.name for path in MAPS_DIR.glob("*/area.toml"))
    if not areas:
        raise SmokeTestError(f"No areas found under {MAPS_DIR}")
    for area_id in areas:
        spawn = next(iter(load_area(area_id).spawns))
        gameplay.travel_to(area_id, spawn)
        for _ in range(SCENE_CHANGE_FRAMES):
            app.step()
            if gameplay.area_id == area_id and app.scenes.top is gameplay:
                break
        if gameplay.area_id != area_id or app.scenes.top is not gameplay:
            raise SmokeTestError(f"Travelling to {area_id!r} did not finish")
        for _ in range(per_move):
            app.step()
        visited.append(area_id)
    if not app.running:
        raise SmokeTestError("The game stopped during the self-test")
    return visited


def run_smoke_test(frames: int = DEFAULT_FRAMES) -> int:
    """Play a short scripted session headlessly. Returns 0 on success, 1 on failure."""
    started = time.monotonic()
    # The dummy drivers only have to be set before ``pygame.init`` (inside ``App``).
    with headless_scratch():
        try:
            visited = play_session(App(seed=1), frames)
        except Exception:
            logger.exception("Smoke test failed")
            return 1
        finally:
            pygame.quit()
    logger.info(
        "Smoke test passed: The Hollow Shrine %s (%s build), areas %s, %.1f s",
        __version__,
        build_kind(),
        ", ".join(visited),
        time.monotonic() - started,
    )
    return 0
