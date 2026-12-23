"""Fail when the non-rendering modules drop below the coverage target.

The plan asks for 70% coverage of everything that is not drawing: data loading,
saving, settings, combat maths, input, the world and the scene plumbing. Screens
and effects are excluded because their job is pixels, and the visual regression
tests cover those.

Usage (after ``pytest --cov=game --cov-report=json:coverage.json``)::

    python tools/coverage_gate.py coverage.json --min 70
"""

import argparse
import json
from pathlib import Path

# Modules whose main purpose is drawing. They are covered by the golden
# screenshots in ``tools/visual.py`` rather than by statement counts.
RENDERING = (
    "/ui/",
    "/fx/",
    "present.py",
    "debug.py",
)


def is_rendering(path: str) -> bool:
    """True for a module that exists to paint pixels."""
    normalized = path.replace("\\", "/")
    return any(token in normalized for token in RENDERING)


def non_rendering_coverage(report: dict) -> tuple[int, int, list[tuple[str, float]]]:
    """Return (covered, total, files below the per-file target) from a coverage JSON."""
    covered = total = 0
    per_file: list[tuple[str, float]] = []
    for path, info in report["files"].items():
        if is_rendering(path):
            continue
        summary = info["summary"]
        statements = int(summary["num_statements"])
        missing = int(summary["missing_lines"])
        covered += statements - missing
        total += statements
        percent = 100.0 * (statements - missing) / statements if statements else 100.0
        per_file.append((path, percent))
    return covered, total, per_file


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path, help="coverage.json from pytest-cov")
    parser.add_argument("--min", type=float, default=70.0, help="Required percentage")
    args = parser.parse_args()

    report = json.loads(args.report.read_text(encoding="utf-8"))
    covered, total, per_file = non_rendering_coverage(report)
    percent = 100.0 * covered / total if total else 100.0
    print(f"Non-rendering coverage: {covered}/{total} statements = {percent:.1f}%")
    print(f"Whole game:             {report['totals']['percent_covered_display']}%")
    for path, value in sorted(per_file, key=lambda item: item[1]):
        if value < args.min:
            print(f"  below target: {path} {value:.1f}%")
    if percent < args.min:
        raise SystemExit(
            f"FAIL: {percent:.1f}% is below the {args.min:.0f}% target for non-rendering modules"
        )
    print(f"OK: at or above the {args.min:.0f}% target")


if __name__ == "__main__":
    main()
