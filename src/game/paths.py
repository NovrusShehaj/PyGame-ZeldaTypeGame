"""Resolve asset paths independent of the working directory (dev + PyInstaller)."""

import sys
from pathlib import Path


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):  # PyInstaller bundle
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    # Phase 0: code/paths.py -> repo root is parents[1]
    # Phase 1: src/game/paths.py -> repo root is parents[2]
    return Path(__file__).resolve().parents[2]


BASE_DIR = _base_dir()


def asset(*parts: str) -> str:
    """Return an absolute path under the repository (or the frozen bundle) root."""
    return str(BASE_DIR.joinpath(*parts))
