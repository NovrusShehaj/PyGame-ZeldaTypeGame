"""Visual regression: the title, a gameplay frame and the pause menu match goldens.

The frames are captured by ``tools.visual`` with a fixed seed and a frozen
clock. Comparison allows a per-channel tolerance and up to ``MAX_DIFFERENT`` of
pixels to differ, because font rasterisation can drift between SDL builds.

Run ``python tools/visual.py --update`` to regenerate the goldens after an
intentional visual change, and commit the PNGs with that change.
"""

import pygame
import pytest
from tools.visual import GOLDEN_DIR, MAX_DIFFERENT, capture_all, compare, differentiate


@pytest.fixture(scope="module")
def shots():
    """Capture the three frames once; each capture boots its own app."""
    return capture_all()


def test_the_golden_files_are_shipped():
    for name in ("title", "gameplay", "pause"):
        assert (GOLDEN_DIR / f"{name}.png").is_file(), f"missing golden {name}.png"


def test_title_gameplay_and_pause_match_their_goldens(shots):
    """Each captured frame stays within tolerance of its committed golden."""
    failures: list[str] = []
    for name, surface in shots.items():
        fraction, ok = compare(name, surface)
        if not ok:
            failures.append(f"{name}: {fraction * 100:.2f}% of pixels differ")
    assert failures == [], "; ".join(failures)


def test_comparison_detects_a_real_change(shots):
    """A deliberately altered frame fails the comparison."""
    altered = shots["gameplay"].copy()
    pygame.draw.rect(altered, (255, 0, 255), pygame.Rect(0, 0, altered.get_width(), 200))
    assert differentiate(altered, shots["gameplay"]) > MAX_DIFFERENT


def test_comparison_accepts_an_identical_frame(shots):
    assert differentiate(shots["title"], shots["title"]) == 0.0
