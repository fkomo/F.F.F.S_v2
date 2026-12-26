# Game design manual

The mechanics of the game, one picture each, and the rule for adding one. The details and numbers are in the
documents linked below.

## 1. Every mechanic has a picture

- Every mechanic has one **simple picture that explains it**, `docs/mechanics/<name>.png`. Someone who has never played should get the mechanic from the picture alone.
- It has **two panels**: before and after, or without and with. Each has a title and at most two short lines.
  One idea per picture, on a plain background, with the real ship sprites.
- No tuning numbers in it: they change, and the picture would be wrong.
- Draw it **before building**. Until the mechanic is built, everything about it stays in [`todo/`](todo/): the picture in `docs/todo/sketches/`,
  the script that draws it in `docs/todo/tools/` (with `sheet()` of `tools/mechanic_sketches.py`).
- **Once it is built**, move the drawing into `tools/mechanic_sketches.py` and run `python tools/mechanic_sketches.py <name>`.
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
| Shield carrier | the Lantern links to the ships around it and makes their shields stronger until its emitter is lost | [picture](mechanics/shield-carrier.png) | `enemy-design.md` section 7 |
| Gun loss | a destroyed gun stops firing | [picture](mechanics/gun-loss.png) | `enemy-design.md` section 8 |
| Ramming | touching ships grind each other's pixels away | [picture](mechanics/ramming.png) | `weapon-design.md` section 7 |
| Crates | destroyed enemies drop ammo, weapons and tiers | [picture](mechanics/crates.png) | `weapon-design.md` section 4 |
| Damage stays | the ship goes from stage to stage as it is, holes and all; only repairs make it whole | [picture](mechanics/damage-stays.png) | `weapon-design.md` section 15 |
| Lives | a defeat takes one and starts the stage again with a new ship; without any left the whole game starts over. A rare crate gives one more | [picture](mechanics/lives.png) | section 5 |
| Cargo ship | a container cut off the Liner intact becomes a crate | [picture](mechanics/cargo-ship.png) | `enemy-design.md` section 12 |
| Laser pointer | a line to the first hull, plate or shield ahead | [picture](mechanics/laser-pointer.png) | `weapon-design.md` section 14 |
| Invulnerability | no pixel loss, and rams hurt more | [picture](mechanics/invulnerability.png) | `weapon-design.md` section 14 |
| Slow time | enemies and their shots crawl | [picture](mechanics/slow-time.png) | `weapon-design.md` section 14 |
| Magnet | crates and scrap come to you | [picture](mechanics/magnet.png) | `weapon-design.md` section 14 |
| Reflector | your shield throws shots back | [picture](mechanics/reflector.png) | `weapon-design.md` section 14 |
| Repair crate | lost pixels grow back from the edges of the holes | [picture](mechanics/repair-crate.png) | `weapon-design.md` section 15 |
| Scrap | torn-off parts leave pieces that regrow a few pixels | [picture](mechanics/scrap.png) | `weapon-design.md` section 15 |
| Repair or upgrade | after the boss you choose one of three cards | [picture](mechanics/repair-or-upgrade.png) | `weapon-design.md` section 15 |
| Take or keep | the boss's random weapon shows what it is, and you may keep your own | [picture](mechanics/take-or-keep.png) | `weapon-design.md` section 15 |
| Kamikaze | some crippled enemies dive at you instead of stalling | [picture](mechanics/kamikaze.png) | `enemy-design.md` section 4 |
| Spinners | some ships spin all the time, now one way, now the other, and fire at you whichever way they face | [picture](mechanics/spinners.png) | `enemy-design.md` section 4 |
| Facing | some ships turn slowly to face you and fire only straight ahead; Skews come mirrored too | [picture](mechanics/facing.png) | `enemy-design.md` section 4 |
| Warning lights | guns glow just before they fire | [picture](mechanics/warning-lights.png) | `enemy-design.md` section 8 |
| Spines | the Urchin flings its own spines and grows them back; without them its eye is bare | [picture](mechanics/spines.png) | `enemy-design.md` section 14 |
| Launcher | the Hive sends out its wasps one by one; a cell still full blows up | [picture](mechanics/launcher.png) | `enemy-design.md` section 14 |
| Jaws | the Maw aims with a thin line, opens its jaws and burns a beam; then its throat is bare | [picture](mechanics/jaws.png) | `enemy-design.md` section 14 |
| Chain | the Serpent is a chain of ships: cut it, and the rear dives at you | [picture](mechanics/chain.png) | `enemy-design.md` section 14 |
| Drill | the Lancer marks a lane and charges down it, past you; then its tail is bare | [picture](mechanics/drill.png) | `enemy-design.md` section 14 |
| Fading | the Wraith shows only to fire, but the holes you make in it never fade | [picture](mechanics/fading.png) | `enemy-design.md` section 14 |
| Bending | the Lodestone pulls your shots, and you, toward itself; beams go straight | [picture](mechanics/bending.png) | `enemy-design.md` section 14 |
| Mirrors | rounds and lasers glance off the Facet's front and can hit anyone | [picture](mechanics/mirrors.png) | `enemy-design.md` section 14 |
| Wire | the Gemini sweep a cutting wire down the screen; alone, one whips the loose end | [picture](mechanics/wire.png) | `enemy-design.md` section 14 |
| Splitting | cells cut off the Colony fly on as ships of their own | [picture](mechanics/splitting.png) | `enemy-design.md` section 14 |
| Rotor | shoot the Cyclone's blades where they come down toward you to brake it; stopped, its eye opens | [picture](mechanics/rotor.png) | `enemy-design.md` section 11 |
| Thrown blade | the Cyclone marks a loop round the screen and throws a blade along it | [picture](mechanics/thrown-blade.png) | `enemy-design.md` section 11 |
| Light and shade | the light of the Solstice's star burns: stay behind its blocks or below its front spear | [picture](mechanics/light-and-shade.png) | `enemy-design.md` section 11 |
| Star breaks out | without enough magnets on one side the Solstice loses its star, and goes down | [picture](mechanics/star-breaks-out.png) | `enemy-design.md` section 11 |
| Feeding | each stone of the Amethyst feeds the shield of the next one in; only the outermost are bare | [picture](mechanics/feeding.png) | `enemy-design.md` section 11 |
| Star of light | the Amethyst's stones fly out and close a star of beams round you; its lines go out one by one | [picture](mechanics/light-star.png) | `enemy-design.md` section 11 |
| Silos | the Nightfall mirrors shots while it is shut: hit the silos in the moment they open | [picture](mechanics/silos.png) | `enemy-design.md` section 11 |
| Drops its wings | with enough silos gone the Nightfall sheds its wings, and the middle dives at you | [picture](mechanics/drops-its-wings.png) | `enemy-design.md` section 11 |
| Cutting the band | light running round in the Gordian's band feeds its core's shield: shoot a gap, and the core is bare for a moment | [picture](mechanics/cut-the-band.png) | `enemy-design.md` section 11 |
| Net of light | the Gordian's corners open and beams cross the whole screen; stay in a cell | [picture](mechanics/net-of-light.png) | `enemy-design.md` section 11 |
| Closing ring | shields of the Phalanx fly round you and close in; one place is always empty, and each shield lost leaves another gap for good | [picture](mechanics/closing-ring.png) | `enemy-design.md` section 11 |
| Locked bomb | four shields of the Phalanx carry a bomb: set off in the wall, it wrecks what is locked to it | [picture](mechanics/locked-bomb.png) | `enemy-design.md` section 11 |
| Steering masts | each mast of the Phalanx's ship steers a sixth of the shields: without it they fall | [picture](mechanics/steering-masts.png) | `enemy-design.md` section 11 |
| Turning sides | the Zenith turns side after side to you, each with other weapons; what you broke stays broken | [picture](mechanics/turning-sides.png) | `enemy-design.md` section 11 |
| Loading turret | a triple turret of the Zenith glows while it loads: hit hard enough then, its own shells tear it apart | [picture](mechanics/loading-turret.png) | `enemy-design.md` section 11 |
| Spirals | the Zenith's heart turns and spins its fire into spirals; every turret shot away leaves a wider lane | [picture](mechanics/spirals.png) | `enemy-design.md` section 11 |
| Line-up | the Vertigo's floors twist and throw spirals; when they line up, beams burn and a lane leads to its core | [picture](mechanics/line-up.png) | `enemy-design.md` section 11 |
| Coming loose | the corners of the Vertigo's floors drop off one by one; the rest turns and fires faster | [picture](mechanics/coming-loose.png) | `enemy-design.md` section 11 |
| Torpedo wakes | the Trident's torpedoes run under the water: watch the wakes, and leave the circle where they surface | [picture](mechanics/torpedo-wakes.png) | `enemy-design.md` section 11 |
| Loose hull | cut a foil of the Trident, and the hull on it sails on alone and rams | [picture](mechanics/loose-hull.png) | `enemy-design.md` section 11 |
| Slug lane | the Sunder's coils light up, then a slug ploughs up its lane; a rail shot short bends it | [picture](mechanics/slug-lane.png) | `enemy-design.md` section 11 |
| Lightning gap | three of the Thunderhead's four coils strike, the gap is safe; each gas cell burst sinks it | [picture](mechanics/lightning-gap.png) | `enemy-design.md` section 11 |
| Sun sails | the Helios's sails mirror shots and feed its beam: cut them at the strut to weaken it | [picture](mechanics/sun-sails.png) | `enemy-design.md` section 11 |
| Flung rocks | the Orrery catches asteroids and flings them; pieces of its rings drift off as cover | [picture](mechanics/flung-rocks.png) | `enemy-design.md` section 11 |
| Blades called back | the Splinter throws blades down marked lanes and calls them back; until then it is open | [picture](mechanics/blades-called-back.png) | `enemy-design.md` section 11 |
| Light in the dark | the Black Sun puts the light out, and every hole in its shell lets a shaft of it back in | [picture](mechanics/light-in-the-dark.png) | `enemy-design.md` section 11 |
| Waves | enemies come in formations, each ship with a job; a wave stays and hunts the player, one at a time | [picture](mechanics/waves.png) | `enemy-design.md` section 13 |
| Stages | eight levels, each with its own background and rules for shadows, falls, crashes, smoke and fire; 10 waves and a boss each, then the ship flies on | [picture](mechanics/stages.png) | `enemy-design.md` sections 4, 9, 10, 11; [`technical.md`](technical.md) section 3 |
| Loops | after the last boss the run starts over, with more, tougher and faster enemies | [picture](mechanics/loops.png) | section 4 |
| Refits | in later loops a gun of a ship may be another weapon: it glows, and can be shot off | [picture](mechanics/refits.png) | `enemy-design.md` section 8 |
| Asteroids | rocks drift through space: cover for both sides, they break up and grind what they touch | [picture](mechanics/asteroids.png) | `enemy-design.md` section 13, `weapon-design.md` section 6 |

**Switched off for now**: the side-dash ([picture](mechanics/side-dash.png)) and the ram boost ([picture](mechanics/ram-boost.png)). They are built, but their
keys do nothing: [`todo/moves.md`](todo/moves.md).

Mechanics that aren't built yet belong in [`todo/`](todo/), pictures and all.

## 3. Stages

A run goes through eight stages in a fixed order (`ORDER` in `stages/stages.gd`), each a level with 10 waves and its
own boss (and an alternate one, only for the cheat-wheel). The edge of space and the alien descent are transitions, but they play like the others. How each one treats
shadows, falls and crashes is in [`enemy-design.md`](enemy-design.md) sections 4, 9 and 10. Every background is drawn
per pixel from noise, lit from the top-left, with ordered dither instead of smooth gradients.

![The eight stages](screens/stages.png)

| Stage | Looks |
|---|---|
| Ocean | open sea at low altitude; the sea state follows the scroll, from calm (flat patches, ripple dashes, glints) to a heavy swell with whitecaps and back. The swell is straight crests all running one way, broken into stretches; splashes are bigger than on land (`SEA_SPLASH`); cloud shadows |
| Earth | hills, woods, sand, rivers, lakes and roads, with buildings beside the roads |
| Clouds | the Earth far below under blue haze, two cloud layers above it (lower grey ones, upper bright ones, some see-through), billowed into rounded lobes, sunlit on the top-left with a bright rim and cool blue shade; faint cirrus, and thin wisps rushing past fastest; four scroll speeds |
| Edge of space | the Earth tiny under deep blue haze with indigo patches, thin silver bands of high cloud, faint stars where it is darkest |
| Space | black into dark purple nebula with magenta hot spots and dust lanes, a far belt of specks, stars in three layers; asteroids |
| Alien descent | thick crimson haze over the dim wastes, violet-rust dust streaks casting shadows on it |
| Alien wastes | cracked crust plates with violet light in some cracks, rose sand seas with wind ridges, black glass flows, ring formations with a glowing core, bone ridges, lonely outposts |
| Alien city | curved blocks of rotated building grids with roofs of different heights, dark streets, teal growth with glowing specks, beacons and wells, one canal of cyan light; towers and domes beside the streets |

Between stages the ship flies off the top of the screen, and a scene of the story leads to the next one
([`story-design.md`](story-design.md)). The ship arrives as it left: with its damage, weapons, tiers and ammo.

## 4. Loops

A run ends only when the last life is lost (section 5). After the last boss it starts over on the first stage, a loop further, with the same ship and
lives, and the enemies are harder every time. `stages/loops.gd` holds what a loop changes. Only the enemies change, bosses included: the
player's ship, the stages, the waves and the bosses' patterns stay the same.

| What changes | Loop 1 | Loop 2 | Loop 3 | Loop 4 | Most, from loop |
|---|---|---|---|---|---|
| Hits per pixel of plain hull (`hull`; plates stay as they are) | x 1 | x 1.4 | x 1.8 | x 2.2 | x 3 (6) |
| What a shield holds (`shield`) | x 1 | x 1.5 | x 2 | x 2.5 | x 4 (7) |
| How fast guns reload (`rate`) | x 1 | x 1.15 | x 1.3 | x 1.45 | x 2 (8) |
| How fast shots fly (`shot`) | x 1 | x 1.1 | x 1.2 | x 1.3 | x 1.6 (7) |
| Armed ships with a refit (`refits`) | none | half | three in four | all | all (4) |
| Kinds of refits (`kinds`) | none | fan, repeater | also mortar, seeker | | |
| Fighters that join a formation (`escorts`) | 0 | 1 | 2 | 2 | 2 (3) |
| Attack runs (`runs`) | x 1 | x 1.25 | x 1.5 | x 1.75 | x 2.5 (7) |
| Crippled ships that dive at the player (`dives`, on top of `KAMIKAZE`) | + 0 | + 10 % | + 20 % | + 30 % | + 40 % (5) |
| Paint of their hulls (`paint`) | their own | ochre | teal | violet | crimson in 5, then again |

- Their hulls are washed with the loop's colour, so it shows at a glance that these are not the ships of the last loop. The stage's
  name comes with LOOP n from the second on, and the pause menu always shows the loop.
- What the refits do: [`enemy-design.md`](enemy-design.md) section 8. Escorts: section 13 there.
- For testing, the pause menu picks a loop like a stage.
- **Rules for a change**: loop 1 is the game as it was designed, so everything in it stays neutral. A later loop is never easier in
  anything than the one before, and everything has a limit, so that a good player isn't stopped by the numbers alone. The tests check all three.

## 5. Lives

A run begins with 3 lives (`LIVES` in `main.gd`), the ship that flies included. The HUD shows them as hearts at the top left.

| What happens | Lives | What comes next |
|---|---|---|
| The ship is destroyed, lives are left | - 1 | the same stage in the same loop from its beginning: its name, no scene |
| The last one is lost | none | GAME OVER, then a clean start: title, first stage, loop 1, starting weapons, no kills |
| RESTART in the pause menu | - 1 | as after a defeat; with the last life a clean start |
| A new SCREEN picked there | the same | the stage from its beginning, as the field has another size |
| Another STAGE or LOOP picked there | 3 again | a new run from there, with the starting weapons and no kills |
| A golden crate opened | + 1, up to 9 (`LIVES_MAX`) | |

- **The new ship** is whole and has the weapons, tiers and ammo that the stage began with (`begun`), so a defeat neither costs a weapon for good nor
  keeps one found on the way to it. The kills go on.
- **Once the ship has flown off** after a boss, a restart begins with the next stage: what is won stays won.
- Nothing restarts by accident: a click within 0.6 s of the defeat (`DEFEAT_WAIT`) was still meant to fire and does nothing.
- The crate drops from 1 % of the kills (`LIFE_DROP`), about one in three stages. Lives are the only thing a defeat costs, so keep them rare.

## 6. Checklist for a new mechanic

- [ ] Picture drawn before building, in `docs/todo/sketches/`; now it is `docs/mechanics/<name>.png`, drawn by `tools/mechanic_sketches.py`.
- [ ] It works with the damage model (pixels, parts, lasting damage) and doesn't sidestep it.
- [ ] Tests for what it does; all three test suites pass.
- [ ] Row added to section 2, details in the document that covers it, its step ticked in `docs/todo/`.
- [ ] `README.md` explains it to players.
