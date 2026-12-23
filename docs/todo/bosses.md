# Bosses (one per stage)

Each stage ends with a boss of its own ([`game-design.md`](../game-design.md) section 3). Today
there is one boss, the **Crescent** (`tools/gen_boss.py`, `enemies/crescent/`, `enemy-design.md`
section 11); until the others exist, every stage uses it: `boss` in `stages/stages.gd` names each stage's, all
`CRESCENT` for now. Nothing else below is built.

## What every boss keeps
The Crescent's rules from `enemy-design.md` section 11 hold for all of them:
- About 560 x 250 px (~10x a normal enemy's area), wide rather than tall; front = bottom.
- Several fuel tanks spaced so one crater doesn't reach the next, armor plates guarding the way in
  but with gaps, many guns on parts that can be cut off.
- A clear way to take it apart in phases, and a critical part that is hard but possible to reach.
- Lift spread so losing one side cripples it without bringing it down.
- No loose pixels; built on a worker thread; a shield, a choice of three crates when it goes down.
- Aim for a time to kill like the Crescent's (about 40 to 60 s with the gun alone).

## One boss per stage: ideas
Sketches by `tools/stage_boss_sketches.py`, one sheet each: the attack over the real stage, the part map, and two steps
of being shot apart. All of them are proposals; nothing is chosen. The older, purely mechanical concepts are in
`tools/boss_sketches.py`.

![All eight](sketches/boss_ideas.png)

| Stage | Boss | Main attack | How it comes apart | Builds on |
|---|---|---|---|---|
| Ocean | [**Maelstrom**](sketches/boss_ocean.png), a kraken | marks a lane, then slams two arms down it; walls of water stay for a moment | six arms cut segment by segment, four ink tanks; the beak between the arms is the weak point | Serpent's chain, Lancer's marked lane |
| Earth | [**Harvester**](sketches/boss_earth.png), a strip miner | digs up the ground and throws earth and houses | saw wheels cut off roll down the screen; without the drum the throat lies open | buildings, thrown hull pieces |
| Clouds | [**Thunderhead**](sketches/boss_clouds.png), an airship | lightning from four coils, a dashed line first; the gap is safe | each gas cell is lift and tank in one: lost, the ship sinks deeper into the clouds | tanks, warning lights |
| Edge of space | [**Helios**](sketches/boss_edge_of_space.png), a sun mirror | a sweeping beam, as strong as the sails that feed it | sails glance rounds away, so cut them at the thin strut; they burn up as they fall | Facet's mirrors, Maw's beam |
| Space | [**Orrery**](sketches/boss_space.png), a ringed station | catches asteroids in its orbit and flings them | two rings turn against each other: shoot the heart when their gaps line up; pieces of ring drift off as cover | asteroids, Lodestone's pull |
| Alien descent | [**Duskmoth**](sketches/boss_alien_descent.png) | wing beats push you and shed burning scales; fades into the haze | the eyespots are its tanks and glow through the haze; torn wings can't fade | Wraith's fading, Gravity's push |
| Alien wastes | [**Brood Queen**](sketches/boss_alien_wastes.png), the only one that walks | spits acid pools that burn whoever hovers over them; hatches wasps | legs instead of lift; a full brood sac blows up, an empty one doesn't | Hive's wasps and cells |
| Alien city (final) | [**Acropolis**](sketches/boss_alien_city.png), a district that takes off | tower beams cut the screen into moving streets | eight districts, cut loose, fight on as ships; then the keep alone, faster, with its eye open | Colony's splitting, Gemini's wire |

To settle when building them:
- The sketches have only 0 to 9 % armor (the Crescent 16 %), and most have fewer guns than its 12: both go up after measuring the time to kill.
- One hit sets off a tank, so Thunderhead's cells need a skin (`hull` or plates) round the small glowing window that is the real tank.
- Orrery's rings have to be bodies of their own (like the Maw's jaw), as they touch nothing.
- Brood Queen stays on the ground: a shadow right under it, and death by collapsing instead of falling.
- Every new mechanic among them needs its picture in `docs/mechanics/` first ([`game-design.md`](../game-design.md) section 1).

## Open questions
- Which of these stay, and which need another idea?
- The Crescent: keep it for Earth instead of the Harvester, or use it as a boss in the middle of a stage?
- Maelstrom, Duskmoth and Brood Queen are creatures, the rest machines. Is that mix right?
- Does each boss bring its own escorts?

## Steps
- [x] Boss concepts: two sheets of ten.
- [x] An idea with a sketch for each stage.
- [x] The Crescent, used in every stage for now.
- [ ] Pick a boss per stage.
- [ ] Build them one by one, each with its generator in `tools/` like `gen_boss.py`, its time to kill
      measured, and `enemy-design.md` section 11 describing it.
- [x] `main.gd`: the boss of the current stage (`rules.boss`) instead of the one `BOSS`.
- [ ] Set each stage's `boss` in `stages/stages.gd` as its boss is built.
