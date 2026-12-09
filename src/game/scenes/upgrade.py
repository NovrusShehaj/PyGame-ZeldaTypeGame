"""Spend experience on the five player stats."""

from typing import Protocol

import pygame

from game.entities.player import Player
from game.entities.vitals import STAT_NAMES
from game.input import Action
from game.scenes.base import Scene, SceneHost
from game.ui import theme
from game.world.level import Level


class _Playfield(Protocol):
    """The gameplay scene the menu spends points on."""

    level: Level

    def save_now(self) -> None:
        """Write the save file."""


class UpgradeScene(Scene):
    """A row of stat columns drawn over the frozen world.

    Left and right select a column. Confirm spends EXP. Pause, back or the
    upgrade key closes the menu.
    """

    blocks_update = True
    draws_below = True

    def __init__(self, app: SceneHost, gameplay: _Playfield) -> None:
        super().__init__(app)
        self.gameplay = gameplay
        self.index = 0
        self.font = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        self.title_font = app.assets.font(theme.FONT_NAME, theme.FONT_MEDIUM)
        self.message = ""

    def apply_input(self) -> None:
        """Move the selection, buy the selected stat, or close the menu."""
        controls = self.app.input
        if controls.just_pressed(Action.PAUSE):
            from game.scenes.pause import PauseScene

            self.app.scenes.push(PauseScene(self.app))
            return
        if controls.just_pressed(Action.UPGRADE) or controls.just_pressed(Action.BACK):
            self.app.scenes.pop()
            return
        if controls.just_pressed(Action.MOVE_LEFT):
            self.index = (self.index - 1) % len(STAT_NAMES)
        elif controls.just_pressed(Action.MOVE_RIGHT):
            self.index = (self.index + 1) % len(STAT_NAMES)
        if controls.just_pressed(Action.CONFIRM) or controls.just_pressed(Action.ATTACK):
            name = STAT_NAMES[self.index]
            if self.gameplay.level.player.try_upgrade(name):
                self.message = f"{name} increased"
                self.gameplay.save_now()
            else:
                self.message = "Not enough EXP, or the stat is maxed"

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the upgrade columns over a dimmed copy of the world."""
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill(theme.DIM)
        surface.blit(shade, (0, 0))
        player = self.gameplay.level.player
        panel = pygame.Rect(80, 120, surface.get_width() - 160, 420)
        pygame.draw.rect(surface, theme.PANEL, panel)
        pygame.draw.rect(surface, theme.PANEL_EDGE, panel, 2)
        title = self.title_font.render(f"Upgrade    EXP {player.exp}", True, theme.EXP)
        surface.blit(title, (panel.x + 24, panel.y + 20))
        column_width = (panel.width - 48) // len(STAT_NAMES)
        for offset, name in enumerate(STAT_NAMES):
            rect = pygame.Rect(
                panel.x + 24 + offset * column_width,
                panel.y + 80,
                column_width - 16,
                260,
            )
            selected = offset == self.index
            pygame.draw.rect(surface, theme.BAR_BG, rect)
            border = theme.HIGHLIGHT if selected else theme.BAR_BORDER
            pygame.draw.rect(surface, border, rect, 3 if selected else 1)
            value = _display_value(player, name)
            ceiling = _display_ceiling(player, name)
            cost = _display_cost(player, name)
            lines = (name.upper(), f"{value}", f"max {ceiling}", f"cost {cost}")
            for line_index, line in enumerate(lines):
                color = theme.TEXT if line_index else theme.EXP
                rendered = self.font.render(line, True, color)
                surface.blit(rendered, (rect.x + 10, rect.y + 16 + line_index * 28))
            fraction = value / ceiling if ceiling else 0
            bar = pygame.Rect(rect.x + 10, rect.bottom - 36, rect.width - 20, 16)
            pygame.draw.rect(surface, theme.BAR_BG, bar)
            fill = bar.inflate(-4, -4)
            fill.width = max(0, int(fill.width * min(1.0, fraction)))
            pygame.draw.rect(surface, theme.ENERGY, fill)
        hint = self.font.render("Arrows select    Enter buys    Esc closes", True, theme.MUTED)
        surface.blit(hint, (panel.x + 24, panel.bottom - 40))
        if self.message:
            note = self.font.render(self.message, True, theme.TEXT)
            surface.blit(note, (panel.x + 24, panel.bottom - 68))


def _display_value(player: Player, name: str) -> int:
    vitals = player.vitals
    if name == "health":
        return int(vitals.health.maximum)
    if name == "energy":
        return int(vitals.energy.maximum)
    if name == "attack":
        return int(vitals.attack.value)
    if name == "magic":
        return int(vitals.magic.value)
    return int(vitals.speed.value)


def _display_ceiling(player: Player, name: str) -> int:
    vitals = player.vitals
    if name == "health":
        return int(vitals.health.ceiling)
    if name == "energy":
        return int(vitals.energy.ceiling)
    if name == "attack":
        return int(vitals.attack.ceiling)
    if name == "magic":
        return int(vitals.magic.ceiling)
    return int(vitals.speed.ceiling)


def _display_cost(player: Player, name: str) -> int:
    vitals = player.vitals
    if name == "health":
        return vitals.health.cost
    if name == "energy":
        return vitals.energy.cost
    if name == "attack":
        return vitals.attack.cost
    if name == "magic":
        return vitals.magic.cost
    return vitals.speed.cost
