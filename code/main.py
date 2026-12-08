import pygame

from level import Level
from paths import asset
from settings import FPS, HEIGHT, WIDTH


class Game:
    def __init__(self):
        # General Setup
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Zelda Type Game")
        icon = pygame.image.load(asset("graphics", "ui", "icon.png"))
        pygame.display.set_icon(icon)
        self.clock = pygame.time.Clock()
        self.running = True

        self.level = Level()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_F3:
                    self.level.toggle_debug()

    def update(self):
        self.screen.fill("black")
        self.level.run()

    def step(self):
        self.handle_events()
        self.update()
        pygame.display.update()
        self.clock.tick(FPS)

    def run(self):
        while self.running:
            self.step()


if __name__ == "__main__":
    game = Game()
    try:
        game.run()
    finally:
        pygame.quit()
