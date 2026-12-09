"""Render game frames headlessly: one screenshot, or the full set of store media.

Usage:
    python tools/screenshot.py --seed 1 --frames 5 --out screenshots/<task-id>.png
    python tools/screenshot.py --media docs/media

The first form saves frame N of a fresh launch, for before/after comparisons.

``--media`` (P6-06) plays one scripted, seeded session with a frozen clock and
writes the store and README media from it: seven screenshots, a gameplay GIF, a
captioned trailer with the game's music, and a hero banner. It needs ``ffmpeg``
on the PATH for the GIF and the trailer. The same seed gives the same pictures.
"""

import argparse
import os
import random
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

# The dummy drivers have to be selected before pygame is imported, and the repo root
# and `src` have to be on the path when this tool is run without an editable install.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_ROOT / "src"))

import pygame  # noqa: E402

from game import __version__  # noqa: E402
from game.app import App  # noqa: E402
from game.config import GAME_TITLE, HEIGHT, WIDTH  # noqa: E402
from game.entities.enemy import Enemy  # noqa: E402
from game.entities.entity import Facing  # noqa: E402
from game.entities.tile import Tile  # noqa: E402
from game.scenes.dialogue import DialogueScene  # noqa: E402
from game.scenes.gameplay import GameplayScene  # noqa: E402
from game.scenes.upgrade import UpgradeScene  # noqa: E402
from game.ui import theme  # noqa: E402
from game.world.level import Level  # noqa: E402
from tools._support import isolated_user_dirs  # noqa: E402
from tools.visual import boot  # noqa: E402

MEDIA_SEED = 11
TRAILER_FPS = 30  # every second simulated frame of the 60 FPS game
GIF_FPS = 15
GIF_WIDTH = 640
HERO_SIZE = (1280, 640)
SHOTS = ("title", "explore", "combat", "magic", "upgrade", "keeper", "shrine")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=1, help="RNG seed (fixes grass variants)")
    parser.add_argument("--frames", type=int, default=5, help="Number of the frame to save")
    parser.add_argument("--out", default="screenshots/frame.png", help="Output PNG path")
    parser.add_argument(
        "--media", type=Path, default=None, help="Write the full store media set to this folder"
    )
    return parser.parse_args(argv)


def single_frame(seed: int, frames: int, out: Path) -> None:
    """The original behaviour: frame N of a fresh launch."""
    random.seed(seed)
    app = App()
    for _ in range(frames):
        app.handle_events()
        app.update()
    out.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(app.screen, out)
    print(f"Saved frame {frames} (seed {seed}) to {out}")


# --- the scripted session -----------------------------------------------------


class Director:
    """Drives one seeded game session and records what the camera sees.

    ``record`` writes every second frame (30 FPS) to the trailer folder with the
    current caption, and the GIF folder takes every fourth frame of the segments
    marked for it. Screenshots are taken on request, without the caption.
    """

    def __init__(self, app: App, workdir: Path) -> None:
        self.app = app
        self.trailer_dir = workdir / "trailer"
        self.gif_dir = workdir / "gif"
        self.trailer_dir.mkdir(parents=True)
        self.gif_dir.mkdir(parents=True)
        self.caption = ""
        self.to_gif = False
        self.frame = 0
        self.trailer_frames = 0
        self.gif_frames = 0
        self.shots: dict[str, pygame.Surface] = {}
        self.world: pygame.Surface | None = None
        self.caption_font = app.assets.font(theme.FONT_NAME, theme.FONT_MEDIUM)

    # --- stepping

    def step(self, frames: int = 1) -> None:
        for _ in range(frames):
            self.app.step()
            self.frame += 1
            if self.frame % 2 == 0:
                self._record()

    def tap(self, key: int, settle: int = 1) -> None:
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
        self.step()
        pygame.event.post(pygame.event.Event(pygame.KEYUP, key=key))
        self.step(settle)

    def hold(self, key: int, frames: int) -> None:
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
        self.step(frames)
        pygame.event.post(pygame.event.Event(pygame.KEYUP, key=key))
        self.step()

    def wait_for(self, ready: Callable[[], bool], limit: int = 240) -> None:
        for _ in range(limit):
            if ready():
                return
            self.step()
        raise RuntimeError("The scripted session did not reach the expected state")

    def shot(self, name: str) -> None:
        self.shots[name] = self.app.screen.copy()

    def world_shot(self) -> None:
        """The world alone, without the HUD, for the hero banner."""
        self.world = pygame.Surface((WIDTH, HEIGHT))
        self.level.draw(self.world)

    # --- game state helpers

    @property
    def gameplay(self) -> GameplayScene:
        for scene in reversed(self.app.scenes.stack):
            if isinstance(scene, GameplayScene):
                return scene
        raise RuntimeError("No gameplay scene")

    @property
    def level(self) -> Level:
        return self.gameplay.level

    def place(self, x: float, y: float, facing: Facing) -> None:
        """Move the player and snap the camera, as if they had walked there."""
        player = self.level.player
        player.pos.update(x, y)
        player.hitbox.center = (round(x), round(y))
        if player.rect is not None:
            player.rect.center = player.hitbox.center
        player.facing = facing
        self.level.visible._has_target = False  # snap instead of gliding across the map

    def refill(self) -> None:
        vitals = self.level.player.vitals
        vitals.health.current = vitals.health.maximum
        vitals.energy.current = vitals.energy.maximum

    def nearest_enemy(self, name: str) -> Enemy:
        player = self.level.player.pos
        enemies = [enemy for enemy in self.level.enemies if isinstance(enemy, Enemy)]
        chosen = [enemy for enemy in enemies if enemy.name == name] or enemies
        return min(chosen, key=lambda enemy: enemy.pos.distance_to(player))

    def enemy_in_the_open(self, name: str, radius: float = 220) -> Enemy:
        """The ``name`` monster with the fewest trees and rocks around it, for a clear shot."""
        objects = [
            pygame.Vector2(tile.rect.center)
            for tile in self.level.visible
            if isinstance(tile, Tile) and tile.sprite_type == "object"
        ]
        enemies = [
            enemy for enemy in self.level.enemies if isinstance(enemy, Enemy) and enemy.name == name
        ]

        def clutter(enemy: Enemy) -> tuple[int, float]:
            near = sum(1 for point in objects if point.distance_to(enemy.pos) < radius)
            return near, enemy.pos.x

        return min(enemies, key=clutter)

    def travel(self, area: str, spawn: str) -> None:
        self.gameplay.travel_to(area, spawn)
        self.wait_for(
            lambda: self.gameplay.area_id == area and self.app.scenes.top is self.gameplay
        )

    # --- recording

    def _record(self) -> None:
        frame = self.app.screen.copy()
        if self.to_gif and self.trailer_frames % 2 == 0:
            pygame.image.save(frame, self.gif_dir / f"{self.gif_frames:05d}.png")
            self.gif_frames += 1
        if self.caption:
            draw_caption(frame, self.caption, self.caption_font)
        pygame.image.save(frame, self.trailer_dir / f"{self.trailer_frames:05d}.png")
        self.trailer_frames += 1

    def end_card(self, seconds: float) -> None:
        card = pygame.Surface((WIDTH, HEIGHT))
        draw_end_card(card, self.app)
        for _ in range(round(seconds * TRAILER_FPS)):
            pygame.image.save(card, self.trailer_dir / f"{self.trailer_frames:05d}.png")
            self.trailer_frames += 1


def draw_caption(surface: pygame.Surface, text: str, font: pygame.font.Font) -> None:
    label = font.render(text, True, theme.HIGHLIGHT)
    # Upper middle: below the HP and EN meters, clear of the boss bar at the bottom.
    band = pygame.Rect(0, 0, surface.get_width(), label.get_height() + 28)
    band.top = 112
    shade = pygame.Surface(band.size, pygame.SRCALPHA)
    shade.fill((8, 10, 18, 190))
    surface.blit(shade, band)
    surface.blit(label, label.get_rect(center=band.center))


def draw_end_card(surface: pygame.Surface, app: App) -> None:
    surface.fill(theme.PANEL)
    large = app.assets.font(theme.FONT_NAME, theme.FONT_LARGE)
    small = app.assets.font(theme.FONT_NAME, theme.FONT_SMALL)
    width, height = surface.get_size()
    lines = (
        (large.render(GAME_TITLE, True, theme.HIGHLIGHT), height // 2 - 60),
        (small.render("a top-down action-adventure", True, theme.MUTED), height // 2),
        (
            small.render("Windows  ·  macOS  ·  Linux  ·  Browser", True, theme.TEXT),
            height // 2 + 60,
        ),
        (small.render(f"v{__version__}", True, theme.MUTED), height - 60),
    )
    for rendered, y in lines:
        surface.blit(rendered, rendered.get_rect(center=(width // 2, y)))


def play_session(director: Director) -> None:
    """The trailer's story, in order. Each block is one captioned segment."""
    app = director.app
    k = pygame

    # 1. Title.
    director.step(20)
    director.shot("title")
    director.step(55)

    # 2. Explore the overworld.
    director.caption = "Explore the Verdant Reach"
    director.to_gif = True
    director.tap(k.K_RETURN)
    director.wait_for(lambda: isinstance(app.scenes.top, GameplayScene))
    director.hold(k.K_RIGHT, 70)
    director.hold(k.K_UP, 40)
    director.shot("explore")
    director.world_shot()
    director.hold(k.K_RIGHT, 50)

    # 3. Combat: walk up to a squid and fight it.
    director.caption = "Fight monsters with five weapons"
    squid = director.enemy_in_the_open("squid")
    director.place(squid.pos.x - 150, squid.pos.y, Facing.RIGHT)
    director.refill()
    director.hold(k.K_RIGHT, 20)
    for swing in range(5):
        director.tap(k.K_SPACE, settle=3)
        if swing == 1:
            director.shot("combat")
        director.step(24)
        director.refill()

    # 4. Magic: flame toward the bamboo, then heal.
    director.caption = "Wield flame and healing magic"
    bamboo = director.nearest_enemy("bamboo")
    director.place(bamboo.pos.x - 260, bamboo.pos.y, Facing.RIGHT)
    director.refill()
    director.step(20)
    director.tap(k.K_LCTRL, settle=10)
    director.shot("magic")
    director.step(40)
    director.tap(k.K_e, settle=10)
    director.tap(k.K_LCTRL, settle=40)
    director.to_gif = False

    # 5. Upgrades.
    director.caption = "Spend EXP to grow stronger"
    director.refill()
    director.level.player.gain_exp(640)
    director.tap(k.K_TAB, settle=20)
    director.wait_for(lambda: isinstance(app.scenes.top, UpgradeScene))
    director.tap(k.K_RETURN, settle=18)
    director.tap(k.K_RIGHT, settle=6)
    director.tap(k.K_RETURN, settle=10)
    director.shot("upgrade")
    director.step(20)
    director.tap(k.K_TAB, settle=10)

    # 6. The Keeper's Grove.
    director.caption = "Seek the Keeper's counsel"
    director.travel("grove", "entry")
    director.place(4.5 * 64, 5.5 * 64, Facing.LEFT)
    director.step(20)
    director.tap(k.K_f)
    director.wait_for(lambda: isinstance(app.scenes.top, DialogueScene))
    dialogue = app.scenes.top
    assert isinstance(dialogue, DialogueScene)
    director.wait_for(lambda: dialogue.finished_typing)
    director.shot("keeper")
    director.step(45)
    while app.scenes.top is not director.gameplay:
        director.tap(k.K_RETURN, settle=4)

    # 7. The Hollow Shrine.
    director.caption = "Open the Hollow Shrine"
    director.travel("shrine", "entrance")
    director.refill()
    director.hold(k.K_UP, 150)
    director.shot("shrine")
    director.step(30)

    # 8. End card.
    director.caption = ""
    director.end_card(3.0)


# --- encoding ---------------------------------------------------------------


def require_ffmpeg() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise SystemExit("error: --media needs ffmpeg on the PATH for the GIF and the trailer")
    return ffmpeg


def video_encoder(ffmpeg: str) -> tuple[list[str], str]:
    """The best available H.264 encoder, or VP9 in a WebM file as a fallback."""
    listing = subprocess.run(
        [ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True, check=True
    ).stdout
    if " libx264 " in listing:
        return [
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "20",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
        ], ".mp4"
    if " libopenh264 " in listing:
        return ["-c:v", "libopenh264", "-b:v", "4M", "-c:a", "aac", "-b:a", "160k"], ".mp4"
    return ["-c:v", "libvpx-vp9", "-b:v", "4M", "-c:a", "libopus", "-b:a", "128k"], ".webm"


def encode_trailer(ffmpeg: str, frames: Path, frame_count: int, out_dir: Path) -> Path:
    codec, extension = video_encoder(ffmpeg)
    seconds = frame_count / TRAILER_FPS
    music = _ROOT / "assets" / "audio" / "main.ogg"
    out = out_dir / f"trailer{extension}"
    for stale in out_dir.glob("trailer.*"):
        stale.unlink()
    subprocess.run(
        [
            ffmpeg, "-loglevel", "error", "-y",
            "-framerate", str(TRAILER_FPS), "-i", str(frames / "%05d.png"),
            "-i", str(music),
            "-filter_complex",
            f"[1:a]afade=t=in:d=0.5,afade=t=out:st={max(0.0, seconds - 2):.2f}:d=2[a]",
            "-map", "0:v", "-map", "[a]", "-t", f"{seconds:.2f}",
            "-pix_fmt", "yuv420p", *codec,
            *(["-movflags", "+faststart"] if extension == ".mp4" else []),
            str(out),
        ],
        check=True,
    )  # fmt: skip
    return out


def encode_gif(ffmpeg: str, frames: Path, out: Path) -> Path:
    graph = (
        f"scale={GIF_WIDTH}:-1:flags=neighbor,split[a][b];"
        "[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=none"
    )
    subprocess.run(
        [
            ffmpeg, "-loglevel", "error", "-y",
            "-framerate", str(GIF_FPS), "-i", str(frames / "%05d.png"),
            "-vf", graph, "-loop", "0", str(out),
        ],
        check=True,
    )  # fmt: skip
    return out


def hero_image(app: App, backdrop: pygame.Surface) -> pygame.Surface:
    """A 2:1 banner for the README and store header: a world shot with the title on it."""
    width, height = HERO_SIZE
    hero = pygame.Surface(HERO_SIZE)
    top = (backdrop.get_height() - height) // 2
    hero.blit(backdrop, (0, 0), pygame.Rect(0, top, width, height))
    shade = pygame.Surface(HERO_SIZE, pygame.SRCALPHA)
    for y in range(height):
        alpha = int(40 + 170 * max(0.0, (y - height * 0.35) / (height * 0.65)))
        pygame.draw.line(shade, (8, 10, 18, min(alpha, 215)), (0, y), (width, y))
    hero.blit(shade, (0, 0))
    large = app.assets.font(theme.FONT_NAME, theme.FONT_LARGE)
    small = app.assets.font(theme.FONT_NAME, theme.FONT_MEDIUM)
    title = large.render(GAME_TITLE, True, theme.HIGHLIGHT)
    tagline = small.render("Defeat the Elders. Open the shrine.", True, theme.TEXT)
    hero.blit(title, title.get_rect(midbottom=(width // 2, height - 120)))
    hero.blit(tagline, tagline.get_rect(midtop=(width // 2, height - 104)))
    return hero


def write_media(out_dir: Path, seed: int = MEDIA_SEED) -> list[Path]:
    """Play the scripted session and write every store and README asset."""
    ffmpeg = require_ffmpeg()
    shots_dir = out_dir / "screenshots"
    shots_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with isolated_user_dirs(), tempfile.TemporaryDirectory(prefix="hollow-shrine-media-") as work:
        app, _clock = boot(seed)
        app.settings.seen_controls_hint = True  # the store shots do not need the hint box
        director = Director(app, Path(work))
        play_session(director)
        for index, name in enumerate(SHOTS, start=1):
            path = shots_dir / f"{index:02d}-{name}.png"
            pygame.image.save(director.shots[name], path)
            written.append(path)
        hero = out_dir / "hero.png"
        assert director.world is not None
        pygame.image.save(hero_image(app, director.world), hero)
        written.append(hero)
        written.append(encode_gif(ffmpeg, director.gif_dir, out_dir / "gameplay.gif"))
        written.append(
            encode_trailer(ffmpeg, director.trailer_dir, director.trailer_frames, out_dir)
        )
        pygame.quit()
    return written


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    if args.media is not None:
        for path in write_media(args.media):
            print(f"wrote {path} ({path.stat().st_size / 1024:.0f} KiB)")
        return
    single_frame(args.seed, args.frames, Path(args.out))
    pygame.quit()


if __name__ == "__main__":
    main()
