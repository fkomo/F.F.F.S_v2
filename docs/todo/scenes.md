# Scenes (backgrounds / levels)

Today there is one ground: `terrain.gdshader`, endless Earth-like land seen from low altitude. The
plan is several scenes, each a full-screen background with its own shader, palette and rules for what
happens on it (shadows, crashes, debris). Nothing below is built.

Sketches are in `sketches/scene_*.png`, at game resolution (960x540 shown at 2x), light from the top-left
like the current ground, with real ship sprites on top to judge how well the action reads.

## Scenes

### 1. Above the clouds: `sketches/scene_clouds.png`
- Higher altitude: the current terrain at about a third of the size under light blue haze, mostly
  visible between smallish clouds.
- Clouds: soft masses of moderate size, four dithered tones (shadowed blue-grey up to white), lit on
  the top-left faces; each cloud's shadow falls on the ground below. Faint high cirrus streaks along
  the flight direction.
- Ships cast their shadow on the cloud tops, close under them and bluish, not on the ground.
- Crashes: whatever falls sinks into the clouds and vanishes (a puff of cloud), no crash site.

### 2. Space: `sketches/scene_space.png`
- Black into very dark purple nebula with magenta hot spots, banded with ordered dither instead of
  smooth gradients; faint dust lanes.
- Stars in three layers (dim specks, bright pixels, a few crosses), tinted blue / white / warm;
  they could scroll at different speeds for parallax.
- No planet: it pulled the eye from the action.
- Asteroids: a far belt of specks and a few big lumpy rocks, background only for now.
- No ground: no ship shadows, debris drifts and fades instead of falling and crashing.

### 3. Alien city: `sketches/scene_alien_city.png`
- Highly urbanised but organic: curved blocks of uneven size (Voronoi on warped coordinates),
  separated by dark streets; inside each block, rectangular buildings on a straight grid turned its
  own way, flat roofs of different heights with cast shadows.
- Little detail on purpose, so ships read: two muted slate-violet roof tones, no surface patterns,
  only a few beacons and glowing wells. Taller in the dense core.
- Patches of dark teal alien growth with rare glowing specks fill gaps and the fringe.
- One winding canal of cyan light is the only strong colour.
- Crashes leave burning holes in roofs.

### 4. Alien wastes (outskirts): `sketches/scene_alien_wastes.png`
- Nothing like the Earth ground: no elevation map, no water. Reddish, uninhabitable.
- Cracked crust: plates of crimson, maroon and rust split by dark cracks; violet light seeps from
  some cracks.
- Rose sand seas with long curving wind ridges, drifting over the crust edges.
- Black glass flows, violet-black with glints.
- Terraced ring formations with a dark glowing core: alien, natural or not.
- Pale bone ridges winding across, casting shadows.
- Outskirts: a couple of lonely outposts with dim red lights.
- Ship shadows tinted dark red.

## Open questions
- Scene order and length: one scene per N waves, or a sequence (Earth -> clouds -> space -> alien
  wastes -> alien city -> boss)? Transitions: climb through clouds, fade to space, descend.
- Do enemies and the boss change per scene (alien city defenders), or only the background?
- Asteroids as hazards that take per-pixel damage like ships?
- Does the city get destructible buildings like the Earth ones?
- What `terrain.gd` (crash kind under a point) needs to know per scene.

## Steps
- [x] Sketches of the four scenes.
- [ ] Decide order, transitions and per-scene rules above.
- [ ] Scene switch in `main.gd`: one ground rect, the shader swapped per scene.
- [ ] Shaders: clouds, space, alien city, alien wastes, each with its `terrain.gd` counterpart.
- [ ] Per-scene shadows, crashes and debris.
- [ ] Docs: `technical.md` section 3, `game-design.md`, `README.md`, new pictures in `docs/screens/`.
