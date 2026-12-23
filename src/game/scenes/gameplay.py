"""The gameplay scene. Menus and fades push on top of it."""

from collections.abc import Callable

import pygame

from game.config import START_AREA, START_SPAWN
from game.dialogue import load_dialogue
from game.entities.vitals import Vitals
from game.input import Action
from game.save import AUTOSAVE_SECONDS, Progress
from game.scenes.base import Scene, SceneHost
from game.scenes.dialogue import DialogueScene
from game.scenes.fade import FadeTransition
from game.scenes.game_over import GameOverScene
from game.scenes.upgrade import UpgradeScene
from game.ui.hud import Hud
from game.world.area import load_area
from game.world.level import Level


class GameplayScene(Scene):
    """Runs the current area and draws the HUD over it.

    ``PAUSE`` still quits. ``UPGRADE`` opens the upgrade menu. At 0 health a
    game-over scene is pushed and this scene stops updating. Walking onto a
    transition or an open door fades to black and loads the next area.
    """

    def __init__(
        self,
        app: SceneHost,
        on_save: Callable[[Progress], None] | None = None,
        on_victory: Callable[[Progress], None] | None = None,
    ) -> None:
        super().__init__(app)
        self.hud = Hud(app.assets)
        self.on_save = on_save
        self.on_victory = on_victory
        self.area_id = START_AREA
        self.spawn_name = START_SPAWN
        self.flags: dict[str, bool] = {}
        self.defeated: set[str] = set()
        self.play_time_s = 0.0
        self._since_save = 0.0
        self._hint_time = 0.0
        self._vitals: Vitals | None = None
        self._weapon_index = 0
        self._spell_index = 0
        self.level = self._new_level()

    def restart(self) -> None:
        """Rebuild the level after a game over, keeping the area and the flags earned."""
        # A retry starts the player over: full resources and starting equipment.
        self._vitals = None
        self._weapon_index = 0
        self._spell_index = 0
        self.level = self._new_level()

    def capture(self) -> Progress:
        """Build a save record from the current game state."""
        player = self.level.player
        values, costs = player.vitals.snapshot()
        return Progress(
            area_id=self.area_id,
            spawn_name=self.spawn_name,
            x=player.pos.x,
            y=player.pos.y,
            health=player.health,
            energy=player.energy,
            exp=player.exp,
            weapon_index=player.weapon_index,
            spell_index=player.spell_index,
            upgrades={name: int(value) for name, value in values.items()},
            costs=costs,
            flags=dict(self.flags),
            defeated=sorted(self.defeated),
            play_time_s=self.play_time_s,
        )

    def apply(self, progress: Progress) -> None:
        """Restore a save record: load its area, then put the player back as they were."""
        self.flags = dict(progress.flags)
        self.defeated = set(progress.defeated)
        self.play_time_s = progress.play_time_s
        self.area_id = progress.area_id
        self.spawn_name = progress.spawn_name
        self.level = self._new_level()
        player = self.level.player
        player.vitals.restore(
            {name: float(value) for name, value in progress.upgrades.items()}, progress.costs
        )
        player.vitals.exp = progress.exp
        player.vitals.health.current = min(progress.health, player.vitals.health.maximum)
        player.vitals.energy.current = min(progress.energy, player.vitals.energy.maximum)
        player.speed = player.vitals.speed.value
        player.weapon_index = min(progress.weapon_index, len(player.weapon_names) - 1)
        player.spell_index = min(progress.spell_index, len(player.spell_names) - 1)
        player.pos.update(progress.x, progress.y)
        player.hitbox.center = (round(progress.x), round(progress.y))
        if player.rect is not None:
            player.rect.center = player.hitbox.center

    def autosave_tick(self, dt: float) -> None:
        """Count play time and write the save file at most once per interval."""
        self.play_time_s += dt
        self._since_save += dt
        if self._since_save >= AUTOSAVE_SECONDS:
            self.save_now()

    def save_now(self) -> None:
        """Write the save file immediately."""
        self._since_save = 0.0
        if self.on_save is not None:
            self.on_save(self.capture())

    def mark_defeated(self, name: str) -> None:
        """Record a beaten unique enemy, save, and end the game if it was the Warden."""
        self.defeated.add(name)
        self.flags[name] = True
        self.save_now()
        if name == "warden" and self.on_victory is not None:
            self.on_victory(self.capture())

    def travel_to(self, area_id: str, spawn_name: str) -> None:
        """Fade out, load ``area_id`` at ``spawn_name``, then fade back in."""
        self.app.scenes.push(FadeTransition(self.app, lambda: self._swap_area(area_id, spawn_name)))

    def _swap_area(self, area_id: str, spawn_name: str) -> None:
        # Remember what the player is holding before the level is rebuilt.
        self._weapon_index = self.level.player.weapon_index
        self._spell_index = self.level.player.spell_index
        self.area_id = area_id
        self.spawn_name = spawn_name
        self.level = self._new_level()
        self.save_now()

    def apply_input(self) -> None:
        """Open the pause or upgrade menu, talk, or toggle the debug overlay."""
        if self.app.input.just_pressed(Action.PAUSE):
            from game.scenes.pause import PauseScene

            self.app.scenes.push(PauseScene(self.app))
        if self.app.input.just_pressed(Action.UPGRADE):
            self.app.scenes.push(UpgradeScene(self.app, self))
        if self.app.input.just_pressed(Action.DEBUG) and self.app.debug_enabled:
            self.level.toggle_debug()
        if self.app.input.just_pressed(Action.INTERACT):
            self._talk()
        if self.app.input.just_pressed(Action.ATTACK) and not self.app.settings.seen_controls_hint:
            self._dismiss_hint()

    def _talk(self) -> None:
        """Open a conversation with the NPC the player is standing near."""
        npc = self.level.npc_here()
        if npc is None:
            return
        dialogue = load_dialogue(npc.dialogue)
        page = dialogue.page_for(self.flags)
        if page.sets:
            self.flags[page.sets] = True
        self.app.scenes.push(DialogueScene(self.app, npc.name, page))
        self.save_now()

    def update(self, dt: float) -> None:
        """Advance the level and the autosave timer. Hit-stop freezes motion."""
        self.level.reduce_flashing = self.app.settings.reduce_flashing
        self.level.allow_shake = self.app.settings.screen_shake
        step = 0.0 if self.level.hit_stop > 0 else dt
        if self.level.hit_stop > 0:
            self.level.hit_stop -= 1
        self.level.update(step)
        if step > 0 and self.level.player.health > 0:
            self.autosave_tick(dt)
            if not self.app.settings.seen_controls_hint:
                self._hint_time += dt
                if self._hint_time > 8:
                    self._dismiss_hint()

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the world, the HUD, then the debug markers when they are on."""
        self.level.draw(surface)
        self.hud.draw(surface, self.level.player, self.level.living_uniques())
        if not self.app.settings.seen_controls_hint:
            self._draw_hint(surface)
        if self.level.debug_visible and self.app.debug_enabled:
            self.level.draw_debug(surface, self.app.fps_value, self.app.frame_ms)

    def _dismiss_hint(self) -> None:
        self.app.settings.seen_controls_hint = True
        self.app.apply_settings(self.app.settings)

    def _draw_hint(self, surface: pygame.Surface) -> None:
        from game.ui import theme

        if self.app.input.device == "gamepad":
            text = "Stick moves    A attacks    X magic    Start pauses"
        else:
            text = "WASD moves    Space attacks    Ctrl magic    Esc pauses"
        font = self.app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        label = font.render(text, True, theme.TEXT)
        panel = label.get_rect(center=(surface.get_width() // 2, surface.get_height() - 120))
        panel.inflate_ip(24, 16)
        pygame.draw.rect(surface, theme.PANEL, panel)
        pygame.draw.rect(surface, theme.PANEL_EDGE, panel, 2)
        surface.blit(label, label.get_rect(center=panel.center))

    def _new_level(self) -> Level:
        level = Level(
            load_area(self.area_id),
            self.spawn_name,
            self.app.assets,
            self.app.data,
            self.app.input,
            self.app.audio,
            self._on_player_death,
            self.travel_to,
            self.mark_defeated,
            self.flags,
            self.app.rng,
        )
        # The player's resources, upgrades and equipment belong to the session,
        # not the area, so they carry across every area change.
        if self._vitals is not None:
            level.player.vitals = self._vitals
            level.player.speed = self._vitals.speed.value
            level.player.weapon_index = self._weapon_index
            level.player.spell_index = self._spell_index
        self._vitals = level.player.vitals
        self._weapon_index = level.player.weapon_index
        self._spell_index = level.player.spell_index
        return level

    def _on_player_death(self) -> None:
        self.app.scenes.push(GameOverScene(self.app, self))
