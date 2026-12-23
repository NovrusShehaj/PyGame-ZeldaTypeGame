"""Golden-screenshot capture and comparison for the visual regression tests.

Captures the title screen, a gameplay frame with the HUD, and the pause menu
with a fixed seed and a fixed clock, so the frames are reproducible. The
comparison allows a per-channel tolerance and a small fraction of differing
pixels, because font rasterisation can drift between SDL builds.

Usage:
    python tools/visual.py --update          regenerate the golden files
    python tools/visual.py                   compare and report (exit 1 on drift)

The test suite in ``tests/test_visual.py`` uses the same helpers.
"""

import argparse
import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]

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

GOLDEN_DIR = _ROOT / "tests" / "golden"
SEED = 7
# Per-channel allowance before a pixel counts as different, and the fraction of
# pixels allowed to differ before the comparison fails.
TOLERANCE = 32
MAX_DIFFERENT = 0.03


def boot(seed: int = SEED) -> tuple[App, FakeClock]:
    """Open the app headlessly with a fixed seed and a frozen clock."""
    clock = FakeClock()
    pygame.time.get_ticks = clock.get_ticks  # type: ignore[method-assign]
    app = App(seed=seed)
    app.clock = clock  # type: ignore[assignment]
    return app, clock


def capture_title(app: App) -> pygame.Surface:
    """One title frame."""
    app.step()
    return app.screen.copy()


def capture_gameplay(app: App) -> pygame.Surface:
    """Start a new game, wait out the fade and settle, then capture."""
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    app.step()
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN))
    for _ in range(80):
        if isinstance(app.scenes.top, GameplayScene):
            break
        app.step()
    for _ in range(12):
        app.step()
    return app.screen.copy()


def capture_pause(app: App) -> pygame.Surface:
    """Pause the running game and capture the frozen frame."""
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    app.step()
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_ESCAPE))
    app.step()
    return app.screen.copy()


def capture_all() -> dict[str, pygame.Surface]:
    """Every golden frame in one app session, in story order.

    The save and settings directories are redirected to a scratch folder, so a
    developer's real save cannot add a "Continue" row or restore a game and
    change the pictures.
    """
    with isolated_user_dirs():
        app, _clock = boot()
        shots: dict[str, pygame.Surface] = {}
        shots["title"] = capture_title(app)
        shots["gameplay"] = capture_gameplay(app)
        shots["pause"] = capture_pause(app)
        return shots


def differing_pixels(golden: pygame.Surface, actual: pygame.Surface) -> int:
    """Pixels whose channels differ from the golden by more than ``TOLERANCE``."""
    width, height = golden.get_size()
    within = pygame.transform.threshold(
        pygame.Surface(golden.get_size()),
        actual,
        None,
        threshold=(TOLERANCE, TOLERANCE, TOLERANCE),
        search_surf=golden,
    )
    return width * height - within


def compare(name: str, actual: pygame.Surface) -> tuple[float, bool]:
    """Compare against the golden file. Returns (differing fraction, passed)."""
    path = GOLDEN_DIR / f"{name}.png"
    golden = pygame.image.load(path).convert()
    if golden.get_size() != actual.get_size():
        return 1.0, False
    fraction = differing_pixels(golden, actual) / (golden.get_width() * golden.get_height())
    return fraction, fraction <= MAX_DIFFERENT


def differentiate(actual: pygame.Surface, reference: pygame.Surface) -> float:
    """Fraction of pixels in ``actual`` that differ from ``reference``."""
    if actual.get_size() != reference.get_size():
        return 1.0
    width, height = reference.get_size()
    return differing_pixels(reference.convert(), actual) / (width * height)


def save(name: str, surface: pygame.Surface) -> None:
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    pygame.image.save(surface, GOLDEN_DIR / f"{name}.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--update", action="store_true", help="Rewrite the golden files")
    args = parser.parse_args()
    shots = capture_all()
    if args.update:
        for name, surface in shots.items():
            save(name, surface)
        print(f"Updated {len(shots)} golden files in {GOLDEN_DIR}")
        return
    failed = False
    for name, surface in shots.items():
        fraction, ok = compare(name, surface)
        print(f"{'PASS' if ok else 'FAIL'} {name}: {fraction * 100:.3f}% of pixels differ")
        failed |= not ok
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
