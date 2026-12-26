# The side-dash and the ram boost: switched off

Both moves are built and tested, but taken out of the game for now: `MOVES` in `main.gd` is false, so A, D and E do nothing. What they
do is in [`weapon-design.md`](../weapon-design.md) section 13.

## Open

- [ ] Decide: bring them back, change them, or drop them for good.

## To bring them back

- `MOVES := true` in `main.gd`. The DASH bar under the status frame then shows by itself while the dash cools down.
- The keys in `HELP` in `menu.gd`: `["A|D", "DASH LEFT / RIGHT"]` and `["E", "RAM BOOST"]`. They take one more row, so `BOX` gets 15 px taller.
- The test in `tests/test_weapons.gd` that says the three keys do nothing.
- Documents: `README.md` (controls), `game-design.md` section 2 (two rows in the table), `weapon-design.md` section 13, `ui-design.md` section 5 (DASH under
  "Running down") and section 8 (size of the menu).

## To drop them

- `dash` and `charge` in `player.gd` with their tests, the keys and the DASH bar in `main.gd`. `RAM_POWER` stays: an invulnerable ship uses it.
- `side-dash.png` and `ram-boost.png` in `docs/mechanics/` with their entries in `tools/mechanic_sketches.py`, and `weapon-design.md` section 13.
- This file.
