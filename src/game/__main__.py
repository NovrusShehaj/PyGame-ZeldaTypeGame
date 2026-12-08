"""Entry point for ``python -m game``."""

import pygame

from game.app import App


def main() -> None:
    """Open the window and run until the player quits."""
    app = App()
    try:
        app.run()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
