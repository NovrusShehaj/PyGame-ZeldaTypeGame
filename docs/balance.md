# Balance

Initial values live in `data/player.toml`, `data/weapons.toml`, `data/enemies.toml` and `data/magic.toml`. The numbers below were measured headlessly with a scripted sword and a fixed 16 ms frame, which is the same clock the tests use. Three playtests were run: a point-blank sword mash against one monster, standing still while that monster attacks, and fighting one of each archetype in a row.

Damage from a weapon is `player.attack + weapon.damage`. The starting sword therefore hits for 10 + 15 = 25. A swing lasts 500 ms, so a mash connects about twice a second when the monster stays in reach.

## Playtest 1: point-blank sword

The player faces the monster and attacks as soon as each swing ends. Full health at the start.

| Enemy | Time to kill | Player HP left | EXP |
|---|---|---|---|
| Bamboo | 0.51 s | 92 | 20 |
| Spirit | 0.51 s | 88 | 35 |
| Squid | 1.52 s | 68 | 45 |
| Raccoon | 4.00 s | 16 | 120 |

Bamboo and spirit die in two swings. Squid takes four. The raccoon is a real trade: nine swings, three hits taken, and 16 HP left. That matches the roles in the plan (fodder, skirmisher, standard melee, mini-boss).

## Playtest 2: stand still

The player does not attack. Time is until the game-over screen.

| Enemy | Time to kill the player |
|---|---|
| Bamboo | 10.61 s |
| Squid | 4.14 s |
| Spirit | 4.24 s |
| Raccoon | 3.25 s |

Bamboo's short reach and 900 ms cooldown make it safe to misplay. Spirit and squid punish standing in range. The raccoon's 28 damage ends a fight in four hits.

## Playtest 3: one of each, no healing

| After | Fight length | HP left | Total EXP |
|---|---|---|---|
| Bamboo | 0.51 s | 92 | 20 |
| Squid | 1.52 s | 60 | 65 |
| Spirit | 0.53 s | 48 | 100 |
| Raccoon | 1.22 s | 0 (game over) | 100 |

Three ordinary kills produce exactly 100 EXP, which is the first upgrade cost. The wounded player then loses to the raccoon. Healing between fights, or spending that 100 EXP on health or attack, is the intended choice. A full-health sword fight against the raccoon is still winnable (playtest 1).

## Why these numbers

| Value | Choice |
|---|---|
| Health 100, rising by 20 to 300 | A new player survives a few mistakes. Upgrades matter before the ceiling. |
| Energy 60, +1% of maximum per second | Flame costs 20 and heal costs 10, so a player can cast several times and then has to wait. Empty energy takes about 100 s to refill. |
| Attack 10 to 20, step 2 | Each upgrade adds two damage to every weapon. The sword goes from 25 to 35 at the cap. |
| Magic 4 to 10 | Added to flame damage (8) and heal strength (20). A starting heal restores 24, capped at the current maximum. |
| Speed 300 to 420 px/s | The opening speed matches Phase 1. Upgrades are a small edge, not a new moveset. |
| Upgrade cost starts at 100 and grows by ×1.4 | One raccoon, or bamboo + squid + spirit, buys the first upgrade. Later purchases take more than one kill. |
| Bamboo: 40 HP, 90 px/s, radius 52, notice 260, 8 damage | Common and weak. The nearest bamboo is 362 px from spawn, so notice 260 does not aggro at the start. |
| Squid: 80 HP, 140 px/s, radius 78, 16 damage | The normal melee fight, about three times the bamboo. |
| Spirit: 36 HP, 210 px/s, notice 460, 12 damage | Fragile and fast, with the longest sight line. The nearest spirit is 773 px away, so it still does not see the spawn. |
| Raccoon: 220 HP, 70 px/s, radius 120, 28 damage, 120 EXP | Slow, heavy, and worth a full upgrade by itself. Knockback speed is only 90 px/s, so it barely slides. |
| Invincibility 500 ms (player) and 300 ms (enemy) | One swing or one monster attack lands once. Flame tiles share that window, so a spell does not melt a target. |
| Knockback lasts 200 ms | Long enough to separate the sprites, short enough that a chasing monster comes back. Bamboo and spirit were slowed to 180 and 160 px/s of knockback so a follow-up swing still reaches them. |
