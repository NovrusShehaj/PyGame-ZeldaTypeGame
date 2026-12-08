"""Window, clock and the scene stack."""

import pygame

from game.assets import AssetManager
from game.audio import AudioManager
from game.config import COLOR_BLACK, FPS, HEIGHT, MAX_DT, WIDTH
from game.data import GameData, load_game_data
from game.input import Input
from game.paths import asset
from game.scenes.base import SceneManager
from game.scenes.gameplay import GameplayScene
from game.world.level import Level


class App:
    """Owns the window, the clock and the main loop.

    ``dt`` starts at one frame at ``FPS`` so a caller that draws without ticking
    (the screenshot tool) still advances animations at the same rate as the old
    per-frame controller. ``step`` replaces that with the clock's real elapsed
    time, capped by ``MAX_DT``.
    """

    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Zelda Type Game")
        icon = pygame.image.load(asset("assets", "graphics", "ui", "icon.png"))
        pygame.display.set_icon(icon)
        self.clock = pygame.time.Clock()
        self.running = True
        self.dt = 1 / FPS
        self.data: GameData = load_game_data()
        self.assets = AssetManager()
        self.audio = AudioManager(self.assets, self.data.audio)
        self.input = Input(self.data.keybinds)
        self.scenes = SceneManager()
        self.scenes.push(GameplayScene(self))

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
            self.input.process(event)
            self.scenes.top.handle_event(event)
        self.input.begin_frame()
        self.scenes.top.apply_input()

    def update(self) -> None:
        """Clear the window, then update and draw the visible scenes."""
        self.screen.fill(COLOR_BLACK)
        self.scenes.update(self.dt)
        self.scenes.draw(self.screen)

    def step(self) -> None:
        """Advance one frame. The clock is ticked first so movement uses this frame's ``dt``."""
        elapsed_ms = self.clock.tick(FPS)
        self.dt = min(elapsed_ms / 1000, MAX_DT)
        self.handle_events()
        self.update()
        pygame.display.update()

    def run(self) -> None:
        """Run until ``quit`` or the window is closed."""
        while self.running:
            self.step()
