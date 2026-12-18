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
| `name` | same as its key in `WEAPONS`; HUD label (bold font: capitals, digits, `- . : ! < >` only) and key into the HUD `ICON` map |
| `rate` | trigger pulls per second |
| `speed` | projectile speed, px/s |
| `accel`, `max_speed` | optional: the projectile speeds up after launch (rocket) |
| `energy` | solid pixels one projectile chews through before it is spent |
| `crater` | radius of the ragged hole per pixel hit (0 = just that pixel; each pixel in the radius goes with 60 % chance) |
| `pellets`, `spread` | optional: projectiles per pull, fanned evenly over `spread` radians. No current weapon uses them |
| `blast` | optional: explodes on first contact, a crater of this radius |
| `power` | beam only: pixels burned per second |
| `shield` | drain on an enemy shield per projectile (beam: per second) |
| `sound` | `Sfx` name played per pull (beam: looped while firing) |
| `color` | tracer, muzzle flash, impact sparks, HUD accent |

## 3. Current arsenal

| Weapon | Slot | Rate | Speed | Energy | Crater | Special | Shield drain |
|---|---|---|---|---|---|---|---|
| Gun | primary | 16 /s | 760 | 12 | 1 | alternates between surviving guns | 4 |
| Rocket | secondary | 2.5 /s | 140 → 560 (+900/s²) | 1 | 0 | blast 42, smoke trail, limited ammo | 40 |
| Laser | secondary | beam | instant | 400 px/s | 1 | overheats, hitscan along the ship's heading | 90 /s |

**Roles**
- **Gun**: precise. It cuts lines through parts, good for slicing joints and picking off guns.
- **Rocket**: limited ammo. It deletes chunks: tanks, cores, whole joints.
- **Laser**: a sustained cutter. It burns through anything given time (plates included), but you
  have to hold it on target and it overheats.

## 4. Slots, controls, ammo and heat

- One weapon per slot at a time, no switching; each has a tier 1-3 (`primary_tier`,
  `secondary_tier`). Tiers only show on the HUD badge so far; they don't change the weapon.
- The game starts with Gun and Rocket. Nothing in the game equips the Laser yet; set `secondary` in
  `main.gd` to try it. How weapons will be found is planned in [`weapon-arsenal.md`](weapon-arsenal.md).
- **Primary** (LMB) fires `WEAPONS[primary]`. Its cooldown is `1 / rate`.
- **Secondary** (RMB) fires `WEAPONS[secondary]`. It has its own cooldown, so primary and secondary fire together.
- **Rockets** use ammo:
  - you start with 6 and can carry at most 20 (`ROCKETS_START`, `ROCKETS_MAX`);
  - a destroyed enemy drops a crate with a 50 % chance, holding 2 to 4 rockets;
  - flying within 26 px of a crate collects it; anything over the cap stays in the crate.
- **Laser heat**: 2.5 s of beam overheats it (`HEAT_TIME`). It cools at 0.6 /s while off
  (`COOL_RATE`). Once overheated it won't fire again until it has **fully** cooled.

## 5. Where shots come from

- Shots leave from the player's **surviving guns** (`player.gun_positions()`, see the player's
  json `guns`).
  - Single-shot weapons alternate between guns.
  - Multi-pellet weapons and the laser use the first one (the nose gun).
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

- **Rocket blast** (`blast`, radius 42): a crater with a ragged edge (75 to 100 % of the radius
  per pixel), a charred ring 5 px wide around it, and a smoke spot as heavy as four hits.
  - Blast area grows with radius squared: radius 42 removes about 2x the pixels of radius 30.
- **Fuel tanks** set off by any weapon:
  - their **force** is the square root of the tank's pixel count;
  - force drives the fireball, a shock ring that pushes and dents nearby ships, and hot
    fragments that hole other ships;
  - the hull around the tank shatters into pieces; some are thrown through the air and smash
    into other ships, the rest fall;
  - all of that is free extra damage. **Hitting tanks in a crowd is the highest-value play.**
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
2. **Slot**: decide primary (LMB) or secondary (RMB); it goes in `primary` / `secondary`.
   A new secondary also needs its own branch in `_process` (anything but the Laser fires the rocket
   today) and its own ammo readout in `_draw_hud` (anything but the Rocket shows laser heat).
3. **HUD**:
   - an entry in `ICON` (`main.gd`) naming a 7 x 7 icon in `pixui.gd` `ICONS`; draw one if
     needed, and a type word in `KIND`;
   - a name the bold font can spell;
   - layout and style rules: [`ui-design.md`](ui-design.md) section 9.
4. **Sound**: a new `Sfx` name means a new entry in `tools/gen_sfx.py` (add it **last**, so the
   other sounds keep their random seed) and in `NAMES` / `VOLUME` in `sfx.gd`. Then run
   `python tools/gen_sfx.py` and reimport.
5. **Special behaviour**:
   - Anything the table can't express (homing, a beam, charge-up) gets its own function next to
     `_fire_laser` / `_fire_rocket`.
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
  laser 90/s, rocket 100/s at full rate). Enemy shields are 40, the boss's is 500 and the player's is 100.
- **Ammo and heat are the throttles.** A stronger weapon needs a harder throttle, not just a
  higher number.
- **Projectiles step 1 px.** Very fast or very many projectiles cost CPU per step. Keep the sum
  of `speed x projectiles on screen` reasonable, or step coarser where no enemy is near.

## 12. Checklist for a new weapon

- [ ] Clear role that isn't already covered; its counter named (plates, shields, distance, heat,
      ammo).
- [ ] Table entry complete: `name`, `crater`, `shield`, `sound`, `color`, plus `rate` / `speed` /
      `energy` or `power`.
- [ ] Primary or secondary, with a HUD icon, a `KIND` word and a name the bold font can spell.
- [ ] Damage goes through `_shield_at()` then `_impact()`: shield, plate and hull feedback all
      show.
- [ ] Sound generated (added last in `gen_sfx.py`), registered in `sfx.gd`, rate limited if it
      fires fast.
- [ ] Tests for hull damage, shield and plate behaviour; all three test suites pass.
