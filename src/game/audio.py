"""Music and sound effects. A missing audio device becomes silence."""

import random
from pathlib import Path

import pygame

from game.assets import AssetManager
from game.data import AudioSettings
from game.logs import logger
from game.paths import asset


class AudioManager:
    """Plays looping music and named effects at separate volumes.

    ``pygame.mixer`` failures (headless CI, no device) switch the manager to a
    no-op. Callers never have to guard the calls.
    """

    def __init__(
        self,
        assets: AssetManager,
        settings: AudioSettings,
        rng: random.Random | None = None,
    ) -> None:
        self.assets = assets
        self.settings = settings
        self.master = settings.master
        self.music_volume = settings.music
        self.sfx_volume = settings.sfx
        # ``rng`` feeds the variant pick and the volume jitter; None keeps the
        # module-level ``random`` functions, which tests can pin.
        self.rng = rng
        self.silent = not _mixer_ready()
        if self.silent:
            logger.warning("No audio device: sound is muted for this session")

    def play_music(self) -> None:
        """Loop the music track from the start."""
        if self.silent:
            return
        try:
            pygame.mixer.music.load(asset("assets", "audio", self.settings.files["music"]))
            pygame.mixer.music.set_volume(self.master * self.music_volume)
            pygame.mixer.music.play(loops=-1)
        except pygame.error:
            self.silent = True

    def play(self, name: str) -> None:
        """Play one variant of the named effect. Unknown names and silence do nothing."""
        if self.silent or name not in self.settings.files or name == "music":
            return
        chosen = self._choice(self.variants(name))
        sound = self.assets.sound(chosen)
        volume = self.master * self.sfx_volume * self._uniform(0.92, 1.0)
        sound.set_volume(volume)
        sound.play()

    def _choice(self, options: tuple[str, ...]) -> str:
        if self.rng is not None:
            return self.rng.choice(options)
        return random.choice(options)

    def _uniform(self, low: float, high: float) -> float:
        if self.rng is not None:
            return self.rng.uniform(low, high)
        return random.uniform(low, high)

    def variants(self, name: str) -> tuple[str, ...]:
        """Relative paths that count as variants of ``name``.

        A file ``sword_2.wav`` next to ``sword.wav`` is a second sword swing. The
        extension follows the configured file, so the browser build's OGG copies
        (P6-04) find their variants too.
        """
        relative = self.settings.files[name]
        path = Path(asset("assets", "audio", relative))
        matches = sorted(
            file
            for file in path.parent.glob(f"{path.stem}*{path.suffix}")
            if file.is_file() and (file.stem == path.stem or file.stem.startswith(f"{path.stem}_"))
        )
        if not matches:
            return (relative,)
        parent = Path(relative).parent
        return tuple(
            file.name if parent == Path() else (parent / file.name).as_posix() for file in matches
        )


def _mixer_ready() -> bool:
    """Initialise the mixer. Return False when the device cannot be opened."""
    if pygame.mixer.get_init():
        return True
    try:
        pygame.mixer.init()
    except pygame.error:
        return False
    return pygame.mixer.get_init() is not None
