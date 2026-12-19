# Game mechanics ideas

**Ideas only: nothing here is built, and only the shield carrier (W1) and the cargo ship
(W3) are decided.** They are picked to fit what makes this game different:
per-pixel damage, parts that tear off, and lasting damage to your own ship.

Effort is a rough guess (S, M or L) made from the design documents, not the code. Check it before planning.

## 1. Moves (always available)

| Idea | How it works | Effort |
|---|---|---|
| **Side-dash** | Quick burst in the direction you're moving, with a cooldown. Lost engines make it shorter, and a lost wing weakens it towards that side | S |
| **Barrel roll** | A dash variant: the ship turns edge-on, so its silhouette is thin for 0.4 s. Shots miss because there are fewer pixels to hit, not because you're invulnerable | M |
| **Ram boost** | Spend your whole shield on a short charge that grinds through whatever you hit | S |

## 2. Timed power-ups (8 to 15 s, from crates)

| Idea | How it works | Effort |
|---|---|---|
| **Laser pointer** | Aim line from the nose that stops at the first hull, plate or shield. Most useful when damage makes you fly crooked | S |
| **X-ray** | Highlights tanks, joints and critical parts on enemies. Also teaches new players where to shoot | S |
| **Invulnerability** | No pixel loss. Ramming becomes a weapon, so keep it to about 5 s | S |
| **Overdrive** | No heat, ammo or fuel use | S |
| **Slow time** | Enemies and their shots slow down, you don't | M |
| **Magnet** | Pulls in crates (and scrap, section 3) | S |
| **Reflector** | Your shield bounces shots back instead of absorbing them | S |

## 3. Repair

- **Repair crate**: restores X% of lost pixels, growing back from the edges of the holes. A torn-off wing
  needs several crates.
- **Scrap**: debris drops small pieces, and collecting them slowly regrows pixels. Rewards tearing ships
  apart over quick kills.
- **Repair or upgrade**: after the boss, show 3 slots to choose from - full repair, weapon tier or new weapon (gamble).

## 4. Enemies and world

- **Shield carrier**: projects one shield over a formation until you cut off its emitter. Picked, as the
  Lantern: [`ships.md`](ships.md).
- **Kamikaze**: a damaged enemy dives at you instead of stalling.
- **Cargo ship**: harmless, and drops whichever crate pods you cut off *intact*. Rewards precision. Picked, as the
  Liner: [`ships.md`](ships.md).
- **Waves and formations**: change current random spawn of enemies to more sofisticated system, where each wave is currated formation of few (2-5) ships with different purpose. (one shield carrier, 2 attackers, cargo ship, ...).

## 5. Checklist

Being listed here doesn't mean an idea is accepted. Each has a picture that explains it
([`game-design.md`](../game-design.md) section 1). Tick one when it is built, the tests pass and the
design documents describe it.

### Moves
- [ ] **M1** [Side-dash](../mechanics/side-dash.png)
- [ ] **M2** [Barrel roll](../mechanics/barrel-roll.png) (a dash variant, so after M1)
- [ ] **M3** [Ram boost](../mechanics/ram-boost.png)

### Timed power-ups
- [ ] **P1** [Laser pointer](../mechanics/laser-pointer.png)
- [ ] **P2** [X-ray](../mechanics/x-ray.png)
- [ ] **P3** [Invulnerability](../mechanics/invulnerability.png)
- [ ] **P4** [Overdrive](../mechanics/overdrive.png)
- [ ] **P5** [Slow time](../mechanics/slow-time.png)
- [ ] **P6** [Magnet](../mechanics/magnet.png) (crates first, scrap once R2 is built)
- [ ] **P7** [Reflector](../mechanics/reflector.png)

### Repair
- [ ] **R1** [Repair crate](../mechanics/repair-crate.png)
- [ ] **R2** [Scrap](../mechanics/scrap.png)
- [ ] **R3** [Repair or upgrade choice after the boss](../mechanics/repair-or-upgrade.png)

### Enemies and world
- [ ] **W1** [Shield carrier](../mechanics/shield-carrier.png)
- [ ] **W2** [Kamikaze](../mechanics/kamikaze.png)
- [ ] **W3** [Cargo ship](../mechanics/cargo-ship.png)
- [ ] **W4** [Waves and formations](../mechanics/waves.png) (uses W1 and W3 in its line-ups)
