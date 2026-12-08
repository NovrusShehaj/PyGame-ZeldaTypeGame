"""Draw the window icon for The Hollow Shrine.

The emblem is an original design: a torii-like shrine gate in front of a rising sun,
on a deep green field. It is drawn on a 16 x 16 grid so the 32 px and 256 px exports
stay pixel-aligned, then upscaled with nearest-neighbour sampling.

Usage: python tools/make_icon.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pygame  # noqa: E402

GRID = 16
SUN = (240, 196, 96)
SUN_CORE = (255, 228, 150)
GATE = (196, 60, 48)
GATE_DARK = (140, 36, 32)
STONE = (150, 158, 150)
OUTLINE = (12, 20, 18)

# Row strings, top to bottom. Each character is one grid cell.
#   . = transparent   o = sun   O = sun core   # = gate   x = gate shadow   s = stone   _ = outline
ART = [
    "................",
    "....oooooooo....",
    "...ooOOOOOOoo...",
    "...oOOOOOOOOo...",
    "...oOOOOOOOOo...",
    "..##_oOOOOo_##..",
    "..###_oooo_###..",
    "..x###....###x..",
    "..x###....###x..",
    "..x###....###x..",
    "..x###....###x..",
    "..x###....###x..",
    ".sx###....###xs.",
    "ssx###____###xss",
    "ssssssssssssssss",
    "................",
]

COLORS = {
    ".": None,
    "o": SUN,
    "O": SUN_CORE,
    "#": GATE,
    "x": GATE_DARK,
    "s": STONE,
    "_": OUTLINE,
}


def draw() -> pygame.Surface:
    """Render the emblem at native 16 x 16 resolution with transparent corners."""
    surface = pygame.Surface((GRID, GRID), pygame.SRCALPHA)
    for y, row in enumerate(ART):
        if len(row) != GRID:
            raise ValueError(f"row {y} has {len(row)} cells, expected {GRID}")
        for x, cell in enumerate(row):
            colour = COLORS[cell]
            if colour is not None:
                surface.set_at((x, y), (*colour, 255))
    return surface


def export(surface: pygame.Surface, size: int, path: Path) -> None:
    """Upscale ``surface`` to ``size`` with nearest-neighbour sampling and save it."""
    scaled = pygame.transform.scale(surface, (size, size))
    pygame.image.save(scaled, path)
    print(f"wrote {path} ({size} x {size})")


def main() -> None:
    """Write assets/graphics/ui/icon.png (32 px) and icon-256.png (256 px)."""
    pygame.init()
    try:
        root = Path(__file__).resolve().parents[1]
        out_dir = root / "assets" / "graphics" / "ui"
        out_dir.mkdir(parents=True, exist_ok=True)
        emblem = draw()
        export(emblem, 32, out_dir / "icon.png")
        export(emblem, 256, out_dir / "icon-256.png")
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
