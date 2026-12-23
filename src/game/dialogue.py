"""Data-driven dialogue: pages chosen by quest flags, shown one at a time."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from game.paths import BASE_DIR

DIALOGUE_DIR = BASE_DIR / "data" / "dialogue"

_PAGE_KEYS = {"text", "requires", "sets"}


class DialogueError(Exception):
    """Raised when a dialogue file is missing or malformed."""


@dataclass(frozen=True)
class Page:
    """One screen of dialogue."""

    text: str
    requires: tuple[str, ...] = ()
    sets: str = ""


@dataclass(frozen=True)
class Dialogue:
    """Every page of one conversation, in priority order."""

    name: str
    pages: tuple[Page, ...]

    def page_for(self, flags: dict[str, bool]) -> Page:
        """Return the first page whose flags are all set.

        The last page is the fallback. A dialogue with no pages cannot be loaded,
        so this always finds one.
        """
        for page in self.pages:
            if all(flags.get(flag, False) for flag in page.requires):
                return page
        return self.pages[-1]


def load_dialogue(name: str, dialogue_dir: Path | None = None) -> Dialogue:
    """Load ``<dialogue_dir>/<name>.toml`` and validate every page."""
    root = DIALOGUE_DIR if dialogue_dir is None else dialogue_dir
    path = root / f"{name}.toml"
    if not path.is_file():
        raise DialogueError(f"Missing dialogue: {path}")
    with path.open("rb") as handle:
        try:
            table = tomllib.load(handle)
        except tomllib.TOMLDecodeError as error:
            raise DialogueError(f"{path}: {error}") from error
    unknown = sorted(set(table) - {"pages"})
    if unknown:
        raise DialogueError(f"{path}: unknown keys {', '.join(unknown)}")
    raw_pages = table.get("pages")
    if not isinstance(raw_pages, list) or not raw_pages:
        raise DialogueError(f"{path}: must define at least one [[pages]] entry")

    pages: list[Page] = []
    for index, raw in enumerate(raw_pages):
        label = f"{path}: pages[{index}]"
        if not isinstance(raw, dict):
            raise DialogueError(f"{label} must be a table")
        unknown = sorted(set(raw) - _PAGE_KEYS)
        if unknown:
            raise DialogueError(f"{label} has unknown keys {', '.join(unknown)}")
        text = raw.get("text")
        if not isinstance(text, str) or not text.strip():
            raise DialogueError(f"{label} text must be a non-empty string")
        requires = raw.get("requires", [])
        if not isinstance(requires, list) or not all(isinstance(f, str) for f in requires):
            raise DialogueError(f"{label} requires must be a list of flag names")
        sets = raw.get("sets", "")
        if not isinstance(sets, str):
            raise DialogueError(f"{label} sets must be a flag name")
        pages.append(Page(text=text.strip(), requires=tuple(requires), sets=sets))

    # The last page must be reachable whatever the flags are, or a player could
    # be left with nothing to read.
    if pages[-1].requires:
        raise DialogueError(f"{path}: the last page must not have `requires`")
    return Dialogue(name=name, pages=tuple(pages))


def wrap(text: str, font: object, width: int) -> list[str]:
    """Split ``text`` into lines that each fit within ``width`` pixels."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and font.size(candidate)[0] > width:  # type: ignore[attr-defined]
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines
