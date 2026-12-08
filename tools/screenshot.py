"""Render a game frame headlessly to a PNG, for before/after comparisons.

Usage: python tools/screenshot.py --seed 1 --frames 5 --out screenshots/<task-id>.png
"""

import argparse
import os
import random
import sys
from pathlib import Path

# The dummy drivers have to be selected before pygame is imported, and `src` has to be
# on the path when this tool is run without an editable install.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pygame  # noqa: E402

from game.app import App  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=1, help="RNG seed (fixes grass variants)")
    parser.add_argument("--frames", type=int, default=5, help="Number of the frame to save")
    parser.add_argument("--out", default="screenshots/frame.png", help="Output PNG path")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    random.seed(args.seed)
    app = App()
    for _ in range(args.frames):
        app.handle_events()
        app.update()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(app.screen, out)
    print(f"Saved frame {args.frames} (seed {args.seed}) to {out}")
    pygame.quit()


if __name__ == "__main__":
    main()
