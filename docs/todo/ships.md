# Ships to build

The ships **picked** to go into the game, in building order. **None is built yet.** Designs still to choose
from are in [`enemy-ideas.md`](enemy-ideas.md); a picked one gets a line here and is ticked off there.

## 1. Talon (player ship)

![Talon](sketches/talon.png)

A violet flying wing, 64 x 64 px like today's ship, with the engines buried in the wing roots. It has the same
parts as `player/player.json` (hull, two wings, two engines, cockpit, reactor), so it can fly in its place.
Source: `tools/talon.py`.

- [ ] **Decide** how it comes into the game: a second ship to choose, or a replacement for today's. If a choice, where
      the player makes it
- [ ] Add its `"tail"` point, which the Tailgun, Mines and Wire fire from (`talon.py` doesn't write one)
- [ ] Export it with `python tools/talon.py <folder>` and reimport
- [ ] Load it in `main.gd` (today `PLAYER_DEF` is the only player ship)
- [ ] Cover it in `tests/test_player.gd`, then run all three test suites
- [ ] Update the documents named in the [index](../index.md) for the player ship

## 2. Next

- [ ] Add the enemies picked from [`enemy-ideas.md`](enemy-ideas.md)
