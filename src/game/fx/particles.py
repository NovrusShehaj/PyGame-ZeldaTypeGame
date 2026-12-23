"""One-shot particle sprites and the player that spawns them."""

from collections.abc import Sequence

import pygame

from game.assets import AssetManager

LEAF_EFFECTS = tuple(f"leaf{index}" for index in range(1, 7))
DIGIT_EFFECTS = (
    "slash",
    "claw",
    "thunder",
    "leaf_attack",
    "smoke",
    "smoke2",
    "smoke_orange",
    "nova",
    "raccoon",
    "bamboo",
    "sparkle",
    "aura",
)


class ParticleEffect(pygame.sprite.Sprite):
    """Plays an animation once at a point, then removes itself."""

    def __init__(
        self,
        pos: tuple[float, float],
        frames: Sequence[pygame.Surface],
        groups: pygame.sprite.AbstractGroup | Sequence[pygame.sprite.AbstractGroup],
        *,
        flip: bool = False,
    ) -> None:
        super().__init__(groups)
        if flip:
            self.frames = tuple(pygame.transform.flip(frame, True, False) for frame in frames)
        else:
            self.frames = tuple(frames)
        self.frame_index = 0.0
        self.anim_fps = 18.0
        self.image = self.frames[0]
        self.rect = self.image.get_rect(center=pos)

    def update(self, dt: float) -> None:
        """Advance the animation and disappear after the last frame."""
        self.frame_index += self.anim_fps * dt
        if self.frame_index >= len(self.frames):
            self.kill()
            return
        center = self.rect.center if self.rect is not None else (0, 0)
        self.image = self.frames[int(self.frame_index)]
        self.rect = self.image.get_rect(center=center)


class AnimationPlayer:
    """Preloads every particle folder and spawns one-shot effects."""

    def __init__(
        self,
        assets: AssetManager,
        group: pygame.sprite.AbstractGroup,
    ) -> None:
        self.group = group
        self.frames: dict[str, tuple[pygame.Surface, ...]] = {}
        for folder in DIGIT_EFFECTS:
            self.frames[folder] = assets.animation(f"particles/{folder}", digits_only=True)
        self.frames["heal"] = assets.animation("particles/heal/frames", digits_only=True)
        self.frames["flame"] = assets.animation("particles/flame/frames", digits_only=True)
        for leaf in LEAF_EFFECTS:
            self.frames[leaf] = assets.animation(f"particles/{leaf}")

    def spawn(self, name: str, pos: tuple[float, float], *, flip: bool = False) -> ParticleEffect:
        """Play ``name`` centred on ``pos``. ``flip`` mirrors the frames."""
        effect = ParticleEffect(pos, self.frames[name], self.group, flip=flip)
        return effect
