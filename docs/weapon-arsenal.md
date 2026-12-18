# Weapon arsenal proposal: tiers, adjusters, crates

A design proposal for the whole game's weapon structure. **Nothing here is implemented.** The
current weapons and their rules are in [`weapon-design.md`](weapon-design.md); this extends them.
Sketches: `docs/sketches/weapons/` (regenerate with `python tools/weapon_sketches.py`).

---

## 1. Structure

Every weapon has these layers:

1. **Weapon**: a role and a counter (see `weapon-design.md` section 11). It sits in the
   **primary** (LMB) or **secondary** (RMB) slot.
2. **Tier 1 to 3**: changes the *pattern*, meaning how many shots and where they go. A higher
   tier puts more pixels on target.

In data terms, a `WEAPONS` entry gains `tiers: [{...}, {...}, {...}]` (overrides on the base
entry).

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
- **Arc** fills the hole the balance rules leave: today only the laser drains shields well.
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
| Any kill | 50 % ammo box (as today) |

- **Death** : keep everything until death

## 4. Sketches

| File | Shows |
|---|---|
| `weapon_<name>.png` (10 sheets) | each weapon at T1 / T2 / T3, on real ship sprites with real pixel damage; header: role, counter, adjusters |
| `crates_style_a/b/c.png` | three crate looks (armored case, drop pod, hex canister): every weapon case, both tier cases, the ammo box at 4x and at in-game size |
| `crates_in_game.png` | style A in play: a kill drops ammo + a weapon case, swapping a weapon drops the old one behind, tier cases and their toasts |
| `icons_13.png` | 13x13 colour icons: the 10 weapons, tier up (primary / secondary colour), ammo |

The 13x13 icons are letter maps (`ICON13` in `tools/weapon_sketches.py`, one Sweetie 16 letter per
pixel; saw and gravity are generated). They can move to `pixui.gd` as strings once a weapon is
built. Regenerate parts with `python tools/weapon_sketches.py crates icons` (or `weapons`).
