"""Window, clock and the scene stack."""

import random

import pygame

from game.assets import AssetManager
from game.audio import AudioManager
from game.config import COLOR_BLACK, FPS, GAME_TITLE, HEIGHT, MAX_DT, START_AREA, WIDTH
from game.data import GameData, load_game_data
from game.fx.particles import DIGIT_EFFECTS, LEAF_EFFECTS
from game.input import Action, Input, parse_key
from game.paths import asset
from game.present import present, window_flags
from game.scenes.base import SceneManager
from game.scenes.gameplay import GameplayScene
from game.scenes.title import TitleScene
from game.settings import Settings, load_settings, write_settings
from game.ui import theme
from game.world.level import Level


class App:
    """Owns the window, the clock and the main loop.

    ``dt`` starts at one frame at ``FPS`` so a caller that draws without ticking
    (the screenshot tool) still advances animations at the same rate as the old
    per-frame controller. ``step`` replaces that with the clock's real elapsed
    time, capped by ``MAX_DT``.
    """

    def __init__(self, debug: bool = False, seed: int | None = None) -> None:
        pygame.init()
        # Settings load first: the window, the audio volumes and the key bindings
        # all depend on them.
        self.settings: Settings = load_settings()
        self.debug_enabled = debug
        self.fps_value = 0.0
        self.frame_ms = 0.0
        # One generator feeds every random choice in the game (grass variants,
        # drops, sound variety, camera shake). ``--seed`` sets it; without a
        # seed the module-level ``random`` functions keep their old behaviour.
        self.rng: random.Random | None = random.Random(seed) if seed is not None else None
        self.window = pygame.display.set_mode(
            self.window_size(), window_flags(self.settings.fullscreen)
        )
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        self._fullscreen = self.settings.fullscreen
        pygame.display.set_caption(GAME_TITLE)
        icon = pygame.image.load(asset("assets", "graphics", "ui", "icon.png"))
        pygame.display.set_icon(icon)
        self.clock = pygame.time.Clock()
        self.running = True
        self.dt = 1 / FPS
        self.data: GameData = load_game_data()
        self.assets = AssetManager()
        self.audio = AudioManager(self.assets, self.data.audio, rng=self.rng)
        self._preflight()
        self.input = Input(self.key_bindings(), self.button_bindings())
        self.apply_volumes()
        self.scenes = SceneManager()
        self.scenes.push(TitleScene(self))

    def _preflight(self) -> None:
        """Load every asset the first frames need, so broken installs fail fast."""
        self.assets.preload_level(self.data.weapons)
        for effect in DIGIT_EFFECTS:
            self.assets.animation(f"particles/{effect}", digits_only=True)
        for frames in ("particles/heal/frames", "particles/flame/frames"):
            self.assets.animation(frames, digits_only=True)
        for leaf in LEAF_EFFECTS:
            self.assets.animation(f"particles/{leaf}")
        for size in (theme.FONT_SMALL, theme.FONT_MEDIUM, theme.FONT_LARGE):
            self.assets.font(theme.FONT_NAME, size)
        self.assets.ground(asset("assets", "maps", START_AREA, "ground.png"))

    def window_size(self) -> tuple[int, int]:
        """The window size for the current scale setting."""
        return WIDTH * self.settings.scale, HEIGHT * self.settings.scale

    def button_bindings(self) -> dict[Action, int]:
        """The current gamepad buttons as actions mapped to button indexes."""
        bindings: dict[Action, int] = {}
        for action in Action:
            index = self.settings.buttons.get(action.value)
            if isinstance(index, int):
                bindings[action] = index
        return bindings

    def key_bindings(self) -> dict[Action, tuple[int, ...]]:
        """The current key bindings as actions mapped to key codes."""
        bindings: dict[Action, tuple[int, ...]] = {}
        for action in Action:
            names = self.settings.keybinds.get(action.value, [])
            codes = []
            for name in names:
                try:
                    codes.append(parse_key(name))
                except ValueError:
                    continue
            if codes:
                bindings[action] = tuple(codes)
        return bindings

    def apply_volumes(self) -> None:
        """Push the saved volumes onto the audio manager."""
        self.audio.master = self.settings.master_volume
        self.audio.music_volume = self.settings.music_volume
        self.audio.sfx_volume = self.settings.sfx_volume

    def apply_settings(self, settings: Settings) -> None:
        """Adopt ``settings`` live: resize the window, rebind keys, set volumes, then save.

        The window's current size is read from the display, not from the old
        settings object, because the caller may have mutated it in place.
        """
        old_size = self.window.get_size()
        self.settings = settings
        if self.window_size() != old_size or self.settings.fullscreen != self._fullscreen:
            self.window = pygame.display.set_mode(
                self.window_size(), window_flags(self.settings.fullscreen)
            )
            pygame.display.set_caption(GAME_TITLE)
            self._fullscreen = self.settings.fullscreen
        self.input.rebind(self.key_bindings())
        self.input.rebind_buttons(self.button_bindings())
        self.apply_volumes()
        write_settings(settings)

    def quit(self) -> None:
        """Stop the loop after the current frame."""
        self.running = False

    @property
    def level(self) -> Level:
        """The level of the active gameplay scene."""
        scene = self.scenes.top
        if not isinstance(scene, GameplayScene):
            raise RuntimeError("The active scene has no level")
        return scene.level

    def handle_events(self) -> None:
        """Pump pygame events, then sample input for the top scene."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
            elif event.type == pygame.VIDEORESIZE and not self.settings.fullscreen:
                self.window = pygame.display.set_mode(
                    (max(WIDTH, event.w), max(HEIGHT, event.h)),
                    window_flags(False),
                )
            self.input.process(event)
            self.scenes.top.handle_event(event)
        self.input.begin_frame()
        self.scenes.top.apply_input()

    def update(self) -> None:
        """Clear the window, then update and draw the visible scenes."""
        self.screen.fill(COLOR_BLACK)
        self.scenes.update(self.dt)
        self.scenes.draw(self.screen)
        if self.settings.show_fps:
            self._draw_fps()
        present(self.window, self.screen)

    def _draw_fps(self) -> None:
        font = self.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
        label = font.render(f"{self.fps_value:.0f} FPS", True, theme.TEXT)
        self.screen.blit(label, (WIDTH - label.get_width() - 16, 8))

    def step(self) -> None:
        """Advance one frame. The clock is ticked first so movement uses this frame's ``dt``."""
        elapsed_ms = self.clock.tick(FPS)
        self.frame_ms = float(elapsed_ms)
        self.fps_value = 1000 / elapsed_ms if elapsed_ms else 0.0
        self.dt = min(elapsed_ms / 1000, MAX_DT)
        self.handle_events()
        self.update()
        pygame.display.update()

    def run(self) -> None:
        """Run until ``quit`` or the window is closed."""
        while self.running:
            self.step()
