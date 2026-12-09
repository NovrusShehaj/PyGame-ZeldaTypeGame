"""Confirm the game's sound effects come from the CC0 Ninja Adventure pack (P6-05).

CREDITS.md note 1: the eight ``.wav`` effects reached this project through the
tutorial bundle, and the pack's public mirror has no ``.wav`` files to compare
against. Download the pack from https://pixel-boy.itch.io/ninja-adventure-asset-pack
(free, "name your own price"), extract it, then run:

    python tools/verify_sfx.py path/to/extracted/pack

Each effect is matched first by exact bytes (SHA-256), then by identical decoded
audio (same sample format and PCM frames), which survives a re-saved header or
stripped metadata. Exit code 0 means every effect was found in the pack.
"""

import argparse
import hashlib
import sys
import wave
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIO_DIR = ROOT / "assets" / "audio"


@dataclass(frozen=True)
class Match:
    """How one game effect was found in the pack, if it was."""

    effect: Path
    source: Path | None
    how: str  # "bytes", "audio" or "none"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audio_fingerprint(path: Path) -> str | None:
    """A hash of the sample format and PCM frames, or None for an unreadable WAV."""
    try:
        with wave.open(str(path), "rb") as handle:
            header = f"{handle.getnchannels()}:{handle.getsampwidth()}:{handle.getframerate()}"
            frames = handle.readframes(handle.getnframes())
    except (wave.Error, EOFError, OSError):
        return None
    return hashlib.sha256(header.encode() + frames).hexdigest()


def game_effects(audio_dir: Path = AUDIO_DIR) -> list[Path]:
    """Every ``.wav`` the game ships (the music is OGG and is checked separately)."""
    return sorted(audio_dir.rglob("*.wav"))


def find_matches(effects: list[Path], pack: Path) -> list[Match]:
    """Look up each effect among the pack's WAV files."""
    by_bytes: dict[str, Path] = {}
    by_audio: dict[str, Path] = {}
    for candidate in sorted(pack.rglob("*")):
        if not candidate.is_file() or candidate.suffix.lower() != ".wav":
            continue
        by_bytes.setdefault(sha256(candidate), candidate)
        fingerprint = audio_fingerprint(candidate)
        if fingerprint is not None:
            by_audio.setdefault(fingerprint, candidate)
    results = []
    for effect in effects:
        exact = by_bytes.get(sha256(effect))
        if exact is not None:
            results.append(Match(effect, exact, "bytes"))
            continue
        fingerprint = audio_fingerprint(effect)
        same = by_audio.get(fingerprint) if fingerprint is not None else None
        results.append(Match(effect, same, "audio" if same is not None else "none"))
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pack", type=Path, help="folder of the extracted Ninja Adventure pack")
    args = parser.parse_args(argv)
    if not args.pack.is_dir():
        print(f"error: {args.pack} is not a folder", file=sys.stderr)
        return 2
    effects = game_effects()
    results = find_matches(effects, args.pack)
    for result in results:
        name = result.effect.relative_to(ROOT).as_posix()
        if result.source is None:
            print(f"NOT FOUND  {name}")
        else:
            print(f"MATCH ({result.how:5})  {name}  <-  {result.source.relative_to(args.pack)}")
    missing = [result for result in results if result.source is None]
    print(f"{len(results) - len(missing)} of {len(results)} effects found in the pack")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
