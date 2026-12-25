# Boss ideas not used

Every stage has its boss, built and described in [`enemy-design.md`](../enemy-design.md) section 11. None of the ideas
below were built: other bosses took their stages. They are kept for later, for a second boss of a stage or a new stage.

## One idea per stage
Sketches by `tools/stage_boss_sketches.py`, one sheet each: the attack over the real stage, the part map, and two steps
of being shot apart. What they share: a machine, not a creature, with one rule you can see at a glance, and every part
shot off changes that rule. The older mechanical concepts are in `tools/boss_sketches.py`. The overview still shows the
Crescent for the alien wastes: it is built, but no stage uses it.

![Overview](sketches/boss_ideas.png)

| Drawn for | Boss | Main attack | How it comes apart | Builds on |
|---|---|---|---|---|
| Ocean | [**Trident**](sketches/boss_ocean.png), three warships on one pair of foils | torpedoes run under the water, seen only by their wakes, and surface beside you | cut a foil and that hull sails on alone and rams; the middle ship is left, fast, its bridge bare | wakes and splashes, Colony's splitting |
| Earth | [**Sunder**](sketches/boss_earth.png), a gun with a ship around it | coils light up one by one, a lane is marked, then a slug ploughs a burning trench through the land and its buildings | a rail shot short makes the slugs fly crooked; without rails the chamber lies open | Lancer's marked lane, warning lights, buildings |
| Clouds | [**Thunderhead**](sketches/boss_clouds.png), an airship | lightning from four coils, a dashed line first; the gap is safe | each gas cell is lift and tank in one: lost, the ship sinks deeper into the clouds | tanks, warning lights |
| Edge of space | [**Helios**](sketches/boss_edge_of_space.png), a sun mirror | a sweeping beam, as strong as the sails that feed it | sails glance rounds away, so cut them at the thin strut; they burn up as they fall | Facet's mirrors, Maw's beam |
| Space | [**Orrery**](sketches/boss_space.png), a ringed station | catches asteroids in its orbit and flings them | two rings turn against each other: shoot the heart when their gaps line up; pieces of ring drift off as cover | asteroids, Lodestone's pull |
| Alien descent | [**Splinter**](sketches/boss_alien_descent.png), fourteen blades round an eye | throws blades down marked lines and calls them back; until then that side is open | a blade shot on its way never comes back; with few left it folds them into a spear and dives | Urchin's spines, kamikaze |

### Two more, drawn for the alien city

![Pendulum and Black Sun](sketches/boss_finals.png)

| | Boss | Main attack | How it comes apart | Builds on |
|---|---|---|---|---|
| 1 | [**Pendulum**](sketches/boss_final_1.png) | a blade on a long arm swings across, lower and faster with every hit | the edge is armour; cut the arm mid-swing and the blade flies off the way it was going | Gemini's wire, Serpent's chain |
| 2 | [**Black Sun**](sketches/boss_final_2.png) | it puts the light out: the screen is dark but for shots, lamps and fires | every hole shot in its shell lets a shaft of light out, so hitting it is how you see; bare, its fire burns what it lights | pixel damage itself, `lights.gdshader` |

## If one is built
- It follows the rules every boss keeps (`enemy-design.md` section 11), and its stage names it as `boss` in `stages/stages.gd`.
- All eight have 0 to 10 % armor (the Crescent 16 %): most of it goes up after measuring the time to kill. Helios and Thunderhead also have few guns.
- One hit sets off a tank, so Thunderhead's cells need a skin (`hull` or plates) round the small glowing window that is the real tank.
- Orrery's rings and Splinter's thrown blades have to be bodies of their own (like the Maw's jaw).
- Pendulum's arm and blade swing on their own: bodies of their own as well.
- Pendulum is 400 px tall: check that it leaves the player room.
- Black Sun needs a darkness layer that leaves the HUD and enemy fire readable.
- Every new mechanic among them needs its picture in `docs/mechanics/` first ([`game-design.md`](../game-design.md) section 1).
