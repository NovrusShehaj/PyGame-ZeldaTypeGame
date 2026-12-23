"""Profile a scripted heavy scene: every overworld monster awake at once.

The player stands still and mashes attack while all 35 monsters crowd around,
chase, swing and take hits, so weapons, particles, knockback and hit-stop all
run every frame. Reports the average wall time per simulated frame.

Usage:
    python tools/profile.py [--frames 120] [--seed 1] [--profile] [--check]

``--check`` is the CI form: it prints ``WARN`` when the average frame is over
the 8 ms budget but still exits 0, so slow hardware surfaces as a warning, not
a failure. A crash still fails the step.
"""

import argparse
import math
import os
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]

# This tool is named ``profile.py``, which would shadow the standard-library
# module that ``cProfile`` imports. Drop the script directory from the path
# before importing anything else...
_SCRIPT_DIR = str(Path(__file__).resolve().parent)
while _SCRIPT_DIR in sys.path:
    sys.path.remove(_SCRIPT_DIR)

import cProfile  # noqa: E402
import pstats  # noqa: E402
from io import StringIO  # noqa: E402

# The dummy drivers have to be selected before pygame is imported, and the repo
# root and ``src`` have to be on the path when this tool runs from a checkout.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_ROOT / "src"))

import pygame  # noqa: E402

from game.app import App  # noqa: E402
from game.scenes.gameplay import GameplayScene  # noqa: E402
from tools._support import FakeClock, isolated_user_dirs  # noqa: E402

BUDGET_MS = 8.0
WARMUP_FRAMES = 10


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frames", type=int, default=120, help="Frames to measure")
    parser.add_argument("--seed", type=int, default=1, help="RNG seed for the scene")
    parser.add_argument("--profile", action="store_true", help="Print a cProfile summary")
    parser.add_argument(
        "--check", action="store_true", help="Exit 0 with a WARN line when over budget"
    )
    return parser.parse_args()


def enter_game(app: App) -> None:
    """Confirm New Game and wait out the title fade."""
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    app.step()
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN))
    for _ in range(120):
        if isinstance(app.scenes.top, GameplayScene):
            return
        app.step()
    raise RuntimeError("Gameplay never started")


def wake_everything(app: App) -> None:
    """Ring every living monster tightly around an unkillable player."""
    level = app.level
    player = level.player
    player.hurt.start(10**9)  # keeps ``invincible`` on, so the player never dies
    enemies = list(level.enemies)
    radius = 96.0
    for index, enemy in enumerate(enemies):
        angle = math.tau * index / len(enemies)
        point = (
            pygame.Vector2(player.hitbox.center)
            + pygame.Vector2(math.cos(angle), math.sin(angle)) * radius
        )
        enemy.pos.update(point)
        enemy.hitbox.center = (round(point.x), round(point.y))
        if enemy.rect is not None:
            enemy.rect.center = enemy.hitbox.center
        enemy.health = float(10**9)  # the fight never ends: a steady heavy scene


def run_frames(app: App, frames: int, profile: cProfile.Profile | None) -> list[float]:
    """Run ``frames`` attack-mashing steps and return each frame's wall time in ms.

    Every iteration attacks; every fourth also casts, so the aura and flame
    animations add their particle load to the scene.
    """
    times: list[float] = []

    def timed_step() -> None:
        start = time.perf_counter()
        if profile is not None:
            profile.enable()
        app.step()
        if profile is not None:
            profile.disable()
        times.append((time.perf_counter() - start) * 1000.0)

    for index in range(frames):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        if index % 4 == 0:
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LCTRL))
        timed_step()
        pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_SPACE))
        pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_LCTRL))
        timed_step()
        if index == WARMUP_FRAMES:
            times.clear()  # discard the warm-up frames from the average
    return times


def main() -> None:
    args = parse_args()
    with isolated_user_dirs():
        _profile(args)


def _profile(args: argparse.Namespace) -> None:
    # A frozen clock keeps ``dt`` at exactly one frame without sleeping inside
    # ``step``, so the measured time is the frame's work and nothing else.
    clock = FakeClock()
    pygame.time.get_ticks = clock.get_ticks  # type: ignore[method-assign]
    app = App(seed=args.seed)
    app.clock = clock  # type: ignore[assignment]
    enter_game(app)
    wake_everything(app)
    profile = cProfile.Profile() if args.profile else None
    times = run_frames(app, max(args.frames, WARMUP_FRAMES + 10), profile)
    average = sum(times) / len(times)
    worst = max(times)
    verdict = "WARN" if average > BUDGET_MS else "OK"
    print(
        f"{verdict}: {average:.2f} ms average frame over {len(times)} frames "
        f"(worst {worst:.2f} ms, budget {BUDGET_MS:.0f} ms, "
        f"{len(app.level.enemies)} monsters awake)"
    )
    if profile is not None:
        stream = StringIO()
        stats = pstats.Stats(profile, stream=stream)
        stats.sort_stats("cumulative").print_stats(15)
        print(stream.getvalue())
    pygame.quit()


if __name__ == "__main__":
    main()
