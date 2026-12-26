# The player ships

There are seven to fly ([picture](../screens/player-ships.png)). For now all of them stay.

## Open

- [ ] Fly each of them (pause menu, SHIP, then RESTART) and see whether they are all worth keeping. If one goes: take it out of `PLAYER_SHIPS`, delete its
  folder and what draws it (`tools/planes.py`, `tools/talon.py`, `tools/gen_sprites.py`), and retake `docs/screens/player-ships.png` and `docs/screens/parts.png`.
  The Classic is also the ship a new game starts with (`ship` in `main.gd`) and the one in all mechanic pictures (`me()` in `tools/mechanic_sketches.py`).

## Ideas, not decided

- All seven fly, shoot and shield the same. They could differ: a Jumbo with a thicker hull but slow, a Biplane that turns quickly, a Seaplane that heals on the ocean.
- A ship to choose before a new game instead of only in the pause menu.
