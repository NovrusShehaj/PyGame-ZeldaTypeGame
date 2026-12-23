"""Find a spawn marker in an Entities layout."""


def find_spawn(layout: list[list[str]], tile_id: int, tilesize: int) -> tuple[int, int]:
    """Pixel position (top-left of the tile) of the first cell holding ``tile_id``.

    Falls back to the centre tile of the map when the marker is missing.
    """
    for row_index, row in enumerate(layout):
        for col_index, col in enumerate(row):
            if col == str(tile_id):
                return col_index * tilesize, row_index * tilesize

    cols = len(layout[0]) if layout else 0
    rows = len(layout)
    return cols // 2 * tilesize, rows // 2 * tilesize
