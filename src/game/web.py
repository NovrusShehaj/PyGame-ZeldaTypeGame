"""The browser build's main loop (P6-04).

pygbag runs the game inside the page's JavaScript event loop, so every frame must
hand control back with ``await asyncio.sleep(0)`` or the tab freezes. Desktop
builds never import this module, which keeps ``asyncio`` out of them.

The pygbag ``main.py`` written by ``tools/package.py web`` is just::

    import asyncio
    from game.web import main
    asyncio.run(main())
"""

import asyncio
from typing import Protocol

from game.app import App


class _Steppable(Protocol):
    running: bool

    def step(self) -> None: ...


async def run(app: _Steppable) -> int:
    """Step ``app`` until it stops, yielding to the browser after every frame.

    Returns the number of frames run, which the tests use.
    """
    frames = 0
    while app.running:
        app.step()
        frames += 1
        await asyncio.sleep(0)
    return frames


async def main() -> None:
    """Open the game in the page's canvas and run it."""
    await run(App())
