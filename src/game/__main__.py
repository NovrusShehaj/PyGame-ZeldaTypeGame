"""Entry point for ``python -m game`` and the packaged ``hollow-shrine`` executable."""

import argparse
import logging
import sys

import pygame

from game import __version__
from game.app import App
from game.assets import AssetError
from game.logs import install_crash_hook, logger, setup_logging, show_message
from game.selftest import DEFAULT_FRAMES, run_smoke_test


def build_parser() -> argparse.ArgumentParser:
    """The command-line options. Split out so the tests can read them."""
    parser = argparse.ArgumentParser(prog="hollow-shrine", description="The Hollow Shrine")
    parser.add_argument("--version", action="version", version=f"The Hollow Shrine {__version__}")
    parser.add_argument("--debug", action="store_true", help="Enable the F3 debug overlay")
    parser.add_argument("--seed", type=int, default=None, help="Seed every random choice")
    parser.add_argument(
        "--smoke-test",
        nargs="?",
        type=int,
        const=DEFAULT_FRAMES,
        default=None,
        metavar="FRAMES",
        help="Play a short scripted session headlessly and exit (0 = the install works)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Open the window and run until the player quits.

    ``--debug`` enables the F3 overlay. ``--seed`` fixes every random choice
    (grass variants, drops, sound variety) so runs can be reproduced.
    ``--smoke-test`` verifies an installed or packaged build without a display.
    """
    args = build_parser().parse_args(argv)
    setup_logging()
    if args.smoke_test is not None:
        # The self-test reports on the console; it never waits for a key press.
        for handler in logger.handlers:
            if type(handler) is logging.StreamHandler:
                handler.setLevel(logging.INFO)
        return run_smoke_test(args.smoke_test)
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
