# Eight bosses, looks first

Eight boss ideas, one per stage. **Nothing here is built or decided.**

Every ship in the game is metal with lamps on it. These are not. Each one starts from a **material**: stained glass, ink,
silk, light. It gives the boss its colours, the way it moves and the way it breaks. How it fights is kept simple on
purpose.

They are invaders, so none of them is made to match its stage. The stage is picked only for contrast, where the boss
shows best, and they can change places.

![The eight bosses, each over its stage, at half their size in the game](sketches/boss_concepts_max.png)

Drawn by `tools/boss_max_sketches.py`. Below, each has a sheet of its own, at the size of the game and over a picture of
the real stage: the fight, its colours, two close-ups, and what becomes of it.

| Stage | Boss | Made of | In one line | Work |
|---|---|---|---|---|
| Ocean | [Rosette](#1-rosette-ocean) | stained glass | a cathedral window that throws its colours on the sea | medium |
| Earth | [Dazzle](#2-dazzle-earth) | black and white stripes | patterns that flow and turn until your eyes give up | small |
| Clouds | [Glyph](#3-glyph-clouds) | wet ink | a letter brushed on the sky, and it rewrites itself | medium |
| Edge of space | [Quicksilver](#4-quicksilver-edge-of-space) | liquid metal | drops that flow together and mirror the sunrise, and you | large |
| Space | [Elsewhere](#5-elsewhere-space) | a hole in space | a ship-shaped window on a summer day; the day ends as it dies | small |
| Alien descent | [Veil](#6-veil-alien-descent) | silk | seven ribbons streaming from a golden spindle | medium to large |
| Alien wastes | [Eden](#7-eden-alien-wastes) | a stolen garden | a piece of the Earth under glass, set in black iron | medium |
| Alien city (final) | [Seraph](#8-seraph-alien-city-the-final-boss) | light | a great eye in turning rings of eyes, on six burning wings | large |

What ties them together is the **eye**: on each of them the critical part looks at you. Only Elsewhere has a sun there
instead.

They keep most of the Crescent's rules ([`enemy-design.md`](../enemy-design.md) section 11): about 570 px wide, front at
the bottom, a critical part that is hard to reach, and 40 to 60 s to bring them down with the gun alone. Three they break
for the sake of the look:

- They are higher: 265 to 360 px.
- No riveted plates. Their hull takes 2 or 3 hits per pixel instead (`hull`).
- Fuel tanks only in Rosette and Eden. The others go down by their eye, or by losing too much of themselves.

All numbers are first guesses to tune in play.

## 1. Rosette (Ocean)

The round window of a cathedral, with rays of glass for wings, hanging over a dark sea.

![Rosette: the fight, whole, and at the end](sketches/boss_max_rosette.png)

- **Look**: about 260 panes in black lead. Amber petals round a white lamp, blue and violet round those, then a ring of
  ruby discs. The rays go from amber to ruby, violet and cobalt, some with a tip of aqua.
- **Its light**: the sun shines through it. Instead of a shadow it throws **its own colours on the water**, bigger than
  itself and swaying with the waves. Where a pane is gone, the light is white.
- **In motion**: the round window turns slowly inside its ring. The slit in the lamp follows you.
- **When you hit it**: a pane breaks **as a whole** and falls out in splinters of its colour. The lead stays until you
  shoot that too. At the end it is a black skeleton round a white lamp.
- **Fight**: the pane it looks through lights up, and its colour tells you what comes: ruby is a beam, amber a fan of
  shots, cobalt a slow curtain of them. The lamp is critical. The amber discs in the rays are its tanks.
- **Uses**: a ship's shadow is its own picture with every hole in it (`destructible.make_shadow`). Here it is added as
  light instead, and a shader sways it. The beam is the Maw's.
- **Watch out**: too many panes to make each one a part (255 at most), so they need a map of their own. Pink shots get
  lost over coloured light: keep the light on the sea faint.

## 2. Dazzle (Earth)

Black and white stripes all over, like the dazzle ships of the First World War, which were painted so that no gunner
could tell where they were heading.

![Dazzle: the fight, before a dash, and at the end](sketches/boss_max_dazzle.png)

- **Look**: flat faces, folded like paper, each striped its own way: straight, bent or in rings. The left half is the
  negative of the right. Two spirals, and in the middle a target with the only colour on it: a red eye (critical).
- **In motion**: the stripes flow, and the spirals turn against each other. It only drifts from side to side, but it
  seems to swell, sink and turn.
- **When you hit it**: the paint comes off in black and white flakes, and under it is a **red-hot frame**. The damage you
  do is the only colour it gets.
- **Fight**: the spirals are its guns and throw rings of shots. Before it dashes, **all its stripes swing round into
  arrows** that point where it will go.
- **Uses**: one sprite and one shader. The sprite says for every face which way its stripes run; the shader draws them
  and makes them flow. With `hull: 2` the first hit takes the paint and the second the pixel.
- **Watch out**: moving stripes make some people ill, and flicker can be dangerous. Keep them wide and slow, never let
  them flash, and add a switch in the menu that holds them still.

## 3. Glyph (Clouds)

A letter of the invaders' script, painted on the sky with a brush 40 px wide.

![Glyph: the fight, another letter, and at the end](sketches/boss_max_glyph.png)

- **Look**: seven strokes of black ink on white clouds. Heavy and shining where the brush was full, streaky where it ran
  dry, with drips. In the middle a red seal with an eye (critical). No lamps, no metal, no shadow: it is only a drawing.
- **In motion**: the ink stays wet. Drips run, the shine slides along the strokes, and grey creeps into the sky round
  them.
- **When you hit it**: no fire and no smoke. The ink splashes off in drops and blots. A stroke shot to less than half
  runs down the sky.
- **Fight**: **it writes**. The strokes come apart and join as another letter, and each letter is another attack. One of
  them is a line right across the screen: first a thin wet thread, then the brush comes along it. Its shots fall as drops
  of ink. A stroke you shot away is missing from every letter after that.
- **Uses**: every stroke is a body of its own, pinned to the seal (`limb.gd`). The thread is the Lancer's marked lane.
- **Watch out**: black needs a bright ground, and the clouds are the brightest there is. Three letters you learn to read
  are better than ten.

## 4. Quicksilver (Edge of space)

A chain of drops that flow into each other, with a skin like a mirror.

![Quicksilver: the fight, as a ring, and at the end](sketches/boss_max_quicksilver.png)

- **Look**: no seam, no gun, no lamp. All you see is what it mirrors: black space with stars, the edge of the Earth,
  **the sun coming up in every drop**, and your own ship, small and upside down.
- **In motion**: never the same shape twice. It swells, stretches, lets drops go and takes them back, and the sunrise
  slides over it.
- **When you hit it**: rings run over it as on water. A hole has a thick bright lip and slowly flows shut. What breaks off
  are drops, and they roll back to it if you leave them alone.
- **Fight**: a shape for each attack: a long **spike** that stabs down at you, a **ring** that throws drops to all sides.
  Every drop you shoot to pieces makes it smaller. In the metal swims a dark seed with an eye (critical), and at the end
  there is too little metal left to hide it.
- **Uses**: `regrow()` closes the holes. The mirror is one small painted sky, looked up by the way the metal bulges.
- **Watch out**: the hardest of the eight to build. A ship's pixels are a fixed picture, and this one has no fixed shape.
  A way out: every drop is a round body (`limb.gd`), and a shader draws only the necks between them.

## 5. Elsewhere (Space)

There is no ship. There is a hole in space in the shape of one, and behind it a summer day.

![Elsewhere: the fight, and its four times of day](sketches/boss_max_elsewhere.png)

- **Look**: a hull, two wings and two fins, with nothing between them. Through all five you see the same land: white
  clouds, a lake, hills, a house with a red roof.
- **In motion**: **the day stands still while the holes sweep over it**, like a cut-out held in front of a view. Clouds
  drift, and birds fly from one piece into the next.
- **When you hit it**: where you hit, there is black space again, with a bright rim. What comes off are scraps of sky that
  drift away, each with its bit of cloud.
- **Its health is the time of day**: noon when it is whole, then golden evening, red dusk, and at the end a night with
  stars and a light in the window of the house.
- **Fight**: what comes out is what is in there: a flock of birds, a shaft of sunlight that burns, at night falling stars.
  The sun, later the moon, is critical.
- **Uses**: one shader that reads the land by the place on the screen instead of the place on the ship, and `health()` for
  the time. The four painted skies are most of the work.
- **Watch out**: the day must really stand still, or it looks painted on. Only the sun goes along with the ship, so that
  it stays in the middle piece and can be hit. The birds hurt, so they need the pink of all enemy shots.

## 6. Veil (Alien descent)

Seven ribbons of silk, streaming up from a golden spindle as it falls.

![Veil: the fight, wrapped up, and at the end](sketches/boss_max_veil.png)

- **Look**: turquoise with a golden hem and sewn-in eyes on one side, gold on the other. The spindle has golden leaves and
  a slit of light in it, with a pupil (critical). Against the red of the descent all of it glows.
- **In motion**: it is falling, and you can see it. The silk flutters, twists over to show its other side, and light runs
  along the folds.
- **When you hit it**: silk tears and **burns**. Fire eats along the edge, and scraps flutter up and glow as they go.
- **Fight**: a ribbon curls up, then **whips right across the screen**. When it is hurt it winds the silk round itself as
  a shield, and its light shines through. Every ribbon you burn is a whip less and a layer less. At the end the spindle is
  almost bare.
- **Uses**: the spreading fire of the Flamer (`ignite`), and the stage's own way of burning up what falls.
- **Watch out**: it needs a new kind of body. A ribbon is a flat strip of pixels, drawn bent along a curve, and a hit is
  looked up along that curve. Seraph's rings need the same.

## 7. Eden (Alien wastes)

A piece of the Earth under a glass dome, set like a brooch in black iron.

![Eden: the fight, whole, and at the end](sketches/boss_max_eden.png)

- **Look**: a lake and a river, a village, trees in blossom, sheep, a small cloud with its own rain and a rainbow. Round it
  black iron spirals with violet lamps, and claws that hold the glass. It is the only green in the wastes.
- **It is your land**: all stages of a run share one seed, so the garden can be **the very land you flew over in the Earth
  stage**.
- **In motion**: in there it is an ordinary day. The cloud rains, and the river runs and spills over the rim.
- **When you hit it**: the glass cracks into stars and bursts. Air rushes out with leaves and petals, and the land under
  it burns black. At the end it is ash under broken glass.
- **Fight**: the lamps in the spirals are its guns. Where the glass is broken, the wind from inside pushes you away. Four
  small suns light the garden; they are its tanks. The violet eye in the pendant at the front is critical.
- **Uses**: the Lodestone's pull on your ship (`player.lure`), turned round for the wind. `ignite` for the land.
- **Watch out**: two layers in one sprite. With `hull: 3` the first hit cracks the glass, the second burns the land, and
  the third goes through. Under it lies a second picture, all ash, so that a hole doesn't show the ground below.

## 8. Seraph (Alien city, the final boss)

An angel as the old books describe it: wheels full of eyes, six wings, and fire.

![Seraph: the fight, whole, and at the end](sketches/boss_max_seraph.png)

- **Look**: a great eye with a golden iris, in three rings that turn through each other. The rings carry 40 smaller eyes.
  Six wings, white at the root, then gold, then rose.
- **Its light**: it has no shadow. It throws light, and wherever it goes the dark city under it turns to day.
- **In motion**: the rings turn like a gyroscope, the feathers ripple, and **every eye follows you**.
- **When you hit it**: feathers come off and fall like shooting stars. An eye that is shot goes out and stays black. As the
  rings break, the gold turns red. At the end the great eye is alone in red light over the city.
- **Fight**: from the open eyes **thin threads of light run to where you are**. A moment later some of them burn, all to
  that one place, so be gone by then. Every eye you shoot out is a thread less. The great eye is critical, and the rings
  turn in front of it.
- **Uses**: the Maw's beam, several at once. Rosette's light on the ground. Veil's strips, closed to rings.
- **Watch out**: the brightest thing in the game, so its own shots must not get lost in it. A ship can have only one beam
  today (`main._move_beams`). Build it last: it needs what Rosette and Veil bring.

## What they need first

- **A skin in the ship's json.** The first and most important step, and all eight need it. Today a hit on any ship leaves
  burnt metal and smoke (`destructible._scorch`, `_add_smoke`), and glass, ink and silk would all look like scorched
  steel. The skin says what the rim of a hole looks like, what each hit on a tough hull changes, what flies off, and
  whether it smokes.
- **Pieces that keep the look.** A ship can have a shader of its own, as the Wraith has. But a piece that comes off is a
  plain picture (`main._on_debris`), so Dazzle, Quicksilver and Elsewhere would lose theirs as they break.
- **Bosses with a script.** `main._spawning` builds every boss as a plain `enemy.gd`. It has to use `_mind()` and add the
  boss's `limbs()`, as `spawn_enemy` does, and the boss bar (`health()`) has to count those limbs too.
- **A body that bends**, for Veil's ribbons and Seraph's rings.
- A picture of each new rule in `docs/mechanics/` before it is built ([`game-design.md`](../game-design.md) section 1).

## Where to start

- **Elsewhere**: the most striking of the eight for the least work.
- **Dazzle**: one sprite and one shader, and a good first test of the skin.
- **Rosette**: its light on the sea is what you will remember, and the shadow already does half of it.
- **Seraph** for the end of the run, built after Rosette and Veil.

## Open questions

- Do eight looks this different still feel like one enemy? The eye ties them together. A second sign could help, like
  Glyph's red seal somewhere on each of them.
- Eden: do you burn the garden, or cut it free? Cut loose from its iron it could land whole, a green spot in the wastes.
- Elsewhere: whose summer day is it? If it is yours, the story should say so.

## Steps

- [x] Eight ideas written down.
- [x] A sheet for each, and one with all eight.
- [ ] Pick the ones to go on with.
- [ ] The skin in the ship's json, tried on the first boss picked.
- [ ] Bosses with a script and limbs of their own in `main._spawning`; a boss bar that counts all of a boss.
- [ ] Build them one by one: generator in `tools/`, picture of the rule, time to kill measured, `boss` set in
      `stages/stages.gd`, the documents named in the [index](../index.md) updated.
