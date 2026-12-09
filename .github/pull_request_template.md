<!--
Thanks for the pull request. Keep the summary about what changed and why;
the reviewer can read the diff for the how.
-->

## Summary

<!-- One or two paragraphs. What does this change, and what problem does it solve? -->

## Task

<!-- The plan task(s) this implements, e.g. P5-05. Write "none" if it is out of plan. -->

## Test plan

<!--
How did you verify it? Tick what ran, and add the manual steps a reviewer can repeat.
-->

- [ ] `ruff check .`
- [ ] `ruff format --check .`
- [ ] `mypy src`
- [ ] `pytest -q`
- [ ] `python tools/visual.py` (if the screen changed, `--update` and commit the goldens)
- [ ] `python tools/profile.py --check` (if gameplay code changed)
- [ ] `python tools/package.py all` (if packaging, the spec or the release workflow changed)
- [ ] `CHANGELOG.md` has a line under `[Unreleased]` (if a player would notice the change)

Manual checks:

<!-- e.g. "Started a new game, killed a bamboo, confirmed EXP rose and the HUD updated." -->

## Notes for the reviewer

<!-- Screenshots, trade-offs, anything intentionally left out. Delete if empty. -->
