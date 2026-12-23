"""A spatial grid for the static obstacles a level builds once.

Obstacle sprites (boundary tiles and world objects) never move, so they are
bucketed by the tiles their hitbox covers. A collision check then looks at the
few cells under the moving hitbox instead of walking the whole group.
"""

import pygame

_TILE = 64


class ObstacleGrid(pygame.sprite.Group):
    """Static obstacles, grouped as usual but queryable by rectangle.

    ``near(rect)`` returns the sprites whose hitboxes share at least one grid
    cell with ``rect``, which is exactly the set that can collide with it. The
    index is rebuilt lazily after sprites join or leave.
    """

    def __init__(self, tilesize: int = _TILE) -> None:
        super().__init__()
        self.tilesize = tilesize
        self._cells: dict[tuple[int, int], list[pygame.sprite.Sprite]] = {}
        self._dirty = True

    def add_internal(self, sprite: pygame.sprite.Sprite, layer: int | None = None) -> None:
        self._dirty = True
        super().add_internal(sprite, layer)

    def remove_internal(self, sprite: pygame.sprite.Sprite) -> None:
        self._dirty = True
        super().remove_internal(sprite)

    def empty(self) -> None:
        self._dirty = True
        super().empty()

    def near(self, rect: pygame.Rect) -> list[pygame.sprite.Sprite]:
        """Sprites that share a cell with ``rect`` — the only possible colliders."""
        if self._dirty:
            self._reindex()
        found: list[pygame.sprite.Sprite] = []
        seen: set[int] = set()
        for col, row in self._cells_of(rect):
            for sprite in self._cells.get((col, row), ()):
                if id(sprite) not in seen:
                    seen.add(id(sprite))
                    found.append(sprite)
        return found

    def _reindex(self) -> None:
        self._cells.clear()
        for sprite in self.sprites():
            hitbox = getattr(sprite, "hitbox", None)
            if hitbox is None:
                continue
            for cell in self._cells_of(hitbox):
                self._cells.setdefault(cell, []).append(sprite)
        self._dirty = False

    def _cells_of(self, rect: pygame.Rect) -> list[tuple[int, int]]:
        """Every grid cell the rectangle's area touches."""
        size = self.tilesize
        first_col = rect.left // size
        last_col = max(rect.left, rect.right - 1) // size
        first_row = rect.top // size
        last_row = max(rect.top, rect.bottom - 1) // size
        return [
            (col, row)
            for row in range(first_row, last_row + 1)
            for col in range(first_col, last_col + 1)
        ]
