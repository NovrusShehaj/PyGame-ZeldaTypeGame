"""Release helpers: check a tag against the version and CHANGELOG, and print notes.

The release workflow (``.github/workflows/release.yml``) calls these so a tag can
only publish when the code and the changelog agree with it (P6-01, P6-03).

Usage:
    python tools/release.py version            print game.__version__
    python tools/release.py check v1.0.0       exit 1 unless the tag is releasable
    python tools/release.py notes 1.0.0        print that version's CHANGELOG section

The version is read from ``src/game/__init__.py`` as text, so these commands work
without installing the game or importing pygame.
"""

import argparse
import datetime
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INIT_PATH = ROOT / "src" / "game" / "__init__.py"
CHANGELOG_PATH = ROOT / "CHANGELOG.md"

TAG_PATTERN = re.compile(r"^v(\d+\.\d+\.\d+)$")
VERSION_LINE = re.compile(r'^__version__\s*=\s*"([^"]+)"', re.MULTILINE)
SECTION = re.compile(r"^## \[(?P<version>[^\]]+)\](?: - (?P<date>.+))?$", re.MULTILINE)


class ReleaseError(Exception):
    """The tag, the version and the changelog disagree."""


def read_version(init_path: Path = INIT_PATH) -> str:
    """``game.__version__``, read without importing the package."""
    match = VERSION_LINE.search(init_path.read_text(encoding="utf-8"))
    if match is None:
        raise ReleaseError(f"No __version__ in {init_path}")
    return match.group(1)


def sections(changelog: str) -> dict[str, tuple[str, str]]:
    """Map each version heading to ``(date text, body)``."""
    found: dict[str, tuple[str, str]] = {}
    matches = list(SECTION.finditer(changelog))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(changelog)
        body = changelog[match.end() : end]
        # Link reference definitions at the end of the file are not release notes.
        body = re.split(r"^\[[^\]]+\]: ", body, maxsplit=1, flags=re.MULTILINE)[0]
        found[match.group("version")] = ((match.group("date") or "").strip(), body.strip())
    return found


def notes(version: str, changelog: str) -> str:
    """The body of ``version``'s section, for the GitHub Release description."""
    entry = sections(changelog).get(version)
    if entry is None:
        raise ReleaseError(f"CHANGELOG.md has no section for {version}")
    return entry[1]


def check(tag: str, version: str, changelog: str) -> None:
    """Raise ``ReleaseError`` unless ``tag`` may be released from this commit."""
    match = TAG_PATTERN.match(tag)
    if match is None:
        raise ReleaseError(f"Tag {tag!r} is not of the form vX.Y.Z")
    if match.group(1) != version:
        raise ReleaseError(f"Tag {tag} does not match game.__version__ {version}")
    entry = sections(changelog).get(version)
    if entry is None:
        raise ReleaseError(f"CHANGELOG.md has no section for {version}")
    date_text, body = entry
    try:
        datetime.date.fromisoformat(date_text)
    except ValueError:
        raise ReleaseError(
            f"CHANGELOG.md section {version} is dated {date_text!r}; "
            "replace it with the release date (YYYY-MM-DD) before tagging"
        ) from None
    if not body:
        raise ReleaseError(f"CHANGELOG.md section {version} is empty")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("version", help="print game.__version__")
    check_parser = commands.add_parser("check", help="verify a tag is releasable")
    check_parser.add_argument("tag")
    notes_parser = commands.add_parser("notes", help="print a version's changelog section")
    notes_parser.add_argument("version")
    args = parser.parse_args(argv)

    try:
        if args.command == "version":
            print(read_version())
        elif args.command == "check":
            check(args.tag, read_version(), CHANGELOG_PATH.read_text(encoding="utf-8"))
            print(f"{args.tag} is releasable")
        else:
            print(notes(args.version, CHANGELOG_PATH.read_text(encoding="utf-8")))
    except ReleaseError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
