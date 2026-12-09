# Triage

How incoming issues are handled after release (`P6-08`). Labels are defined in
[`.github/labels.yml`](../../.github/labels.yml) and synced by the `Labels` workflow
(`python tools/sync_labels.py` applies them by hand).

## Labels

| Group | Labels | Meaning |
|---|---|---|
| Type | `bug`, `crash`, `regression`, `enhancement`, `documentation`, `question` | What the report is |
| Status | `needs-triage`, `needs-repro`, `confirmed`, `blocked` | Where it is in triage |
| Priority | `priority: P0` … `priority: P3` | How soon it ships |
| Platform | `platform: windows`, `macos`, `linux`, `web` | Only when it is platform-specific |
| Area | `area: gameplay`, `ui`, `save`, `audio`, `packaging` | Which part of the game |
| Resolution | `duplicate`, `invalid`, `wontfix` | Closed without a change |

New issues from the templates arrive with `bug` or `enhancement` plus `needs-triage`.

## Triage steps (aim for within three days of a report)

1. **Read it and reproduce it.** Use the version, OS and steps in the report. For a
   crash, open the attached `crash-*.log`; its traceback usually names the module.
   `hollow-shrine --seed <n>` reproduces randomness if the reporter used a seed.
2. **Label it.** Replace `needs-triage` with `confirmed` (reproduced) or `needs-repro`
   (ask for steps, the crash log or the save, linking
   [crash-reports.md](crash-reports.md)). Add type, area, platform and priority.
3. **Prioritise:**

   | Priority | When | Ships in |
   |---|---|---|
   | `priority: P0` | Crash on start, crash that loses progress, corrupt save, cannot finish the game | A hotfix release as soon as it is fixed (see `docs/release.md` §7) |
   | `priority: P1` | Serious bug with a workaround; a regression | The next patch release |
   | `priority: P2` | Minor bug, cosmetic problem | The next minor release |
   | `priority: P3` | Nice to have | No timeline |

4. **Close the loop.** The fixing pull request says `Fixes #<n>`. The CHANGELOG entry
   names the bug in player terms. When the release ships, reply on the issue with the
   version that fixes it.

A `needs-repro` issue with no reply for 30 days may be closed with a note inviting the
reporter to reopen it with more detail.
