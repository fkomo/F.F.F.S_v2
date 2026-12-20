# Bosses (one per scene)

Each scene ends with a boss of its own ([`scenes.md`](scenes.md), "From one scene to the next"). Today
there is one boss, the **Crescent** (`tools/gen_boss.py`, `enemies/crescent/`, `enemy-design.md`
section 11); until the others exist, every scene uses it. Nothing below is built.

## What every boss keeps
The Crescent's rules from `enemy-design.md` section 11 hold for all of them:
- About 560 x 250 px (~10x a normal enemy's area), wide rather than tall; front = bottom.
- Several fuel tanks spaced so one crater doesn't reach the next, armor plates guarding the way in
  but with gaps, many guns on parts that can be cut off.
- A clear way to take it apart in stages, and a critical part that is hard but possible to reach.
- Lift spread so losing one side cripples it without bringing it down.
- No loose pixels; built on a worker thread; a shield, a choice of three crates when it goes down.
- Aim for a time to kill like the Crescent's (about 40 to 60 s with the gun alone).

## One boss per scene
Concepts to pick from are in `sketches/boss_concepts.png` and `sketches/boss_concepts_2.png`
(`tools/boss_sketches.py` draws the second). The pairing below is a proposal, nothing is chosen.

| Scene | Proposal | Why it fits | Scene-specific twist |
|---|---|---|---|
| Ocean | Flying carrier or Trimaran | a ship of the sea, low and long | launches small fighters; its wreck splashes and leaves a big slick |
| Earth | Crescent (exists) | the first boss built | none, the Earth rules |
| Clouds | Skywhale airship or Fan-wing lifter | lifts with gas cells / fans | loses height as cells or fans go, sinking into the cloud layer |
| Edge of space | Hexa gunship | rotors give way to thrusters | parts torn off burn up as streaks |
| Space | Citadel ring or Star fort | a station, not an aircraft | no lift at all: torn-off parts drift away; spins (`spin`) |
| Alien descent | Leviathan wing | a big glider diving with the player | rides the dust streaks, fades in and out of the haze |
| Alien wastes | Mantis or Hive Mother | alien, organic outline | rises from a glowing ring formation |
| Alien city (final) | Monolith or Ziggurat | a building that flies; the biggest | in stages: the shell comes off and a second core fights on |

## Open questions
- Which concept for each scene, and do the concepts need an alien restyle to match the enemies
  (the Crescent is grey and mechanical, the enemies are alien)?
- Does the final boss get more than one phase, or a size beyond 560 x 250?
- Does each boss bring its own escorts?

## Steps
- [x] Boss concepts: two sheets of ten.
- [x] The Crescent, used in every scene for now.
- [ ] Pick a boss per scene.
- [ ] Build them one by one, each with its generator in `tools/` like `gen_boss.py`, its time to kill
      measured, and `enemy-design.md` section 11 describing it.
- [ ] `main.gd`: the boss of the current scene instead of the one `BOSS`.
