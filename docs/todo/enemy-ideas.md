# New enemy ships: designs to choose from

**Ideas only: nothing here is built.** Everything is picked, and the
picked ships are planned in [`ships.md`](ships.md): Lantern, Triskel, Rift, Eclipse, Skew, Prism and the dark Liner.
The sheets come from `tools/enemy_sketches.py`. Each card shows the ship enlarged, its part mask (hatched grey =
plate, orange = explodes, red dots = guns) and the ship in the game at true size.

## 1. Small cargo ship (dark Liner picked): no guns

About 60 px, half the size of a normal enemy. Round shapes and soft colours, so it reads as harmless.

![Small cargo ships](sketches/enemies_cargo_small.png)

| Design | How it plays | Plates |
|---|---|---|
| **A Bauble** | One crate in a glass globe: crack the glass without hitting the crate | 7 % |
| **B Spool** | Three coils between two discs. Losing a disc brings it down | 9 % |
| **C Carousel** | Six cans around a hub, turning. Snip them off one by one. Shares the Triskel's spinning | 12 % |
| **D Cradle** | Two floats with a slung crate. One strap to cut, and the crate drops whole | 15 % |
| **E Hexpack** | Six cells around a window: every cell is cargo | 12 % |
| **F Train** | A round tug pulling two cars. Cut a coupling and everything behind it comes off | 17 % |

On the Carousel and the Hexpack the cargo also carries the ship: take too much and it goes down.

### Between the Hexpack and the Bauble

![Hexpack and Bauble mixed](sketches/enemies_cargo_mix.png)

Every crate sits in a glass globe: crack the glass away and the crate comes loose whole.

| Design | How it plays | Plates |
|---|---|---|
| **G Terrarium** | One big globe in a hex frame, carried by four small pods, so taking the crate doesn't bring it down | 8 % |
| **H Trefoil** | Three hex cells with a globe each. It flies on two cells, not on one | 11 % |
| **I Cluster** | The Hexpack with a globe in all six cells. The crates are tiny, 5 px | 6 % |

### Variations of the Cluster

![Cluster variations](sketches/enemies_cargo_cluster.png)

| Design | How it plays | Plates |
|---|---|---|
| **I1 Clear** | The same six cells in one colour, with thinner rims and bigger crates | 7 % |
| **I2 Liner** | Lamp in front, engine behind, five crates. The middle one is the hardest to take | 7 % |
| **I3 Kernel** | One big crate, carried by the small cells around it | 4 % |
| **I4 Diamond** | Four big cells, the biggest crates of the packs | 9 % |
| **I5 Loose** | Five cells on thin links, turning: cut a link and cell and crate drop together | 8 % |

On all but the Kernel the cells with the crates also carry the ship.

### The Liner, plain

![Plain Liner](sketches/enemies_cargo_liner.png)

The Liner's shape is the one to go with, but simpler and less colourful: it is a working ship. Five sealed hex
containers (four outside, one in the middle), engine behind, bow window in front. No glass globes, 10 % plates.
Losing two of the four outer containers brings it down.

| Version | Look |
|---|---|
| **I2a Steel** | all gray |
| **I2b Dark** (picked) | dark containers, gray frame |
| **I2c Bone** | pale containers, gray frame |

### First round: big cargo ships, not picked

![Big cargo ships](sketches/enemies_cargo.png)

| Design | How it plays | Plates |
|---|---|---|
| **A Mule** | Four pods on thin clamps. Cut a clamp and the pod drops whole: fits the cargo idea W3 best | 13 % |
| **B Barge** | Crates sunk into a flat hull behind a plated bow: you dig them out, and it takes the longest to kill | 16 % |
| **C Tanker** | Three fuel spheres. A bomb to set off next to its escort, but no loot to save | 16 % |

## 2. Alien fighters (all picked but the Monolith): machines, not creatures

![Alien fighters](sketches/enemies_fighters.png)

| Design | How it plays | Plates |
|---|---|---|
| **A Rift** | Two blades held by one small heart: a narrow target that comes apart in halves | 17 % |
| **B Eclipse** | Dagger through a hollow ring. Shots pass through the gaps | 19 % |
| **C Prism** | Crystal with four shards on thin links: easy to strip, and its heart explodes | 12 % |
| **D Triskel** | Three arms and no nose, spins as it flies. Needs spinning added to `enemy.gd` | 32 % |
| **E Monolith** | Five slabs on short bars. A slab takes its rod with it | 13 % |
| **F Skew** | Lopsided: losing the blade and losing the pod make it fly differently | 9 % |

## 3. Shield bearer (Lantern picked): medium to high armor, two light guns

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

- [x] Small cargo ship picked: **Liner**, the dark one
- [x] Fighters picked: **Triskel, Rift, Eclipse, Skew, Prism**
- [x] Shield bearer picked: **Lantern**, see [`ships.md`](ships.md)
- [x] Picked designs added to [`ships.md`](ships.md)
- [ ] Picked designs moved to `tools/gen_ships.py` and built ([`enemy-design.md`](../enemy-design.md) sections 12 and 13)
