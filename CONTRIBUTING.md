# Contributing to The Hollow Shrine

Thanks for helping. This page covers everything you need to run the game, the
checks it must pass, and the conventions the code follows.

## Setup

Requires Python 3.11 or newer. The game runs on [pygame-ce](https://pyga.me/).

```bash
git clone git@github.com:NovrusShehaj/PyGame-ZeldaTypeGame.git
cd PyGame-ZeldaTypeGame
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Run it:

```bash
python -m game            # or: game
python -m game --debug    # F3 overlay: FPS, frame ms, entity count, hitboxes
python -m game --seed 7   # reproducible grass, drops and sound variety
```

## Checks

CI runs these on Linux, Windows and macOS across Python 3.12–3.14. Run them
before opening a pull request:

```bash
ruff check .
ruff format --check .
mypy src
pytest -q
```

Headless machines need the dummy drivers, which `tests/conftest.py` sets for
you. Outside pytest:

```bash
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
```

Useful extras:

| Command | What it does |
|---|---|
| `pytest -q --cov=game --cov-report=term-missing` | Coverage. Non-rendering modules must stay at or above 70%; the suite currently sits near 90%. |
| `python tools/visual.py` | Compare the title, gameplay and pause frames against the goldens. Add `--update` after an intentional visual change, and commit the PNGs. |
| `python tools/profile.py --check` | Frame time in the all-monsters-awake scene. Budget is 8 ms; CI treats a miss as a warning. |
| `python tools/screenshot.py --frames 5 --out screenshots/shot.png` | Render one frame to a PNG for a before/after comparison. |
| `python tools/screenshot.py --media docs/media` | Regenerate the store and README media (needs ffmpeg). Commit the result after a visual change. |
| `python tools/package.py all` | Build, smoke-test and zip the packaged game for your OS (`pip install -e ".[release]"`). |
| `python tools/release.py check vX.Y.Z` | What the release workflow runs before it publishes a tag. |

## Layout

```
src/game/            the package
  app.py             window, clock, main loop, settings application
  scenes/            one module per screen; SceneManager stacks them
  entities/          player, enemies, tiles, weapons, vitals
  world/             areas, tilemap, camera, obstacle grid
  fx/                particles and spells
  ui/                HUD and the colour/font theme
  data.py            loads and validates data/*.toml
  save.py            save file, migrations, atomic writes
  settings.py        settings file, key remapping
  logs.py            rotating log and crash reports
  present.py         integer scaling of the 1280x720 frame
assets/              graphics, audio, maps (lowercase filenames only)
data/                tuning as TOML: player, weapons, enemies, magic, audio, keybinds
docs/                design notes, balance, ADRs, release runbook, support guides, store copy
packaging/           PyInstaller spec, launcher, icons, player README, third-party notices
tools/               package, release, screenshot/media, visual goldens, profiler, labels
tests/               pytest suite and golden images
```

## Conventions

**Task IDs.** Work maps to the plan in `.agents/PLAN.md`. Commit messages,
pull requests and any code comment that explains a non-obvious decision cite
the task, for example `P5-05`. If you add scope the plan does not cover, say so
in the pull request instead of quietly widening a task.

**Data over code.** Numbers live in `data/*.toml`, not in Python. If you change
balance, update `docs/balance.md` with the playtest that justified it.

**Assets.** Filenames are lowercase, and every new asset needs a row in
`CREDITS.md` with its licence before it is committed.

**Typing.** `mypy src` must pass with `check_untyped_defs`. Public functions
and classes get docstrings; private helpers get one when the name is not
enough.

**Imports.** Keep imports at the top of the module. Inline imports are allowed
only for a real circular dependency and must be commented, as in
`scenes/pause.py`.

**Determinism.** Anything random must draw from a `random.Random` passed in
(`App.rng`), never the module-level functions, so `--seed` reproduces a run.

**No `print`.** Use `game.logs.logger`. The only exception is the stderr
fallback in `logs.py`, and a test enforces it.

**Tests.** A bug fix comes with a test that fails before the fix. New pure
logic goes in a unit test; a new screen or flow gets a scripted test through
`App.step`, not a direct call into the scene.

## Pull requests

- One topic per pull request, based on the branch it builds on (stacked
  branches are normal here: `p0-…`, `p1-…`, and so on).
- Fill in the template: what changed, why, and how you verified it.
- Do not force-push a branch someone is reviewing.
- Keep the history readable. Squash fixups locally; do not rewrite published
  commits.

## Versions, changelog and releases

The version lives only in `src/game/__init__.py`. A change a player would notice gets a
line under `## [Unreleased]` in `CHANGELOG.md`, in player terms. Releases, signing and
hotfixes follow [docs/release.md](docs/release.md); do not push `v*` tags from a feature
branch, because a tag publishes a release.

A change to packaging (the spec, `tools/package.py`, `selftest.py`, `web.py`, or the
release workflow) runs the `Release` workflow's build jobs on your pull request, so all
three desktop builds and the web build are built and smoke-tested before review.

## Triage and labels

Labels are defined in `.github/labels.yml` and synced by a workflow; edit that file
rather than the GitHub UI. [docs/support/triage.md](docs/support/triage.md) explains the
type, status, priority, platform and area labels and how `priority: P0` bugs become
hotfixes.

## Reporting a bug

Use the bug report template. The player guide is
[docs/support/crash-reports.md](docs/support/crash-reports.md). A crash writes
`crash-<timestamp>.log` beside the game log:

- Linux: `~/.local/state/hollow-shrine/log/`
- macOS: `~/Library/Logs/hollow-shrine/`
- Windows: `%LOCALAPPDATA%\hollow-shrine\Logs\`

Attach that file, plus the save and settings files if the bug involves
progress. They live in the user data directory (`~/.local/share/hollow-shrine/`
on Linux, `~/Library/Application Support/hollow-shrine/` on macOS,
`%LOCALAPPDATA%\hollow-shrine\` on Windows).
