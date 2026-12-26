# The player ships: three, chosen at the start

**Goal:** a new game begins with a choice of three ships. The one picked is flown for the whole run, and nothing changes it on the way.

**Now:** there are seven ([picture](../screens/player-ships.png)). They all fly, shoot and shield the same, and the pause menu switches them (SHIP, then
RESTART). All seven stay until the three are picked. Four more are only sketched (below).

## Decided

- Three ships, no more.
- The choice comes at the start of the game, not in the pause menu.
- No other ship during a run: a new life, the next stage and the next loop all keep it.
- After GAME OVER the choice comes again, with the last ship already selected.
- Another STAGE or LOOP picked in the pause menu (for testing) begins a new run with the same ship, without a choice.

## Open questions

- **Which three?** Fly them first.
- **Do they differ, and in what?** Maybe in properties, starting weapons or more. A first proposal, to try out and not decided:

  | Role | Candidates | Better | Worse | Starting weapons |
  |---|---|---|---|---|
  | All-rounder | Classic, Talon, Warbird, *Forktail* | nothing | nothing | Gun, Rocket (as now) |
  | Quick | Biplane, Talon, *Racer*, *Swift* | faster, shield recharges sooner | weaker shield | Gun, Arc |
  | Heavy | Jumbo, Shuttle, Seaplane, *Warthog* | stronger shield, regrows faster | slower, a bigger target | Flamer, Flak |

  *In italics*: the new ones, not in the game.

![All eleven by role, at the size they have in the game](sketches/ships_by_role.png)

## Four new ships

![Forktail, Racer, Swift and Warthog, with their parts and with a wing lost](sketches/ships_new.png)

| Ship | Role | What it is | How it breaks |
|---|---|---|---|
| Forktail | all-rounder | twin-boom propeller fighter in bare metal, the pilot in a pod between the engines | a lost wing takes its engine, its boom and half of the tail along |
| Racer | quick | fat radial engine, stubby wings, the pilot in front of the fin | the smallest of all (1082 px, the others 1373 to 1901): little to hit, and little to lose |
| Swift | quick | jet with its wings swept forward and a small pair in front of them | both engines lie side by side in the tail, so one hit there can cost both |
| Warthog | heavy | flying tank: a big gun in the nose, pylons under wide wings, a shark's mouth | its engines sit on the hull, so it keeps them when a wing goes. With the Seaplane the biggest target |

- `tools/player_ship_sketches.py` (in this folder) draws them. Each lies in `sketches/ships/<name>/` in the game's own format, with the same seven parts,
  three guns and tail muzzle as the others. In a trial copy of the game all four passed the player tests.
- **To fly one before deciding**: copy its folder to `player/`, add it to `PLAYER_SHIPS` in `main.gd` and reimport. It is then under SHIP in the pause menu.

## The choice

![Three cards side by side: Forktail, Swift and Warthog](sketches/ship_choice.png)

Drawn with the game's UI kit by `tools/ship_choice_sketch.gd` (in this folder; how to run it with three other ships is at its top). The three ships, the
bars and the texts are examples.

- A dark band over the sea of the first stage, like the choice after a boss, but with bigger cards (236 x 366) and no clock: nobody is waiting.
- **A card**, from the top: the ship at 2x, its name, what it is like in one or two rows, bars for SPEED, SHIELD and RECHARGE, the two weapons it starts
  with and the mouse button each fires on, and the button TAKE OFF. Each role has its colour.
- **The picked one** rises, gets yellow brackets, its engines run and its button lights up. At the first start that is the all-rounder, after GAME OVER the last ship.
- **Mouse**: point and click. **Keyboard**: Left / Right and Enter.

## Steps

- [x] Sketch more ships to pick from: one all-rounder, two quick ones, a heavy one.
- [x] Sketch the choice.
- [ ] Fly each of the seven, and of the new ones those you like, and pick three.
- [ ] A new one that is picked moves out of this folder: its function to `tools/planes.py` (into `PLANES`), its paint to `RAMPS` in `tools/hs.py`, its
  sprites to `player/<name>/`, itself into `PLAYER_SHIPS`.
- [ ] Decide what sets them apart, if anything.
- [ ] Give each ship its own values. Today they are shared: speed and shield are constants in `player.gd` (`MAX_SPEED`, `SHIELD_MAX`, `SHIELD_DELAY`,
  `SHIELD_REGEN`, `HEAL_RATE`), the starting weapons are the defaults of `slots` and `ammo` in `main.gd`. `PLAYER_SHIPS` could hold them next to the path.
  The HUD and the tests read `SHIELD_MAX` too.
- [ ] Build the choice as sketched. It comes before the title and the first scene of the story. `reward.gd` has most of what it needs: the band, the cards, the pointer.
- [ ] Take SHIP out of the pause menu (`menu.gd`: `ITEMS`, the `..._ROW` indexes, `_draw_ship`, `_step_ship`, the NEW SHIP AFTER RESTART notice, the size of
  `BOX`) and `flown` out of `main.gd`.
- [ ] Take out the ships in the game that were not picked: their entries in `PLAYER_SHIPS`, their folders and what draws them (`tools/planes.py`, `tools/talon.py`,
  `tools/gen_sprites.py`). If the Classic goes: a new game starts with it (`ship` in `main.gd`), other ships copy the order of its parts
  (`player/player.json`), and it is in all mechanic pictures (`me()` in `tools/mechanic_sketches.py`) and boss sketches (`tools/stage_boss_sketches.py`).
- [ ] Tests: the choice begins a run with the right ship, values and weapons; a defeat, a new stage, a new loop and another STAGE or LOOP from the
  pause menu keep the ship; GAME OVER brings the choice back with the last ship selected. The one in
  `tests/test_weapons.gd` that steps through SHIP goes.
- [ ] Play a loop with each ship: is each worth picking, and none clearly the best?
- [ ] Documents: `README.md`, `game-design.md` (a mechanic with its picture, section 5), `weapon-design.md` section 4, `ui-design.md` section 8,
  `story-design.md` (how a run starts), `technical.md`, `enemies/README.md`, and in `docs/screens/` `player-ships.png`, `parts.png` and a picture of the
  choice. Then delete this file, `ship*` in `sketches/`, and the two scripts in `tools/`.
