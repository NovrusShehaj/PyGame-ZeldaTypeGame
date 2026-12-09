"""PyInstaller entry point for the packaged game (P6-02).

PyInstaller needs a script rather than ``python -m game``. This one hides
pygame's import banner (there is no console in a windowed build) and hands over
to the same ``main`` the source checkout uses.
"""

import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from game.__main__ import main  # noqa: E402

raise SystemExit(main())
