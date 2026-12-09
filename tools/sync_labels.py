"""Create or update the repository's issue labels from ``.github/labels.yml`` (P6-08).

Usage:
    python tools/sync_labels.py              apply with the GitHub CLI (needs gh auth)
    python tools/sync_labels.py --dry-run    print what would be applied

Labels are created or updated (``gh label create --force``), never deleted, so a
label someone added by hand survives. The file uses a small YAML subset (a list of
``name``/``color``/``description`` maps), parsed here without third-party packages
so the workflow needs nothing beyond Python and gh.
"""

import argparse
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

LABELS_PATH = Path(__file__).resolve().parents[1] / ".github" / "labels.yml"


@dataclass(frozen=True)
class Label:
    name: str
    color: str
    description: str


def _value(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def parse_labels(text: str) -> list[Label]:
    """Read ``- name: …`` entries with ``color`` and ``description`` keys."""
    labels: list[Label] = []
    current: dict[str, str] = {}

    def flush() -> None:
        if current:
            missing = {"name", "color", "description"} - current.keys()
            if missing:
                raise ValueError(f"label {current.get('name', '?')!r} lacks {sorted(missing)}")
            color = current["color"].lstrip("#").lower()
            if len(color) != 6 or any(c not in "0123456789abcdef" for c in color):
                raise ValueError(f"label {current['name']!r} has a bad colour {color!r}")
            labels.append(Label(current["name"], color, current["description"]))
            current.clear()

    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- "):
            flush()
            stripped = stripped[2:]
        key, separator, raw = stripped.partition(":")
        if not separator or key not in ("name", "color", "description"):
            raise ValueError(f"labels.yml line {number}: expected name, color or description")
        current[key] = _value(raw)
    flush()
    names = [label.name for label in labels]
    duplicates = {name for name in names if names.count(name) > 1}
    if duplicates:
        raise ValueError(f"duplicate labels: {sorted(duplicates)}")
    return labels


def commands(labels: list[Label], repo: str | None = None) -> list[list[str]]:
    target = ["--repo", repo] if repo else []
    return [
        ["gh", "label", "create", label.name, "--color", label.color,
         "--description", label.description, "--force", *target]
        for label in labels
    ]  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="print, do not apply")
    parser.add_argument("--repo", default=None, help="owner/name (default: the current repo)")
    args = parser.parse_args(argv)
    labels = parse_labels(LABELS_PATH.read_text(encoding="utf-8"))
    for command in commands(labels, args.repo):
        if args.dry_run:
            print(" ".join(command))
            continue
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        print(f"synced {command[3]}")
    print(f"{len(labels)} labels")
    return 0


if __name__ == "__main__":
    sys.exit(main())
