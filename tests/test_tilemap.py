"""Area loading, sidecar validation and the CSV layers of an area."""

import pytest

from game.config import TILESIZE
from game.data import DataError
from game.world.area import AreaError, load_area
from game.world.spawns import find_spawn
from game.world.tilemap import TileMap


def _write_area(tmp_path, body: str, *, layers=("map_FloorBlocks.csv", "map_Objects.csv")):
    """Write a 2 x 2 area named "test" under ``tmp_path`` and return its folder."""
    folder = tmp_path / "test"
    folder.mkdir()
    (folder / "area.toml").write_text(body, encoding="utf-8")
    for name in layers:
        (folder / name).write_text("-1,-1\n-1,-1\n", encoding="utf-8")
    (folder / "ground.png").write_bytes(b"not read by the loader")
    return folder


VALID = """
id = "test"
name = "Test"
cols = 2
rows = 2
ground = "ground.png"

[spawns]
start = { tile = [0, 0] }

[[transitions]]
rect = { x = 1, y = 0, w = 1, h = 2 }
to = "test"
spawn = "start"
"""


def test_overworld_loads_with_its_door_and_grove_transition():
    area = load_area("overworld")
    assert area.name == "The Verdant Reach"
    assert (area.cols, area.rows) == (57, 50)
    assert area.spawns["start"] == (33, 21)
    assert area.spawns["from_shrine"] == (27, 5)
    assert area.spawns["from_grove"] == (1, 31)
    assert [(d.to, d.spawn, d.requires) for d in area.doors] == [
        ("shrine", "entrance", ("elder_north", "elder_south"))
    ]
    assert [(t.to, t.spawn) for t in area.transitions] == [("grove", "entry")]


def test_shrine_and_grove_load_with_different_sizes():
    shrine = load_area("shrine")
    grove = load_area("grove")
    assert (shrine.cols, shrine.rows) == (15, 13)
    assert (grove.cols, grove.rows) == (11, 9)
    assert [n.name for n in grove.npcs] == ["Keeper"]
    assert [(t.to, t.spawn) for t in shrine.transitions] == [("overworld", "from_shrine")]


def test_retired_floor_and_details_layers_are_not_loaded():
    area = load_area("overworld")
    tilemap = TileMap(area, TILESIZE)
    assert set(tilemap.layers) == {"floor_blocks", "grass", "objects", "entities"}
    assert "floor" not in tilemap.layers and "details" not in tilemap.layers


def test_optional_layers_default_to_empty(tmp_path):
    _write_area(tmp_path, VALID)
    area = load_area("test", tmp_path)
    tilemap = TileMap(area, TILESIZE)
    assert tilemap.grass_tiles == ()
    assert tilemap.spawns == ()


def test_layer_must_match_the_area_size(tmp_path):
    folder = _write_area(tmp_path, VALID)
    area = load_area("test", tmp_path)
    (folder / "map_Grass.csv").write_text("-1,-1,-1\n-1,-1,-1\n", encoding="utf-8")
    with pytest.raises(DataError, match="2 columns by 2 rows"):
        TileMap(area, TILESIZE)


def test_unknown_key_is_rejected(tmp_path):
    _write_area(tmp_path, VALID + '\nextra = "nope"\n')
    with pytest.raises(AreaError, match="unknown keys"):
        load_area("test", tmp_path)


def test_spawn_outside_the_map_is_rejected(tmp_path):
    _write_area(tmp_path, VALID.replace("tile = [0, 0]", "tile = [5, 0]"))
    with pytest.raises(AreaError, match="outside the 2 by 2 map"):
        load_area("test", tmp_path)


def test_transition_to_a_missing_area_is_rejected(tmp_path):
    _write_area(tmp_path, VALID.replace('to = "test"', 'to = "ghost"'))
    with pytest.raises(AreaError, match="unknown area 'ghost'"):
        load_area("test", tmp_path)


def test_transition_to_an_unknown_spawn_is_rejected(tmp_path):
    # Point the transition back at this area, which exists but has no "nowhere" spawn.
    body = VALID.replace('spawn = "start"\n', 'spawn = "nowhere"\n')
    _write_area(tmp_path, body)
    with pytest.raises(AreaError, match="unknown spawn 'nowhere' in area 'test'"):
        load_area("test", tmp_path)


def test_missing_ground_image_is_rejected(tmp_path):
    folder = _write_area(tmp_path, VALID)
    (folder / "ground.png").unlink()
    with pytest.raises(AreaError, match="Missing ground image"):
        load_area("test", tmp_path)


def test_missing_required_layer_is_rejected(tmp_path):
    folder = _write_area(tmp_path, VALID)
    (folder / "map_Objects.csv").unlink()
    with pytest.raises(AreaError, match="Missing map layer"):
        load_area("test", tmp_path)


def test_missing_area_folder_is_rejected(tmp_path):
    with pytest.raises(AreaError, match="Missing area"):
        load_area("nope", tmp_path)


def test_overworld_still_spawns_from_the_394_marker():
    area = load_area("overworld")
    tilemap = TileMap(area, TILESIZE)
    assert find_spawn(tilemap.layers["entities"], 394, TILESIZE) == (2112, 1344)
    assert any(s.tile_id == 394 and s.pixel == (2112, 1344) for s in tilemap.spawns)
