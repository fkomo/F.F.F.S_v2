# Ships to build

The ships **picked** to go into the game, in building order. **None is built yet.** The enemies
were chosen from the designs in [`enemy-ideas.md`](enemy-ideas.md).

## 1. Talon (player ship)

![Talon](sketches/talon.png)

A violet flying wing, 64 x 64 px like today's ship, with the engines buried in the wing roots. It has the same
parts as `player/player.json` (hull, two wings, two engines, cockpit, reactor), so it can fly in its place.
**Decided:** it is a second ship the player can choose; today's ship stays.
Source: `tools/talon.py`.

- [ ] **Decide** where the player chooses. Proposed: a `SHIP` row in the pause menu (`menu.gd`), switched with
      Left/Right like the volume; the new ship flies after a restart
- [ ] Add its `"tail"` point, which the Tailgun, Mines and Wire fire from (`talon.py` doesn't write one)
- [ ] Export it with `python tools/talon.py <folder>` and reimport
- [ ] Load the chosen ship in `main.gd` (today `PLAYER_DEF` is the only one) and keep the choice over a restart, which
      reloads the scene
- [ ] Cover it in `tests/test_player.gd`, then run all three test suites
- [ ] Update the documents named in the [index](../index.md) for the player ship

## 2. Lantern (enemy, shield bearer)

![Shield bearers, the Lantern in the middle](sketches/enemies_bearers.png)

A big cyan orb in an armored cage (26 % plates, two light guns). Its field covers every ship around it. Shoot into
the open mouth from below: with the orb destroyed or cut off, the field is gone and the whole group is open.
This is the shield carrier W1 in [`mechanics-ideas.md`](mechanics-ideas.md). Source: `lantern()` in
`tools/enemy_sketches.py`.

**Decided:**

- The field is one shared shield with its own strength that stops shots from outside. The ships inside keep their own
  weaker shields, so breaking the field still leaves a fight.
- Losing the orb only ends the field. The Lantern itself has to be destroyed like any other ship: it dies with its
  yoke or falls with its arms.

- [ ] Set the field's strength, recharge and reach
- [ ] Redraw the [shield carrier picture](../mechanics/shield-carrier.png) with the Lantern (it shows a Warden)
- [ ] Build the field over other ships: today a shield only hugs its own ship
- [ ] Move `lantern()` to `tools/gen_ships.py`, generate, reimport, add it to `ENEMY_TYPES` in `main.gd`
- [ ] Let the damage test and [`enemy-design.md`](../enemy-design.md) section 8 accept two guns (today at least 4)
- [ ] Test the field: it protects an escort, and ends with the orb while the Lantern flies on. Then run all three test suites
- [ ] Update the documents named in the [index](../index.md) for an enemy and for a new mechanic

## 3. Alien fighters

![Alien fighters](sketches/enemies_fighters.png)

Five of the six (not the Monolith), each a function in `tools/enemy_sketches.py`. How each one plays is in
[`enemy-ideas.md`](enemy-ideas.md) section 2.

- [ ] **Triskel**: also needs to spin as it flies (new in `enemy.gd`, which turns a ship only to bank it)
- [ ] **Rift**
- [ ] **Eclipse**
- [ ] **Skew**
- [ ] **Prism**

For each: move it to `tools/gen_ships.py`, generate, reimport, add it to `ENEMY_TYPES` in `main.gd`, run the three
test suites, and update the documents named in the [index](../index.md) for an enemy.

**Watch out:** Eclipse, Skew and Prism have a single tank, and a ship whose last tank blows always goes down. So the
tank is a one-hit kill once the shield is gone. If that is too easy in play, make it a plain part.

## 4. Liner (cargo ship)

![Plain Liner, the dark one in the middle](sketches/enemies_cargo_liner.png)

The **dark** version (I2b): seven hex cells, about 60 px, half the size of a normal enemy. Four dark containers outside
and one in the middle, engine behind, bow window in front (critical). No guns, 10 % plates. It flies on with one
outer container gone; losing two brings it down. Source: `liner_dark()` in `tools/enemy_sketches.py`.

This is the cargo ship W3 in [`mechanics-ideas.md`](mechanics-ideas.md): harmless, and a container cut off intact is
yours.

**Decided:**

- A container that comes off with at least 70 % of its pixels left counts as intact and becomes a crate to collect.
- The four outer containers hold ammo. The middle one, the hardest to take, holds a weapon or a tier upgrade.

- [ ] Redraw the [cargo ship picture](../mechanics/cargo-ship.png) with the Liner (it shows a Hammer)
- [ ] Build the drop: a container that comes off intact becomes a crate to collect, today it is only debris
- [ ] Move `liner_dark()` to `tools/gen_ships.py`, generate, reimport, add it to `ENEMY_TYPES` in `main.gd`
- [ ] Let the damage test and [`enemy-design.md`](../enemy-design.md) section 8 accept a ship without guns
- [ ] Test the drop: an intact container gives a crate, a shot-up one doesn't. Then run all three test suites
- [ ] Update the documents named in the [index](../index.md) for an enemy and for a new mechanic
