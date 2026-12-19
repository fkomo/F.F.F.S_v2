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
| `rate` | trigger pulls per second (leave out for a beam: it fires every frame) |
| `ammo`, `ammo_max` | optional throttle: rounds at the start and the most you can carry; one per pull |
| `heat_time` | optional throttle: seconds of continuous fire until it overheats |
| `cost`, `regen` | optional, with `ammo`: rounds per pull (default 1); rounds per second that come back while it isn't firing |
| `charge`, `full` | optional throttle: seconds to hold. Letting go fires it: from half charge one weaker shot, at full charge with the overrides in `full` |
| `discs` | optional throttle: how many can be out at once (Saw) |
| `range`, `fuse` | optional: px a shot flies, and px from an enemy's shield or hull; at either, or on contact, it goes off (`_go_off`) |
| `burst`, `burst_life`, `cluster` | Flak: fragments, how long they fly, and shells it splits into first |
| `well`, `reach`, `pull`, `end_blast`, `mirror` | Gravity: seconds a well lasts, px it reaches, px/s it drags at its centre, radius of the last blast, px in which it swallows enemy shots |
| `hook`, `reel`, `pull`, `pins` | Harpoon: hooks per cable, seconds until the part rips, px/s ships are dragged together, and whether one hook goes on through a line of ships |
| `flame`, `flame_r`, `flame_spread` | Flamer: seconds the hull burns, radius set alight, and chance per 0.1 s that a burning pixel lights a neighbour |
| `plate_cost`, `wake` | Railgun: energy a plate pixel costs instead of stopping the slug, and px to either side its trail tears |
| `jitter` | optional: random extra angle per shot, rad |
| `tiers` | optional: `[{}, {}, {}]`, the keys each tier overrides in this entry (`_tiered()`). Tiers don't stack: tier 3 starts from the base entry too |
| `speed` | projectile speed, px/s |
| `accel`, `max_speed` | optional: the projectile speeds up after launch (rocket) |
| `energy` | solid pixels one projectile chews through before it is spent |
| `crater` | radius of the ragged hole per pixel hit (0 = just that pixel; each pixel in the radius goes with 60 % chance) |
| `pellets`, `spread` | optional: projectiles per pull, fanned evenly over `spread` radians (gun and rocket tier 3) |
| `wings` | optional: fires from every surviving wing gun at once instead of the nose gun |
| `homing` | optional: turns toward the enemy closest to straight ahead, at most this many rad/s; never toward one behind it |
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
| Rocket | secondary | 2.5 /s | 140 → 560 (+900/s²) | 1 | 0 | blast 42, smoke trail, limited ammo | 40 |
| Laser | secondary | beam | instant | 400 px/s | 1 | overheats, hitscan along the ship's heading | 90 /s |
| Flamer | primary | 10 /s | 260 | 1 | 0 | 3 flames, range 95, burns 1.2 s in a 3 px radius | 4 per flame |
| Flak | secondary | 1.5 /s | 320 | 1 | 3 per fragment | bursts into 12 fragments, limited ammo | 12 per hit |
| Railgun | secondary | 0.8 s charge | 2400 | 200 | 1 | a plate pixel costs 5 energy instead of stopping it | 60 |
| Arc | secondary | beam | instant | 30 px/s | 1 | range 120, aims itself, stuns guns 1 s, overheats | 120 /s |
| Saw | secondary | 1 disc out | 200 (80 while cutting) | - | 3 | 4 s or 3 bounces | 12 per bounce |
| Harpoon | secondary | 1 per 1.5 s | 520 | 1 | 1 | rips the hooked part off | 20 |
| Gravity | secondary | 1 /s | 240 | 1 | 0 | well of 2 s, reach 150, last blast 12; limited ammo | 20 |

The table shows tier 1. Higher tiers change the pattern; everything not listed stays the same:

| Weapon | Tier 2 | Tier 3 |
|---|---|---|
| Gun | **double**: two parallel streams from the wing guns | **arc**: five streams fanned over 0.56 rad, energy 10 |
| Rocket | **salvo**: two rockets from the wing guns for one round of ammo | **swarm**: four small rockets fanned over 1.6 rad for one round, homing 2.5 rad/s, blast 22, shield drain 12 each |
| Laser | **lance**: drawn 3 px wide, crater 2, overheats after 1.67 s instead of 2.5 s | **prism**: splits on the hull into three cutters (0 and ±0.7 rad), 40 px long |
| Flamer | **blowtorch**: wider cone of four, range 125 instead of 95, the fire spreads | **napalm**: lobbed blobs, range 190, burn 2.5 s in an 8 px radius and spread; 3 fuel each |
| Flak | **big burst**: 18 fragments that fly further | **cluster**: splits into three shells, each bursting into 12 |
| Railgun | **shock trail**: also tears the hull about 4 px to either side | **trident**: full charge fires three slugs over 0.3 rad |
| Arc | **chain**: jumps to 2 more ships | **storm**: 5 jumps, also through falling debris |
| Saw | **twin**: two discs out | **orbit**: both discs circle the ship for up to 6 s, grinding and eating enemy shots; the next pull flings them |
| Harpoon | **tether**: a second hook on another ship drags the two together | **chain**: one hook pins up to 4 ships on its line and drags them together |
| Gravity | **maw**: 3 s, reach 210, pulls harder | **mirror**: also swallows enemy shots within 70 px and throws them back at the end |

**Roles**
- **Gun**: precise. It cuts lines through parts, good for slicing joints and picking off guns.
- **Rocket**: limited ammo. It deletes chunks: tanks, cores, whole joints.
- **Laser**: a sustained cutter. It burns through anything given time (plates included), but you
  have to hold it on target and it overheats.
- **Flamer**: sets the hull burning. Each burning pixel goes when its time is up, so damage comes late
  but reaches tanks and joints. Plates don't burn, and its range is short.
- **Flak**: a shell that bursts 16 px from a ship or after 220 px. Best in the middle of a group; a single
  ship catches only a few fragments. Your own ship is safe from them.
- **Railgun**: hold to charge, let go to fire. The slug goes through every ship in line and through
  plates. Any shield stops it.
- **Arc**: aims itself at the nearest ship within 120 px. It drains shields fast and
  silences the guns of a ship without a shield for 1 s, but hardly hurts the hull.
- **Saw**: a slow disc that grinds a groove. It bounces off plates, shields and screen edges, three times
  or for 4 s.
- **Harpoon**: hooks a part and rips it off after about a second; the thicker the joint, the longer. In the
  core it only tears a hole. One cable at a time.
- **Gravity**: an orb that opens a well near a ship or after 200 px. Ships in it are dragged together and
  grind each other down, then a small blast finishes it.

## 4. Slots, controls, ammo and heat

- One weapon per slot at a time, no switching; `slots` in `main.gd` holds each slot's `weapon`, `tier`
  (1-3) and `cooldown`. What each tier does is in section 3.
- The game starts with Gun and Rocket, both at tier 1. Other weapons and tiers come from crates (below).
- **Primary** is LMB, **secondary** RMB. Each slot has its own cooldown (`1 / rate`), so both fire together.
- `_trigger()` runs every frame a slot's button is held. It checks the throttles the weapon has in the
  table (cooldown, ammo, heat), charges for the shot and calls the weapon's `fire` method.
- **Rocket, Flak and Gravity** use ammo:
  - Rocket and Flak start with 6 and hold 20, Gravity starts with 2 and holds 4 (`ammo`, `ammo_max`; what is left is in `main.ammo`, which
    only lists carried weapons);
  - ammo boxes refill them.
- **Fuel** (Flamer): 100, one per pull, so 10 s of fire. It comes back at 5 /s once you stop firing for
  0.3 s, so a primary is never dead for long.
- **Laser heat**: 2.5 s of beam overheats it (`heat_time`; 1.67 s at tier 2). It cools at 0.6 /s while off
  (`COOL_RATE`). Once overheated it won't fire again until it has **fully** cooled. The Arc uses
  the same heat and overheats after 3 s.

**Crates** (`_on_enemy_destroyed`, `_crate`, `_open` in `main.gd`). Each kill rolls once; flying within
26 px (`PICKUP_R`) of a crate opens it.

| Crate | Chance | Gives |
|---|---|---|
| Ammo box | 50 % (`AMMO_DROP`) | 25 % of the maximum (`AMMO_BOX`) for every carried weapon that uses ammo. If none needs it, the box stays |
| Weapon case | 6 % (`WEAPON_DROP`) | a random weapon from `WEAPONS` at tier 1 with its starting ammo, or one tier up if you carry it already |
| Tier case | 4 % (`TIER_DROP`); the boss always drops one | one tier up for the primary (yellow) or the secondary (cyan), picked at random. If the secondary is already at tier 3, its case becomes a weapon case with a random other secondary at tier 1 |

- A tier case for a primary at tier 3, or a second copy of a weapon at tier 3, is used up for nothing. So is
  a secondary tier case that dropped before the secondary reached tier 3.
- **Swapping**: the old weapon drops 48 px beside the ship in a case that keeps its tier and rounds. It
  can't be picked up for the first 0.5 s and lasts 4 s (`SWAP_WAIT`, `SWAP_TIME`), shown by the ring
  around it. Fly over it to undo the swap.

## 5. Where shots come from

- Shots leave from the player's **surviving guns** (`player.gun_positions()`, see the player's
  json `guns`).
  - Weapons fire from the first one (the nose gun); if it is gone, from the next one that works.
  - Weapons with `wings` fire from both wing guns at once. With one wing gone they lose that stream;
    with both gone they fall back to the nose gun.
- A gun dies when more than half of the 3 x 3 pixels around its muzzle are gone. Losing a wing
  loses its gun, so **damage to the player weakens their firepower**.
- With no guns left, nothing fires.
- Shots follow the ship's **heading**: a banked, damaged ship fires off-angle.

## 6. What a shot meets, in order

At each 1 px step a player shot checks:

1. **Enemy shield**: does the step lie inside an enemy forcefield (the hull outline + 5 px)?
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

Then, when the enemy updates:
- explosive parts that were hit blow (see `enemy-design.md` section 5);
- parts whose joints are broken tear off;
- the ship dies if its core or a critical part is gone.

## 7. Explosions caused by weapons

- **Rocket blast** (`blast`, radius 42; 22 for the tier 3 swarm): a crater with a ragged edge (75 to 100 % of the radius
  per pixel), a charred ring 5 px wide around it, and a smoke spot as heavy as four hits.
  - Blast area grows with radius squared: radius 42 removes about 2x the pixels of radius 30.
- **Fuel tanks** set off by any weapon:
  - their **force** is the square root of the tank's pixel count;
  - force drives the fireball, a shock ring that pushes and dents nearby ships, and hot
    fragments that hole other ships;
  - the hull around the tank shatters into pieces; some are thrown through the air and smash
    into other ships, the rest fall;
  - all of that is free extra damage. **Hitting tanks in a crowd is the highest-value play.**
- **Pulled ships** (`_pull`, `_crashes_between`): ships dragged by a cable or a well ram each other, and
  overlapping pixels grind away on both. If one has its shield up, only the other loses pixels; if both
  do, both shields drain 40 /s. The boss is too heavy to be dragged, but a hook still tears off its parts.
- **Fire** (`destructible.ignite`, `_burn`): burning pixels flicker in the sprite and go when their time is
  up, like any other hole, so fire cuts joints and sets off tanks. At most 600 px burn per ship.
- **Ramming**: overlapping pixels grind away on both ships. With the player's shield up, only the
  enemy loses pixels and the shield drains 0.4 per pixel ground away.

## 8. Enemy fire

`ENEMY_SHOT` in `main.gd`:
- speed 240 px/s, energy 3, crater 1;
- aimed at the player with ±0.12 rad error;
- every working gun fires together, every 1.2 to 2.6 s.

Against the player:
- **Shield up**: it absorbs each shot for 12 (out of 100), and recharges after 1 s without
  hits at 35 /s. The "shield down" warble plays when it breaks.
- **Shield down**: shots hole the hull; lost wings or engines slow the ship and drag it
  sideways, and lost guns weaken its fire (section 5).

## 9. Feedback every weapon must give

The player should be able to tell, without the HUD, what each shot did:

| Event | Visual | Sound |
|---|---|---|
| fire | muzzle flash in the weapon colour (bigger for pellets / rocket), tracer | `sound` |
| hull hit | sparks back out of the hole, chip of hull colour, flash, char, smoke spot | `hit` (rate limited) |
| plate hit | white glancing sparks, flash, no hole | `ricochet` |
| shield hit | cyan / pink sparks on the field edge, impact ring on the shield | `shield` |
| blast | fireball, white core, ring, smoke, screen shake | `boom` / `boom_big` |

Rapid sounds are rate limited per name (`GAP` in `sfx.gd`) so 16 rounds a second don't turn
into noise.

## 10. Adding a weapon

1. **Table**: add a dictionary to `WEAPONS` with at least `name`, `crater`, `shield`, `sound` and
   `color`. Projectiles also need `rate`, `speed` and `energy`; beams need `power`.
   Every weapon needs `fire`, and at least one throttle if it is a secondary.
2. **Slot**: decide primary (LMB) or secondary (RMB) and set `slot`.
   Weapon cases then drop it on their own. The HUD shows a secondary's ammo as a rocket rack (up to
   20 rounds) and its heat as a bar; fuel, charge and reload have bars
   too. Another kind of throttle needs a check in `_trigger` and a readout in `_hud_throttle`.
3. **HUD**:
   - a 13 x 13 icon under the weapon's name in `pixui.gd` `ICONS13` (drawn as text;
     `ICON13` in `tools/weapon_sketches.py` has the same format), and a type word in `KIND`;
   - a name the bold font can spell;
   - layout and style rules: [`ui-design.md`](ui-design.md) section 9.
4. **Sound**: a new `Sfx` name means a new entry in `tools/gen_sfx.py` (add it **last**, so the
   other sounds keep their random seed) and in `NAMES` / `VOLUME` in `sfx.gd`. A sound that hums on while
   the weapon works also goes in `LOOPS`. Then run `python tools/gen_sfx.py` and reimport.
5. **Special behaviour**:
   - Anything the table can't express (a chain, charge-up) gets its own function next to
     `_fire_laser` or `_fire_arc`, named in the weapon's `fire`. A shot that does something at its range or
     near a ship goes in `_go_off`; something that stays in play gets its own list and `_move_...`
     function, like the saws, cables and wells.
   - It must still resolve damage through `_impact()`, so shields, plates, ricochets and effects
     all work, and it must check `_shield_at()` first.
6. **Tests** (`tests/test_weapons.gd`): fire it at the test plane (`plane_at`, shield off) and
   assert what it should remove. Also add one assert each for its behaviour on a shield and on
   a plate.

## 11. Balance rules

- **Every weapon must have a counter and a niche.** Plates exist to punish spray. Shields exist
  to punish slow single hits. Tanks reward precision.
- **Nothing ignores plates for free.** A weapon that gets through armor pays in ammo (rocket),
  heat (laser) or rate.
- **Energy x crater sets how deep a round digs.** High energy means a line that slices parts off
  (gun). Low energy over many pellets means surface stripping. Don't give one weapon
  both.
- **Shield drain per second** should be comparable across weapons (gun 64/s,
  laser 90/s, rocket 100/s at full rate, all at tier 1). Higher tiers with every shot on target: gun 128
  and 320/s, rocket 200 and 120/s, laser unchanged. Simulated against a still ship, the later weapons drain: Flamer
  80 to 95/s, Arc 86/s (cooling included), Flak 64 / 102 / 234, Railgun 70 / 70 / 190. Saw, Harpoon and
  Gravity stay under 30/s: they need the primary to open the shield. Enemy shields are 40, the boss's is 500 and the player's is 100.
- **Ammo and heat are the throttles.** A stronger weapon needs a harder throttle, not just a
  higher number.
- **Projectiles step 1 px.** Very fast or very many projectiles cost CPU per step. Keep the sum
  of `speed x projectiles on screen` reasonable, or step coarser where no enemy is near.

## 12. Checklist for a new weapon

- [ ] Clear role that isn't already covered; its counter named (plates, shields, distance, heat,
      ammo).
- [ ] Table entry complete: `name`, `slot`, `fire`, its throttle, `crater`, `shield`, `sound`, `color`, plus `rate` / `speed` /
      `energy` or `power`.
- [ ] Primary or secondary, with a HUD icon, a `KIND` word and a name the bold font can spell.
- [ ] Damage goes through `_shield_at()` then `_impact()`: shield, plate and hull feedback all
      show.
- [ ] Sound generated (added last in `gen_sfx.py`), registered in `sfx.gd`, rate limited if it
      fires fast.
- [ ] Tests for hull damage, shield and plate behaviour; all three test suites pass.
