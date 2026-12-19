# Scenes (backgrounds / levels)

Today there is one ground: `terrain.gdshader`, endless Earth-like land seen from low altitude. The
plan is several scenes, each a full-screen background with its own shader, palette and rules for what
happens on it (shadows, crashes, debris). Nothing below is built.

Sketches are in `sketches/scene_*.png`, at game resolution (960x540 shown at 2x), light from the top-left
like the current ground, with real ship sprites on top to judge how well the action reads.

## Scenes

### 1. Above the clouds: `sketches/scene_clouds.png`
- Much higher altitude: the current terrain, at about a third of the size, washed into blue haze,
  shows only through gaps in the cloud deck.
- Cloud deck: big soft masses, four dithered tones (shadowed blue-grey up to white), lit on the
  top-left faces; the deck's own shadow falls on the far ground below. High see-through cirrus
  streaks along the flight direction.
- Ships cast their shadow on the cloud tops, close under them and bluish, not on the ground.
- Crashes: whatever falls sinks into the clouds and vanishes (a puff of cloud), no crash site.

### 2. Space: `sketches/scene_space.png`
- Black into very dark purple nebula with magenta hot spots, banded with ordered dither instead of
  smooth gradients; faint dust lanes.
- Stars in three layers (dim specks, bright pixels, a few crosses), tinted blue / white / warm;
  they could scroll at different speeds for parallax.
- A big banded gas giant half off one edge, limb-darkened, with a storm; a small cratered moon.
- Asteroids: a far belt of specks and a few big lumpy rocks, background only for now.
- No ground: no ship shadows, debris drifts and fades instead of falling and crashing.

### 3. Alien city: `sketches/scene_alien_city.png`
- Highly urbanised, high-tech: a rotated hex grid of blocks; each block one of stepped hex
  towers, domes, rings around a glowing well, clusters of pods, low decks, or a park of dark teal
  alien growth with bioluminescent specks.
- Huge glass arcology domes spanning many blocks, ribbed, with a glowing cyan rim.
- Dark trench lanes between blocks with energy rails and traffic lights; two grand avenues with
  magenta centre lines.
- Palette: cold indigo / violet metal, light in cyan, magenta and acid green. Darker than the Earth
  ground so the ships still read.
- Towers cast shadows to the bottom-right by height; crashes leave burning holes in roofs.

### 4. Alien wastes (outskirts): `sketches/scene_alien_wastes.png`
- Uninhabitable reddish land: rust plains, ochre highlands, raised mesas with stepped terraces and
  dark cliffs on the shaded side, pale pinkish salt flats with cracks, dune stripes.
- Even-width canyons with a lit wall and a dark drop; glowing orange lava / energy fissures.
- Turquoise acid pools with stained shores, violet and teal crystal clusters: the only cold
  colours on the ground.
- Craters of all sizes with lit inner rims and ejecta.
- Outskirts: a few lonely dome outposts with blinking lights, linked by a track.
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
