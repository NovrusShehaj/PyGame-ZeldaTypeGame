"""Rotating file logging and the crash-report hook.

The game writes to ``<user log dir>/hollow-shrine.log`` (rotated at 1 MB, three
backups). An uncaught exception writes ``crash-<timestamp>.log`` next to it with
the version, the OS and the traceback, logs the error, and leaves a friendly
message on screen or on stderr instead of a raw traceback.
"""

import logging
import logging.handlers
import platform
import sys
import time
import traceback
from pathlib import Path
from types import TracebackType

from game import __version__
from game.paths import BASE_DIR

LOG_NAME = "hollow-shrine.log"
MAX_BYTES = 1_000_000
BACKUP_COUNT = 3

logger = logging.getLogger("game")


def log_dir() -> Path:
    """The per-user directory crash and runtime logs live in."""
    from platformdirs import user_log_dir

    return Path(user_log_dir("hollow-shrine", appauthor=False))


def setup_logging(directory: Path | None = None) -> logging.Logger:
    """Attach a rotating file handler (and a stderr handler for warnings).

    Safe to call twice; the second call keeps the existing handlers.
    """
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    try:
        directory = directory or log_dir()
        directory.mkdir(parents=True, exist_ok=True)
        file_handler = logging.handlers.RotatingFileHandler(
            directory / LOG_NAME,
            maxBytes=MAX_BYTES,
            backupCount=BACKUP_COUNT,
            encoding="utf-8",
        )
    except OSError:
        # A read-only home must not stop the game; stderr still gets warnings.
        logger.warning("Could not open the log file; console logging only")
    else:
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        logger.addHandler(file_handler)
    console = logging.StreamHandler()
    console.setLevel(logging.WARNING)
    console.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    logger.addHandler(console)
    logger.propagate = False
    logger.info("The Hollow Shrine %s started from %s", __version__, BASE_DIR)
    return logger


def install_crash_hook(directory: Path | None = None) -> None:
    """Write a crash report for any uncaught exception, then show a friendly note."""

    def hook(kind: type[BaseException], value: BaseException, tb: TracebackType | None) -> None:
        if issubclass(kind, KeyboardInterrupt):
            sys.__excepthook__(kind, value, tb)
            return
        report = _write_crash_report(kind, value, tb, directory)
        logger.critical("Unhandled %s: %s (report: %s)", kind.__name__, value, report)
        _show_friendly_message(report)

    sys.excepthook = hook


def _write_crash_report(
    kind: type[BaseException],
    value: BaseException,
    tb: TracebackType | None,
    directory: Path | None,
) -> Path:
    """Write ``crash-<timestamp>.log`` and return its path. Never raises."""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = (directory or log_dir()) / f"crash-{stamp}.log"
    body = [
        f"game: The Hollow Shrine {__version__}",
        f"os: {platform.platform()}",
        f"python: {sys.version.split()[0]}",
        f"when: {stamp}",
        "",
        "Traceback:",
        "".join(traceback.format_exception(kind, value, tb)),
    ]
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(body), encoding="utf-8")
    except OSError:
        # Nowhere to write (read-only home, full disk). The report path still
        # names the intended location so support can ask about it.
        pass
    return path


def _show_friendly_message(report: Path) -> None:
    """Tell the player where the report is, on the window or on stderr."""
    show_message(
        f"The Hollow Shrine hit a problem and has to close.\nA crash report was saved to:\n{report}"
    )


def show_message(note: str) -> None:
    """Show ``note`` on the live window, falling back to stderr when headless."""
    try:
        _show_on_window(note)
    except Exception:
        print(note, file=sys.stderr)


def _show_on_window(note: str) -> None:
    import pygame

    surface = pygame.display.get_surface() if pygame.display.get_init() else None
    driver = pygame.display.get_driver()
    if surface is None or driver == "dummy":
        raise RuntimeError("no window to draw the message on")
    surface.fill((24, 20, 28))
    small = pygame.font.Font(None, 34)
    lines = note.splitlines()
    y = surface.get_height() // 2 - len(lines) * 24
    for line in lines:
        rendered = small.render(line, True, (232, 226, 214))
        surface.blit(rendered, rendered.get_rect(center=(surface.get_width() // 2, y)))
        y += 48
    pygame.display.flip()
