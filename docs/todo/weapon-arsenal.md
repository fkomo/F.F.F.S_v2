# Weapon arsenal plan: sides and back

The plan for seven more weapons. All are accepted, **none is built yet**. The weapons in the game and the rules
every weapon follows are in [`weapon-design.md`](../weapon-design.md).

Most of the new ones cover what today's weapons can't: the **sides and the back**. Today a ship that gets past
you usually leaves the screen unharmed.

Sketches: `docs/sketches/weapons/idea_<name>.png`, each weapon at its three tiers (regenerate with
`python tools/weapon_sketches.py`). Numbers here and on the sheets are starting values to tune.

---

## 1. Weapons

P = primary (LMB), S = secondary (RMB).

| Weapon | Slot | Covers | Role | Counter | Throttle | T1 | T2 | T3 |
|---|---|---|---|---|---|---|---|---|
| Broadside | S | sides | heavy shells from both flanks: fly between two ships | plates, nothing ahead | slow reload | 1 shell per side | 3 per side | 5 per side, fanned over 0.7 rad |
| Tailgun | S | back | shoots ships that slipped past, into their engines | plates, blind ahead | heat | one stream straight back | turret: aims itself within 60° of the tail | two barrels, two targets, 100° |
| Mines | S | back | dropped behind, blow up what follows | sit still, shields | ammo | 1 mine, blast 30 | string of 4 for one ammo | limpets: fly to a hull, latch on, go off together |
| Wire | S | back, area | a cutting wire that ships fly into | placed ahead of time, shields snap it | 1 out | from a post to your tail, 3 s | between two posts, 5 s | triangle of three posts |
| Ricochet | P | sides, by bounce | gets around armor and hits from the side | hard to aim, weak head on | low rate, 5 /s | 1 bolt, 2 bounces | 2 bolts in a V | each bounce splits a bolt in two |
| Nova | S | all around | a ring around the ship when surrounded | short range, shallow cuts | 40 of your own shield | ring, radius 85 | radius 110, throws ships outward | also reflects enemy shots |
| Drones | S | all around | small wingmen that shoot at the nearest ship | enemy fire kills them, weak guns | rebuild 6 s | 1 drone | 2, also block shots | 3, sent out to circle a ship each |

## 2. What each one needs

| Weapon | Reuses | New |
|---|---|---|
| Broadside | `_fire`, `rate` as the reload | shots at an angle to the heading, from the flanks |
| Tailgun | `_fire`, laser heat | a muzzle at the tail; picking a target inside an arc |
| Mines | ammo, `fuse`, `blast`, `_go_off` | a list of mines that stay in play; latching onto a hull |
| Wire | `_impact`, `_shield_at` | posts; cutting along a line every frame |
| Ricochet | `_move_bullets` | bouncing off screen edges, plates and shields |
| Nova | `_pull` with a negative speed, ship-to-ship rams, the Gravity mirror | ring damage; a throttle that spends the player's shield |
| Drones | `_fire`, target picking from the Tailgun | small ships of your own that can be shot down; a rebuild timer |

## 3. Open points

Proposed answers. Settle each before its step.

| OK | Question | Proposal | Step |
|---|---|---|---|
| [ ] | Broadside muzzles | the wing guns: lose a wing, lose that side | A1 |
| [ ] | Tailgun muzzle | a spot on the tail that dies like a gun when its pixels are gone; it doesn't count as a gun for other weapons | A2 |
| [ ] | Do mines and wire posts hurt the player? | no | B1, B2 |
| [ ] | Do mines and posts scroll with the ground? | no, they hang in the air where you left them | B1, B2 |
| [ ] | Ricochet off plates | the bolt still costs the plate its hit, like any round | C1 |
| [ ] | Nova with too little shield | it doesn't fire below 40 shield | C2 |
| [ ] | Nova and Wire against the boss | the boss isn't thrown; the wire cuts it like any hull | B2, C2 |
| [ ] | Drones when swapped out | they disappear, and the next pickup starts with full drones | D1 |
| [ ] | Weapon cases pick from 15 weapons instead of 8, so a second copy gets rarer | keep the odds, check again in the balance pass | E1 |

## 4. Checklist

Top to bottom: cheap ones first, and each phase uses what the one before added.

A weapon is ticked when the checklist in `weapon-design.md` section 12 is done for all three tiers, and
`weapon-design.md` describes it.

### Phase A: shooting sideways and back
- [ ] **A1** Broadside: cannon, battery, full salvo
- [ ] **A2** Tailgun: fixed, turret, twin turret

### Phase B: things left behind
- [ ] **B1** Mines: mine, string, limpet
- [ ] **B2** Wire: trail, tripwire, fence; measure the frame time with the fence on the boss

### Phase C: bounce and ring
- [ ] **C1** Ricochet: bounce, mirrored, split; cap the number of bolts
- [ ] **C2** Nova: ring, shockwave, reflect

### Phase D: wingmen
- [ ] **D1** Drones: wingman, pair, hunters

### Phase E: finish
- [ ] **E1** Balance pass: shield drain per second, throttles, crate odds with 15 weapons
- [ ] **E2** Every document in [`index.md`](../index.md) matches the game
