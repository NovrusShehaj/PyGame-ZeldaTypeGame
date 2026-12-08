from pathlib import Path

import pygame

from paths import BASE_DIR, asset
from settings import TILESIZE, weapon_data
from support import find_spawn, import_folder


def write_png(folder: Path, name: str, width: int, height: int) -> None:
    pygame.image.save(pygame.Surface((width, height)), folder / name)


def test_import_folder_natural_sort_png_only_non_recursive(tmp_path, display):
    folder = tmp_path / "anim"
    folder.mkdir()
    (folder / "sub").mkdir()
    write_png(folder, "3.png", 103, 6)
    write_png(folder, "10.png", 110, 3)
    write_png(folder, "2.png", 102, 5)
    write_png(folder, "01.png", 100, 2)
    write_png(folder, "1.png", 101, 4)
    write_png(folder, "0.png", 100, 1)
    write_png(folder / "sub", "0.png", 999, 999)
    (folder / "notes.txt").write_text("not an image", encoding="utf-8")
    (folder / "ignored.bmp").write_bytes(b"not an image")

    surfaces = import_folder(folder)

    assert [(surface.get_width(), surface.get_height()) for surface in surfaces] == [
        (100, 1),
        (100, 2),
        (101, 4),
        (102, 5),
        (103, 6),
        (110, 3),
    ]


def test_import_folder_matches_baseline_order_for_objects(display):
    surfaces = import_folder(asset("graphics", "objects"))
    names = ["0.png"] + [f"{index:02d}.png" for index in range(1, 21)]

    assert len(surfaces) == len(names) == 21
    for surface, name in zip(surfaces, names, strict=True):
        reference = pygame.image.load(asset("graphics", "objects", name)).convert_alpha()
        assert pygame.image.tobytes(surface, "RGBA") == pygame.image.tobytes(reference, "RGBA")


def test_find_spawn_returns_marker_position():
    layout = [["-1", "-1", "-1"], ["-1", "394", "-1"], ["-1", "-1", "-1"]]
    assert find_spawn(layout, 394, TILESIZE) == (64, 64)


def test_find_spawn_falls_back_to_map_centre():
    layout = [["-1"] * 57 for _ in range(50)]
    assert find_spawn(layout, 394, TILESIZE) == (28 * TILESIZE, 25 * TILESIZE)


def test_every_weapon_graphic_exists():
    for data in weapon_data.values():
        assert Path(data["graphic"]).is_file()
        assert Path(data["graphic"]).is_relative_to(BASE_DIR)
