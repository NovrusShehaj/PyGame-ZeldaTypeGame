# Reporting a crash or a bug

Thank you for helping fix The Hollow Shrine. A good report has four things: what
happened, how to make it happen again, the game version, and the crash report if the
game closed.

## 1. Find the version

- On the title screen, in the bottom-right corner (for example `v1.0.0`).
- Or run `hollow-shrine --version` in a terminal from the game folder.

## 2. Find the crash report

If the game closes with "The Hollow Shrine hit a problem and has to close", the message
names the file it wrote. It stays on screen until you press a key. The reports are
called `crash-<date>-<time>.log` and live here:

| System | Folder |
|---|---|
| Windows | `%LOCALAPPDATA%\hollow-shrine\Logs\` (paste that into the Explorer address bar) |
| macOS | `~/Library/Logs/hollow-shrine/` (Finder → Go → Go to Folder…) |
| Linux | `~/.local/state/hollow-shrine/log/` |

The same folder has `hollow-shrine.log`, the game's normal log, which is also useful.

**What is in a report:** the game version, whether it is a packaged build, your
operating system name and version, the Python version, the time, and the error's
traceback. The traceback contains file paths, which can include your user name (for
example `C:\Users\Alex\...`). Open the file in a text editor and replace anything you
would rather not share before attaching it.

## 3. If it is about progress or settings, attach those too

`save.json` and `settings.json` live in:

| System | Folder |
|---|---|
| Windows | `%LOCALAPPDATA%\hollow-shrine\` |
| macOS | `~/Library/Application Support/hollow-shrine/` |
| Linux | `~/.local/share/hollow-shrine/` |

Copy them before playing again, because the game autosaves.

## 4. Open the report

Use the **Bug report** template on the
[issues page](https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame/issues/new/choose).
Drag the crash report into the "Crash log" box to attach it. Screenshots or a short
clip of the moment help a lot.

## 5. Check the install

`hollow-shrine --smoke-test` plays a short scripted session without opening a window
and prints whether it passed. If it fails, the install is damaged: download the game
again. If it passes, the problem is in play, so describe the steps that lead to it.
