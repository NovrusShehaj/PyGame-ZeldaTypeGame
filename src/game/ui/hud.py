"""Health, energy, experience and the weapon and magic boxes."""

import pygame

from game.assets import AssetManager
from game.entities.player import Player
from game.ui import theme


class Hud:
    """Draws the player's resources in screen space, after the world."""

    def __init__(self, assets: AssetManager) -> None:
        self.assets = assets
        self.font = assets.font(theme.FONT_NAME, theme.FONT_SMALL)

    def draw(self, surface: pygame.Surface, player: Player) -> None:
        """Paint the bars and the two equipment boxes."""
        self._bar(
            surface,
            pygame.Rect(theme.MARGIN, 48, theme.BAR_WIDTH, theme.BAR_HEIGHT),
            player.health / player.vitals.health.maximum,
            theme.HEALTH,
        )
        self._bar(
            surface,
            pygame.Rect(theme.MARGIN, 72, theme.BAR_WIDTH, theme.BAR_HEIGHT),
            player.energy / player.vitals.energy.maximum,
            theme.ENERGY,
        )
        weapon_box = pygame.Rect(
            theme.MARGIN,
            surface.get_height() - theme.BOX - theme.MARGIN,
            theme.BOX,
            theme.BOX,
        )
        weapon_lit = player.switch_highlight == "weapon" and player.switch_cooldown.active
        self._box(
            surface,
            weapon_box,
            self.assets.image(player.weapons[player.weapon].graphic),
            weapon_lit,
        )
        spell = player.spells[player.spell]
        self._box(
            surface,
            pygame.Rect(
                theme.MARGIN + theme.BOX + 12,
                surface.get_height() - theme.BOX - theme.MARGIN,
                theme.BOX,
                theme.BOX,
            ),
            self.assets.image(spell.icon),
            player.switch_highlight == "magic" and player.switch_cooldown.active,
        )
        label = self.font.render(f"EXP {player.exp}", True, theme.EXP)
        label_x = surface.get_width() - label.get_width() - theme.MARGIN
        surface.blit(label, (label_x, surface.get_height() - 36))

    def _bar(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        fraction: float,
        color: tuple[int, int, int],
    ) -> None:
        pygame.draw.rect(surface, theme.BAR_BG, rect)
        inner = rect.inflate(-4, -4)
        inner.width = max(0, int(inner.width * max(0.0, min(1.0, fraction))))
        pygame.draw.rect(surface, color, inner)
        pygame.draw.rect(surface, theme.BAR_BORDER, rect, 2)

    def _box(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        icon: pygame.Surface,
        highlighted: bool,
    ) -> None:
        pygame.draw.rect(surface, theme.BAR_BG, rect)
        border = theme.HIGHLIGHT if highlighted else theme.BAR_BORDER
        pygame.draw.rect(surface, border, rect, 3 if highlighted else 2)
        icon_rect = icon.get_rect(center=rect.center)
        surface.blit(icon, icon_rect)
