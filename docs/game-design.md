# Game design manual

The mechanics of the game, one picture each, and the rule for adding one. The details and numbers are in the
documents linked below.

## 1. Every mechanic has a picture

- Every mechanic, planned or built, has one **simple picture that explains it**, kept in the repo as
  `docs/mechanics/<name>.png`. Someone who has never played should get the mechanic from the picture alone.
- It has **two panels**: before and after, or without and with. Each has a title and at most two short lines.
  One idea per picture, on a plain background, with the real ship sprites.
- No tuning numbers in it: they change, and the picture would be wrong.
- Draw it **before building**: add the mechanic to `tools/mechanic_sketches.py` and run
  `python tools/mechanic_sketches.py <name>`.
- The picture stays after the mechanic is built. Redraw it when the mechanic changes, and delete it only
  when the mechanic is dropped.

Weapons follow the same rule with their own pictures: [`weapon-design.md`](weapon-design.md) section 10.

## 2. Mechanics in the game

| Mechanic | In short | Picture | Details |
|---|---|---|---|
| Pixel damage | every hit removes pixels; there are no hit points | [picture](mechanics/pixel-damage.png) | [`weapon-design.md`](weapon-design.md) section 1 |
| Tearing off | a part falls off when most of its joint is shot through | [picture](mechanics/tearing-off.png) | [`enemy-design.md`](enemy-design.md) section 2 |
| Weak points | a ship dies with its cockpit or core | [picture](mechanics/weak-points.png) | `enemy-design.md` section 3 |
| Flight damage | lost wings and engines make a ship slow and crooked; enemies stall | [picture](mechanics/flight-damage.png) | `enemy-design.md` section 4 |
| Fuel tanks | one hit sets them off, and the blast reaches other ships | [picture](mechanics/fuel-tanks.png) | `enemy-design.md` section 5 |
| Armor plates | stop gun rounds dead | [picture](mechanics/armor-plates.png) | `enemy-design.md` section 6 |
| Shields | take hits before the hull and recharge | [picture](mechanics/shields.png) | `enemy-design.md` section 7 |
| Shield carrier | the Lantern's field covers the ships around it until its emitter is lost | [picture](mechanics/shield-carrier.png) | `enemy-design.md` section 7 |
| Gun loss | a destroyed gun stops firing | [picture](mechanics/gun-loss.png) | `enemy-design.md` section 8 |
| Ramming | touching ships grind each other's pixels away | [picture](mechanics/ramming.png) | `weapon-design.md` section 7 |
| Crates | destroyed enemies drop ammo, weapons and tiers | [picture](mechanics/crates.png) | `weapon-design.md` section 4 |
| Cargo ship | a container cut off the Liner intact becomes a crate | [picture](mechanics/cargo-ship.png) | `enemy-design.md` section 12 |
| Side-dash | a quick burst the way you are moving | [picture](mechanics/side-dash.png) | `weapon-design.md` section 13 |
| Barrel roll | a slower dash, edge-on: fewer pixels to hit | [picture](mechanics/barrel-roll.png) | `weapon-design.md` section 13 |
| Ram boost | the whole shield for a charge that grinds through ships | [picture](mechanics/ram-boost.png) | `weapon-design.md` section 13 |
| Laser pointer | a line to the first hull, plate or shield ahead | [picture](mechanics/laser-pointer.png) | `weapon-design.md` section 14 |
| X-ray | shows tanks, joints and critical parts | [picture](mechanics/x-ray.png) | `weapon-design.md` section 14 |
| Invulnerability | no pixel loss, and rams hurt more | [picture](mechanics/invulnerability.png) | `weapon-design.md` section 14 |
| Overdrive | shots cost no ammo, heat, fuel or shield | [picture](mechanics/overdrive.png) | `weapon-design.md` section 14 |
| Slow time | enemies and their shots crawl | [picture](mechanics/slow-time.png) | `weapon-design.md` section 14 |
| Magnet | crates and scrap come to you | [picture](mechanics/magnet.png) | `weapon-design.md` section 14 |
| Reflector | your shield throws shots back | [picture](mechanics/reflector.png) | `weapon-design.md` section 14 |
| Repair crate | lost pixels grow back from the edges of the holes | [picture](mechanics/repair-crate.png) | `weapon-design.md` section 15 |
| Scrap | torn-off parts leave pieces that regrow a few pixels | [picture](mechanics/scrap.png) | `weapon-design.md` section 15 |
| Repair or upgrade | the boss leaves three crates, you take one | [picture](mechanics/repair-or-upgrade.png) | `weapon-design.md` section 15 |
| Kamikaze | some crippled enemies dive at you instead of stalling | [picture](mechanics/kamikaze.png) | `enemy-design.md` section 4 |
| Waves | enemies come in formations, each ship with a job | [picture](mechanics/waves.png) | `enemy-design.md` section 13 |

Mechanics that aren't built yet belong in [`todo/`](todo/), with their pictures here.

## 3. Checklist for a new mechanic

- [ ] Picture in `docs/mechanics/<name>.png`, drawn before building.
- [ ] It works with the damage model (pixels, parts, lasting damage) and doesn't sidestep it.
- [ ] Tests for what it does; all three test suites pass.
- [ ] Row added to section 2, details in the document that covers it, its step ticked in `docs/todo/`.
- [ ] `README.md` explains it to players.
