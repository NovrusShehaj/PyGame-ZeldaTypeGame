# Credits

Asset provenance and licensing audit (task `P0-08`, audited 2026-12-07).

- **Code license:** MIT — see [LICENSE](LICENSE). The code originated from Clear Code's tutorial
  (published under CC0) and was rewritten and extended for this project.
- **Asset license key:**
  - **OK** — the license allows redistribution and commercial use.
  - **FLAGGED** — the license does not allow redistribution, or is unknown. The asset must not be
    shipped until it is replaced (see the backlog under `P3-01` in [`.agents/PLAN.md`](.agents/PLAN.md)).
- **Confidence key:**
  - **Verified** — the license statement was read on the original source's page.
  - **Attributed** — the license is stated by the party that redistributed the asset (Clear Code's
    tutorial repository), but the individual file was not matched against the original pack.

## Summary

| Status | Assets |
|---|---|
| OK (CC0 1.0) | All art in `assets/graphics/` (except the font), all audio in `assets/audio/` |
| OK (MIT, this project) | `assets/graphics/ui/icon.png` |
| FLAGGED — do not ship | `assets/fonts/joystix.ttf` (font may not be bundled in a game), `Zelda.jpg` (unknown license) |

## Art and audio

With the exception of the font and `Zelda.jpg`, every asset in `assets/graphics/` and `assets/audio/` comes from the
asset bundle of Clear Code's *"Creating a Zelda style game in Python"* Pygame tutorial. The tutorial's
repository states: *"The art assets and the soundtrack have been done by Pixel-boy and AAA and can be
found here: <https://pixel-boy.itch.io/ninja-adventure-asset-pack>. They are also published under a CC0
license."* The Ninja Adventure Asset Pack page confirms the license: *"They are released under the
Creative Commons Zero (CC0) license. You can use any and all the assets found in this package in your
own games, even commercial ones. Attribution is not required but appreciated."*

| Folder / file | Contents | Author | License | Status | Used by the game |
|---|---|---|---|---|---|
| `assets/graphics/player/` | 12 animation sets (walk, idle, attack × 4 directions) | Pixel-boy and AAA — [Ninja Adventure Asset Pack](https://pixel-boy.itch.io/ninja-adventure-asset-pack) | CC0 1.0 Universal | OK | Yes |
| `assets/graphics/weapons/` | sword, lance, axe, rapier, sai (4 directions + icon) | Pixel-boy and AAA — Ninja Adventure Asset Pack | CC0 1.0 Universal | OK | Yes (directional sprites) |
| `assets/graphics/objects/` | 21 world objects (`0.png`, `01.png` … `20.png`) | Pixel-boy and AAA — Ninja Adventure Asset Pack | CC0 1.0 Universal | OK | Yes |
| `assets/graphics/grass/` | 3 grass variants | Pixel-boy and AAA — Ninja Adventure Asset Pack | CC0 1.0 Universal | OK | Yes |
| `assets/graphics/tilemap/ground.png` | Pre-rendered 3648 × 3200 world background | Pixel-boy and AAA — Ninja Adventure Asset Pack | CC0 1.0 Universal | OK | Yes |
| `assets/graphics/tilemap/Floor.png`, `details.png` | Tilesets used to build `ground.png` | Pixel-boy and AAA — Ninja Adventure Asset Pack | CC0 1.0 Universal | OK | No |
| `assets/graphics/monsters/` | bamboo, raccoon, spirit, squid (idle, move, attack) | Pixel-boy and AAA — Ninja Adventure Asset Pack | CC0 1.0 Universal | OK | No (planned `P2-03`) |
| `assets/graphics/particles/` | About 20 effect animations | Pixel-boy and AAA — Ninja Adventure Asset Pack | CC0 1.0 Universal | OK | No (planned `P2-05` – `P2-07`) |
| `assets/graphics/ui/icon.png` | 32 × 32 window icon | Novrus Shehaj — original work for this project | MIT (this project) | OK | Yes |
| `assets/audio/main.ogg` | Music track | Pixel-boy and AAA — Ninja Adventure Asset Pack | CC0 1.0 Universal | OK | No (planned `P2-08`) |
| `assets/audio/sword.wav`, `hit.wav`, `death.wav`, `heal.wav`, `Fire.wav`, `attack/claw.wav`, `attack/fireball.wav`, `attack/slash.wav` | 8 sound effects | Ninja Adventure Asset Pack (as attributed by the tutorial repository) | CC0 1.0 Universal | OK — see note 1 | No (planned `P2-08`) |

Confidence for the art: **Verified** for the pack license, **Attributed** for the link between the pack
and these specific files (they were obtained through the tutorial bundle, not downloaded from itch.io
directly). Both source statements were re-read on 2026-12-08 and match the quotes above.

> **Re-verified 2026-12-22.** Both quotes above were re-read on their source pages ([itch.io pack](https://pixel-boy.itch.io/ninja-adventure-asset-pack), [clear-code-projects/Zelda](https://github.com/clear-code-projects/Zelda)) and match verbatim.
>
> `assets/graphics/ui/icon.png` was re-checked at the same time and its earlier provenance note ("derived from `assets/graphics/player/down_idle/idle_down.png`") was **wrong**. The icon is a 32 × 32 nine-colour flat image; resizing the named sprite to 32 × 32 differs from it by a mean per-channel error of 142.74/255, and no other pack PNG is closer. It is original work for this project, not pack-derived art. It was committed as a binary in `P0-03` with no generator script, so treat it as a placeholder — `P3-01` replaces it.

### Notes

1. The tutorial repository attributes its "art assets and soundtrack" to the Ninja Adventure pack, and
   the pack advertises "100+ Sound effects". The sound effects were not compared against the pack's own
   file list because the pack's public GitHub mirror contains only its music. `P3-01` includes a task to
   confirm this before the first public release.

## Font

| File | Font | Author | License | Status | Used by the game |
|---|---|---|---|---|---|
| `assets/fonts/joystix.ttf` | Joystix Monospace 5.000 | Ray Larabie — [Typodermic Fonts](https://typodermicfonts.com/) | [Typodermic Desktop EULA](https://typodermicfonts.com/license/) | **FLAGGED — do not ship** | No (planned `P2-02`) |

Confidence: **Verified**.

The font is free to download and may be used to create commercial *finished artwork*, but the
Typodermic Desktop EULA lists under "Not covered": "Embedding in websites, software, apps, games,
devices, or commercial electronic publications", and says PC or console games need custom handling.
Shipping `joystix.ttf` inside the game is therefore not covered by its license. Replace it with a CC0
or OFL pixel font before the HUD (`P2-02`) is built. The Ninja Adventure pack's own font, which the pack's author states is
CC0, and any font released under the [SIL Open Font License](https://openfontlicense.org/), are
suitable candidates.

## Other files

| File | Contents | Author | License | Status | Used by the game |
|---|---|---|---|---|---|
| `assets/maps/*.csv` | 6 Tiled map layers (57 × 50 tiles) | Project author, built in [Tiled](https://www.mapeditor.org/) while following Clear Code's tutorial | MIT (this project); CC0 1.0 Universal if derived from the tutorial's own map files | OK | Yes (spawn plus collision/visual layers; Floor and Details are validated only) |
| `Zelda.jpg` | 518 × 612 stock photo of a letter "Z" (per its embedded description) | Unknown | Unknown | **FLAGGED — do not ship** | No (removed from use in `P0-03`) |

`Zelda.jpg` was the window icon until `P0-03`. Its source and license could not be traced, and the
image relates to a Nintendo trademark. It must be deleted (`P3-01`).

## Trademarks

"Zelda" is a trademark of Nintendo. This is an unaffiliated learning project; "Zelda-type" describes
the genre only. The repository name and window caption still contain the word and will be replaced
with an original title in `P3-01`.

## Tools

- [Pygame Community Edition](https://pyga.me/) (pygame-ce) — engine, LGPL-2.1.
- [Clear Code](https://github.com/clear-code-projects) — *"Creating a Zelda style game in Python"*
  tutorial and [its files](https://github.com/clear-code-projects/Zelda), CC0 1.0 Universal.
- [Tiled](https://www.mapeditor.org/) — map editor, GPL-2.0-or-later (not distributed with the game).
