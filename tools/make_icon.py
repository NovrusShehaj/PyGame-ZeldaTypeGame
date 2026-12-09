"""Draw the window icon for The Hollow Shrine.

The emblem is an original design: a torii-like shrine gate in front of a rising sun,
on a deep green field. It is drawn on a 16 x 16 grid so the 32 px and 256 px exports
stay pixel-aligned, then upscaled with nearest-neighbour sampling.

P6-02 adds the platform icons the packaged builds need, from the same pixels:
``packaging/icons/hollow-shrine.ico`` (Windows, 16 to 256 px) and
``hollow-shrine.icns`` (macOS, 16 to 1024 px). Those two need Pillow
(``pip install -e ".[release]"``); the PNGs only need pygame.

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


ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
ICNS_SIZES = (16, 32, 64, 128, 256, 512, 1024)


def export_platform_icons(source_png: Path, out_dir: Path) -> tuple[Path, Path]:
    """Write the Windows ``.ico`` and macOS ``.icns`` from the 16 px emblem PNG.

    Every size is supplied as its own nearest-neighbour upscale of the 16 px grid,
    so Pillow never smooths the pixel art. All sizes are whole multiples of 16
    except the 24 px Windows icon, which is 1.5x.
    """
    from PIL import Image  # Pillow is a release-only dependency.

    out_dir.mkdir(parents=True, exist_ok=True)
    native = Image.open(source_png).convert("RGBA")

    def scaled(size: int) -> Image.Image:
        return native.resize((size, size), Image.Resampling.NEAREST)

    ico = out_dir / "hollow-shrine.ico"
    icns = out_dir / "hollow-shrine.icns"
    ico_frames = [scaled(size) for size in ICO_SIZES]
    ico_frames[-1].save(
        ico, sizes=[(size, size) for size in ICO_SIZES], append_images=ico_frames[:-1]
    )
    icns_frames = [scaled(size) for size in ICNS_SIZES]
    icns_frames[-1].save(icns, append_images=icns_frames[:-1])
    print(f"wrote {ico} ({', '.join(str(size) for size in ICO_SIZES)} px)")
    print(f"wrote {icns} ({', '.join(str(size) for size in ICNS_SIZES)} px)")
    return ico, icns


def main() -> None:
    """Write the window icons, then the platform icons for the packaged builds."""
    pygame.init()
    root = Path(__file__).resolve().parents[1]
    try:
        out_dir = root / "assets" / "graphics" / "ui"
        out_dir.mkdir(parents=True, exist_ok=True)
        emblem = draw()
        export(emblem, 32, out_dir / "icon.png")
        export(emblem, 256, out_dir / "icon-256.png")
        native = root / "build" / "icon-16.png"
        native.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(emblem, native)
    finally:
        pygame.quit()
    try:
        export_platform_icons(native, root / "packaging" / "icons")
    except ImportError:
        print("Pillow is not installed; skipped the .ico and .icns (pip install -e '.[release]')")


if __name__ == "__main__":
    main()
