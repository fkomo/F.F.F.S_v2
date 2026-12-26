# Which player ships stay

There are seven to fly ([picture](../screens/player-ships.png)): the Classic and the Talon, and five new designs to choose from, the Warbird, the Biplane, the
Jumbo, the Seaplane and the Shuttle. The new ones may replace the first two.

## Steps

- [ ] Fly each of them (pause menu, SHIP, then RESTART) and pick the ones that stay.
- [ ] If the Classic goes: it is also the ship a new game starts with (`ship` in `main.gd`), the one in all mechanic pictures (`me()` in
  `tools/mechanic_sketches.py`) and in most of `docs/screens/`.
- [ ] Take the others out of `PLAYER_SHIPS`, delete their folders and what draws them (`tools/planes.py`, `tools/talon.py`, `tools/gen_sprites.py`), and retake
  `docs/screens/player-ships.png` and `docs/screens/parts.png`.

## Ideas, not decided

- All seven fly, shoot and shield the same. They could differ: a Jumbo with a thicker hull but slow, a Biplane that turns quickly, a Seaplane that heals on the ocean.
- A ship to choose before a new game instead of only in the pause menu.
