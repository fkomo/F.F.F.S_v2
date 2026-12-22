# New enemies: five ideas

Nothing here is built. Each idea does something none of the ten enemies in play does
([`enemy-design.md`](../enemy-design.md)). `tools/enemy_sketches.py` draws the sheets.

| Idea | What is new | Needs moving parts | Work |
|---|---|---|---|
| **Mender** | regrows lost pixels on other ships | no (arms can stay still) | small |
| **Urchin** | shoots off its own parts, and regrows them | no | small to medium |
| **Hive** | launches small ships | no | medium |
| **Maw** | opens and shuts; a beam instead of shots | yes, two jaws | medium to large |
| **Serpent** | one enemy made of several bodies | yes, but each link is a body of its own | large |

All numbers below are first guesses to tune in play.

## Mender

![Mender](sketches/enemy_mender.png)

- Unarmed. Its beam regrows the nearest damaged ship within 150 px at about 40 px/s, lost guns and wings included.
- **Salvage** (later, optional): catches a torn-off part before it falls and brings it back. The part can be shot in its claws.
- **Beat it**: shoot it first; its arms hang on thin elbows, and without claws it can't mend. Cockpit critical.
- **Uses**: `regrow()` in `destructible.gd` does this for the player already; the beam can be drawn like the Lantern's links.
- **Watch out**: a mended ship must not outlast the player's fire. It can't mend armor, blown tanks or another Mender.

## Urchin

![Urchin](sketches/enemy_urchin.png)

- Spins. Every volley flings the spines on the player's side as real pieces: slower than a shot, but each cuts a deep hole.
  They hole other enemies too.
- A flung spine grows back in 6 s; one shot off by the player doesn't.
- **Beat it**: make it shoot, then hit the bare eye (critical). Cutting spines off disarms it.
- **Uses**: `spin`, thrown pieces (`flying`, which already hole ships), `regrow()`. The hub carries the lift.

## Hive

![Hive](sketches/enemy_hive.png)

- Slow and unarmed itself. Six cells, each with a wasp; it launches one every 3 s. A wasp is about 24 px, quick, with one gun
  and no shield.
- **Beat it**: a cell with a wasp in it is a tank: one hit blows the cell off. An empty cell is only hull. The cells
  carry the lift. Core critical.
- **Uses**: tanks, `spawn_enemy`. The wasp is a second, tiny ship file.
- **Watch out**: wasps shouldn't drop crates, and a wave must count as over only when they are gone too. The sprite needs an
  empty look under each wasp.

## Maw

![Maw](sketches/enemy_maw.png)

- Shut, its plated jaws cover the throat. A thin line shows for 1 s where the beam will go, then it opens and the beam burns for
  1.5 s, sweeping slowly after the player.
- **Beat it**: leave the line and shoot down the throat (a tank) while it is open, or cut a jaw off at its hinge.
- **Uses**: `face`, the Laser's ray (`_ray`) turned on the player.
- **Watch out**: the jaws turn while the rest stays still, which one pixel grid can't do: they need to be bodies of their own
  that follow the ship. More than 35 % plates breaks the armor cap.

## Serpent

![Serpent](sketches/enemy_serpent.png)

- Seven links: head, guns, plates, a tank, a tail. Each follows the head's path, so the body winds across the screen.
- **Beat it**: blow a link and it breaks in two. The front flies on; the rear dives at the player like a kamikaze. The head is
  critical: without it every link goes down.
- **Uses**: `prey` for the dive, tanks for the cut. Every link is a small ship of its own.
- **Watch out**: links must not push each other apart (`_separate`), count as one kill and one health bar, and stay on screen.
  Longer, it would make a boss for one of the stages ([`bosses.md`](bosses.md)).

## Steps
- [x] Sketches of the five.
- [ ] Pick which to build, and in which order.
- [ ] Build them one by one with the checklist in `enemy-design.md` section 15.
