"""Health, energy, experience and the weapon and magic boxes."""

from collections.abc import Sequence

import pygame

from game.assets import AssetManager
from game.entities.enemy import Enemy
from game.entities.player import Player
from game.ui import theme


class Hud:
    """Draws the player's resources in screen space, after the world."""

    def __init__(self, assets: AssetManager) -> None:
        self.assets = assets
        self.font = assets.font(theme.FONT_NAME, theme.FONT_SMALL)

    def draw(self, surface: pygame.Surface, player: Player, bosses: Sequence[Enemy] = ()) -> None:
        """Paint the bars, the two equipment boxes and the nearest boss's health."""
        self._bar(
            surface,
            pygame.Rect(theme.MARGIN, 48, theme.BAR_WIDTH, theme.BAR_HEIGHT),
            player.health / player.vitals.health.maximum,
            theme.HEALTH,
            "HP",
            striped=False,
        )
        self._bar(
            surface,
            pygame.Rect(theme.MARGIN, 72, theme.BAR_WIDTH, theme.BAR_HEIGHT),
            player.energy / player.vitals.energy.maximum,
            theme.ENERGY,
            "EN",
            striped=True,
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
        self._text(
            surface,
            f"EXP {player.exp}",
            theme.EXP,
            topright=(surface.get_width() - theme.MARGIN, surface.get_height() - 36),
        )
        self._boss_bar(surface, player, bosses)

    def _boss_bar(self, surface: pygame.Surface, player: Player, bosses: Sequence[Enemy]) -> None:
        """Show the name and health of the nearest unique enemy."""
        alive = [boss for boss in bosses if boss.alive()]
        if not alive:
            return
        boss = min(
            alive,
            key=lambda enemy: (
                (enemy.hitbox.centerx - player.hitbox.centerx) ** 2
                + (enemy.hitbox.centery - player.hitbox.centery) ** 2
            ),
        )
        # Bottom centre, between the equipment boxes and the EXP counter, so the
        # name has room above the bar and never overlaps the HP and EN meters.
        rect = pygame.Rect(0, 0, surface.get_width() // 2, theme.BAR_HEIGHT)
        rect.midbottom = (surface.get_width() // 2, surface.get_height() - theme.MARGIN - 8)
        self._bar(surface, rect, boss.health / boss.stats.health, theme.HEALTH, "")
        self._text(
            surface,
            boss.stats.title or boss.name,
            theme.TEXT,
            midbottom=(rect.centerx, rect.top - 4),
        )

    def _bar(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        fraction: float,
        color: tuple[int, int, int],
        label: str,
        striped: bool = False,
    ) -> None:
        pygame.draw.rect(surface, theme.BAR_BG, rect)
        inner = rect.inflate(-4, -4)
        inner.width = max(0, int(inner.width * max(0.0, min(1.0, fraction))))
        pygame.draw.rect(surface, color, inner)
        if striped:
            for x_pos in range(inner.left, inner.right, 8):
                pygame.draw.line(
                    surface,
                    theme.BAR_BG,
                    (x_pos, inner.top),
                    (x_pos + 4, inner.bottom),
                    2,
                )
        pygame.draw.rect(surface, theme.BAR_BORDER, rect, 2)
        if label:
            self._text(surface, label, theme.TEXT, midleft=(rect.right + 8, rect.centery))

    def _text(
        self, surface: pygame.Surface, text: str, color: tuple[int, int, int], **anchor: object
    ) -> None:
        """Draw HUD text with a 2 px dark shadow, readable on light and dark ground."""
        rendered = self.font.render(text, True, color)
        rect = rendered.get_rect(**anchor)
        surface.blit(self.font.render(text, True, theme.TEXT_SHADOW), rect.move(2, 2))
        surface.blit(rendered, rect)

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
