"""Cached images, animations, sounds and fonts."""

import re
from collections.abc import Mapping
from pathlib import Path

import pygame

from game.data import PLAYER_ANIMATION_FOLDERS, WeaponStats
from game.paths import asset


class AssetError(Exception):
    """Raised when a graphics, audio or font file cannot be loaded."""

    def __init__(self, path: str) -> None:
        super().__init__(f"Missing asset: {path}")
        self.path = path


def _natural_key(path: Path) -> list[int | str]:
    return [
        int(token) if token.isdigit() else token.lower() for token in re.split(r"(\d+)", path.stem)
    ]


def import_folder(folder: str | Path, *, digits_only: bool = False) -> list[pygame.Surface]:
    """Load every PNG directly inside ``folder`` (non-recursive), in natural order.

    ``digits_only`` skips export duplicates such as ``0 - Copy.png``.
    """
    files = sorted(
        (
            file
            for file in Path(folder).iterdir()
            if file.is_file() and file.suffix.lower() == ".png"
        ),
        key=lambda file: (_natural_key(file), file.name),
    )
    if digits_only:
        files = [file for file in files if file.stem.isdigit()]
    return [pygame.image.load(file).convert_alpha() for file in files]


class _SilentSound:
    """Stand-in used when the audio device cannot be opened."""

    def play(self, *args: object, **kwargs: object) -> None:
        """Do nothing."""
        return None

    def stop(self) -> None:
        """Do nothing."""
        return None

    def set_volume(self, volume: float) -> None:
        """Do nothing."""
        return None


class AssetManager:
    """Load each asset once, convert it once, and hand back the cached object.

    ``image`` and ``animation`` keys are paths relative to ``assets/graphics``
    using forward slashes, for example ``weapons/sword/up.png`` or ``player/down``.
    ``sound`` keys are relative to ``assets/audio``. ``font`` names are files in
    ``assets/fonts``.
    """

    def __init__(self) -> None:
        self._images: dict[str, pygame.Surface] = {}
        self._animations: dict[str, tuple[pygame.Surface, ...]] = {}
        self._sounds: dict[str, pygame.mixer.Sound | _SilentSound] = {}
        self._fonts: dict[tuple[str, int], pygame.font.Font] = {}
        self._grounds: dict[str, pygame.Surface] = {}
        self._mixer_ready: bool | None = None

    def image(self, key: str) -> pygame.Surface:
        """Return the converted surface for ``key``, loading it on first use."""
        cached = self._images.get(key)
        if cached is None:
            path = self._graphics_file(key)
            try:
                cached = pygame.image.load(path).convert_alpha()
            except pygame.error as error:
                raise AssetError(str(path)) from error
            self._images[key] = cached
        return cached

    def animation(self, folder: str, *, digits_only: bool = False) -> tuple[pygame.Surface, ...]:
        """Return the PNG frames directly inside ``folder``, in natural order."""
        cache_key = f"{folder}|digits" if digits_only else folder
        cached = self._animations.get(cache_key)
        if cached is None:
            path = self._graphics_file(folder)
            if not path.is_dir():
                raise AssetError(str(path))
            frames = import_folder(path, digits_only=digits_only)
            if not frames:
                raise AssetError(str(path))
            cached = tuple(frames)
            self._animations[cache_key] = cached
        return cached

    def sound(self, key: str) -> pygame.mixer.Sound | _SilentSound:
        """Return the sound for ``key``. A missing audio device yields a silent object."""
        cached = self._sounds.get(key)
        if cached is None:
            path = self._audio_file(key)
            ready = self._mixer_is_ready()
            cached = pygame.mixer.Sound(path) if ready else _SilentSound()
            self._sounds[key] = cached
        return cached

    def font(self, name: str, size: int) -> pygame.font.Font:
        """Return ``assets/fonts/<name>`` at ``size`` points, cached per pair."""
        cache_key = (name, size)
        cached = self._fonts.get(cache_key)
        if cached is None:
            path = Path(asset("assets", "fonts", name))
            if not path.is_file():
                raise AssetError(str(path))
            cached = pygame.font.Font(path, size)
            self._fonts[cache_key] = cached
        return cached

    def ground(self, path: str | Path) -> pygame.Surface:
        """Return a pre-rendered area background, converted once per path.

        Ground images are opaque, so they use ``convert`` and are cached by path.
        A missing or unreadable image raises ``AssetError`` naming the path.
        """
        key = str(path)
        cached = self._grounds.get(key)
        if cached is None:
            if not Path(path).is_file():
                raise AssetError(key)
            try:
                cached = pygame.image.load(path).convert()
            except pygame.error as error:
                raise AssetError(key) from error
            self._grounds[key] = cached
        return cached

    def preload_level(self, weapons: Mapping[str, WeaponStats]) -> None:
        """Load the sprites every area draws: weapons, the player, objects and grass."""
        for stats in weapons.values():
            self.image(stats.graphic)
            for direction in ("up", "down", "left", "right"):
                self.image(stats.sprite_key(direction))
        for folder in PLAYER_ANIMATION_FOLDERS:
            self.animation(f"player/{folder}")
        self.animation("objects")
        self.animation("grass")

    def _graphics_file(self, key: str) -> Path:
        return self._relative_file("graphics", key)

    def _audio_file(self, key: str) -> Path:
        return self._relative_file("audio", key)

    def _relative_file(self, kind: str, key: str) -> Path:
        parts = tuple(Path(key).parts)
        if not parts or ".." in parts or Path(key).is_absolute():
            raise AssetError(key)
        path = Path(asset("assets", kind, *parts))
        if not path.exists():
            raise AssetError(str(path))
        return path

    def _mixer_is_ready(self) -> bool:
        if self._mixer_ready is not None:
            return self._mixer_ready
        if pygame.mixer.get_init():
            self._mixer_ready = True
            return True
        try:
            pygame.mixer.init()
        except pygame.error:
            self._mixer_ready = False
            return False
        self._mixer_ready = True
        return True
