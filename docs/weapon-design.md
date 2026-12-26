# Weapon design manual

How the player's weapons (and enemy fire) work, what every number does, and what a new weapon
has to touch. Companion to [`enemy-design.md`](enemy-design.md): weapons only make sense against
the pixel bodies described there (parts, plates, tanks, shields).

All weapons live in the `WEAPONS` table at the top of `main.gd`. Numbers quoted here are the
current tuning; their source is named so you can check them.

---

## 1. The damage model in one paragraph

Every shot is resolved **per pixel**.
- **Projectiles** move **1 px per step**, so nothing tunnels through a thin wing however fast it
  flies.
- Each step that lands on a solid enemy pixel is a **hit**. A hit removes that pixel plus a
  ragged crater around it, chars the hull nearby and starts a smoke spot.
- A shot keeps going until its **energy** (pixels it can chew) runs out, it hits a **plate**
  (stops dead), it hits a **shield** (stops), or it leaves the screen.
- Removing pixels is what tears parts off, silences guns, cuts lift and sets off tanks. Damage is
  therefore about **where** pixels go, not hit points.

## 2. The WEAPONS table

One dictionary per weapon:

| Key | Meaning |
|---|---|
| `name` | same as its key in `WEAPONS`; HUD label (bold font: capitals, digits, `- . : ! < >` only) and key into `KIND` and the HUD icons |
| `slot` | `PRIMARY` or `SECONDARY`: the slot it goes in when picked up |
| `fire` | the method in `main.gd` that fires it, called with (weapon, delta): `_fire` for projectiles, `_fire_laser` for the beam |
| `rate` | trigger pulls per second, the same at every frame rate (leave out for a beam: it fires every frame) |
| `ammo`, `ammo_max` | optional throttle: rounds at the start and the most you can carry; one per pull |
| `heat_time` | optional throttle: seconds of continuous fire until it overheats |
| `cost`, `regen` | optional, with `ammo`: rounds per pull (default 1); rounds per second that come back while it isn't firing |
| `charge`, `full` | optional throttle: seconds to hold. Letting go fires it: from half charge one weaker shot, at full charge with the overrides in `full` |
| `range`, `fuse` | optional: px a shot flies, and px from an enemy's shield or hull or from an asteroid; at either, or on contact, it goes off (`_go_off`) |
| `burst`, `burst_life`, `cluster` | Flak: fragments, how long they fly, and shells it splits into first |
| `end_blast` | Flak, Gravity and Mines: radius of the crater blown into every ship and asteroid next to the burst, the closing well or the mine (`_blast_near`) |
| `well`, `reach`, `pull`, `mirror` | Gravity: seconds a well lasts, px it reaches, px/s it drags at its centre, px in which it swallows enemy shots |
| `flame`, `flame_r`, `flame_spread` | Flamer: seconds the hull burns, radius set alight, and chance per 0.1 s that a burning pixel lights a neighbour |
| `plate_cost`, `wake` | Railgun: energy a plate pixel costs instead of stopping the slug, and px to either side its trail tears |
| `from` | optional: where it leaves the ship (`_outlets`): `sides` (wing guns only), `tail` (the tail muzzle) or `hull` (needs no gun) |
| `tap` | optional: fires once per pull, however long the button is held |
| `aim`, `barrels` | Tailgun: how far off the tail it aims itself (rad), and streams that each pick a ship |
| `arm`, `string`, `magnet`, `latch` | Mines: seconds until armed, mines per round, px from which one is drawn to a hull, seconds it sits there before going off |
| `throw`, `reflect` | Nova (its radius is `reach`): px/s it pushes ships outward, and whether it turns enemy shots back |
| `drones`, `hits`, `rebuild`, `blocks`, `hunt` | Drones: how many, shots one survives, seconds to replace one, whether they stop shots, whether the trigger sends them out |
| `jitter` | optional: random extra angle per shot, rad |
| `tiers` | optional: `[{}, {}, {}]`, the keys each tier overrides in this entry (`_tiered()`). Tiers don't stack: tier 3 starts from the base entry too |
| `speed` | projectile speed, px/s |
| `accel`, `max_speed` | optional: the projectile speeds up after launch (rocket) |
| `energy` | solid pixels one projectile chews through before it is spent |
| `crater` | radius of the ragged hole per pixel hit (0 = just that pixel; each pixel in the radius goes with 60 % chance) |
| `pellets`, `spread` | optional: projectiles per pull, fanned evenly over `spread` radians (gun and rocket tier 3) |
| `wings` | optional: fires from every surviving wing gun at once instead of the nose gun |
| `homing` | optional: turns toward the enemy closest to straight ahead, at most this many rad/s; never toward one behind it or a faded Wraith |
| `blast` | optional: explodes on first contact, a crater of this radius |
| `power` | beam only: pixels burned per second |
| `width` | beam only, optional: how wide it is drawn; the cut's width comes from `crater` |
| `split`, `reach` | beam only, optional: the beam splits at the first hull pixel it meets into one cutter per angle in `split`, each up to `reach` px long and burning at full `power` |
| `shield` | drain on an enemy shield per projectile (beam: per second) |
| `sound` | `Sfx` name played per pull (beam: looped while firing) |
| `color` | tracer, muzzle flash, impact sparks, HUD accent |

## 3. Current arsenal

| Weapon | Slot | Rate | Speed | Energy | Crater | Special | Shield drain |
|---|---|---|---|---|---|---|---|
| Gun | primary | 16 /s | 760 | 12 | 1 | fires from the nose gun | 4 |
| Rocket | secondary | 2.5 /s | 140 → 560 (+900/s²) | 1 | 0 | blast 27, smoke trail, limited ammo | 16 |
| Laser | secondary | beam | instant | 400 px/s | 1 | overheats, hitscan along the ship's heading | 90 /s |
| Flamer | primary | 10 /s | 400 | 1 | 0 | 3 flames, range 150, burns 1.2 s in a 3 px radius | 4 per flame |
| Flak | secondary | 2 /s | 420 | 1 | 4 per fragment | blast 18 into ships next to the burst, 20 fragments, limited ammo | 12 per hit |
| Railgun | secondary | 0.8 s charge | 2400 | 200 | 1 | a plate pixel costs 5 energy instead of stopping it | 60 |
| Arc | secondary | beam | instant | 120 px/s | 1 | range 260, aims itself, stuns guns 1 s, overheats | 120 /s |
| Gravity | secondary | 1 /s | 240 | 1 | 0 | well of 2 s, reach 150, last blast 12; limited ammo | 20 |
| Broadside | secondary | 12 /s | 620 | 16 | 3 | one shell out of each wing gun, sideways; nothing ahead; overheats | 5 |
| Tailgun | secondary | 12 /s | 700 | 10 | 1 | fires backward from the tail, overheats | 5 |
| Mines | secondary | 1 per pull | - | - | 0 | dropped from the tail, arm in 0.5 s, fuse 16, blast 30; limited ammo | 40 |
| Nova | secondary | 2 /s | wave, 420 | 4 | 1 | radius 127.5, limited ammo | 40 |
| Drones | secondary | 8 /s each | 600 | 7 | 1 | one wingman that shoots on its own, range 260; rebuilt in 6 s | 3 |

The table shows tier 1. Higher tiers change the pattern; everything not listed stays the same:

| Weapon | Tier 2 | Tier 3 |
|---|---|---|
| Gun | **double**: two parallel streams from the wing guns | **arc**: five streams fanned over 0.56 rad, energy 10 |
| Rocket | **salvo**: two rockets from the wing guns for one round of ammo | **swarm**: four small rockets fanned over 1.6 rad for one round, homing 2.5 rad/s, blast 14, shield drain 5 each |
| Laser | **lance**: drawn 3 px wide, crater 2, overheats after 1.67 s instead of 2.5 s | **prism**: splits on the hull into three cutters (0 and ±0.7 rad), 40 px long |
| Flamer | **blowtorch**: wider cone of four, range 200 instead of 150, the fire spreads | **napalm**: lobbed blobs, range 300, burn 2.5 s in an 8 px radius and spread; 3 fuel each |
| Flak | **big burst**: blast 25, 32 fragments that fly further | **cluster**: splits into three shells, each with a blast of 16 and 16 fragments |
| Railgun | **shock trail**: also tears the hull about 4 px to either side | **trident**: full charge fires three slugs over 0.3 rad |
| Arc | **chain**: jumps to 2 more ships | **storm**: 5 jumps, also through falling debris |
| Gravity | **maw**: 3 s, reach 210, pulls harder | **mirror**: also swallows enemy shots within 70 px and throws them back at the end |
| Broadside | **battery**: three shells per side, side by side, energy 12, crater 2, shield drain 3 | **full salvo**: five per side, fanned over 0.7 rad, energy 12, crater 2, shield drain 2 |
| Tailgun | **turret**: aims itself at the nearest ship within 60° of the tail | **twin turret**: two barrels, two targets, 100° |
| Mines | **string**: four along your path for one round, 0.15 s apart | **limpets**: four that fly to a hull from 110 px, latch on and go off together after 1.2 s, blast 20 each |
| Nova | **shockwave**: radius 165, throws ships outward so they ram each other | **reflect**: the shockwave also turns enemy shots back |
| Drones | **pair**: one on each side; they also stop the shots that hit them | **hunters**: three; a pull sends them out to circle a ship each, the next calls them back |

**Roles**
- **Gun**: precise. It cuts lines through parts, good for slicing joints and picking off guns.
- **Rocket**: limited ammo. It deletes chunks: tanks, cores, whole joints.
- **Laser**: a sustained cutter. It burns through anything given time (plates included), but you
  have to hold it on target and it overheats.
- **Flamer**: sets the hull burning. Each burning pixel goes when its time is up, so damage comes late
  but reaches tanks and joints. Plates don't burn, and its range is limited. It needs air: in space (`fire`
  false in the stage's rules) it won't light, and no crate brings one there (`_burns` in `main.gd`).
- **Flak**: a shell that bursts 16 px from a ship or an asteroid, on contact, or after 300 px. The burst blows a crater into
  each of them within 30 px (`BLAST_REACH`), then its fragments hole whatever is around. Best in the middle of
  a group. Your own ship is safe from it.
- **Railgun**: hold to charge, let go to fire. The slug goes through every ship in line and through
  plates. Any shield stops it.
- **Arc**: aims itself at the nearest ship within 260 px, and higher tiers jump on up to 120 px
  from hull to hull (`ARC_HOP`). It drains shields fast and
  silences the guns of a ship without a shield for 1 s, while it burns small holes into the hull (`power` px a second, each
  with its crater). With no ship in reach it strikes the nearest asteroid, and an asteroid between you and the ship takes the bolt.
- **Gravity**: an orb that opens a well near a ship or an asteroid or after 200 px. What is in it is dragged together, ships
  grind each other down, then a small blast finishes it.
- **Broadside**: a stream of heavy shells from both flanks: fly between two ships. Plates stop it.
- **Tailgun**: for ships that slipped past; engines and tanks sit on the side it hits. With no ship in its arc
  a turret fires straight back. Plates stop it.
- **Mines**: blow up what follows you. They hang in the air where they were dropped, never hurt you, and stay
  until a ship or an asteroid comes near. A shield eats the blast. A limpet only goes for ships; one whose ship goes down
  comes loose and looks for another (`_move_mines`).
- **Nova**: for when you are surrounded. Strips a few pixels off the side of every ship and asteroid in reach, bit by bit as its ring
  passes over it (`_meet`, `_strip`), or drains its shield. The boss isn't thrown.
- **Drones**: weak guns, but they shoot at ships in any direction without you. Two enemy shots kill one; below tier 2 the
  shots go on. Swapped out they disappear, and a fresh pickup or a new tier comes with all of them
  (`_move_drones`). Below tier 3 the trigger does nothing.

## 4. Slots, controls, ammo and heat

- One weapon per slot at a time, no switching; `slots` in `main.gd` holds each slot's `weapon`, `tier`
  (1-3) and `cooldown`. What each tier does is in section 3.
- The game starts with Gun and Rocket, both at tier 1. Other weapons and tiers come from crates (below),
  or from the cheat-wheel (hold Q, `cheat.gd`), which gives any weapon at any tier with full ammo.
- **Primary** is LMB, **secondary** RMB. Each slot has its own cooldown (`1 / rate`), so both fire together. The part of a frame
  that is left over when a shot goes off counts for the next one, or the frame rate would set the pace.
- `_trigger()` runs every frame a slot's button is held. It checks the throttles the weapon has in the
  table (cooldown, ammo, heat), charges for the shot and calls the weapon's `fire` method.
- **Rocket, Flak, Gravity, Mines and Nova** use ammo:
  - Rocket and Nova start with 6 and Flak with 8, all three hold 20; Gravity starts with 2 and holds 4, Mines with 4 and 8 (`ammo`, `ammo_max`; what is left is in `main.ammo`, which
    only lists carried weapons);
  - ammo boxes refill them.
- **Fuel** (Flamer): 100, one per pull, so 10 s of fire. It comes back at 5 /s once you stop firing for
  0.3 s, so a primary is never dead for long.
- **Laser heat**: 2.5 s of beam overheats it (`heat_time`; 1.67 s at tier 2). It cools at 0.6 /s while off
  (`COOL_RATE`). Once overheated it won't fire again until it has **fully** cooled. The Arc uses
  the same heat and overheats after 3 s, and so do the Tailgun and the Broadside, whose shots each add their share.
  Another secondary starts cool (`_fresh`).
- **Charge** (Railgun): lost when the boss falls or a scene begins with the button held. Letting go then fires nothing.
- **Rebuild** (Drones): a lost drone is replaced after 6 s, one at a time.

**Crates** (`_on_enemy_destroyed`, `_crate`, `_open` in `main.gd`). Each kill rolls once, also a ship that was shot down and
leaves the screen before it lands. A crate never comes in lower than 60 px above the bottom, where you couldn't get it; flying within
26 px (`PICKUP_R`) of it opens it.

| Crate | Chance | Gives |
|---|---|---|
| Ammo box | 50 % (`AMMO_DROP`) | 25 % of the maximum (`AMMO_BOX`) for every carried weapon that uses ammo. If none needs it, the box stays |
| Weapon case | 6 % (`WEAPON_DROP`) | a random weapon from `WEAPONS` at tier 1 with its starting ammo, or one tier up if you carry it already |
| Tier case | 4 % (`TIER_DROP`) | one tier up for the primary (yellow) or the secondary (cyan), picked at random. If the secondary is already at tier 3, its case becomes a weapon case with a random other secondary at tier 1 |
| Power-up | 12 % (`POWER_DROP`) | one of the five in section 14, picked at random |
| Repair crate | 12 % (`REPAIR_DROP`) | regrows 15 % of the ship (section 15). If nothing is missing, it stays |
| Golden crate | 1 % (`LIFE_DROP`) | one more life ([`game-design.md`](game-design.md) section 5). With 9 (`LIVES_MAX`) none drops, and one that lies there stays |

- The boss drops none of these: after it the player chooses one of three cards (section 15).
- A container cut off a Liner intact is a crate too: [`enemy-design.md`](enemy-design.md) section 12.
- A tier case for a primary at tier 3, or a second copy of a weapon at tier 3, is used up for nothing. So is
  a secondary tier case that dropped before the secondary reached tier 3.
- **Swapping**: the old weapon drops 48 px beside the ship in a case that keeps its tier and rounds. It
  can't be picked up for the first 0.5 s and lasts 4 s (`SWAP_WAIT`, `SWAP_TIME`), shown by the ring
  around it. Fly over it to undo the swap. The boss's random weapon asks first instead (section 15).

## 5. Where shots come from

- Shots leave from the player's **surviving guns** (`player.gun_positions()`, see the player's
  json `guns`).
  - Weapons fire from the first one (the nose gun); if it is gone, from the next one that works.
  - Weapons with `wings` fire from both wing guns at once. With one wing gone they lose that stream;
    with both gone they fall back to the nose gun.
- A gun dies when more than half of the 3 x 3 pixels around its muzzle are gone. Losing a wing
  loses its gun, so **damage to the player weakens their firepower**.
- The **tail muzzle** (`tail` in the player's json, `player.tail_position()`) serves Tailgun and Mines. It dies like a
  gun, but no other weapon uses it.
- The Broadside needs its wing guns: lose a wing, lose that side.
- With no guns left, nothing else fires. Nova and Drones need none.
- Shots follow the ship's **heading**: a banked, damaged ship fires off-angle.

## 6. What a shot meets, in order

At each 1 px step a player shot checks:

1. **Enemy shield**: does the step lie inside an enemy forcefield (the hull outline + 5 px), or in a Lantern's field the
   shot didn't start in ([`enemy-design.md`](enemy-design.md) section 7)?
   - The shield is drained by the weapon's `shield` value, the shot **stops**, and cyan sparks
     plus a "shield" zap play.
   - A rocket bursts on the shield with a small explosion.
   - The laser beam ends at the shield edge and drains `shield` per second.
2. **Armor plate**: a plate pixel takes **1 hit** (it has `armor` hits).
   - A gun round or pellet **stops dead** and glances off: white sparks skip away, there is a
     flash and a "ricochet" ping. The hull is not holed.
   - The laser spends one unit of power per plate hit, so a plate with 5 hits per pixel takes 5x
     as long to burn.
   - A rocket still detonates; its blast takes 2 hits off every plate pixel in it.
3. **Hull**: the pixel and its crater go and the hull is charred.
   - Hot sparks, a chip in the hull's own colour, a flash and a "hit" tick play.
   - The shot loses 1 energy and continues if it has any left.

An **asteroid** (space, [`enemy-design.md`](enemy-design.md) section 13) is met like a hull with no shield: every
weapon chips it, the beams and the pointer stop on it, and it takes 2 hits per pixel. It is cover for both sides. What aims
itself (homing rockets, limpets, turrets, drones) looks for ships only; the Arc takes an asteroid if there is no ship.

Then, when the enemy updates:
- explosive parts that were hit blow (see `enemy-design.md` section 5);
- parts whose joints are broken tear off;
- the ship dies if its core or a critical part is gone.

## 7. Explosions caused by weapons

- **Rocket blast** (`blast`, radius 27; 14 for the tier 3 swarm): a crater with a ragged edge (75 to 100 % of the radius
  per pixel), a charred ring 5 px wide around it, and a smoke spot as heavy as four hits.
  - Blast area grows with radius squared: radius 27 removes about half the pixels of radius 38.
- **Fuel tanks** set off by any weapon:
  - their **force** is the square root of the tank's pixel count;
  - force drives the fireball, a shock ring that pushes and dents nearby ships, and hot
    fragments that hole other ships;
  - the hull around the tank shatters into pieces; some are thrown through the air and smash
    into other ships, the rest fall;
  - all of that is free extra damage. **Hitting tanks in a crowd is the highest-value play.**
- **Pulled ships** (`_pull`, `_crashes_between`): ships dragged by a gravity well or thrown by a Nova ram each other, and
  overlapping pixels grind away on both. If one has its shield up, only the other loses pixels; if both
  do, both shields drain 40 /s. The boss is too heavy to be moved. A well drags asteroids too.
- **Fire** (`destructible.ignite`, `_burn`): burning pixels flicker in the sprite and go when their time is
  up, like any other hole, so fire cuts joints and sets off tanks. At most 600 px burn per ship.
- **Ramming**: overlapping pixels grind away on both ships. With the player's shield up, only the
  enemy loses pixels and the shield drains 0.4 per pixel ground away.
- All that touches takes its hits 60 times a second (`TOUCH`, `main._touch`), at every frame rate.

## 8. Enemy fire

`ENEMY_SHOT` in `main.gd`:
- speed 240 px/s, energy 3, crater 1;
- aimed at the player with ±0.12 rad error; a ship that faces the player (`"face"`, [`enemy-design.md`](enemy-design.md)
  section 4) fires straight along its front instead, with the same error, so it only hits once it has turned to you;
- every working gun fires together, every 1.2 to 2.6 s.
- announced: the muzzles glow for the last 0.4 s before a burst (`Fx.warm_up`);
- drawn to be dodged (`Fx.enemy_shot`, `Fx.enemy_shot_glow`): a solid pink ball, about 9 px wide with a dark rim, above ships and
  smoke, with a white core, a halo and a short tail as light on top. The rim and the solid ball keep it readable on bright
  ground, where light alone washes out. The look is wider than the hit: a shot still hits with the one pixel in its middle.

Some ships attack in other ways ([`enemy-design.md`](enemy-design.md) section 14): the Urchin flings its spines, the Maw burns a beam
(`BEAM`), the Hive sends out wasps, which fire like the rest, the Lancer charges, and the Gemini sweep a wire (`WIRE`) that cuts enemies too.
Beams, wires and the light of the Solstice and the Black Sun hum with a sound of their own (`beam` in `sfx.gd`), so you hear them beside your Laser.
Two ships turn the player's own shots: the Lodestone bends them and the Facet's mirrors throw them back.

In later loops of a run ([`game-design.md`](game-design.md) section 4) shots fly faster, guns reload faster, and some guns are swapped for a fan, a repeater, a
mortar or a missile launcher, which glow in their own colour ([`enemy-design.md`](enemy-design.md) section 8).

Against the player:
- **Shield up**: it absorbs each shot for 12 (out of 100), and recharges after 1 s without
  hits at 35 /s. The "shield down" warble plays when it breaks.
- **Shield down**: shots hole the hull; lost wings or engines slow the ship and drag it
  sideways, and lost guns weaken its fire (section 5).
- **Drones** can be hit too. A Gravity mirror and a tier 3 Nova send shots back.
- **Asteroids** stop enemy shots too, and lose pixels to them.

## 9. Feedback every weapon must give

The player should be able to tell, without the HUD, what each shot did:

| Event | Visual | Sound |
|---|---|---|
| fire | muzzle flash in the weapon colour (bigger for pellets / rocket), tracer; fire, lightning, railgun, gravity, nova and drones have their own look (`weapon_fx.gd`) | `sound` |
| hull hit | sparks back out of the hole, chip of hull colour, flash, char, smoke spot | `hit` (rate limited) |
| plate hit | white glancing sparks, flash, no hole | `ricochet` |
| shield hit | cyan / pink sparks on the field edge, impact ring on the shield | `shield` |
| blast | fireball, white core, ring, smoke, screen shake | `boom` / `boom_big` |

**Special looks** (`weapon_fx.gd`, fed by `_move_flames` and `_update_distort` in `main.gd`):
- **Flamer**: some 900 flames a second, white at the nozzle, then yellow, orange and red, ending in wisps of
  smoke. They splash off hull and shields but are only for show; the invisible `flame` shots do the burning.
  Burning hull gives off flames too.
- **Arc**: jagged bolts with side branches and a claw of forks at each strike, redrawn 20 times a second.
- **Railgun**: purple. The slug leaves a discharge that hangs for 0.5 s: a fading core, two strands unwinding
  round it and shock rings, while `distort.gdshader` makes the air along it ripple and its colours split.
- **Gravity**: a wormhole. Spiral arms run into a bright turning rim round a black throat, with matter
  streaking in; the shader swirls ships and ground toward it. The mirror adds a ring of glass shards with the
  swallowed shots circling inside.
- **Mines**: spiked balls whose light starts blinking inside a ring once armed, and fast on a hull.
- **Nova**: force waves. A flash, then four rings one behind the other, each a white crest with its pressure fading out
  behind it, sparks and air torn along, while the shader pushes ships and ground outward under the first one and splits
  their colours. Turning purple shards behind the first wave when it reflects.
- **Drones**: Pucks, not aircraft: flat hexagonal discs with lights chasing round the rim and a soft halo, a dome on top
  whose twin barrels turn to what they shoot and kick when they fire. They spark once one more hit would kill them.

Rapid sounds are rate limited per name (`GAP` in `sfx.gd`) so 16 rounds a second don't turn
into noise.

## 10. Adding a weapon

1. **Table**: add a dictionary to `WEAPONS` with at least `name`, `crater`, `shield`, `sound` and
   `color`. Projectiles also need `rate`, `speed` and `energy`; beams need `power`.
   Every weapon needs `fire`, and at least one throttle if it is a secondary.
2. **Slot**: decide primary (LMB) or secondary (RMB) and set `slot`.
   Weapon cases then drop it on their own. The HUD shows a secondary's ammo as a rocket rack (up to
   20 rounds) and its heat as a bar; every other throttle has a bar
   too. A new kind of throttle needs a check in `_trigger` and a readout in `_readout`.
3. **HUD**:
   - a 13 x 13 icon under the weapon's name in `pixui.gd` `ICONS13` (drawn as text;
     the format is explained above the table), and a type word in `KIND`;
   - a name the bold font can spell;
   - what it does at each tier, in a few words, in `ABOUT` in `reward.gd`: the cards after a boss show it;
   - layout and style rules: [`ui-design.md`](ui-design.md) section 9.
4. **Sound**: a new `Sfx` name means a new entry in `tools/gen_sfx.py` (add it **last**, so the
   other sounds keep their random seed) and in `NAMES` / `VOLUME` in `sfx.gd`. A sound that hums on while
   the weapon works also goes in `LOOPS`. Then run `python tools/gen_sfx.py` and reimport.
5. **Special behaviour**:
   - Anything the table can't express (a chain, charge-up) gets its own function next to
     `_fire_laser` or `_fire_arc`, named in the weapon's `fire`. A shot that does something at its range or
     near a ship goes in `_go_off`; something that stays in play gets its own list and `_move_...`
     function, like the wells, mines and drones.
   - It must still resolve damage through `_impact()`, so shields, plates, ricochets and effects
     all work, and it must go through `_absorb()` (shots, beams) or `_soak()` (blasts, bolts) first.
6. **Tests** (`tests/test_weapons.gd`): fire it at the test plane (`plane_at`, shield off) and
   assert what it should remove. Also add one assert each for its behaviour on a shield and on
   a plate.
7. **Sketch**: every weapon, planned or built, has one picture of its three tiers side by side, kept in
   the repo as `docs/weapons/<name>.png`. Add the weapon to `tools/weapon_sketches.py` and run it before
   building. The picture stays after the weapon is built and goes only when the weapon does. It shows the
   idea of each tier; where its numbers differ from `WEAPONS`, the table is right.

## 11. Balance rules

- **Every weapon must have a counter and a niche.** Plates exist to punish spray. Shields exist
  to punish slow single hits. Tanks reward precision.
- **Nothing ignores plates for free.** A weapon that gets through armor pays in ammo (rocket),
  heat (laser) or rate.
- **Energy x crater sets how deep a round digs.** High energy means a line that slices parts off
  (gun). Low energy over many pellets means surface stripping. Don't give one weapon
  both.
- **Shield drain per second** should be comparable across weapons (gun 64/s,
  laser 90/s, rocket 40/s at full rate, all at tier 1). Higher tiers with every shot on target: gun 128
  and 320/s, rocket 80 and 50/s, laser unchanged. Simulated against a still ship, the later weapons drain: Flamer
  80 to 95/s, Arc 86/s (cooling included), Flak 172 / 260 / 510 (while its ammo
  lasts), Railgun 70 / 70 / 190, Tailgun 40 / 40 / 80 (cooling included). At full rate: Broadside 60 / 108 / 120 per side
  until it overheats, Nova 80 while its ammo lasts, Drones 24 / 48 / 72. Mines take 40 each. Gravity stays under 30/s: it
  needs the primary to open the shield. Enemy shields are 40, the boss's is 500 and the player's is 100.
- **Case odds**: weapon cases pick evenly from all 13 weapons, so a given one is in 1 of 13 and a second copy
  of something you carry in 2 of 13. Tiers come mostly from tier cases, so the odds stay as they are.
- **Ammo and heat are the usual throttles.** A stronger weapon needs a harder throttle, not just a
  higher number.
- **Projectiles step 1 px.** Very fast or very many projectiles cost CPU per step. Keep the sum
  of `speed x projectiles on screen` reasonable, or step coarser where no enemy is near. A beam steps 1 px too, but asks only
  the bodies near its line (`main._along`).

## 12. Checklist for a new weapon

- [ ] Clear role that isn't already covered; its counter named (plates, shields, distance, heat,
      ammo).
- [ ] Sketch of all three tiers in `docs/weapons/<name>.png`.
- [ ] Table entry complete: `name`, `slot`, `fire`, its throttle, `crater`, `shield`, `sound`, `color`, plus `rate` / `speed` /
      `energy` or `power`.
- [ ] Primary or secondary, with a HUD icon, a `KIND` word, a name the bold font can spell and its three texts in `ABOUT` (`reward.gd`).
- [ ] Damage goes through `_absorb()` or `_soak()`, then `_impact()`: shield, plate and hull feedback all
      show.
- [ ] Sound generated (added last in `gen_sfx.py`), registered in `sfx.gd`, rate limited if it
      fires fast.
- [ ] Tests for hull damage, shield and plate behaviour; all three test suites pass.

## 13. Moves

**Switched off for now**: `MOVES` in `main.gd` is false, so the keys do nothing and no text in the game names them. The code and its tests stay;
how to bring them back is in [`todo/moves.md`](todo/moves.md). What they do when switched on (`player.gd`; the keys are read in
`main._unhandled_input`), always available and with no pickup needed:

| Move | Key | What it does | Cost |
|---|---|---|---|
| Side-dash | A / D | 1300 px/s for 0.16 s straight left / right, some 200 px | 1.5 s cooldown |
| Ram boost | E | 900 px/s straight ahead, 0.6 s with a full shield, less with less | the whole shield; needs 40 |

- Lost engines make a dash shorter. A lost wing weakens it toward that side.
- In a ram boost each enemy pixel the ship touches takes 3 hits (`RAM_POWER`) every 60th of a second and your hull loses none to the
  contact. Shots still hurt, and the shield is at 0.
- After flying past the cursor, the cursor comes along; otherwise the ship would fly straight back.

## 14. Power-ups

`POWERS` in `main.gd`; `powers` holds the seconds left. A second one of the same kind starts its time over, different
ones run side by side. They come from crates, or from the inner ring of the cheat-wheel (hold Q).

| Power-up | Time | Effect |
|---|---|---|
| POINTER | 15 s | a line from the nose gun to the first shield or hull (`_aim_end`) |
| INVULNERABLE | 5 s | the hull loses no pixels; rams take 3 hits per pixel and cost no shield. Shots still drain the shield |
| SLOW TIME | 8 s | enemies and their shots run at 35 % (`SLOW`, `Enemy.slow`) |
| MAGNET | 15 s | crates and scrap fly to the ship from anywhere, except a weapon just swapped out |
| REFLECTOR | 12 s | the shield throws shots back without draining. With the shield down it does nothing |

A new one needs an entry in `POWERS`, an icon under the same name in `ICONS13`, a check of `_on(name)` where it acts,
and a test.

## 15. Repair

- Lost pixels grow back from the edges of the holes, over time (`player.repair`, `destructible.regrow`). A torn-off
  part grows out of its joint and holds while it does (`grafted`); its guns, lift and thrust come back with its
  pixels. A blown reactor comes back empty: it can't explode again.
- **Repair crate**: 15 % of the ship (`REPAIR_BOX`), so a lost wing takes several.
- **Scrap**: a part torn off an enemy that is still in one piece otherwise leaves up to 6 pieces, by its size. Each
  regrows 3 px, lasts 9 s and flies to you from 70 px. A ship that blows up leaves none: tearing apart pays, quick
  kills don't.
- **After the boss** three cards come up (`main._offer`, `reward.gd`), and a click takes one: FULL REPAIR, TIER UP for the weapon whose tier is
  lower, or RANDOM WEAPON, one you don't carry, at tier 1. With nothing to repair or to raise that card is grey and can't be taken. After 25 s
  (`LEAVE_WAIT`) without a click the ship flies on with nothing. How it looks and works: [`ui-design.md`](ui-design.md) section 8.
- **Take or keep**: the random weapon shows what it is before you decide. Two cards take its place (`_offer_swap`), TAKE with the new
  weapon and KEEP with the one it would replace, each with its tier. KEEP changes nothing. TAKE is final: the old weapon doesn't drop
  beside you as it does with a weapon case. There are another 25 s for it.
- **Between stages nothing is repaired**, nor between loops: the ship arrives with the pixels, parts, weapons, tiers and ammo it left with. Only what a crate was
  still growing back is finished, fire goes out and the shield is full (`player.settle`). So after a boss a repair
  competes with a better weapon.
- **After a defeat** the new ship is whole. It has the weapons, tiers and ammo the stage began with: [`game-design.md`](game-design.md) section 5.
