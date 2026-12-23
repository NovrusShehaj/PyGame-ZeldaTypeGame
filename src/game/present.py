"""Scale the fixed 1280×720 frame onto the window with integer letterboxing."""

import pygame

from game.config import COLOR_BLACK, HEIGHT, WIDTH


def window_flags(fullscreen: bool) -> int:
    """Flags for a resizable window. HiDPI is requested when pygame provides it."""
    flags = pygame.RESIZABLE
    hidpi = getattr(pygame, "WINDOW_ALLOW_HIGHDPI", 0)
    flags |= hidpi
    if fullscreen:
        flags |= pygame.FULLSCREEN
    return flags


def integer_scale(window_size: tuple[int, int], logical: tuple[int, int] = (WIDTH, HEIGHT)) -> int:
    """How many window pixels fit into one logical pixel, at least one."""
    scale_x = max(1, window_size[0] // logical[0])
    scale_y = max(1, window_size[1] // logical[1])
    return max(1, min(scale_x, scale_y))


def present(window: pygame.Surface, logical: pygame.Surface) -> None:
    """Blit ``logical`` centred on ``window`` with black bars around it."""
    scale = integer_scale(window.get_size(), logical.get_size())
    size = (logical.get_width() * scale, logical.get_height() * scale)
    scaled = pygame.transform.scale(logical, size)
    window.fill(COLOR_BLACK)
    origin = (
        (window.get_width() - size[0]) // 2,
        (window.get_height() - size[1]) // 2,
    )
    window.blit(scaled, origin)
