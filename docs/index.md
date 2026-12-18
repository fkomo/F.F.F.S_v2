# Documentation index

Which document to read before a change, and which to update after it.

| Document | Covers |
|---|---|
| [`README.md`](../README.md) | the game for players: how it is played, controls, core mechanics. No technical detail |
| [`technical.md`](technical.md) | running, tests, generators, code structure |
| [`enemy-design.md`](enemy-design.md) | how ships take damage, fly, explode and shield; enemies and the boss; new-enemy checklist |
| [`weapon-design.md`](weapon-design.md) | the weapons in the game, how shots meet shields / plates / hull, enemy fire; new-weapon checklist |
| [`weapon-arsenal.md`](weapon-arsenal.md) | the **plan** for more weapons, tiers and crates, with its step-by-step checklist |
| [`ui-design.md`](ui-design.md) | HUD and pause menu: style rules, colours, layout, states; UI checklist |
| [`enemies/README.md`](../enemies/README.md) | file format of a ship (sprite, part mask, json) |

## What to read and what to update

Read the documents in the row before starting. After the change, check the same ones against the code.

| Changing | Documents |
|---|---|
| Damage, joints, tanks, plates, shields (`destructible.gd`) | `enemy-design.md`, `weapon-design.md`, `technical.md` section 3 |
| An enemy, the boss, waves or spawning | `enemy-design.md`, `enemies/README.md` |
| A weapon, ammo, heat, crates or enemy fire | `weapon-design.md`, `weapon-arsenal.md` (tick its step), `ui-design.md` for the HUD part |
| HUD, menu, fonts, icons or colours (`pixui.gd`, `menu.gd`) | `ui-design.md`, `docs/screens/` |
| Controls | `README.md`, `ui-design.md` section 8, `weapon-design.md` section 4, `HELP` in `menu.gd` |
| The player ship (`player.gd`, `player/`) | `README.md`, `weapon-design.md` sections 5 and 8, `enemies/README.md` |
| The ship file format | `enemies/README.md`, `enemy-design.md` |
| Terrain, effects, crashes or debris | `technical.md` section 3, `enemy-design.md` sections 4, 9 and 10 |
| Sounds | `weapon-design.md` sections 9 and 10, `technical.md` |
| Tools, tests, commands or files added, moved or removed | `technical.md` |
| Anything a player would notice | also `README.md` |
| A document added, renamed or removed | this index |

## Keeping documents true

After every change, before calling it done:

1. Find the row above and re-read those documents where they touch the change.
2. Search all `.md` files for every name and number you changed or removed: constants, functions,
   files, keys, weapon names.
3. Fix what is no longer true in the same change. Delete what describes something that is gone.
4. Check the comments at the top of the scripts you changed.
5. If the game looks different, retake the affected pictures in `docs/screens/`.

Plans belong in `weapon-arsenal.md` only. Every other document describes the game as it is now.
Pictures in `docs/sketches/` are old concept art and don't have to match the game.
