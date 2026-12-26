# Documentation index

Which document to read before a change, and which to update after it.

| Document | Covers |
|---|---|
| [`README.md`](../README.md) | the game for players: how it is played, controls, core mechanics. No technical detail |
| [`technical.md`](technical.md) | running, tests, generators, code structure |
| [`game-design.md`](game-design.md) | every mechanic in the game with its picture; the stages; the loops of a run; lives; new-mechanic checklist |
| [`story-design.md`](story-design.md) | the story: what happens, who speaks, the scenes between the stages, their pictures; how to change or add one |
| [`enemy-design.md`](enemy-design.md) | how ships take damage, fly, explode and shield; enemies and the boss; new-enemy checklist |
| [`weapon-design.md`](weapon-design.md) | the weapons in the game, how shots meet shields / plates / hull, enemy fire, moves, power-ups, repair; new-weapon checklist |
| [`ui-design.md`](ui-design.md) | HUD, pause menu, the choice after a boss, cheat-wheel and story screens: style rules, colours, layout, states; UI checklist |
| [`enemies/README.md`](../enemies/README.md) | file format of a ship (sprite, part mask, json) |

These hold the design rules and describe the game **as it is now**. Everything new or not built yet is in
[`docs/todo/`](todo/), and only there; list the folder to see what it has: the plans, their pictures (`sketches/`) and the scripts that draw
them (`tools/`). So whatever lies outside it is in the game, or marked as deprecated ([`technical.md`](technical.md) section 4).

## What to read and what to update

Read the documents in the row before starting. After the change, check the same ones against the code.

| Changing | Documents |
|---|---|
| A mechanic added, changed or dropped | `game-design.md`, `docs/mechanics/`, and the document that has its details |
| Damage, joints, tanks, plates, shields (`destructible.gd`) | `enemy-design.md`, `weapon-design.md`, `technical.md` section 3 |
| An enemy, the boss, waves or spawning | `enemy-design.md`, `enemies/README.md` |
| A weapon, ammo, heat, crates or enemy fire | `weapon-design.md`, `ui-design.md` for the HUD part |
| Moves, power-ups, repair, scrap | `weapon-design.md` sections 13 to 15, `README.md` |
| The choice after a boss (`reward.gd`) | `weapon-design.md` section 15, `ui-design.md` section 8, `docs/screens/reward.png`, `README.md` |
| HUD, menu, fonts, icons or colours (`pixui.gd`, `icons/`, `tools/gen_icons.py`, `menu.gd`, `cheat.gd`, `reward.gd`) | `ui-design.md`, `docs/screens/` |
| Controls | `README.md`, `ui-design.md` section 8, `weapon-design.md` sections 4 and 13, `HELP` in `menu.gd` |
| The player ships (`player.gd`, `player/`) | `README.md`, `weapon-design.md` sections 5, 8 and 13, `enemies/README.md`, `docs/screens/player-ships.png` |
| The ship file format | `enemies/README.md`, `enemy-design.md` |
| Terrain, effects, crashes or debris | `technical.md` section 3, `enemy-design.md` sections 4, 9 and 10 |
| A stage, its background or rules (`stages/`), asteroids | `game-design.md` section 3, `enemy-design.md` sections 4, 9 to 11 and 13, `technical.md` section 3, `README.md`, `docs/screens/stages.png`, `docs/screens/alternate-bosses.png` |
| What a loop changes (`stages/loops.gd`), refits, escorts | `game-design.md` section 4, `enemy-design.md` sections 8 and 13, `README.md` |
| Lives, what a defeat or a restart costs | `game-design.md` section 5, `weapon-design.md` section 4, `ui-design.md` sections 5, 7 and 8, `README.md` |
| The story: text, speakers, pictures, how it plays (`story.gd`, `story/`) | `story-design.md`, `ui-design.md` section 8, `docs/screens/story.png`, `README.md` for the controls |
| Sounds | `weapon-design.md` sections 9 and 10, `technical.md` |
| Tools, tests, commands or files added, moved, removed or deprecated | `technical.md` |
| Anything a player would notice | also `README.md` |
| Something planned in `docs/todo/` | its document there: tick the step |
| A new plan or idea, nothing built | only `docs/todo/`, with its sketches and the scripts that draw them |
| A document added, renamed or removed outside `docs/todo/` | this index |

## Keeping documents true

After every change, before calling it done:

1. Find the row above and re-read those documents where they touch the change.
2. Search all `.md` files for every name and number you changed or removed: constants, functions,
   files, keys, weapon names.
3. Fix what is no longer true in the same change. Delete what describes something that is gone.
4. Check the comments at the top of the scripts you changed.
5. If the game looks different, retake the affected pictures in `docs/screens/`.

Plans, ideas and open questions belong in `docs/todo/` only; add a file there if none fits. The same goes for what is made for them:
pictures into `docs/todo/sketches/`, scripts into `docs/todo/tools/`. Once something is
built, tick its step there, describe it in the design documents, and move out of `docs/todo/` what the game or its documents use now.
Delete a plan when all of it is built.
Pictures in `docs/todo/sketches/` are concept art, old and new, and don't have to match the game. `docs/weapons/` holds the
sketch every weapon must have (`weapon-design.md` section 10); don't delete one while its weapon exists.
`docs/mechanics/` does the same for mechanics (`game-design.md` section 1).
