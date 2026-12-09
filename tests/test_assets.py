"""Asset integrity: every file the data files promise is present and well formed.

These tests do not render anything. They walk the shipped ``assets/`` and
``data/`` trees and check the invariants the runtime trusts, so a typo in a TOML
path or a map export that drops a column fails here instead of at startup.
"""

from pathlib import Path

import pygame
import pytest

from game.assets import AssetError, AssetManager
from game.data import DATA_DIR, PLAYER_ANIMATION_FOLDERS, load_game_data
from game.paths import BASE_DIR
from game.world.area import load_area
from game.world.tilemap import TileMap

ASSETS = BASE_DIR / "assets"
GRAPHICS = ASSETS / "graphics"
AUDIO = ASSETS / "audio"
AREA_IDS = ("overworld", "grove", "shrine")
DATA = load_game_data()


def _pngs(folder: Path, *, digits_only: bool = False) -> list[Path]:
    if not folder.is_dir():
        return []
    files = [path for path in folder.iterdir() if path.is_file() and path.suffix == ".png"]
    if digits_only:
        files = [path for path in files if path.stem.isdigit()]
    return files


def test_every_path_in_the_data_files_exists():
    """Each graphic and sound named in ``data/*.toml`` is a real file."""
    missing: list[str] = []
    for name, stats in DATA.weapons.items():
        for relative in (
            stats.graphic,
            *(stats.sprite_key(d) for d in ("up", "down", "left", "right")),
        ):
            if not (GRAPHICS / relative).is_file():
                missing.append(f"weapon {name}: {relative}")
    for folder in PLAYER_ANIMATION_FOLDERS:
        if not _pngs(GRAPHICS / "player" / folder):
            missing.append(f"player animation: {folder}")
    for spell in DATA.magic.values():
        for relative in (spell.icon, spell.frames, spell.aura):
            if relative and not (GRAPHICS / relative).is_file() and not _pngs(GRAPHICS / relative):
                missing.append(f"spell {spell.name}: {relative}")
    for enemy in DATA.enemies.by_name.values():
        for action in ("idle", "move", "attack"):
            if not _pngs(GRAPHICS / "monsters" / enemy.art_folder / action, digits_only=True):
                missing.append(f"enemy {enemy.name}: {action}")
    for name, relative in DATA.audio.files.items():
        if not (AUDIO / relative).is_file():
            missing.append(f"audio {name}: {relative}")
    assert missing == []


def test_every_animation_folder_is_non_empty():
    """No leaf folder of graphics ships without a frame in it.

    Containers (``monsters/``, ``particles/``) hold only subfolders and are
    skipped; a leaf folder with no PNG is either a lost export or a stale
    directory, and either way it should not ship.
    """
    empty = sorted(
        str(folder.relative_to(GRAPHICS))
        for folder in GRAPHICS.rglob("*")
        if folder.is_dir()
        and not any(child.is_dir() for child in folder.iterdir())
        and not _pngs(folder)
    )
    assert empty == []


@pytest.mark.parametrize("area_id", AREA_IDS)
def test_every_object_id_used_in_the_map_has_an_image(area_id):
    """Object cells and spawn markers name an image and a monster that exist."""
    objects = _pngs(GRAPHICS / "objects")
    area = load_area(area_id)
    tilemap = TileMap(area, 64)
    for cell in tilemap.objects:
        assert 0 <= cell.tile_id < len(objects), (
            f"{area_id} tile ({cell.col}, {cell.row}) uses object {cell.tile_id}, "
            f"but only {len(objects)} object graphics exist"
        )
    known = set(DATA.enemies.by_id) | {DATA.player.spawn_id}
    for spawn in tilemap.spawns:
        assert spawn.tile_id in known, (
            f"{area_id} tile ({spawn.col}, {spawn.row}) spawns unknown id {spawn.tile_id}"
        )


@pytest.mark.parametrize("area_id", AREA_IDS)
def test_all_map_layers_share_the_area_dimensions(area_id, display):
    """Every CSV layer is exactly the size ``area.toml`` declares."""
    area = load_area(area_id)
    tilemap = TileMap(area, 64)
    for name, layout in tilemap.layers.items():
        assert len(layout) == area.rows, f"{area_id}:{name} has {len(layout)} rows"
        assert all(len(row) == area.cols for row in layout), f"{area_id}:{name} row width"
    ground = pygame.image.load(area.folder / area.ground)
    assert ground.get_size() == (area.cols * 64, area.rows * 64)


def test_every_shipped_filename_is_lowercase():
    """Lowercase names avoid case-mismatch bugs between machines and archives.

    Runtime CSV layers are lowercase (``map_floorblocks.csv``); so are the
    graphics, audio, data files and their folders. The check covers directories
    as well, because a stray ``Graphics/`` folder would split the tree on a
    case-sensitive filesystem.
    """
    offenders: list[str] = []
    for root in (ASSETS, DATA_DIR):
        for path in (root, *root.rglob("*")):
            if path.name != path.name.lower():
                offenders.append(str(path.relative_to(BASE_DIR)))
    assert offenders == []


def test_every_area_referenced_by_a_transition_exists():
    """Cross-area links resolve, so no door leads to a folder that is not shipped."""
    for area_id in AREA_IDS:
        area = load_area(area_id)
        targets = {edge.to for edge in area.transitions} | {door.to for door in area.doors}
        for target in targets:
            assert (ASSETS / "maps" / target / "area.toml").is_file(), f"{area_id} -> {target}"


def test_missing_assets_raise_asset_error_with_the_path():
    """``AssetError`` names the path it could not load, for the crash message."""
    manager = AssetManager()
    with pytest.raises(AssetError) as caught:
        manager.animation("monsters/does-not-exist/idle")
    assert "does-not-exist" in caught.value.path


def test_every_spawn_marker_in_every_map_resolves():
    """Each marker names a monster or the player that the data files define.

    ``Level`` skips an unknown spawn id without a word, so a typo in a map would
    quietly lose an enemy. This is the check that catches it.
    """
    known = set(DATA.enemies.by_id) | {DATA.player.spawn_id}
    unresolved: list[str] = []
    for area_id in AREA_IDS:
        for spawn in TileMap(load_area(area_id), 64).spawns:
            if spawn.tile_id not in known:
                unresolved.append(f"{area_id} ({spawn.col}, {spawn.row}): {spawn.tile_id}")
    assert unresolved == []


def test_unused_enemy_archetypes_are_documented():
    """A stat block no map places must be deliberate, not forgotten.

    ``raccoon`` (392) is the measured mini-boss in ``docs/balance.md``; Phase 3
    replaced its two map spawns with the unique Elders, which reuse its art.
    Keeping the block gives the balance notes and the Elders a reference point.
    Any *other* unreferenced archetype is dead config and should be deleted.
    """
    placed = {
        spawn.tile_id for area_id in AREA_IDS for spawn in TileMap(load_area(area_id), 64).spawns
    }
    unused = {enemy.name for enemy in DATA.enemies.by_name.values() if enemy.tile_id not in placed}
    assert unused <= {"raccoon"}, f"unreferenced enemy data: {sorted(unused)}"
