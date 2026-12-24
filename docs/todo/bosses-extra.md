# Eight more bosses

A second set of boss ideas, one per stage, beside the ones chosen in [`bosses.md`](bosses.md). **Nothing here is built or
decided.** Only [Helios](#4-helios-edge-of-space) overlaps with one from there: the Helios chosen in `bosses.md` is a sun
mirror whose beam depends on its sails. Same name, nearly the same idea.

Each one starts from its shape: you should know **what it is at the first glance**, and from that guess how it fights
and where it breaks. A ship has masts, a bird has feathers, a scorpion stings.

| Stage | Boss | In one line | Work |
|---|---|---|---|
| Ocean | [Galleon](#1-galleon-ocean) | broadsides that roll from stern to bow; its masts fall on its own guns | medium |
| Earth | [Express](#2-express-earth) | an armoured train, longer than the screen, on a track of light | medium |
| Clouds | [Roc](#3-roc-clouds) | a great bird; its wingbeats blow you and your shots back | medium |
| Edge of space | [Helios](#4-helios-edge-of-space) | a satellite; every solar cell you break makes its beam thinner | small |
| Space | [Geode](#5-geode-space) | a ship inside an asteroid; it fires only out of the holes you dig | medium |
| Alien descent | [Bloom](#6-bloom-alien-descent) | a flower that opens to brake and closes to dive | medium to large |
| Alien wastes | [Scorpion](#7-scorpion-alien-wastes) | stabs with its tail, and gets stuck when it misses | medium |
| Alien city (final) | [Colossus](#8-colossus-alien-city-the-final-boss) | a golden face and two hands; shoot out an eye and it is blind there | large |

The rules in `bosses.md`, "What every boss keeps", hold here too; where a boss breaks one, it says so. All numbers are
first guesses to tune in play.

![The eight bosses, each in its stage at game size, with its parts](sketches/boss_concepts_extra.png)

Drawn by `tools/boss_extra_sketches.py`. Each scene shows how the boss works, not a moment of a real fight.

## 1. Galleon (Ocean)

An old sailing ship, 560 px long, skimming the waves side-on: wooden deck, three red sails, ten guns on each side, a
glass cabin at the stern (critical), three powder stores between the masts (tanks).

- **Attack**: a rolling broadside. Its ten guns fire one after the other from stern to bow, 0.15 s apart, so the shots
  come down as a slanted line: run ahead of it, or slip through where a gun is gone.
- **Coming about**: after two broadsides that side is empty. It turns round in 3 s to show the loaded one, and its cabin
  swings past you while it does.
- **Take it apart**: **a mast you cut falls across its own deck**, on your side, and smashes the guns under it. Every
  sail lost makes the turn slower and leaves the cabin open for longer. The powder lies bare on the deck between the
  masts, behind a plated side with gaps at the gun ports.
- **Uses**: turning as in `lancer.gd`, warning lights on the guns, foam and splashes of the stage.
- **Watch out**: a piece that comes off never hurts its own ship today; the falling mast needs that. The turn sweeps a
  560 px hull across the screen, so it has to back off to the top first.

## 2. Express (Earth)

An armoured train on a track of light: a locomotive with a steel plough and five cars, about 1100 px in all, so you never
see the whole of it. It breaks the 560 px rule, but no single piece is longer than 230 px.

- **Attack**: the track lights up 1.5 s before the train comes: straight across, in a loop round you, down one side of
  the screen. The train then runs along it at 260 px/s, rams what is in the way, and its cars fire as they pass.
- **The cars**: guns (two big turrets), fuel (two tanks that take the neighbours along), cargo (two containers that
  leave ammo if they come off whole), and an armoured one in front of the last guns.
- **Take it apart**: shoot a coupling and everything behind it is left behind and falls. What you shoot off is gone the
  next time round, so each pass is shorter, and faster. At the end the locomotive comes alone, with its boiler (tank)
  and its cab (critical) behind the plough.
- **Uses**: the chain of `serpent_link.gd` for the cars, on a given path instead of behind a head; `cargo` parts.
- **Watch out**: the Serpent is a chain too. What makes this one different is the track: you see where it will be, and
  the fight comes in passes with a pause between them. Cutting it right behind the locomotive must not end the fight:
  plate that coupling.

## 3. Roc (Clouds)

A bird of metal, 560 px from wing tip to wing tip, head toward you: 34 long feathers in the wings, a tail of five, plated
wing bones, red eyes. The head is critical and holds the beak in front of it.

- **Attack**: every 5 s it lifts its wings for 0.8 s and beats them down. The **gust** pushes you 80 px down the screen
  and turns your slow shots round. In between, four guns on the wing bones fire.
- **The stoop**: with its wings half gone it folds them and dives past you once, claws open, then climbs back.
- **Take it apart**: every long feather is a part that carries lift and makes wind. Pluck enough and the gust is a
  breeze; pluck one side more and it veers that way in the beat. Four tanks sit in the wings, above the bones.
- **Uses**: `player.lure` for the push, the bending of shots (`main._bend`) for the wind, `lancer.gd` for the stoop.
- **Watch out**: 39 feathers are 39 joints, and each one cut through costs a structure check (~20 ms on a hull this
  big). Make three or four feathers one part if that stutters. Beams, flames and the Railgun ignore wind.

## 4. Helios (Edge of space)

A satellite with two wings of solar cells, 36 in all, a golden body, and a lens underneath that focuses sunlight.

- **Attack**: the **beam**. The lens glows for 1.2 s, then burns a beam straight down the screen for 3 s that follows you
  at 60 px/s. With every cell whole it is 130 px wide. Four small turrets keep you busy at its sides.
- **Take it apart**: the width of the beam is the number of cells that still work, so **you see at once what a hit was
  worth**. A cell dies with half its pixels. Each wing also tears off in three pieces, which burn up on their way down.
- **The last third**: with 12 cells left it goes over to its four batteries. Until then they are empty and do nothing when
  hit; charged, they are tanks. Its red eye (critical) sits between them.
- **Uses**: the Maw's beam (`main._move_beams`), wider and with more rays; `burn` of the stage for the falling pieces.
- **Watch out**: cells are glass and bare, so it must not melt at once: count on the shield and two hits per pixel. It is
  the simplest of the eight, and the Maw has a beam as well: the width has to be what you notice.

## 5. Geode (Space)

An asteroid 360 px across with light in its cracks. Something is inside.

- **The crust** is thick rock in eight pieces. It does nothing by itself, but asteroids drift in as usual, and big
  pieces you break off drift away as asteroids of their own.
- **The ship** in it has ten guns all round, five crystals (tanks) and an eye in the middle (critical). It turns inside
  the rock and **can only fire out of the holes you make**.
- **Your choice**: a small hole lets little out, but you have to hit it. A big one opens the eye to all your guns, and
  you to all of its.
- **Second half**: with half of the crust gone it bursts out, throwing the rest of the rock in all directions, and fights
  on as a small, fast ship.
- **Uses**: `limb.gd` for the crust over the ship, `Rock.image` and `add_rock` for the pieces, `rock.gd`'s two hits per
  pixel.
- **Watch out**: shooting at rock gets dull. The cracks should break off in big pieces, and the first shot out of a hole
  should come soon. Its shots have to stop at its own crust, which no enemy's do today.

## 6. Bloom (Alien descent)

A flower 340 px across, sinking through the haze with you: eight pink petals, eight violet ones inside, eight stamens
with a gun each round a glowing pistil (critical), and four small tanks between them.

- **Open**: the petals catch the air. It floats up to the top of the screen and fires rings of shots from its stamens.
  The middle is bare.
- **Closed**: after 6 s the petals fold over the middle into a bud with plated edges, and it **drops at you** point first
  down to three quarters of the screen, too heavy to ram. Then it opens and floats up again.
- **Take it apart**: the petals are parachute and shield in one. **Holes you make in an open petal are still there when
  it closes**: a way through to the pistil. And with less petal to brake with, it floats up less each time. When it can
  no longer hold itself, it falls out of the bottom of the screen.
- **Uses**: `limb.gd` for the petals, `fall` and `sink` of the stage.
- **Watch out**: the drawing shows two sprites. In the game it has to be the same petals folding in, or the holes won't
  match. Round and 340 px, not 560 x 250. It needs somewhere to drop to: never the lowest quarter.

## 7. Scorpion (Alien wastes)

Green shell, golden claws, eight legs, and a tail of fourteen links that arches over its back. 420 px wide, the tail
longer than the screen is high.

- **Attack**: a shadow marks where you are for 0.8 s, then the **tail stabs** down there. Two turrets fire while it
  aims. The claws snap shut when you come close, and otherwise hold still in front of its eyes (critical).
- **Stuck**: a stab that misses sticks in the crust for 2.5 s and cracks it. The scorpion is held in place and its tail
  is stretched out: the time to shoot. It pulls free with a piece of the ground.
- **Take it apart**: cut the tail and it is shorter by what you cut off. The sac behind the sting is a tank full of
  venom: hit it while it is stuck and the blast runs up the tail. Then the claws: without one its eyes are bare from that
  side. Four more glands (tanks) sit on its back.
- **Uses**: `serpent_link.gd` for the tail, the marked lane of `lancer.gd` for the shadow, the wastes' cracks.
- **Watch out**: the tail has to bend from the root to the target without looking like a rope: work out the curve first.
  Sixteen bodies with a shield outline each: measure the frame time.

## 8. Colossus (Alien city, the final boss)

A golden face, 260 px wide, with a crown of towers, and two hands that move on their own. Together they fill the 560 px
and more.

- **The eyes** follow you, and the hands strike **where the eyes see you**. Each eye watches its half of the screen and
  is a tank behind a plated brow. Shoot one out and it is **blind on that side**: there the hands strike only where it
  last saw you.
- **The hands** tell you what comes: a pointing finger burns a beam, a fist punches down the screen, an open hand holds
  itself in front of the face. Each finger is a part: no pointing finger, no beam; no fingers, no guard. A hand falls
  when its middle (tank) goes.
- **Behind the mask**: the mask is a body of its own, and it breaks like any hull. Under it is a black skull with the
  city's cyan light in it and its mind in the forehead (critical). With the mask gone it opens its mouth and fires from
  there: the last part of the fight.
- **Uses**: `limb.gd` for the hands and the mask, the Maw's beam for the finger, the Lancer's charge for the fist.
- **Watch out**: three fights in one, so the largest of the eight. Start with one hand and the face. Both eyes gone must
  not make it harmless: then the hands strike at random and faster.

## What they need first

- `main._spawning` builds every boss as a plain `enemy.gd`. It has to use `_mind()` and add the boss's `limbs()`, as
  `spawn_enemy` does. All eight need the first, and Express, Geode, Bloom, Scorpion and Colossus also the second.
- `health()` (the boss bar) sees only the boss's own body. It has to count the limbs of those five.
- A picture of each new rule in `docs/mechanics/` before it is built ([`game-design.md`](../game-design.md) section 1).

## Where to start

- **Helios**: the least work, one body, and its rule shows in the beam itself.
- **Scorpion**: the best attack for its trouble, and most of its tail exists in the Serpent.
- **Colossus** for the end of the run, built last: it uses what the others need.

## Open questions

- Does any of these replace one chosen in `bosses.md`, or serve as a second boss for its stage?
- Helios is in both files: drop this one, or take its cells and its narrowing beam over into the chosen one?
- A galleon, a train and a bird are things from Earth. Fine for the first three stages, or should the aliens show in them
  more?

## Steps

- [x] Eight ideas written down.
- [x] Concept sheet of all eight.
- [ ] Pick the ones to go on with.
- [ ] Bosses with a script and limbs of their own in `main._spawning`; a boss bar that counts all of a boss.
- [ ] Build them one by one: generator in `tools/`, picture of the rule, time to kill measured, `boss` set in
      `stages/stages.gd`, the documents named in the [index](../index.md) updated.
