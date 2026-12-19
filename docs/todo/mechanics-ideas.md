# Game mechanics ideas

**Ideas only: nothing here is decided or built.** They are picked to fit what makes this game different:
per-pixel damage, parts that tear off, and lasting damage to your own ship. The plan for more weapons is in
[`weapon-arsenal.md`](weapon-arsenal.md).

Effort is a rough guess (S, M or L) made from the design documents, not the code. Check it before planning.

## 1. Moves (always available)

| Idea | How it works | Effort |
|---|---|---|
| **Side-dash** | Quick burst in the direction you're moving, with a cooldown. Lost engines make it shorter, and a lost wing weakens it towards that side | S |
| **Barrel roll** | A dash variant: the ship turns edge-on, so its silhouette is thin for 0.4 s. Shots miss because there are fewer pixels to hit, not because you're invulnerable | M |
| **Ram boost** | Spend your whole shield on a short charge that grinds through whatever you hit | S |
| **Jettison** | Shed a damaged wing on purpose and launch it as a missile. You lose its lift and gun | M |
| **Focus** | Hold to fly slowly and steadily for precise joint cuts | S |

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
- **Graft**: catch a torn-off enemy part and bolt it onto your ship. An enemy wing gives lift, a turret gives
  a gun and a plate gives armor. Effort L.
- **Repair or upgrade**: after the boss, choose between a full repair and a weapon tier.

## 4. Enemies and world

- **Salvage bonus**: score for *how* you kill, such as stripping all guns, a tank chain or a crash onto
  another ship. Needs a score system.
- **Repair ship**: regrows the pixels of its neighbours, so it's the priority target.
- **Shield carrier**: projects one shield over a formation until you cut off its emitter.
- **Kamikaze**: a damaged enemy dives at you instead of stalling.
- **Cargo ship**: harmless, and drops whichever crate pods you cut off *intact*. Rewards precision.
- **Storm clouds**: hide ships, and lightning drains shields on both sides.

## 5. Suggested order

1. **Side-dash**: changes every second of play and ties into damage.
2. **Repair crate**: lasting damage currently has no way back.
3. **Laser pointer and X-ray**: a cheap first test of timed power-ups.
4. **Graft**, later, as the signature mechanic: the riskiest, but the most memorable.

Hold back on **slow time** and **invulnerability**: they're generic, and they sidestep the damage model
instead of using it.
