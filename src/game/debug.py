"""On-screen debug text. The font is created on first use, not at import."""

import functools

import pygame

from game.config import COLOR_DEBUG_BG, COLOR_DEBUG_TEXT


@functools.cache
def _get_font() -> pygame.font.Font:
    return pygame.font.Font(None, 30)


def debug(info: object, y: int = 10, x: int = 10) -> None:
    """Draw ``info`` on the current display surface."""
    display_surface = pygame.display.get_surface()
    if display_surface is None:
        return
    debug_surf = _get_font().render(str(info), True, COLOR_DEBUG_TEXT)
    debug_rect = debug_surf.get_rect(topleft=(x, y))
    pygame.draw.rect(display_surface, COLOR_DEBUG_BG, debug_rect)
    display_surface.blit(debug_surf, debug_rect)
