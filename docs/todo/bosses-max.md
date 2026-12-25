# Bosses: eight warships

Eight boss ideas, one per stage. **Nothing here is built.** Amethyst, Nightfall, Phalanx, Cyclone and Zenith are chosen;
Solstice, Schism and Vertigo are proposals in the same spirit.

All eight are warships of the fleet you already fight, grown to boss size: flat armour faces with fine seams, in the
metals and the light of `tools/hs.py`. Each is one simple, hard shape: a ring, cut stones, a wing, a cracked wedge,
tiles, blades, a tower, a disc. It has one main metal and one glow, and mostly **one thing repeated many times**:
blocks, stones, silos, teeth, shields, blades or floors. What is repeated is the weapon or the armour, so you see at
once what the ship does and where to shoot.

The invaders only pass through our stages, so no boss belongs to its place. The stage is picked for contrast, and most
of them can swap.

![The eight bosses at game size](sketches/boss_concepts_max.png)

Drawn by `tools/boss_max_sketches.py` at the game's true size, over the real stages. Each boss has a sheet below: the
fight, the ship at twice its size with its parts named, and two more moments of the fight.

| Stage | Boss | What it is, and how you beat it | Takes after | Work |
|---|---|---|---|---|
| Ocean | [Solstice](#1-solstice-ocean) | a captive star in a ring of armour; stay out of its light and shoot its magnets | Eclipse | medium |
| Earth | [Amethyst](#2-amethyst-earth) | nine cut stones that burn beams down the screen; break them from the outside in | Prism | medium |
| Clouds | [Nightfall](#3-nightfall-clouds) | a black wing full of silos; hit what it opens | Kite | medium |
| Edge of space | [Schism](#4-schism-edge-of-space) | one hull torn in two that snaps shut on you; hit its core while it is open | Rift, Gemini | small |
| Space | [Phalanx](#5-phalanx-space) | 31 shields that fly as a wall, a spear or a ring round you; every one you destroy is a gap | Liner, Rift | large |
| Alien descent | [Cyclone](#6-cyclone-alien-descent) | two rotors on one hub; shoot it to a standstill and its eye opens | Triskel | medium |
| Alien wastes | [Vertigo](#7-vertigo-alien-wastes) | a twisted tower, seen from above; when its floors line up, a lane opens to its core | Triskel, Facet | medium |
| Alien city (final) | [Zenith](#8-zenith-alien-city-the-final-boss) | the mothership; it turns side after side to you, and what you broke stays broken | War Halo | large |

## What makes them hard

The Crescent ([`enemy-design.md`](../enemy-design.md) section 11) goes down in about 63 s with the gun alone, and with
rockets into its tanks in 11 s. These should take **2 to 3 minutes with the gun, and never less than one**; the Zenith 4
to 5. All numbers here are first guesses to tune in play.

**Harder to kill**

- 1.5 to 3.3 times the metal of the Crescent, the Zenith far more. 3 hits per pixel (`hull`) where the Crescent has 2,
  and about 30 % armour where it has 16 %.
- Three layers: a defence to break first, then the weapons, then a critical part that is open only at times.
- No quick win through the tanks. One that blows up tears a big hole and takes a weapon along, but the ship flies on.

**Harder to survive**

- Always two kinds of fire: one takes room away (a lane, a beam, a ring, marked places), the other is aimed at you.
- Every weapon you destroy makes the others fire faster, and after each big loss it fights in a new way.
- Still fair, as every heavy attack in the game: it warns first, leaves a way out, and opens the ship while it lasts.

## 1. Solstice (Ocean)

![Solstice: the fight, the ship, two more moments](sketches/boss_max_solstice.png)

636 x 349 px. A small star in a ring of eight armoured blocks, held in its place by twelve magnets.

- **Look**: ivory blocks with gold edges, four golden spears, and dark magnets that pull the star out into points. Its
  light falls through the gaps onto the sea.
- **Attacks**: **its light burns.** It comes out between the blocks in eight shafts, and the ring turns, so they sweep
  round the screen. You fly along in the shade of a block while eight twin turrets fire into it.
- **Defence**: the blocks are thick, and the ring turns every hole you shot away from you.
- **Take it apart**: a block you destroy bares the magnets behind it, but lets out much more light. The front spear
  throws a shade that never moves, and **your own shots break that spear**. Shoot away four magnets next to each other,
  and **the star breaks out there**: it melts what is in its way and rolls off over the sea. Without it the ship is
  dead.
- **Uses**: the spin of the ships that turn, `limb.gd` for the ring, the damage of the Maw's beam for the light.
- **Watch out**: the shade has to be at least 120 px wide where you fly, with clear edges on every ground. The light
  takes your shield first, so that you can cross a shaft.

## 2. Amethyst (Earth)

![Amethyst: the fight, the ship, two more moments](sketches/boss_max_amethyst.png)

658 x 319 px. Nine cut stones on one steel spine, the middle one as long as the ship is deep.

- **Look**: violet metal in flat, sharp faces, a slit of magenta light in every stone, dark steel and engines behind.
- **Attacks**: dashed lines show where the stones aim, then **nine beams burn down the screen**, a few at a time, while
  eight twin turrets fire between them. Later six stones fly off and close a **star of light** round you. It turns and
  gets smaller, and one line after the other goes out: that is the way out.
- **Defence**: each stone feeds the shield of the next one in, so only the outermost on each side is bare.
- **Take it apart**: shoot through a mount and the stone falls whole. **Shatter it, and its shards cut the next ones.**
  Alone, the great stone in the middle (critical) has no shield left, but it burns without a pause and swings after you.
- **Uses**: Gemini's wires for the star, the Maw's beam, the Lantern's links for the shields, `limb.gd` for the stones.
- **Watch out**: always leave 120 px between two beams, twice the width of your ship.

## 3. Nightfall (Clouds)

![Nightfall: the fight, the ship half open and half shut, two more moments](sketches/boss_max_nightfall.png)

652 x 242 px. A stealth bomber: flat black faces and hardly a light, until the hatches open and it glows red from
inside.

- **Look**: obsidian, crimson edges, a red visor. The sheet shows its left half open and its right half shut.
- **Attacks**: sixteen silos open in waves of four to eight for 1 s, and each fires a **missile that curves toward
  you**; you can shoot them down. Bombs fall on circles marked behind you, one after the other. Six turrets come up
  through trapdoors, fire and sink back.
- **Defence**: shut, its black faces turn rounds and lasers away. It opens only what it fires.
- **Take it apart**: an open silo is soft and its missile is a tank: hit it, and the blast tears into the wing and its
  neighbours. **A broken silo can't shut again**, so the wing gets softer with each one. With half its hull gone it
  drops both wings, and the middle dives at you, small and fast, with two turrets and the bombs.
- **Uses**: the Facet's mirrors, the Hive's wasps for the missiles, the Lancer's charge for the dive.
- **Watch out**: it needs a bright ground; over Space nobody would see it. Silos look different open and shut, and a
  part has only one picture today.

## 4. Schism (Edge of space)

![Schism: the fight, the ship, two more moments](sketches/boss_max_schism.png)

684 x 342 px. One hull, torn in two along a jagged crack. After the Zenith the heaviest of the eight.

- **Look**: red plates like cut stones on a black frame, grey splinters round them, steel teeth that fit into each
  other. Magenta lightning burns in the crack and runs on, weaker, between the plates.
- **Attacks**: the halves slide apart, and lightning jumps between them. Then it comes down a marked lane, over you, and
  **snaps shut**. Eight twin turrets cross their fire from both sides.
- **Defence**: shut, it is one block of armour, and the core lies behind the upper teeth.
- **Take it apart**: open, its core (critical) hangs bare in the lightning. The teeth break pixel by pixel, like any
  hull: **shoot a gap into both rows, and you can sit in it while they shut**, with the core right in front of you. The
  plates hang on each other, so an inner one takes the outer ones along. When one half is lost, the other hides the core
  behind itself and fights on, whipping loose lightning about.
- **Uses**: the Gemini: two ships that open, a wire between them, and one left alone that whips the loose end.
- **Watch out**: your ship is 58 px wide. Light up the edges of a gap as soon as it is 70 px.

## 5. Phalanx (Space)

![Phalanx: the fight, the ship, two more moments](sketches/boss_max_phalanx.png)

590 x 285 px as a wall. A six-sided command ship and 31 shields of 59 x 68 px, each a small ship of its own.

- **Look**: steel frames, teal faces, gold coils, green light. They lock together like tiles and never stay in one
  shape.
- **Attacks**: the formation is the weapon. The **wall** comes down on you, firing from six turrets. The **spear**: ten
  shields lock into a wedge and charge down a marked lane. The **ring**: a dozen fly round you, close in and fire
  inwards. One place in the ring always stays empty.
- **Defence**: shields drift to wherever you aim. Four coil shields give the others a forcefield.
- **Take it apart**: **a shield you destroy leaves a gap for good**: one more way out of the ring, one hole more in the
  wall. Four bomb shields wreck whatever is locked to them, so hit them while they are in the wall. Each of the six
  masts steers a sixth of the shields; without it they drift away. The last ones close round the ship as a shell.
- **Uses**: the formations of the waves (`squad`, `slot`), `limb.gd`, the Lantern's links for the coils, the Lancer's
  charge.
- **Watch out**: 31 more bodies at once. Each is small, but measure the frame time before anything else.

## 6. Cyclone (Alien descent)

![Cyclone: the fight, the ship, two more moments](sketches/boss_max_cyclone.png)

351 x 348 px. Two rotors of three blades each on one hub, turning against each other.

- **Look**: bright steel blades in front, dark ones behind, a line of blue light along each. The smallest of the eight,
  and nothing on it ever stands still.
- **Attacks**: nine twin turrets ride on the front blades, so **its spin turns their fire into spirals**, and you fly
  along in the gaps. Then a blade comes off, sweeps once round the screen and returns to its place.
- **Defence**: the blades sweep past the hub and catch your shots. While it spins, its eye is shut.
- **Take it apart**: **hits push it.** Shoot the side where the blades come down toward you and it slows down; the other
  side speeds it up. Stopped, its eye (critical) opens for 4 s, then it starts again the other way round. Without one of
  its blades it wobbles, and the spirals have holes.
- **Uses**: the Triskel's spin, `limb.gd` for the rear rotor and the loose blade.
- **Watch out**: show which side brakes it, with sparks and a deep grinding. It has the least metal of the eight, so its
  hull has to be the hardest.

## 7. Vertigo (Alien wastes)

![Vertigo: the fight, the ship, two more moments](sketches/boss_max_vertigo.png)

636 x 292 px. A tower, seen from above: six triangles on top of each other, each smaller than the one below and turned
12 degrees further. A small tower on either side turns the other way.

- **Look**: blue steel and dark metal in turns, a line of blue light along every edge, the white core on top. The floors
  shift a little against each other as it flies, so you really look down into it.
- **Attacks**: the floors never stop turning, and their corners leave **spirals of shots**; those of the side towers run
  against them. Fifteen small turrets aim at you. Every 20 s **all floors line up, and three beams burn from the
  corners** and turn on slowly.
- **Defence**: the core lies in the middle, five floors deep, and a hole you shot turns away from you.
- **Take it apart**: every floor has a slot in each of its three edges. **When the floors line up, the slots make a lane
  straight to the core** (critical): get between two beams, turn with them and shoot in. Or break it from the outside
  in: with every floor gone, what is left is smaller and turns faster. A side tower takes its spirals along.
- **Uses**: the Triskel's spin, the Maw's beam, `limb.gd` for the floors and the side towers.
- **Watch out**: the floors are bodies in the same place, and a blast hits every body near it (`main._blast_near`). Let
  only the lowest one take it. As each floor goes on under the next, the tower alone has 2.3 times the metal of the
  Crescent.

## 8. Zenith (Alien city, the final boss)

![Zenith: the fight, the ship, two more moments](sketches/boss_max_zenith.png)

A disc 1280 px across. Only its front fits on the screen (the white frame on the sheet): 960 x 262 px, from edge to
edge.

- **Look**: the mothership the others came from. A rim of sloped armour, a gallery of red turrets behind it, a trench
  full of light, and in the middle a city of towers with lit windows.
- **Attacks**: it has eight sides, and each carries one of four weapons: two triple turrets that shell marked places,
  three runways that send fighters, eighteen silos (Nightfall) or a row of stones (Amethyst), each kind twice. It
  **turns a new side to you** every 20 s. The gallery fires all the time.
- **Defence**: the rim takes whatever comes from below. A side that is badly hit is turned away, and a fresh one comes.
- **Take it apart**: **what you break stays broken, and comes round again.** A hole in a runway stops its fighters, and
  a triple turret blows up if you hit it while it loads. Behind a wrecked side the lit trench lies open: burn it out
  there. After four of the eight sides the disc breaks up and its **heart** drops out, a fast ship of 273 x 272 px with
  eight turrets that spins its fire into spirals. That is the second fight.
- **Uses**: Nightfall's silos, the Amethyst's stones, the Hive's wasps for the fighters, the Flak's bursts for the
  shells, `limb.gd` for the sides.
- **Watch out**: each side has 1.7 times the metal of the Crescent. At most three are on the screen; the others have to
  sleep.

## What they need first

1. **A script of its own**: `main._spawning` builds every boss as a plain `Enemy`. It has to pick the script (`MINDS`)
   and add the ship's `limbs()`, as `spawn_enemy` does.
2. **The boss bar**: `health()` counts only the ship's own body. It has to count the halves, the floors, the stones or
   the shields too.
3. **Tanks that are only bombs**: today a ship goes down when its last tank has blown (`out_of_fuel()`). A boss needs a
   way to say that it doesn't.
4. **Phases**: something is lost (one half, two floors, half the wing) and the boss fights in a new way.
5. **Ammo on the way**: crates come only from kills, so the second weapon would run dry in a fight this long.
   Containers (`cargo`) that leave ammo when cut off whole already work, on the Liner.
6. **Speed**: cutting through a joint checks the whole hull, about 20 ms on the Crescent, and these have up to 3.3 times
   its metal. Floors, stones, shields and big plates that are bodies of their own keep that down.

The sprites can come from the sketches: `tools/boss_max_sketches.py` builds each ship from a height map at game size,
with the metals and the light of the real ships. The part mask and the json are missing.

## Where to start

With the **Schism**. It is two hulls that only slide apart and together, and the Gemini already do most of that: two
ships, a wire between them, and one that fights on alone. The gap in its teeth needs no code at all, because ships touch
pixel by pixel. It also brings points 1 to 4 above, which the others need too. Each half has 1.7 times the metal of the
Crescent, so look at point 6 early. The **Cyclone** or the **Vertigo** would be next: both are bodies that spin round
one middle, so the second one is half done with the first.

The **Zenith** comes last. Its silos and stones come from Nightfall and the Amethyst.

## Open questions

- Do Solstice, Schism and Vertigo stay, and does every boss keep its stage?
- Is 2 to 3 minutes the right length for a boss fight?
- Should the first bosses be easier than the last ones? As written, all but the Zenith are about equally hard.

## Steps

- [x] Ideas and a sheet for each
- [x] Five chosen: Amethyst, Nightfall, Phalanx, Cyclone, Zenith
- [ ] Decide on Solstice, Schism and Vertigo, and on the first one to build
- [ ] Points 1 to 4 of "What they need first"
- [ ] Build them one by one: generator in `tools/`, picture of the rule, time to kill measured, `boss` set in
  `stages/stages.gd`, the documents named in the [index](../index.md) updated
