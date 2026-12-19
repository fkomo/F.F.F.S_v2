# Weapon arsenal plan: weapons, tiers, crates

The plan for the whole game's weapon structure. **All of it is in the game**: section 6 ticks
what is done. The weapons in the game and their rules are in
[`weapon-design.md`](weapon-design.md); this extends them.
Sketches: `docs/sketches/weapons/` (regenerate with `python tools/weapon_sketches.py`).

---

## 1. Structure

Every weapon has these layers:

1. **Weapon**: a role and a counter (see `weapon-design.md` section 11). It sits in the
   **primary** (LMB) or **secondary** (RMB) slot.
2. **Tier 1 to 3**: changes the *pattern*, meaning how many shots and where they go. A higher
   tier puts more pixels on target.

In data terms, a `WEAPONS` entry gains `tiers: [{...}, {...}, {...}]` (each one overrides the base
entry; they don't stack).

## 2. Weapons

| Weapon | Slot | Role | Counter / throttle | T1 | T2 | T3 | New code |
|---|---|---|---|---|---|---|---|
| Gun | P | precise lines, cuts joints, picks off guns | plates / none | single | double (wing guns) | arc of 5 | table |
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
- **Harpoon and Gravity** are the most on-theme. They do damage through what the engine already
  does well: parts tearing off and pixel-exact rams.
- **Arc** fills the hole the balance rules leave: today only the laser and rockets drain shields well.
- **Flamer** is the costliest to build: burning pixels are per-frame work, the same perf risk as
  the flood fill.

## 3. Crates and drops

### 3.1 Three kinds

Look: **style A, armored case** (`crates_style_a.png`): a riveted steel case about 21x23 px, colour bands
top and bottom, the 13x13 icon in a dark window. The ammo box is the olive variant with stencil stripes.

| Kind | Looks | Gives | Frequency |
|---|---|---|---|
| **Weapon case** | armored case, weapon-colour bands, the weapon's icon | the weapon at T1, or **+1 tier** if you already hold it | rare |
| **Weapon tier upgrade case** | tier upgrade icon with two possible colors - primary or secondary | upgrades current weapon tier | rare |
| **Ammo box** | ammo box icon | ammo for all weapons (primary/secondary) you carry | common (50 % of kills, as today) |

Rules:
- **Weapon cases** for a weapon you don't hold replace the weapon *in the same slot*. The old one
  is dropped as a case behind you for a few seconds, so a misclick is recoverable.
- **Tier 3 plus another case of the same weapon** gives nothing.

### 3.2 Sources

| Source | Drops |
|---|---|
| Any kill | one roll: 50 % ammo box, 6 % weapon case, 4 % tier case |
| Boss | always a tier case |
| Secondary at tier 3 | its tier cases become weapon cases with another secondary |

- **Death** : keep everything until death

## 4. Sketches

| File | Shows |
|---|---|
| `weapon_<name>.png` (10 sheets) | each weapon at T1 / T2 / T3, on real ship sprites with real pixel damage; header: role, counter, throttle. Ignore its ADJUSTERS line: that idea was dropped |
| `crates_style_a/b/c.png` | three crate looks (armored case, drop pod, hex canister): every weapon case, both tier cases, the ammo box at 4x and at in-game size |
| `crates_in_game.png` | style A in play: a kill drops ammo + a weapon case, swapping a weapon drops the old one behind, tier cases and their toasts |
| `icons_13.png` | 13x13 colour icons: the 10 weapons, tier up (primary / secondary colour), ammo |

The 13x13 icons are letter maps (`ICON13` in `tools/weapon_sketches.py`, one Sweetie 16 letter per
pixel; saw and gravity are generated). Those of built weapons are copied to
`ICONS13` in `pixui.gd`; copy the others when their weapon is built.
Regenerate parts with `python tools/weapon_sketches.py crates icons` (or `weapons`).

## 5. Open points

Not settled above, or in conflict with the current code. All answers below are **accepted**.
The last column is the step that uses each.

| OK | Question | Answer | Step |
|---|---|---|---|
| [x] | **Case sources.** 3.2 only lists ammo, so nothing drops weapon or tier cases | one roll per kill: 50 % ammo, 6 % weapon case, 4 % tier case, else nothing. Boss: always one tier case | B3, B4 |
| [x] | Starting loadout | Gun T1 + Rocket T1 (as today) | A3 |
| [x] | Which weapon a case holds | random among the weapons already built, either slot | B3 |
| [x] | Tier of a swapped-out weapon | the dropped case remembers its tier, lasts 4 s, can't be picked up in its first 0.5 s | B3 |
| [x] | Ammo box amount; weapons without ammo | 25 % of each carried weapon's maximum. Gun, Laser, Railgun, Arc, Saw and Harpoon need none, so a box does nothing for them | B2 |
| [x] | Ammo maximums | Rocket 20, Flak 20, Gravity 4, Flamer 100 fuel (10 s of fire) | B2 |
| [x] | Flamer out of fuel | a primary must never be dead: fuel also refills slowly when not firing | F1 |
| [x] | **Flak range.** The sheet says "bursts at the cursor", but the ship flies *to* the cursor | proximity fuse (16 px from an enemy), else bursts after 220 px | D1 |
| [x] | **Ships ramming ships** (Harpoon, Gravity). Today only the player rams, and `_separate()` pushes enemies apart | add enemy-enemy `collide()`, only for ships being pulled; `_separate()` skips those | E1 |
| [x] | Boss vs Harpoon / Gravity | the boss isn't moved; a hook can still tear off its parts | E1 |

## 6. Implementation checklist

Top to bottom: each phase builds on the ones before. Numbers on the sheets are starting values; the tuned ones are in `weapon-design.md`.

A weapon is ticked when:
- T1, T2 and T3 work, and shield, plate and hull each react as they should;
- it has its sound, HUD icon, `KIND` word and throttle readout;
- `tests/test_weapons.gd` covers each tier plus a shield and a plate, and all test suites pass;
- `weapon-design.md` is updated. (D to F were checked by tests and simulation, not yet by playing.)

### Phase A: foundation
- [x] **A1** Remove Spread: `WEAPONS`, `ICON`, `KIND`, its sound and test. Look weapons up by name, not index (`ROCKET_W`, `LASER_W` and the tests use indices)
- [x] **A2** `tiers` in `WEAPONS`, plus one function that merges the base entry with the current tier
- [x] **A3** Generic slots: each weapon brings its own fire function and throttle (rate, ammo and heat so far; charge comes with D2, reload is a slow `rate`), replacing the rocket-or-laser branches in `_process` and `_draw_hud`
- [x] **A4** 13x13 colour icons in `pixui.gd`, used by the HUD

### Phase B: crates
- [x] **B1** Style A crates drawn in game (case, tier case, ammo box), with glow and pickup toast
- [x] **B2** Ammo box refills every carried weapon that uses ammo
- [x] **B3** Weapon case: new weapon at T1, +1 tier if held, the old one drops behind
- [x] **B4** Tier case: primary and secondary; nothing at T3 (a secondary at T3 gets a case with another secondary instead)

### Phase C: tiers for the current weapons
- [x] **C1** Gun: single, double, arc of 5
- [x] **C2** Rocket: dumbfire, salvo, homing swarm
- [x] **C3** Laser: beam, lance, prism

### Phase D: new weapons on existing systems
- [x] **D1** Flak: burst, big burst, cluster (its shrapnel must not hit the player)
- [x] **D2** Railgun: slug, shock trail, trident (needs charge input; plates cost energy instead of stopping it)
- [x] **D3** Arc: zap, chain, storm (needs a gun stun on enemies)
- [x] **D4** Saw: disc, twin, orbit

### Phase E: pulling ships
- [x] **E1** Pull force on ships and ship-to-ship rams; measure the frame time (`collide()` scans every pixel of a ship)
- [x] **E2** Harpoon: hook, tether, chain
- [x] **E3** Gravity: well, maw, mirror

### Phase F: fire
- [x] **F1** Burning pixels in `destructible.gd`: spread, plates don't burn, tanks cook off; measure the frame time on the boss
- [x] **F2** Flamer: torch, blowtorch, napalm

### Phase G: finish
- [x] **G1** Balance pass over all 10 weapons: drop rates, ammo, shield drain per second (gun T3 drains up to 320/s), and the ~35 ms hitches when tier 3 weapons cut up the boss
- [x] **G2** every document in [`index.md`](index.md) matches the game
