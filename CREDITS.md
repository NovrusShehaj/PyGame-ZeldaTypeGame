# Credits

<!-- credits:roll -->
The Hollow Shrine

A top-down action-adventure

Design, code and maps
Novrus Shehaj

Built with pygame-ce
the community edition of pygame

Art and music
Ninja Adventure Asset Pack
by Pixel-boy and AAA
CC0 1.0

Font
Wingtip Pixel
by SpritePilot
CC0 1.0

Tutorial basis
Creating a Zelda style game in Python
by Clear Code
CC0 1.0

Licenses
Code: MIT License
Art, music, sound effects and font: CC0 1.0
pygame-ce: LGPL 2.1, SDL: zlib License
Full texts ship with the game: LICENSE.txt,
CREDITS.md and THIRD-PARTY-NOTICES.txt

Trademarks
"Zelda" is a trademark of Nintendo.
The Hollow Shrine is an independent game,
not affiliated with or endorsed by Nintendo.

Thank you for playing.
<!-- /credits:roll -->

---

## Asset provenance and licensing audit

Task `P0-08`, first audited 2026-12-07 and updated 2026-12-08 (`P3-01`).

- **Code license:** MIT, see [LICENSE](LICENSE). The code originated from Clear Code's
  tutorial (published under CC0) and was rewritten and extended for this project.
- **Status key:**
  - **OK**: the license allows redistribution and commercial use.
  - **FLAGGED**: the license does not allow redistribution, or is unknown. The asset must
    not be shipped until it is replaced.
- **Confidence key:**
  - **Verified**: the license statement was read on the original source's page.
  - **Attributed**: the license is stated by the party that redistributed the asset, but
    the individual file was not matched against the original pack.

### Summary

| Status | Assets |
|---|---|
| OK (CC0 1.0) | All art in `assets/graphics/`, all audio in `assets/audio/` (see note 1), `assets/fonts/wingtip-pixel.ttf` |
| FLAGGED, do not ship | None. `joystix.ttf` and `Zelda.jpg` were removed in `P3-01`. |

### Art and audio

Every image in `assets/graphics/` and every track in `assets/audio/` comes from the asset
bundle of Clear Code's *"Creating a Zelda style game in Python"* Pygame tutorial. The
tutorial's repository states: *"The art assets and the soundtrack have been done by
Pixel-boy and AAA and can be found here:
<https://pixel-boy.itch.io/ninja-adventure-asset-pack>. They are also published under a
CC0 license."* The Ninja Adventure Asset Pack page confirms: *"They are released under the
Creative Commons Zero (CC0) license. You can use any and all the assets found in this
package in your own games, even commercial ones. Attribution is not required but
appreciated."* Both statements were re-read on 2026-12-08.

| Folder / file | Contents | Author | License | Status |
|---|---|---|---|---|
| `assets/graphics/player/` | 12 animation sets | Pixel-boy and AAA, [Ninja Adventure Asset Pack](https://pixel-boy.itch.io/ninja-adventure-asset-pack) | CC0 1.0 Universal | OK |
| `assets/graphics/weapons/` | sword, lance, axe, rapier, sai | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/graphics/objects/` | 21 world objects | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/graphics/grass/` | 3 grass variants | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/graphics/tilemap/floor.png`, `details.png` | Tilesets | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/graphics/monsters/` | bamboo, raccoon, spirit, squid | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/graphics/particles/` | About 20 effect animations | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/maps/overworld/ground.png` | Pre-rendered overworld | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/maps/shrine/ground.png`, `assets/maps/grove/ground.png` | Generated from `floor.png` by `tools/build_ground.py` | Derived from the Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/graphics/ui/icon.png`, `icon-256.png` | Window icon, drawn by `tools/make_icon.py` | Novrus Shehaj | MIT (this project) | OK |
| `assets/audio/main.ogg` | Music track | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/audio/*.wav`, `assets/audio/attack/*.wav` | 8 sound effects | Ninja Adventure Asset Pack (attributed, see note 1) | CC0 1.0 Universal | OK, see note 1 |

Confidence for the art: **Verified** for the pack license, **Attributed** for the link
between the pack and these specific files, which came through the tutorial bundle.

#### Note 1: sound effects

The tutorial repository attributes its "art assets and soundtrack" to the Ninja Adventure
pack, and the pack advertises "100+ Sound effects". The pack's public GitHub mirror
(`pixel-boy/NinjaAdventure`) contains no `.wav` files, so the eight effects could not be
matched by hash against the original. They are treated as CC0 on the strength of the
tutorial's attribution.

`P6-05` (2026-12-09) added `tools/verify_sfx.py`, which compares the eight files with an
extracted copy of the pack by exact bytes and by decoded audio. Running it needs the
pack itself, which is a free "name your own price" download from the itch.io page and
was not fetched automatically. **Release gate:** before the first public release, run
`python tools/verify_sfx.py <extracted pack folder>` and record the result here, or
replace any effect it cannot match (see `docs/release.md`).

> **Verified 2026-12-22: CLOSED, 8 of 8 effects matched byte-for-byte.** The tutorial
> repository itself ships the sound effects inside its per-chapter project zips (each
> published under the repo's CC0 statement, and each README attributes the assets to
> Pixel-boy and AAA, the Ninja Adventure pack authors). Downloaded
> `15 - fixes audio.zip` from <https://github.com/clear-code-projects/Zelda>, extracted
> it, and ran `python tools/verify_sfx.py` against it. Result: all eight effects
> reported `MATCH (bytes)`, exit code 0:
>
> ```
> MATCH (bytes)  assets/audio/attack/claw.wav     <- audio\attack\claw.wav
> MATCH (bytes)  assets/audio/attack/fireball.wav <- audio\attack\fireball.wav
> MATCH (bytes)  assets/audio/attack/slash.wav    <- audio\attack\slash.wav
> MATCH (bytes)  assets/audio/death.wav           <- audio\death.wav
> MATCH (bytes)  assets/audio/fire.wav            <- audio\Fire.wav
> MATCH (bytes)  assets/audio/heal.wav            <- audio\heal.wav
> MATCH (bytes)  assets/audio/hit.wav             <- audio\hit.wav
> MATCH (bytes)  assets/audio/sword.wav           <- audio\sword.wav
> 8 of 8 effects found in the pack
> ```
>
> Exact SHA-256 matches on all eight files. The tutorial repo's README states CC0 and
> names Pixel-boy and AAA as the authors of the art and soundtrack, which is the same
> attribution the Ninja Adventure pack page carries (verified on both pages 2026-12-22).
> This is now verification, not assertion.


### Font

| File | Font | Author | License | Status |
|---|---|---|---|---|
| `assets/fonts/wingtip-pixel.ttf` | Wingtip Pixel 1.000 | [SpritePilot](https://spritepilot.com/free-game-assets/pixel-font) | CC0 1.0 Universal | OK |

Confidence: **Verified**. The font's embedded name table reads "CC0 1.0, by SpritePilot",
the shipped `wingtip-pixel-license.txt` is a CC0 1.0 dedication, and the author's README
states "You may embed it in games and apps."

`joystix.ttf` (Joystix Monospace, Ray Larabie, Typodermic Fonts) was removed in `P3-01`.
The Typodermic Desktop EULA lists "Embedding in websites, software, apps, games" under
*Not covered*, so it could not be bundled. The Ninja Adventure pack's own font was
considered as a replacement and rejected: its embedded license reads "FontStruct
Non-Commercial License", which contradicts the pack page's CC0 claim.

### Other files

| File | Contents | Author | License | Status |
|---|---|---|---|---|
| `assets/maps/**/*.csv`, `area.toml` | Map layers and area definitions | Novrus Shehaj, built in [Tiled](https://www.mapeditor.org/) | MIT (this project) | OK |

`Zelda.jpg` (unknown license, Nintendo trademark) was the window icon until `P0-03` and
was removed from the repository in `P3-01`.

### Trademarks

"Zelda" is a trademark of Nintendo. This is an unaffiliated, original game. The word
appears only in this file, in the design documents and in the credits roll, as the name
of the tutorial the project started from and as a genre descriptor. Because the roll is
shown in game, it carries the trademark notice too (`P6-05`). The store description in
`docs/store/` does not use the word at all.

### Packaged builds

Task `P6-05`. A packaged build (`tools/package.py`) contains the Python runtime,
pygame-ce, platformdirs and the native libraries the pygame-ce wheel bundles (SDL2 and
its image, mixer and ttf libraries, FreeType, HarfBuzz, libpng, libjpeg-turbo, libtiff,
libwebp, Ogg/Vorbis, Opus, FLAC, WavPack, mpg123, libsndfile, FluidSynth and others).
Every one of them is listed with its license and copyright in
[`packaging/THIRD-PARTY-NOTICES.txt`](packaging/THIRD-PARTY-NOTICES.txt), which each build
ships next to the executable with the bundled Python's PSF license appended. The build
leaves out the stdlib modules that would bring in OpenSSL, bzip2, xz, zstd and mpdecimal,
because the game never uses them.

The LGPL components are shipped as separate, replaceable shared libraries (one-folder
build), and the notices point to their source. Decided 2026-12-23 (issue #9): because
the distribution channel is GitHub Releases, every tagged release also attaches
`LGPL-SOURCE-OFFER.txt` and the exact-version pygame-ce source distribution, so the
written offer is explicit rather than implied. See the legal checklist in
[`docs/release.md`](docs/release.md).

### Tools

- [pygame-ce](https://pyga.me/), LGPL-2.1, the engine.
- [platformdirs](https://github.com/platformdirs/platformdirs), MIT, locates the save
  and settings directories.
- [PyInstaller](https://pyinstaller.org/), GPL-2.0-or-later with the bootloader
  exception, builds the desktop releases. The exception lets the game keep its own
  license.
- [pygbag](https://github.com/pygame-web/pygbag), MIT, builds the browser version.
- [Pillow](https://python-pillow.org/), MIT-CMU, writes the `.ico` and `.icns` icons and
  the store GIF (development only, not shipped).
- [FFmpeg](https://ffmpeg.org/), converts sound effects to OGG for the browser build and
  encodes the trailer (development only, not shipped).
- [Tiled](https://www.mapeditor.org/), GPL-2.0-or-later, the map editor (not distributed).
- [Clear Code](https://github.com/clear-code-projects), the tutorial and
  [its files](https://github.com/clear-code-projects/Zelda), CC0 1.0 Universal.
