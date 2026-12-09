# Store page: The Hollow Shrine

Copy and settings for the itch.io page (also usable for other storefronts). Media is
in [`docs/media/`](../media/) and is regenerated with
`python tools/screenshot.py --media docs/media`. Per the plan's originality guardrail,
this page must not name or compare the game to any other franchise.

Before publishing, confirm the macOS minimum version on the oldest Mac in the
clean-machine test and add it to the system requirements.

---

## Page settings

| Field | Value |
|---|---|
| Title | The Hollow Shrine |
| Short description (tagline) | Defeat the two Elders, open the sealed shrine, and face its Warden. |
| Classification | Game |
| Kind of project | Downloadable, plus HTML (play in browser) |
| Release status | Released |
| Pricing | Free or "name your own price" (publisher's choice) |
| Genre | Action |
| Tags | action-adventure, top-down, pixel-art, singleplayer, short, fantasy, keyboard, gamepad |
| Average session | Time the clean-machine playthrough (`docs/release.md` §2), then pick the closest itch.io option |
| Inputs | Keyboard, Xbox controller, Playstation controller |
| Accessibility | Configurable controls, Subtitles (all dialogue is text), Reduced motion option (screen shake and flashing toggles) |
| Languages | English |
| Platforms (uploads) | Windows (`windows` channel), macOS (`mac`), Linux (`linux`), HTML5 (`html5`) |
| Cover image | `docs/media/hero.png`, cropped to 630 × 500 if the store asks for that ratio |
| Screenshots | `docs/media/screenshots/01-title.png` … `07-shrine.png` |
| Trailer | `docs/media/trailer.mp4` (upload to a video host and paste the link) |
| Embed options (HTML5) | Viewport 1280 × 720, "Click to launch in fullscreen" off, mobile-friendly off |

---

## Description

> **The Hollow Shrine** is a short top-down action-adventure. A lone wanderer returns to
> the Verdant Reach, a forest valley whose shrine has gone silent. Two masked guardians,
> the Raccoon Elders, have turned feral and sealed its inner door. Fight your way to
> them, open the shrine, and learn what has been waiting inside.
>
> **Features**
>
> - Five weapons with their own reach and rhythm: sword, lance, axe, rapier and sai.
> - Flame and healing magic powered by an energy meter.
> - Three kinds of monster, then the two Elders and the Warden of the Shrine, each boss
>   with its own health bar.
> - Spend the experience you earn on health, energy, attack, magic and speed.
> - Three areas to explore: the Verdant Reach, the Keeper's Grove and the Hollow Shrine.
> - Talk to the Keeper, whose advice changes as the quest moves on.
> - Autosave and Continue, remappable keys and gamepad buttons, adjustable volume, and
>   options to turn off screen shake and flashing.
>
> **Controls**
>
> | | Keyboard | Gamepad |
> |---|---|---|
> | Move | WASD or arrow keys | Left stick or D-pad |
> | Attack | Space | A |
> | Cast magic | Left Ctrl | X |
> | Next weapon / spell | Q / E | Left / right bumper |
> | Talk | F | |
> | Upgrades | Tab or M | Y |
> | Pause | Esc | Start |
>
> **System requirements**
>
> - Windows 10 or 11 (64-bit), macOS on Apple silicon, or a 64-bit Linux distribution
>   with glibc 2.36 or newer (Debian 12, Ubuntu 22.10 and later).
> - No dedicated graphics card needed; the game draws at 1280 × 720 and scales to your
>   window.
> - About 50 MB of disk space. No Python installation is needed.
> - The browser version needs a current desktop browser and an internet connection.
>   Saves are not kept between visits in the browser.
>
> **Install notes**
>
> - Windows may show "Windows protected your PC" for a new, unsigned game: choose
>   *More info* → *Run anyway*.
> - macOS may say the app cannot be verified: open *System Settings → Privacy &
>   Security* and choose *Open Anyway*.
> - Linux: unzip and run `./hollow-shrine`. Run `./install-desktop-entry.sh` to add it
>   to your applications menu.
>
> **Credits**
>
> Design, code and maps by Novrus Shehaj. Art and music from the Ninja Adventure Asset
> Pack by Pixel-boy and AAA (CC0). Wingtip Pixel font by SpritePilot (CC0). Built with
> pygame-ce. The game's code is MIT licensed. Full credits and licenses ship with the
> game.

---

## Short versions

- **One line (social, 100 characters):** A short pixel-art action-adventure: defeat
  the two Elders and open the Hollow Shrine.
- **Two lines (store capsule):** Fight through a forest valley with five weapons and
  two spells. Defeat the Elders, open the shrine, face the Warden.

---

## Release announcement template

> **The Hollow Shrine {version} is out** for Windows, macOS, Linux and the browser.
>
> {one-paragraph summary from the CHANGELOG}
>
> Download: {itch.io or GitHub Releases link}. Found a bug? The game names its crash
> report, and the guide to attaching it is here: {link to docs/support/crash-reports.md}.
