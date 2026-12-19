# New enemy ships: designs to choose from

**Ideas only: nothing here is decided or built.** Wanted: 1 cargo ship, 2 alien fighters, 1 shield bearer.
The sheets come from `tools/enemy_sketches.py`. Each card shows the ship at 2x, its part mask (hatched grey =
plate, orange = explodes, red dots = guns) and the ship in the game at true size.

## 1. Cargo ship (pick 1): no guns, medium armor

![Cargo ships](sketches/enemies_cargo.png)

| Design | How it plays | Plates |
|---|---|---|
| **A Mule** | Four pods on thin clamps. Cut a clamp and the pod drops whole: fits the cargo idea W3 best | 13 % |
| **B Barge** | Crates sunk into a flat hull behind a plated bow: you dig them out, and it takes the longest to kill | 16 % |
| **C Tanker** | Three fuel spheres. A bomb to set off next to its escort, but no loot to save | 16 % |

## 2. Alien fighters (pick 2): machines, not creatures

![Alien fighters](sketches/enemies_fighters.png)

| Design | How it plays | Plates |
|---|---|---|
| **A Rift** | Two blades held by one small heart: a narrow target that comes apart in halves | 17 % |
| **B Eclipse** | Dagger through a hollow ring. Shots pass through the gaps | 19 % |
| **C Prism** | Crystal with four shards on thin links: easy to strip, and its heart explodes | 12 % |
| **D Triskel** | Three arms and no nose, spins as it flies. Needs spinning added to `enemy.gd` | 32 % |
| **E Monolith** | Five slabs on short bars. A slab takes its rod with it | 13 % |
| **F Skew** | Lopsided: losing the blade and losing the pod make it fly differently | 9 % |

## 3. Shield bearer (pick 1): medium to high armor, two light guns

![Shield bearers](sketches/enemies_bearers.png)

The cyan orb is always the emitter: destroy it and the field is gone. This is the shield carrier W1 in
[`mechanics-ideas.md`](mechanics-ideas.md).

| Design | How it plays | Plates |
|---|---|---|
| **A Aegis** | Wall and field at the front only. Shoot through the slot or get around it | 25 % |
| **B Lantern** | Orb in an armored cage, field all around. Shoot into the open mouth from below | 26 % |
| **C Gemini** | Two towers with half a field each: one side opens at a time | 20 % |

## 4. What building them needs

- The damage test wants 4 guns on every enemy. The cargo ship (0) and the shield bearer (2) need an exception
  there and in [`enemy-design.md`](../enemy-design.md) section 8.
- A shield over other ships doesn't exist yet: today's shield hugs its own ship.
- Dropping intact pods as crates doesn't exist yet either.

## 5. Checklist

- [ ] Cargo ship picked
- [ ] Two fighters picked
- [ ] Shield bearer picked
- [ ] Picked designs added to [`ships.md`](ships.md)
- [ ] Picked designs moved to `tools/gen_ships.py` and built ([`enemy-design.md`](../enemy-design.md) sections 12 and 13)
