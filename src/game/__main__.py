"""Entry point for ``python -m game``."""

import argparse

import pygame

from game.app import App


def main(argv: list[str] | None = None) -> None:
    """Open the window and run until the player quits.

    ``--debug`` enables the F3 overlay. Release builds leave it off.
    """
    parser = argparse.ArgumentParser(description="The Hollow Shrine")
    parser.add_argument("--debug", action="store_true", help="Enable the F3 debug overlay")
    args = parser.parse_args(argv)
    app = App(debug=args.debug)
    try:
        app.run()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
