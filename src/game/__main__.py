"""Entry point for ``python -m game``."""

import argparse
import sys

import pygame

from game.app import App
from game.assets import AssetError
from game.logs import install_crash_hook, logger, setup_logging, show_message


def main(argv: list[str] | None = None) -> int:
    """Open the window and run until the player quits.

    ``--debug`` enables the F3 overlay. ``--seed`` fixes every random choice
    (grass variants, drops, sound variety) so runs can be reproduced.
    """
    parser = argparse.ArgumentParser(description="The Hollow Shrine")
    parser.add_argument("--debug", action="store_true", help="Enable the F3 debug overlay")
    parser.add_argument("--seed", type=int, default=None, help="Seed every random choice")
    args = parser.parse_args(argv)
    setup_logging()
    install_crash_hook()
    try:
        app = App(debug=args.debug, seed=args.seed)
    except AssetError as error:
        # Development wants the exception in the face; a shipped build shows a
        # readable note and exits instead of blinking out.
        logger.critical("Startup aborted: %s", error)
        if getattr(sys, "frozen", False):
            show_message(
                "The Hollow Shrine is missing a file it needs:\n"
                f"{error.path}\n\nReinstalling the game should fix this."
            )
            return 1
        raise
    logger.info("Starting with seed %s", args.seed)
    try:
        app.run()
    finally:
        pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
