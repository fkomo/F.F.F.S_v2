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

## One boss per stage
Sketches by `tools/stage_boss_sketches.py`, one sheet each: the attack over the real stage, the part map, and two steps
of being shot apart. These seven are chosen; the last stage's is still open, see below. What they share: a machine, not a creature,
with one rule you can see at a glance, and every part shot off changes that rule. The older mechanical concepts are in
`tools/boss_sketches.py`.

![The seven](sketches/boss_ideas.png)

| Stage | Boss | Main attack | How it comes apart | Builds on |
|---|---|---|---|---|
| Ocean | [**Trident**](sketches/boss_ocean.png), three warships on one pair of foils | torpedoes run under the water, seen only by their wakes, and surface beside you | cut a foil and that hull sails on alone and rams; the middle ship is left, fast, its bridge bare | wakes and splashes, Colony's splitting |
| Earth | [**Sunder**](sketches/boss_earth.png), a gun with a ship around it | coils light up one by one, a lane is marked, then a slug ploughs a burning trench through the land and its buildings | a rail shot short makes the slugs fly crooked; without rails the chamber lies open | Lancer's marked lane, warning lights, buildings |
| Clouds | [**Thunderhead**](sketches/boss_clouds.png), an airship | lightning from four coils, a dashed line first; the gap is safe | each gas cell is lift and tank in one: lost, the ship sinks deeper into the clouds | tanks, warning lights |
| Edge of space | [**Helios**](sketches/boss_edge_of_space.png), a sun mirror | a sweeping beam, as strong as the sails that feed it | sails glance rounds away, so cut them at the thin strut; they burn up as they fall | Facet's mirrors, Maw's beam |
| Space | [**Orrery**](sketches/boss_space.png), a ringed station | catches asteroids in its orbit and flings them | two rings turn against each other: shoot the heart when their gaps line up; pieces of ring drift off as cover | asteroids, Lodestone's pull |
| Alien descent | [**Splinter**](sketches/boss_alien_descent.png), fourteen blades round an eye | throws blades down marked lines and calls them back; until then that side is open | a blade shot on its way never comes back; with few left it folds them into a spear and dives | Urchin's spines, kamikaze |
| Alien wastes | [**Crescent**](sketches/crescent_boss.png), built | as it is now | as it is now | |
| Alien city (final) | to pick from the five below | | | |

### The final boss: five to choose from

![Five final bosses](sketches/boss_finals.png)

| | Boss | Main attack | How it comes apart | Builds on |
|---|---|---|---|---|
| 1 | [**Revolver**](sketches/boss_final_1.png) | a drum of six chambers, each a different weapon; it clicks round, and what sits at the barrel fires next | a blown chamber is a click, and a moment to breathe; with two rounds left it spins and fires without aiming | tanks, warning lights, spinners |
| 2 | [**Vise**](sketches/boss_final_2.png) | two huge jaws slam together from the sides; only while they are open can the heart be hit | knocked-out teeth leave a gap to stand in; cut the pistons and a whole jaw falls | Maw's jaws, plates, ramming |
| 3 | [**Pendulum**](sketches/boss_final_3.png) | a blade on a long arm swings across, lower and faster with every hit | the edge is armour; cut the arm mid-swing and the blade flies off the way it was going | Gemini's wire, Serpent's chain |
| 4 | [**Husk**](sketches/boss_final_4.png) | a dreadnought with a cruiser docked in it, and in that a fighter as quick as the player, with the player's weapons | three phases, each a smaller and faster ship: broadsides, then runs, then a duel | everything a plain ship does |
| 5 | [**Black Sun**](sketches/boss_final_5.png) | it puts the light out: the screen is dark but for shots, lamps and fires | every hole shot in its shell lets a shaft of light out, so hitting it is how you see; bare, its fire burns what it lights | pixel damage itself, `lights.gdshader` |

To settle when building them:
- The six new ones and the five finals have 0 to 16 % armor (the Crescent 16 %): most of it goes up after measuring the time to kill. Helios and Thunderhead also have few guns.
- One hit sets off a tank, so Thunderhead's cells need a skin (`hull` or plates) round the small glowing window that is the real tank.
- Orrery's rings and Splinter's thrown blades have to be bodies of their own (like the Maw's jaw).
- Revolver's drum, Vise's jaws, Pendulum's arm and Husk's inner ships move on their own: bodies of their own as well.
- Vise is 800 px wide open and has to stay in the middle. Pendulum is 400 px tall: check that it leaves the player room.
- Black Sun needs a darkness layer that leaves the HUD and enemy fire readable.
- Every new mechanic among them needs its picture in `docs/mechanics/` first ([`game-design.md`](../game-design.md) section 1).

## Open questions
- Which of the five is the final boss?
- The Crescent in the alien wastes: does it need a recolour to look alien there?
- Does each boss bring its own escorts?

## Steps
- [x] Boss concepts: two sheets of ten.
- [x] An idea with a sketch for each stage.
- [x] The Crescent, used in every stage for now.
- [ ] Pick a boss per stage (all but the alien city's are picked).
- [ ] Build them one by one, each with its generator in `tools/` like `gen_boss.py`, its time to kill
      measured, and `enemy-design.md` section 11 describing it.
- [x] `main.gd`: the boss of the current stage (`rules.boss`) instead of the one `BOSS`.
- [ ] Set each stage's `boss` in `stages/stages.gd` as its boss is built.
