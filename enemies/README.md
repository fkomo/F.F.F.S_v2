# Enemy format

Each enemy is a folder with three files:

- `sprite.png` – what you see. Transparent pixels are empty space. Nose points down.
- `parts.png` – same size. Paint every visible pixel with a flat colour that says which part it belongs to.
- `<name>.json` – the skeleton: one entry per part with its mask `color` and `parent`.
  The **first** part is the core (no parent); when most of it is shot away the enemy dies.
  A part tears off (with its children) when its joint to the parent is shot through.
  Optional per part: `lift` / `thrust` (share of flight), `explosive: r` (blows a hole of radius r
  when first hit), `critical: f` (the whole body dies when this part has less than f of its pixels
  left, e.g. the player's cockpit at 0.5; the core defaults to 0.45), `armor: n` (a plate: each
  pixel takes n hits, glances shots off, and is restyled as riveted steel; at most 35 % of the
  ship, never the core or a critical part), `field: r` (an emitter: feeds the shields of the ships
  within r px of it), `glass: [x, y]` (a mirror facing that way in the sprite: rounds and lasers glance off that side), `cargo: "ammo"` or `"prize"` (a container: cut off intact, it becomes a crate).
  Optional for the whole ship: `hull: n` (1 to 3, default 1): every plain hull pixel takes n hits,
  the first ones only dent and blacken it. For bosses; plates stay far tougher. In later loops of a run every ship's hull takes more
  (`stages/loops.gd`).
  `spin: [lo, hi]`: it turns all the time as it flies, at a speed from lo to hi rad/s, and every few seconds turns the
  other way at a new speed (a single number: always that speed). It fires at the player whatever way it faces.
  `face: true`: it turns slowly to point its front at the player, and fires only straight ahead, along its front.
  `front: [x, y]`: which way its front points in the sprite (default `[0, 1]`, the nose at the bottom); it faces, dives
  and fires that way. The Skew's is `[-1, 0]`, its armoured blade on the left.
  `pivot: [x, y]`: the point of the sprite a body that belongs to a ship is pinned by and turns about (default: the middle; it may lie
  outside the sprite). The bodies of a boss have the middle of the boss, or the point they turn round.
  `mirror: true`: half of these ships come x-mirrored (sprite, mask, guns and front flipped left for right).

Design rules for every mechanic (tanks, plates, shields, joints, flight, guns): `docs/enemy-design.md`.

Mask colours must be exact (no anti-aliasing), so draw the mask with a pencil tool.
Then add the json path to `ENEMY_TYPES` in `main.gd`.

The player ships (`player/` and the folders in it, listed in `PLAYER_SHIPS` in `main.gd`) use the same format with the nose up, plus `"guns": [[x, y], ...]` (sprite pixels; the
first is the nose gun the laser fires from), `"tail": [x, y]`, the muzzle its rear weapons use, and optionally `"props": [[x, y, r], ...]`: propellers that turn
at these points, `r` px to each side. A ship with propellers has no engine fire; one is gone while the pixel under its hub is, and all of them are while no engine is left. Enemies use `guns` too. A gun stops once over half of the pixels in the 3x3 around it are destroyed (shot away or gone with its part), so put the point on solid barrel pixels.

`tools/gen_ships.py` generates the enemies (War Halo, Warden, Kite, Lantern, Liner, Triskel, Rift, Eclipse, Skew, Prism, Urchin, Hive, Maw, Serpent, Lancer, Wraith, Lodestone, Facet, Gemini, Colony, and the deprecated Hammer and Strider) with the hard-surface renderer in `tools/hs.py`; `tools/gen_sprites.py` the Classic player ship and the plane only the tests use, `tools/talon.py` the Talon, `tools/planes.py` the other player ships, `tools/gen_boss.py` the Crescent boss, `tools/gen_warships.py` the other stage bosses and `tools/gen_alternates.py` the alternate ones. Edit the
script and run it again (it overwrites the folder), or paint the PNGs by hand and stop using the generator.

**A new player ship**: 64 x 64 with the nose up. Its first seven parts are those of `player/player.json` in the same order (hull, both wings, both engines, cockpit,
reactor), more may follow. The two wings share the lift and the engines the thrust, so that each adds up to 1. An engine may hang on a wing instead of the hull;
then it must not cut the wing in two, or the outer half has nothing to hold on to. One gun in the nose and one in each wing, in that order, since the weapons
count on it. Draw it in `tools/planes.py`, add it to `PLAYER_SHIPS`, reimport, run the tests (`test_player.gd` takes every ship apart), and add it to
`docs/screens/player-ships.png` and `docs/screens/parts.png`.

A folder can hold more bodies that go with its ship: `<body>.json`, `<body>.png` and `<body>_parts.png` in the same format
(the Hive's `wasp`, the Maw's `jaw`, the Serpent's `gun`, `plate`, `tank` and `tail` links, the Cyclone's `blade`, `rear`, `eye` and `shutter`, and the bodies of the bosses after it). Pixels in a glow colour of
`tools/hs.py` pulse with light in the game.
After changing PNGs, reimport: `docs/technical.md` section 2.
