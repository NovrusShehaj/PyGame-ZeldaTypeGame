THE HOLLOW SHRINE  {version}
A top-down action-adventure. Defeat the two Elders, open the shrine, face the Warden.

------------------------------------------------------------------------------
STARTING THE GAME
------------------------------------------------------------------------------
Windows  Open the "hollow-shrine" folder and run hollow-shrine.exe.
         This build is not code-signed yet, so Windows SmartScreen may say
         "Windows protected your PC". Choose "More info", then "Run anyway".

macOS    Drag "The Hollow Shrine.app" into Applications and open it.
         If macOS says the app "cannot be opened because the developer cannot
         be verified", open System Settings > Privacy & Security and choose
         "Open Anyway" (or Control-click the app and choose Open).
         This build runs on Apple silicon Macs.

Linux    Run ./hollow-shrine inside the "hollow-shrine" folder.
         To add it to your applications menu, run ./install-desktop-entry.sh
         once from the same folder.

No Python installation is needed. Keep the folder together: the game reads its
art, maps and data from the files next to the executable.

------------------------------------------------------------------------------
CONTROLS
------------------------------------------------------------------------------
Move           WASD or arrow keys     Left stick or D-pad
Attack         Space                  A
Cast magic     Left Ctrl              X
Next weapon    Q                      Left bumper
Next spell     E                      Right bumper
Talk           F
Upgrades       Tab or M               Y
Pause          Esc                    Start
Every binding can be changed in Settings.

------------------------------------------------------------------------------
SAVES, SETTINGS AND LOGS
------------------------------------------------------------------------------
The game saves automatically. Your save (save.json) and settings
(settings.json) live in:
  Windows  %LOCALAPPDATA%\hollow-shrine\
  macOS    ~/Library/Application Support/hollow-shrine/
  Linux    ~/.local/share/hollow-shrine/

Logs and crash reports (crash-<date>-<time>.log) live in:
  Windows  %LOCALAPPDATA%\hollow-shrine\Logs\
  macOS    ~/Library/Logs/hollow-shrine/
  Linux    ~/.local/state/hollow-shrine/log/

If the game closes with an error it names the crash report it wrote. Please
attach that file when you report the problem:
  https://github.com/NovrusShehaj/PyGame-ZeldaTypeGame/issues

Check an install without opening a window:  hollow-shrine --smoke-test
Print the version:                          hollow-shrine --version

------------------------------------------------------------------------------
LICENSES
------------------------------------------------------------------------------
The game's code is MIT licensed (LICENSE). Its art, music, sound effects and
font are CC0 (CREDITS.md). The bundled Python runtime, pygame-ce and SDL
libraries keep their own licenses (THIRD-PARTY-NOTICES.txt).
