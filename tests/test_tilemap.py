import pytest

from game.config import MAP_COLS, MAP_ROWS, TILESIZE
from game.data import DataError
from game.paths import asset
from game.world.spawns import find_spawn
from game.world.tilemap import LAYER_FILES, TileMap


def test_real_map_is_57_by_50_and_exposes_spawns():
    tilemap = TileMap(asset("assets", "maps"))
    assert set(tilemap.layers) == set(LAYER_FILES)
    for layout in tilemap.layers.values():
        assert len(layout) == MAP_ROWS
        assert all(len(row) == MAP_COLS for row in layout)
    assert find_spawn(tilemap.layers["entities"], 394, TILESIZE) == (2112, 1344)
    assert any(spawn.tile_id == 394 and spawn.pixel == (2112, 1344) for spawn in tilemap.spawns)
    assert tilemap.solid_tiles
    assert tilemap.grass_tiles
    assert tilemap.objects


def test_layer_with_the_wrong_size_is_rejected(tmp_path):
    row = ",".join(["-1"] * MAP_COLS)
    for filename in LAYER_FILES.values():
        (tmp_path / filename).write_text(row + "\n", encoding="utf-8")
    with pytest.raises(DataError, match="57 columns by 50 rows"):
        TileMap(tmp_path)
