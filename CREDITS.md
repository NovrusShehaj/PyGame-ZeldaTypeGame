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
| `assets/graphics/tilemap/Floor.png`, `details.png` | Tilesets | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/graphics/monsters/` | bamboo, raccoon, spirit, squid | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/graphics/particles/` | About 20 effect animations | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/maps/overworld/ground.png` | Pre-rendered overworld | Pixel-boy and AAA, Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
| `assets/maps/shrine/ground.png`, `assets/maps/grove/ground.png` | Generated from `Floor.png` by `tools/build_ground.py` | Derived from the Ninja Adventure Asset Pack | CC0 1.0 Universal | OK |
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
tutorial's attribution. Before the first public release, either confirm them against the
itch.io download or replace them (tracked in `P6-05`).

### Font

| File | Font | Author | License | Status |
|---|---|---|---|---|
| `assets/fonts/wingtip-pixel.ttf` | Wingtip Pixel 1.000 | [SpritePilot](https://spritepilot.com/free-game-assets/pixel-font) | CC0 1.0 Universal | OK |

Confidence: **Verified**. The font's embedded name table reads "CC0 1.0, by SpritePilot",
the shipped `wingtip-pixel-LICENSE.txt` is a CC0 1.0 dedication, and the author's README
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
appears only in this file and in the design documents, as the name of the tutorial the
project started from and as a genre descriptor.

### Tools

- [pygame-ce](https://pyga.me/), LGPL-2.1, the engine.
- [platformdirs](https://github.com/platformdirs/platformdirs), MIT, locates the save
  and settings directories.
- [Tiled](https://www.mapeditor.org/), GPL-2.0-or-later, the map editor (not distributed).
- [Clear Code](https://github.com/clear-code-projects), the tutorial and
  [its files](https://github.com/clear-code-projects/Zelda), CC0 1.0 Universal.
