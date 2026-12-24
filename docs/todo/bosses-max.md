# Bosses: eight war machines

Eight boss ideas, one per stage. **Nothing here is built or decided.**

All eight are machines built the way our fleet is: bevelled plates with bolts and seams, the metals and the light of
`tools/hs.py`, one main metal, one strong colour and one glow each. What a boss adds is size and **machinery that
moves**: a string is drawn, a blade falls, a door rolls, a belt runs. You see what the machine does, and that tells you
where to shoot.

The invaders only pass through our stages, so no boss belongs to its place. The stage is picked for contrast, and most
of them can swap.

![The eight bosses at game size](sketches/boss_concepts_max.png)

Drawn by `tools/boss_max_sketches.py` at the game's true size, over the real stages. Each boss has a sheet below: the
fight, the ship at twice its size with its parts named, and two more moments of the fight.

| Stage | Boss | What it is, and how you beat it | Takes after | Work |
|---|---|---|---|---|
| Ocean | [Arbalest](#1-arbalest-ocean) | a crossbow as big as a cruiser; cut its string while it is drawn | Eclipse, Lancer | medium |
| Earth | [Guillotine](#2-guillotine-earth) | a gate with a falling blade; shoot a gap in the blade before it drops | Prism | small |
| Clouds | [Nightfall](#3-nightfall-clouds) | a black wing full of silos; hit what it opens | Kite | medium |
| Edge of space | [Dynamo](#4-dynamo-edge-of-space) | a power plant that fences you in with lightning; break its insulators | Lodestone, Lantern | medium |
| Space | [Phalanx](#5-phalanx-space) | 31 shields that fly as a wall, a spear or a ring round you; every one you destroy is a gap | Liner, Rift | large |
| Alien descent | [Vault](#6-vault-alien-descent) | a strongroom; its door opens only to fire | War Halo, Warden | medium |
| Alien wastes | [Juggernaut](#7-juggernaut-alien-wastes) | a fortress inside its own track; the gaps you shoot come round again | Urchin, Warden | large |
| Alien city (final) | [Drydock](#8-drydock-alien-city-the-final-boss) | a shipyard building a battleship; wreck it before the ship is finished | Crescent, Hammer | large |

## What makes them hard

The Crescent ([`enemy-design.md`](../enemy-design.md) section 11) goes down in about 63 s with the gun alone, and with
rockets into its tanks in 11 s. These should take **2 to 3 minutes with the gun, and never less than one**. All numbers
here are first guesses to tune in play.

**Harder to kill**

- 1.7 to 3.6 times the metal of the Crescent, 3 hits per pixel (`hull`) where it has 2, and about 30 % armour where it
  has 16 %.
- Three layers: a defence to break first, then the weapons, then a critical part that is open only at times.
- No quick win through the tanks. One that blows up tears a big hole and takes a weapon along, but the ship flies on.

**Harder to survive**

- Always two kinds of fire: one takes room away (a lane, a blade, a beam, a fence, a ring), the other is aimed at you.
- Every weapon you destroy makes the others fire faster, and after each big loss it fights in a new way.
- Still fair, as every heavy attack in the game: it warns first, leaves a way out, and opens the ship while it lasts.

## 1. Arbalest (Ocean)

![Arbalest: the fight, the ship, two more moments](sketches/boss_max_arbalest.png)

634 x 310 px. A crossbow with the bridge of a warship on its stock.

- **Look**: ivory plates, crimson turrets, gold cam wheels. The whole ship moves when it shoots: rams bend the arms,
  the wheels turn, the string begins to glow, and then everything snaps forward.
- **Attacks**: it draws for 2 s while a lane lights up. Then a **bolt of 230 px** shoots down the screen, stops upright
  near the bottom with its fuse sparking, and bursts into two rings of shots after 3 s. Up to three stand there at once
  and take your room away, while four twin turrets cross their fire outside the lane.
- **Defence**: steel guards cover the arms from below, armour covers the middle. The wave of each shot sweeps your
  rounds and rockets out of the air.
- **Take it apart**: the string can be hit only while it is drawn. **Cut it then and that arm snaps forward and
  breaks**, with its turret. The racks beside the stock hold six more bolts and blow up like tanks. Without arms it
  fires its spare bolts as rockets, and the trigger house (critical) is open from both sides.
- **Uses**: the Lancer's marked lane, the Urchin's flung spines for the bolts, `limb.gd` for the arms.
- **Watch out**: the string is 3 px thin. Let shots that pass within 6 px of it count.

## 2. Guillotine (Earth)

![Guillotine: the fight, the ship, two more moments](sketches/boss_max_guillotine.png)

632 x 305 px. A gate of two towers, a reactor in its beam, and a blade on cables between them.

- **Look**: dark steel and violet, a gold crest on the blade, its edge and its rails in magenta light.
- **Attacks**: the rails light up down the whole screen for 1.5 s, then the **blade of 370 px drops** between them,
  stays down for 3 s and is winched up again. Six twin turrets fire across the gate. Two foot guns fire straight down
  outside the rails, so going round the blade costs you.
- **Defence**: while it is up, the blade hangs below the reactor and takes your shots. Each tower wears three shells of
  armour.
- **Take it apart**: **shoot a gap in the blade, and that gap is your way through** when it falls. Its six dark panels
  are thin, the bar above them is not. While the blade is down the reactor (critical) is bare. Without one winch the
  blade hangs crooked and cuts askew. Break the beam, and the two towers fight on alone, with a wire of light between
  them.
- **Uses**: `limb.gd` for the blade, the Lancer's lane for the warning, Gemini's wire for the end.
- **Watch out**: the gap has to fit your ship (56 px). Light up its edges once it does, or nobody will dare. The blade
  must never mend.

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

## 4. Dynamo (Edge of space)

![Dynamo: the fight, the ship, two more moments](sketches/boss_max_dynamo.png)

640 x 276 px. A rotor in a ring of copper coils, with a generator in ivory armour on each side.

- **Look**: gunmetal, ivory and copper, blue light. The rotor turns all the time, the fans too, and four stacks of
  ceramic insulators hang down like on a power line.
- **Attacks**: the four electrodes send **balls of lightning** down the screen. They stop, dashed lines join them for
  1 s, and then the lines burn: fences that cut the screen into lanes. The magnet drags you toward the ring, and so into
  the fences. Four twin turrets fire all the while.
- **Defence**: the magnet bends your rounds and rockets off their way. As long as the rotor turns, its shield is back
  2 s after it broke.
- **Take it apart**: **break an insulator and that lightning runs into its own generator**, burns it, and leaves the
  ship without a shield for 8 s. Every coil shot out makes the rotor slower and the pull weaker. At last the ring
  breaks free and rolls round the edge of the screen, with six arcs turning on it. Its hub is the critical part.
- **Uses**: the Lodestone's pull, Gemini's wires for the fences, the Arc's lightning.
- **Watch out**: the pull may never take you into a fence faster than you can fly out of it. Beams and the Railgun
  don't bend, so they are strong here.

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

## 6. Vault (Alien descent)

![Vault: the fight, the ship, two more moments](sketches/boss_max_vault.png)

612 x 280 px. A strongroom that flies. Its door is 243 px wide and holds as much metal as the whole Crescent.

- **Look**: thick blocks of gunmetal and a round door with teeth, eight locking bolts, a dial and a gold wheel. To
  open, the wheel turns, the bolts draw in one by one, and the door rolls aside on its rail like a gear.
- **Attacks**: open, a **beam as wide as your ship** burns for 3 s and turns after you. Shut, the door turns and
  strikes with its bolts, three at a time and 130 px out, at places marked before. Four triple turrets fire in fans.
- **Defence**: shut, the door takes everything; nobody shoots through that much armour in one fight. Rolled aside, it
  covers the two turrets on that side, but those can't fire either.
- **Take it apart**: the inside is open only while the beam burns: three rings to shoot through, then the core
  (critical). A bolt that is out can be shot off. **Break the rail and the door comes off**, rolls across the screen
  once, and the core lies bare from then on; the beam gets thinner but hardly stops.
- **Uses**: the Maw's beam, `limb.gd` for the door, marked lanes for the bolts.
- **Watch out**: waiting for a door is dull. Never shut for more than 6 s, and always the rail, a bolt or a turret to
  shoot at.

## 7. Juggernaut (Alien wastes)

![Juggernaut: the fight, the ship, two more moments](sketches/boss_max_juggernaut.png)

646 x 274 px. A fortress inside its own tank track: 30 armour plates run round it all the time.

- **Look**: olive armour, warning stripes, two big gear wheels, furnaces glowing behind grilles. In turn the plates
  carry a gun, a spike, or only armour.
- **Attacks**: ten gun plates fire the way they face as they pass, so the fire sweeps round the ship. The twin heavy
  cannon fires slow shells that burst into rings. Every 15 s it **comes down and grinds** with its spikes; the way out
  is at the sides.
- **Defence**: the belt covers the hull on every side. At the rear it welds new plates into the gaps, one every 4 s.
- **Take it apart**: shoot plates off faster than it can weld, and **a gap comes round to the front again** every 8 s:
  that is your shot at the hull. A new plate is red-hot and soft for 4 s. Hit a wheel through a gap and the belt stops:
  the gaps stay where they are, and nothing is welded any more. A torn belt whips its loose end across the screen.
  Inside, the furnaces blow up; the main turret is critical.
- **Uses**: `regrow()` for new plates, the Serpent's chain for the loose end, `limb.gd` for the plates.
- **Watch out**: 30 plates are 30 more bodies, as with the Phalanx. Each has to keep its damage as it goes round.

## 8. Drydock (Alien city, the final boss)

![Drydock: the fight, the ship, two more moments](sketches/boss_max_drydock.png)

672 x 348 px. A shipyard in the sky. Between its arms hangs a battleship, still bare ribs, and it is being finished
while you fight.

- **Look**: dark dock walls, gold cranes, welding arms throwing sparks, a ship in red primer that gets its steel plate
  by plate.
- **Attacks**: six dock turrets, and two cutting beams that close in from the sides. The **battleship's guns wake one
  by one** as its armour reaches them, and its bow cannon fires down a marked lane.
- **Defence**: the cranes hold the next plate between you and the ship, and four welding arms mend what you shoot off.
- **Take it apart**: every arm and crane you break slows the work. When the control tower falls, or the ship is
  finished after 2 minutes, the dock breaks up and the battleship sets sail **as finished as it is then**: a half-bare
  wreck with three guns, or a full warship with six turrets. That is the second fight, against a fast ship that turns
  its bow cannon on you.
- **Uses**: `regrow()` to build the ship, `limb.gd` for cranes and arms, the Maw's beam for the cutters.
- **Watch out**: the biggest of the eight, and two fights in one. The boss bar has to show how far the ship is
  finished, or nobody knows why to hurry.

## What they need first

1. **A script of its own**: `main._spawning` builds every boss as a plain `Enemy`. It has to pick the script (`MINDS`)
   and add the ship's `limbs()`, as `spawn_enemy` does.
2. **The boss bar**: `health()` counts only the ship's own body. It has to count the blade, the door or the shields
   too.
3. **Tanks that are only bombs**: today a ship goes down when its last tank has blown (`out_of_fuel()`). A boss needs a
   way to say that it doesn't.
4. **Phases**: something is lost (a string, a wheel, half the hull) and the boss fights in a new way.
5. **Ammo on the way**: crates come only from kills, so the second weapon would run dry in a fight this long.
   Containers (`cargo`) that leave ammo when cut off whole already work, on the Liner.
6. **Speed**: cutting through a joint checks the whole hull, about 20 ms on the Crescent, and these are up to 1.7 times
   as big. Big pieces that are bodies of their own keep that down.

The sprites can come from the sketches: `tools/boss_max_sketches.py` builds each ship from a height map at game size,
with the metals and the light of the real ships. The part mask and the json are missing.

## Where to start

With the **Guillotine**. It needs only one extra body, and its rule is the pixel damage itself: the hole you shoot is
the hole you fly through. It also brings steps 1 to 4, which the others need too. The **Dynamo** would be next: its
pull, wires and lightning already exist.

## Open questions

- Which ones get built, and for which stage?
- Is 2 to 3 minutes the right length for a boss fight?
- Should the first bosses be easier than the last ones? As written, all but the Drydock are about equally hard.

## Steps

- [x] Ideas and a sheet for each
- [ ] Pick the ones to build, and the first
- [ ] Points 1 to 4 of "What they need first"
- [ ] Build them one by one: generator in `tools/`, picture of the rule, time to kill measured, `boss` set in
  `stages/stages.gd`, the documents named in the [index](../index.md) updated
