"""Music and sound effects. A missing audio device becomes silence."""

import pygame

from game.assets import AssetManager
from game.data import AudioSettings
from game.paths import asset


class AudioManager:
    """Plays looping music and named effects at separate volumes.

    ``pygame.mixer`` failures (headless CI, no device) switch the manager to a
    no-op. Callers never have to guard the calls.
    """

    def __init__(self, assets: AssetManager, settings: AudioSettings) -> None:
        self.assets = assets
        self.settings = settings
        self.master = settings.master
        self.music_volume = settings.music
        self.sfx_volume = settings.sfx
        self.silent = not _mixer_ready()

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
        """Play the named effect. Unknown names and silence do nothing."""
        if self.silent or name not in self.settings.files or name == "music":
            return
        sound = self.assets.sound(self.settings.files[name])
        sound.set_volume(self.master * self.sfx_volume)
        sound.play()


def _mixer_ready() -> bool:
    """Initialise the mixer. Return False when the device cannot be opened."""
    if pygame.mixer.get_init():
        return True
    try:
        pygame.mixer.init()
    except pygame.error:
        return False
    return pygame.mixer.get_init() is not None
