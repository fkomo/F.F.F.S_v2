# Bosses: eight warships

Eight boss ideas, one per stage. **Nothing here is built.** Nightfall and Phalanx are chosen; the other six are
proposals in the same spirit.

All eight are warships of the fleet you already fight, grown to boss size: flat armour faces with fine seams, in the
metals and the light of `tools/hs.py`. Each has a clear outline, one main metal and one glow, and most have **one thing
repeated many times**: fighters, stones, silos, shields, blades or turrets. What is repeated is also the weapon, so you
see at once what the ship does and where to shoot.

The invaders only pass through our stages, so no boss belongs to its place. The stage is picked for contrast, and most
of them can swap.

![The eight bosses at game size](sketches/boss_concepts_max.png)

Drawn by `tools/boss_max_sketches.py` at the game's true size, over the real stages. Each boss has a sheet below: the
fight, the ship at twice its size with its parts named, and two more moments of the fight.

| Stage | Boss | What it is, and how you beat it | Takes after | Work |
|---|---|---|---|---|
| Ocean | [Armada](#1-armada-ocean) | a carrier with two flight decks; hole a runway and its own fighters crash into it | Hive, Hammer | large |
| Earth | [Amethyst](#2-amethyst-earth) | nine cut stones that burn beams down the screen; break them from the outside in | Prism | medium |
| Clouds | [Nightfall](#3-nightfall-clouds) | a black wing full of silos; hit what it opens | Kite | medium |
| Edge of space | [Ravager](#4-ravager-edge-of-space) | a gunship that dives through the whole screen; shoot its engines as it climbs back | Skew, Lancer | medium |
| Space | [Phalanx](#5-phalanx-space) | 31 shields that fly as a wall, a spear or a ring round you; every one you destroy is a gap | Liner, Rift | large |
| Alien descent | [Cyclone](#6-cyclone-alien-descent) | two rotors on one hub; shoot it to a standstill and its eye opens | Triskel | medium |
| Alien wastes | [Barrage](#7-barrage-alien-wastes) | five triple turrets on one hull; hit their shells while they load | Warden, Hammer | small |
| Alien city (final) | [Zenith](#8-zenith-alien-city-the-final-boss) | the mothership; it turns side after side to you, and what you broke stays broken | War Halo | large |

## What makes them hard

The Crescent ([`enemy-design.md`](../enemy-design.md) section 11) goes down in about 63 s with the gun alone, and with
rockets into its tanks in 11 s. These should take **2 to 3 minutes with the gun, and never less than one**; the Zenith 4
to 5. All numbers here are first guesses to tune in play.

**Harder to kill**

- 1.5 to 3.4 times the metal of the Crescent, the Zenith far more. 3 hits per pixel (`hull`) where the Crescent has 2,
  and about 30 % armour where it has 16 %.
- Three layers: a defence to break first, then the weapons, then a critical part that is open only at times.
- No quick win through the tanks. One that blows up tears a big hole and takes a weapon along, but the ship flies on.

**Harder to survive**

- Always two kinds of fire: one takes room away (a lane, a beam, a ring, marked places), the other is aimed at you.
- Every weapon you destroy makes the others fire faster, and after each big loss it fights in a new way.
- Still fair, as every heavy attack in the game: it warns first, leaves a way out, and opens the ship while it lasts.

## 1. Armada (Ocean)

![Armada: the fight, the ship, two more moments](sketches/boss_max_armada.png)

668 x 327 px. A carrier: a heavy hull between two flight decks.

- **Look**: dark steel with one red stripe, sixteen red fighters parked in rows, and blue arrows that run down both
  runways all the time.
- **Attacks**: the **fighters take off two at a time** down a lit runway, come round at you and land again. When the
  arrows race, the next one is shot straight down the screen in a marked lane. Twelve twin turrets cross their fire from
  the rims and the hull.
- **Defence**: a thick armoured rim round each deck. As long as a deck works, it sends a new fighter for every one you
  shoot down.
- **Take it apart**: the rim is open only at the launch gate, so shoot in there. Parked fighters are bombs and set each
  other off. **Tear a hole in a runway, and the next fighter to start crashes into it** on its own deck. Each deck hangs
  on one joint. Without both, the hull fights on alone, faster, and its command tower (critical) is bare.
- **Uses**: the Hive's wasps for the fighters, the Lancer's marked lane, `limb.gd` for the decks.
- **Watch out**: sixteen more ships. At most six in the air at once.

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

## 4. Ravager (Edge of space)

![Ravager: the fight, the ship, two more moments](sketches/boss_max_ravager.png)

658 x 362 px. A gunship with its wings swept forward and a long cannon on each tip.

- **Look**: red plates, a black back, steel stripes, amber light along the front edges. It is the one that really flies:
  it banks, swings round and uses the whole screen.
- **Attacks**: the two **long cannons** fire slow, heavy shells in turn, six missiles curve toward you, and six twin
  turrets fill the gaps. Every 15 s it pulls in its wings and **dives through the whole screen**, down a marked lane.
- **Defence**: it never sits still, and the front edges of its wings are plated.
- **Take it apart**: after the dive it climbs back past you, nose up, and **for 3 s its engines are open to your guns**.
  Missiles still under a wing blow up there. A cannon comes off with its pod. With one wing gone it flies on, but it
  limps and dives askew. The reactor on its back is critical.
- **Uses**: the Lancer's lane and charge, `limb.gd` for the wings, which slide in.
- **Watch out**: the lane is 370 px wide, more than a third of the screen. Light it up 1.5 s before.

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

## 7. Barrage (Alien wastes)

![Barrage: the fight, the ship, two more moments](sketches/boss_max_barrage.png)

656 x 302 px. Five battleship turrets with three barrels each, side by side on one broad hull.

- **Look**: pale steel, dark turret edges, a red stripe over every turret. The turrets turn after you, the barrels kick
  back, glow red and cool down again.
- **Attacks**: the turrets fire in turn at **marked places**. The shells land after 1 s and burst into rings of shots.
  Every 20 s all turn straight down and fire **all fifteen barrels at once**; you fly between the shells. Four small
  turrets aim at you all the while.
- **Defence**: a turret always turns its thick face to you.
- **Take it apart**: barrels come off one by one, and a turret without barrels is silent. After a salvo it loads for
  3 s with the **shell lifts beside it open: a hit there sets off the magazine, which throws the whole turret off the
  ship**. The bridge (critical) lies behind the middle turret.
- **Uses**: `limb.gd` for the turrets, the Flak's bursts for the shells.
- **Watch out**: the marks have to stand out on every ground.

## 8. Zenith (Alien city, the final boss)

![Zenith: the fight, the ship, two more moments](sketches/boss_max_zenith.png)

A disc 1280 px across. Only its front fits on the screen (the white frame on the sheet): 960 x 262 px, from edge to
edge.

- **Look**: the mothership the others came from. A rim of sloped armour, a gallery of red turrets behind it, a trench
  full of light, and in the middle a city of towers with lit windows.
- **Attacks**: it has eight sides, and each carries a weapon you know by then: two triple turrets (Barrage), three
  runways (Armada), eighteen silos (Nightfall) or a row of stones (Amethyst), each kind twice. It **turns a new side to
  you** every 20 s. The gallery fires all the time.
- **Defence**: the rim takes whatever comes from below. A side that is badly hit is turned away, and a fresh one comes.
- **Take it apart**: **what you break stays broken, and comes round again.** Behind a wrecked side the lit trench lies
  open: burn it out there. After four of the eight sides the disc breaks up and its **heart** drops out, a fast ship of
  273 x 272 px with eight turrets that spins its fire into spirals. That is the second fight.
- **Uses**: the weapons of the four bosses named above, `limb.gd` for the sides.
- **Watch out**: each side has 1.7 times the metal of the Crescent. At most three are on the screen; the others have to
  sleep.

## What they need first

1. **A script of its own**: `main._spawning` builds every boss as a plain `Enemy`. It has to pick the script (`MINDS`)
   and add the ship's `limbs()`, as `spawn_enemy` does.
2. **The boss bar**: `health()` counts only the ship's own body. It has to count the decks, the stones or the
   shields too.
3. **Tanks that are only bombs**: today a ship goes down when its last tank has blown (`out_of_fuel()`). A boss needs a
   way to say that it doesn't.
4. **Phases**: something is lost (a deck, a wing, half the hull) and the boss fights in a new way.
5. **Ammo on the way**: crates come only from kills, so the second weapon would run dry in a fight this long.
   Containers (`cargo`) that leave ammo when cut off whole already work, on the Liner.
6. **Speed**: cutting through a joint checks the whole hull, about 20 ms on the Crescent, and these have up to 3.4 times
   its metal. Decks, stones and turrets that are bodies of their own keep that down.

The sprites can come from the sketches: `tools/boss_max_sketches.py` builds each ship from a height map at game size,
with the metals and the light of the real ships. The part mask and the json are missing.

## Where to start

With the **Barrage**. Only its turrets move, and all five are one design in three sizes. Marked places, barrels that
come off and a magazine that blows up are a whole boss fight already. It also brings points 1 to 4 above, which the
others need too. The **Ravager** would be next: its lane and its dive exist in the Lancer.

The **Zenith** comes last. Its sides are the weapons of the Barrage, the Armada, Nightfall and the Amethyst, so most of
it is done once those are.

## Open questions

- Are the six new ones right, and which stage does each get?
- Is 2 to 3 minutes the right length for a boss fight?
- Should the first bosses be easier than the last ones? As written, all but the Zenith are about equally hard.

## Steps

- [x] Ideas and a sheet for each
- [x] Nightfall and Phalanx chosen
- [ ] Decide on the other six, and on the first one to build
- [ ] Points 1 to 4 of "What they need first"
- [ ] Build them one by one: generator in `tools/`, picture of the rule, time to kill measured, `boss` set in
  `stages/stages.gd`, the documents named in the [index](../index.md) updated
