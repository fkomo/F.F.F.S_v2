# The player ships: three, chosen at the start

**Goal:** a new game begins with a choice of three ships. The one picked is flown for the whole run, and nothing changes it on the way.

**Now:** there are seven ([picture](../screens/player-ships.png)). They all fly, shoot and shield the same, and the pause menu switches them (SHIP, then
RESTART). All seven stay until the three are picked.

## Decided

- Three ships, no more.
- The choice comes at the start of the game, not in the pause menu.
- No other ship during a run: a new life, the next stage and the next loop all keep it.
- After GAME OVER the choice comes again, with the last ship already selected.
- Another STAGE or LOOP picked in the pause menu (for testing) begins a new run with the same ship, without a choice.

## Open questions

- **Which three?** Fly all seven first.
- **Do they differ, and in what?** Maybe in properties, starting weapons or more. A first proposal, to try out and not decided:

  | Role | Candidates | Better | Worse | Starting weapons |
  |---|---|---|---|---|
  | All-rounder | Classic, Talon, Warbird | nothing | nothing | Gun, Rocket (as now) |
  | Quick | Biplane, Talon | faster, shield recharges sooner | weaker shield | Gun, Arc |
  | Heavy | Jumbo, Shuttle, Seaplane | stronger shield, regrows faster | slower, a bigger target | Flamer, Flak |


## Steps

- [ ] Fly each of the seven and pick three.
- [ ] Decide what sets them apart, if anything.
- [ ] Give each ship its own values. Today they are shared: speed and shield are constants in `player.gd` (`MAX_SPEED`, `SHIELD_MAX`, `SHIELD_DELAY`,
  `SHIELD_REGEN`, `HEAL_RATE`), the starting weapons are the defaults of `slots` and `ammo` in `main.gd`. `PLAYER_SHIPS` could hold them next to the path.
  The HUD and the tests read `SHIELD_MAX` too.
- [ ] A sketch of the choice, then the screen: three ships side by side with picture, name, what sets each apart and its starting weapons. Mouse and
  keyboard, in the style of the cards after a boss (`reward.gd`). It comes before the title and the first scene of the story.
- [ ] Take SHIP out of the pause menu (`menu.gd`: `ITEMS`, the `..._ROW` indexes, `_draw_ship`, `_step_ship`, the NEW SHIP AFTER RESTART notice, the size of
  `BOX`) and `flown` out of `main.gd`.
- [ ] Take out the four ships not picked: their entries in `PLAYER_SHIPS`, their folders and what draws them (`tools/planes.py`, `tools/talon.py`,
  `tools/gen_sprites.py`). If the Classic goes: a new game starts with it (`ship` in `main.gd`), other ships copy the order of its parts
  (`player/player.json`), and it is in all mechanic pictures (`me()` in `tools/mechanic_sketches.py`) and boss sketches (`tools/stage_boss_sketches.py`).
- [ ] Tests: the choice begins a run with the right ship, values and weapons; a defeat, a new stage, a new loop and another STAGE or LOOP from the
  pause menu keep the ship; GAME OVER brings the choice back with the last ship selected. The one in
  `tests/test_weapons.gd` that steps through SHIP goes.
- [ ] Play a loop with each ship: is each worth picking, and none clearly the best?
- [ ] Documents: `README.md`, `game-design.md` (a mechanic with its picture, section 5), `weapon-design.md` section 4, `ui-design.md` section 8,
  `story-design.md` (how a run starts), `technical.md`, `enemies/README.md`, and in `docs/screens/` `player-ships.png`, `parts.png` and a picture of the
  choice. Then delete this file.
