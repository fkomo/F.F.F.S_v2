# Scenes (backgrounds / levels)

Today there is one ground: `terrain.gdshader`, endless Earth-like land seen from low altitude. The
plan is several scenes, each a full-screen background with its own shader, palette and rules for what
happens on it (shadows, crashes, debris). Nothing below is built.

Sketches are in `sketches/scene_*.png`, at game resolution (960x540 shown at 2x), light from the top-left
like the current ground, with real ship sprites on top to judge how well the action reads. The ocean's
dynamic sea state and the two transitions are strips of three screens: the top is what scrolls in next.

## Scenes

### 1. Above the clouds: `sketches/scene_clouds.png`
- Higher altitude: the current terrain at about a third of the size under light blue haze, mostly
  visible between smallish clouds.
- Clouds: soft masses of moderate size, four dithered tones (shadowed blue-grey up to white), lit on
  the top-left faces; each cloud's shadow falls on the ground below. Faint high cirrus streaks along
  the flight direction.
- Two cloud layers for a cloudier feel: a lower one of smaller, greyer, hazier clouds and an upper
  one of big bright clouds whose shadows fall on the lower layer and the ground.
- Parallax, three speeds: the terrain slowest (much slower than the Earth scene's ground, it is far
  below), the lower clouds faster, the upper clouds fastest.
- Some clouds are partly see-through: thin veils that show the terrain dimly through them.
- Rules: see "How each scene behaves" below.

### 2. Space: `sketches/scene_space.png`
- Black into very dark purple nebula with magenta hot spots, banded with ordered dither instead of
  smooth gradients; faint dust lanes.
- Stars in three layers (dim specks, bright pixels, a few crosses), tinted blue / white / warm;
  they could scroll at different speeds for parallax.
- No planet: it pulled the eye from the action.
- Asteroids: a far belt of specks in the background, and big lumpy rocks drifting through the
  action that take per-pixel damage like ships: shots chip them, and they break into smaller rocks
  and debris that fly off without friction.
- Rules: see "How each scene behaves" below.

### 3. Alien city: `sketches/scene_alien_city.png`
- Highly urbanised but organic: curved blocks of uneven size (Voronoi on warped coordinates),
  separated by dark streets; inside each block, rectangular buildings on a straight grid turned its
  own way, flat roofs of different heights with cast shadows.
- Destructible buildings, like the Earth ones: placed beside the streets as the city scrolls in,
  drawn on the crash-site layer, flattened by crashes.
- Little detail on purpose, so ships read: two muted slate-violet roof tones, no surface patterns,
  only a few beacons and glowing wells. Taller in the dense core.
- Patches of dark teal alien growth with rare glowing specks fill gaps and the fringe.
- One winding canal of cyan light is the only strong colour.
- Rules: the same as the Earth ground, buildings included.

### 4. Alien wastes (outskirts): `sketches/scene_alien_wastes.png`
- Nothing like the Earth ground: no elevation map, no water. Reddish, uninhabitable.
- Cracked crust: plates of crimson, maroon and rust split by dark cracks; violet light seeps from
  some cracks.
- Rose sand seas with long curving wind ridges, drifting over the crust edges.
- Black glass flows, violet-black with glints.
- Terraced ring formations with a dark glowing core: alien, natural or not.
- Pale bone ridges winding across, casting shadows.
- Outskirts: a couple of lonely outposts with dim red lights.
- Rules: the same as the Earth ground; ship shadows maybe tinted dark red.

### 5. Ocean: the dynamic sea state
Water only, at lower altitude than the Earth scene. The sea changes while playing between the calm
and swell sketches below, through the mix; how is under "Dynamic sea state".
- **Swell** `sketches/scene_ocean_swell.png`: big swell bands across the flight direction, four
  dithered tones, sparse whitecaps on the crests. The most wavy.
- **Calm** `sketches/scene_ocean_calm.png`: open sea in flat tone patches, scattered short ripple
  dashes (classic pixel-art water), glints, cloud shadows. No swell.
- **Mix** `sketches/scene_ocean_mix.png`: between calm and swell. The calm flat patches and ripple
  dashes, with a soft, longer swell that comes and goes in patches (four dithered tones) and a few
  whitecaps only where it is strongest. Roughness about 0.5.

**Dynamic sea state** `sketches/scene_ocean_dynamic.png` (a strip of three screens, rough at the
top easing to calm at the bottom): the ocean changes while playing, from wavy to calm and back.
- One roughness value, 0 = calm (the calm sketch) to 1 = full swell (the swell sketch), drives
  everything together: swell strength and wavelength (shorter when rough), how much of the sea has
  swell, whitecap amount and brightness (none when calm). The mix sketch is about 0.5.
- Roughness follows the scroll, not the clock: it is a slow noise along the world's y, so rough and
  calm stretches scroll in from the top and the whole screen never switches at once. A stretch lasts
  on the order of a minute or two of flight; the scale is to tune.
- The shader takes it per pixel from world y; `terrain.gd`'s counterpart can give the same value
  if splashes, sounds or debris should grow with rough sea (optional).
- Lots of splashes: irregular foam bursts with spray and a broken ring for wrecks, many small ones
  for bits of debris; oil slicks with a sheen where wrecks went down.
- Rules: see "How each scene behaves" below.

### 6. Edge of space (clouds into space): `sketches/scene_edge_of_space.png`
- The climb out of the clouds scene. One altitude value along the world's y, 0 = the clouds scene,
  1 = open space, slightly wavy so the change never crosses the screen as a straight line; it
  rises over the scene's length, like the ocean's roughness.
- The ground and the clouds get smaller and thinner as it climbs, under haze that darkens in a few
  dithered steps: light blue, deep blue, indigo, black.
- In the middle, thin silver wave bands of the high air (noctilucent clouds) across the flight
  direction.
- Near the top, stars fade in, then the first of the space nebula.

### 7. Alien descent (space into the alien wastes): `sketches/scene_alien_descent.png`
- Entry into the alien planet. One descent value along the world's y, 0 = open space, 1 = low over
  the alien wastes, slightly wavy, like the edge of space.
- Stars and nebula fade as a dark crimson glow layer begins; below it the air turns to rust dust.
- The wastes show through the haze, small and dim at first (crust plates, violet-lit cracks, rose
  sand, black glass), growing clearer as the ship descends.
- High violet-rust dust streaks along the flight direction, casting shadows on the haze below.

## How each scene behaves
- **Earth** (today) and both **alien** scenes: the same rules. Ships cast shadows on the ground,
  falling parts crash there, crash kind (splash / dust / fire) comes from the scene's ground. The
  alien scenes need a `terrain.gd` counterpart that says which kind lies under a point (the city and
  crust burn, sand raises dust; the wastes have no water).
- **Ocean**: the Earth rules with water everywhere, so every crash is a splash and leaves an oil
  slick (as on Earth water today), never a crater, fire or smoke on the surface, no buildings.
  - Lower altitude: shadows closer under the ships and darker; the sea scrolls faster than the Earth ground.
  - Lots of splashes: every falling bit of debris and every spent shell splashes, not only wrecks.
- **Clouds**: much higher altitude, so whatever falls drops a long way, through the clouds.
  - Three layers scrolling at different speeds: the far terrain much slower than the Earth ground,
    the lower clouds faster, the upper clouds fastest.
  - Ship shadows fall on the cloud tops, not on the ground (only where a cloud is under the ship);
    on see-through clouds they are fainter.
  - Ground explosions none, or very small and subtle: far below, hazed, no crash site that lasts.
  - No buildings.
- **Space**: the big difference.
  - No shadows, no ground, no crashes, no buildings.
  - Asteroids drift through the action and take per-pixel damage; ships and shots hit them.
  - No fire and no smoke, from hits or explosions.
  - Damage throws off a lot of small debris.
  - Debris never falls: it flies out to the sides at a constant speed that does not fade with
    distance (no air, no friction) until it leaves the screen. Torn-off parts likewise drift and
    spin instead of falling.

- **Edge of space** and **alien descent**: the rules change along the scene, by the altitude or
  descent value under each thing.
  - The air end follows the scene next to it: falling debris and torn-off parts fall, but too high
    to reach the ground: they burn up as short glowing streaks and leave no crash site. No ship
    shadows (the ground is too far), except over the last part of the descent, where they fade in.
  - The space end follows the space rules: no fire or smoke, debris and parts drift without
    friction.
  - In between, a piece switches from drifting to falling as it moves into thicker air.

## Choosing a scene
For now through a new pause-menu row, **SCENE**, picked left / right like **SHIP**
(`menu.gd` `SHIP_ROW`, `main.PLAYER_SHIPS`). Changing it restarts the run on the chosen scene.
Order, length and transitions between scenes come later.

## Open questions
- Scene order and length later: one scene per N waves, or a sequence? The edge of space and the
  alien descent are the transitions for Earth -> clouds -> space -> alien wastes; is that the
  order, and does the alien city come after the wastes?
- How long the transitions last: fixed, or until a wave is cleared?
- Do enemies and the boss change per scene, or only the background?
- Asteroids: do they damage ships on contact, and do they drop anything?

## Steps
- [x] Sketches of the four scenes.
- [x] Sketches of the two transitions: edge of space, alien descent.
- [x] Rules per scene and how to choose one (above).
- [ ] `SCENE` menu row and a scene setting in `main.gd`: one ground rect, the shader swapped per scene.
- [ ] Space: star / nebula shader, no shadows or crashes, side-flying debris without friction, no
      fire or smoke.
- [ ] Space: destructible asteroids (per-pixel damage, break into smaller rocks).
- [ ] Clouds: shader (slow far terrain, two faster cloud layers, some clouds see-through), shadows on cloud tops, subtle ground explosions, no buildings.
- [ ] Ocean: shader with the dynamic sea state, terrain kind always water, splashes for all falling debris, closer shadows.
- [ ] Alien wastes and alien city shaders, each with its `terrain.gd` counterpart.
- [ ] Edge of space and alien descent shaders, the altitude / descent value readable from code, debris
      that burns up in the air and drifts in space.
- [ ] Alien city: destructible buildings beside the streets, like `main._grow_buildings`.
- [ ] Docs: `technical.md` section 3, `game-design.md`, `enemy-design.md` sections 4, 9 and 10,
      `ui-design.md` (menu), `README.md`, new pictures in `docs/screens/`.
