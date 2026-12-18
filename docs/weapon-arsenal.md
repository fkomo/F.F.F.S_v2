# Weapon arsenal proposal: tiers, adjusters, crates

A design proposal for the whole game's weapon structure. **Nothing here is implemented.** The
current weapons and their rules are in [`weapon-design.md`](weapon-design.md); this extends them.
Sketches: `docs/sketches/weapons/` (regenerate with `python tools/weapon_sketches.py`).

---

## 1. Structure

Every weapon has three layers:

1. **Weapon**: a role and a counter (see `weapon-design.md` section 11). It sits in the
   **primary** (LMB) or **secondary** (RMB) slot.
2. **Tier 1 to 3**: changes the *pattern*, meaning how many shots and where they go. A higher
   tier puts more pixels on target.
3. **Adjusters (mods)**: change what *one shot* does. A weapon at tier N has **N mod slots**.

Every adjuster is a trade, not a free upgrade: it pays in rate, energy, heat, ammo or shield drain.

In data terms, a `WEAPONS` entry gains `tiers: [{...}, {...}, {...}]` (overrides on the base
entry) and `mods: [...]` (the adjusters it allows). Adjusters are small dicts of multipliers plus
flags, applied after the tier. The table stays data-driven.

## 2. Weapons

| Weapon | Slot | Role | Counter / throttle | T1 | T2 | T3 | New code |
|---|---|---|---|---|---|---|---|
| Gun | P | precise lines, cuts joints, picks off guns | plates / none | single | double (wing guns) | arc of 5 | table |
| Spread | P | close shotgun, strips surface pixels | plates, range | 5 pellets | 7 pellets | double volley | table |
| Flamer | P | sets the hull burning, cooks off tanks | plates don't burn, range 90 / fuel | torch | blowtorch | napalm blobs | **burning pixels** in `destructible.gd` |
| Rocket | S | deletes chunks | shields / ammo | dumbfire | salvo of 2 | swarm of 4, weak homing | homing |
| Laser | S | sustained cutter, burns through plates | hold on target / heat | beam | 3 px lance | prism split | split beam |
| Railgun | S | pierces a line of ships, core sniper | plates cost 5 energy / charge 0.8 s | slug | shock trail | trident (3 slugs) | charge input |
| Arc | S | shield breaker, chains through crowds | weak on hull, range 120 / heat | zap | chain of 3 | storm of 5, also via debris | `_fire_arc`, gun stun |
| Flak | S | anti-swarm: a shell bursts into shrapnel | weak vs a single armored ship / ammo | burst of 12 | burst of 18 | cluster of 3 bursts | reuses `shrapnel` |
| Saw | S | grinds grooves, cuts parts off | slow, plates bounce it / discs out | 1 disc | 2 discs | orbit, then fling | persistent projectile |
| Harpoon | S | tears parts off, yanks ships together | one target, slow / reload 1.5 s | hook | tether 2 ships | chain hook | cable + pull on a part |
| Gravity | S | pulls ships and debris into rams | slow setup / rare ammo | well | maw (bigger, longer) | mirror (eats bullets) | force field, uses `collide()` |

Notes:
- **Spread** could fold into Gun T3 to free a primary slot.
- **Harpoon and Gravity** are the most on-theme. They do damage through what the engine already
  does well: parts tearing off and pixel-exact rams.
- **Arc** fills the hole the balance rules leave: today only the laser drains shields well.
- **Flamer** is the costliest to build: burning pixels are per-frame work, the same perf risk as
  the flood fill.

## 3. Adjusters

Each weapon has a whitelist (shown on its sheet). Shared pool:

| Adjuster | Effect | Cost |
|---|---|---|
| Heavy | +energy, +crater | -rate |
| AP | goes through 1 plate pixel instead of stopping | -energy, -hull crater |
| Ricochet | bounces off a plate once instead of stopping | -energy after the bounce |
| Incendiary | hit pixels start burning (shares the Flamer system) | -shield drain |
| Explosive tip | small blast (r 4 to 6) on the first hull hit | energy 1: no line cutting |
| Ion | x2 shield drain | -hull damage |
| Velocity | +speed, tighter aim | -crater |
| Seeker | weak homing | -speed, -rate |
| Overcharge (laser, rail, arc) | +power | heats faster |
| Coolant (beams, flamer) | cools faster | -power |
| Magazine (ammo weapons) | +ammo cap, +ammo per crate | -blast / -fragments |
| Weapon-specific | Cluster (rocket), Quick charge (rail), Jump+ / EMP (arc), Napalm (flamer), Proximity (flak), Return (saw), Barbed / Magnet / Reel (harpoon), Wide / Long / Implode (gravity) | each pays in its throttle |

Enemy design decides which adjuster the player wants. Ion counters shielded waves, AP and
Ricochet counter armored ones, Incendiary counters tank-heavy ones. That makes the build matter.

## 4. Crates and drops

### 4.1 Three kinds (sketch `crates_1.png`)

| Kind | Looks | Gives | Frequency |
|---|---|---|---|
| **Weapon case** | tall armored case, weapon-colour bands, the weapon's icon | the weapon at T1, or **+1 tier** if you already hold it | rare |
| **Ammo box** | today's squat olive rocket crate, stencil stripes, the icon of what it refills | ammo for an ammo weapon you carry | common (50 % of kills, as today) |
| **Mod chip** | small green hex | one adjuster for the weapon in hand | uncommon |

Rules:
- **Ammo boxes only roll weapons you carry.** Lasers, arcs and flamers use heat or fuel, not
  ammo. A player with no ammo weapon gets no ammo boxes.
- **Weapon cases** for a weapon you don't hold replace the weapon *in the same slot*. The old one
  is dropped as a case behind you for a few seconds, so a misclick is recoverable.
- **Tier 3 plus another case of the same weapon** gives a mod chip instead.
- **A mod chip on a full weapon** pauses briefly (like the menu) and asks which mod to swap out.
  An alternative: it always replaces the oldest mod, so the game never pauses.

### 4.2 Sources

| Source | Drops | Sketch |
|---|---|---|
| Any kill | 50 % ammo box (as today) | `crates_2.png` DROP |
| Kill by tank chain / elite variant | 15 % weapon case or mod chip | |
| Enemy type themes its weapon cases | Warden (armored): Railgun, AP chip · War Halo (shielded): Arc, Ion chip · Hammer: Rocket, Flak · Strider: Saw, Harpoon · Kite swarms: Spread, Flak | |
| **Cycling case** | weapon case whose contents flip every 0.8 s; shooting it flips it at once, so the player times or shoots the pickup to get the weapon they want | `crates_2.png` CYCLING |
| **Supply drone** | a neutral drone crosses every ~90 s carrying a case on a cable; shoot the cable and the case falls, miss it and it leaves | `crates_3.png` DRONE |
| **Boss** | three pods: a tier-up, a mod, an ammo stack. Fly through one and the other two burst | `crates_3.png` BOSS |
| Pity timer | no weapon case for 3 waves: the next elite kill always drops one | |

### 4.3 Behaviour and feedback
- **Pop-out.** A crate pops out of the kill with a flash and a faint light beam, so it reads over
  busy ground. Then it drifts down at 45 px/s (as today) with the pulsing glow already in `main.gd`.
- **Pickup.** A 26 px magnet pulls it in (as today). A toast over the ship names it:
  `RAILGUN T2`, `+1 MOD SLOT`, `ROCKETS +4`. It uses the `pickup` sound; a tier-up gets a new,
  brighter sound.
- **Fragile ammo** (optional): an ammo box is a 12-HP pixel body. Overshoot it and its rockets
  cook off into nearby enemies. That's a risk and also a trick shot.
- **Death or tier loss** (undecided): keep everything until death, or lose one tier of the
  current weapon when the hull drops below 30 %. The second fits the "damage changes how you
  fly" core, but it can snowball.

## 5. Open decisions

1. Which new weapons to build first. Least new code: Railgun and Flak (mostly table data).
   Most on-theme: Harpoon. Last: Flamer (burning pixels).
2. Spread as its own weapon, or Gun T3?
3. Two weapons per slot (today: keys 1/2 and the wheel), or one per slot that swaps on pickup.
4. Mod swap UI: pause-and-pick, or auto-replace the oldest.
5. Lose a tier on heavy damage or not.

## 6. Sketches

| File | Shows |
|---|---|
| `weapon_<name>.png` (11 sheets) | each weapon at T1 / T2 / T3, on real ship sprites with real pixel damage; header: role, counter, adjusters |
| `crates_1.png` | the three crate kinds at 4x and at in-game size |
| `crates_2.png` | drop, pickup + toast, cycling case |
| `crates_3.png` | supply drone, boss reward pods, fragile ammo |

New 7x7 HUD icons for the proposed weapons (`rail`, `arc`, `flame`, `flak`, `saw`, `hook`,
`grav`, `mod`) are drafted in `tools/weapon_sketches.py` (`ICONS`). They would move to
`pixui.gd` once a weapon is built.
