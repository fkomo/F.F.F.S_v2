# Enemy design manual

Every ship in this game is a pixel body: each sprite pixel belongs to a **part**, parts hang off
each other in a **skeleton**, and every mechanic below works on those pixels. Use this manual as
the checklist when designing a new enemy (or a boss), so it uses every mechanic on purpose and
none by accident.

File format details live in [`enemies/README.md`](../enemies/README.md); how weapons meet these
mechanics is in [`weapon-design.md`](weapon-design.md). Numbers quoted here are
the current tuning; their source is named so you can check them.

---

## 1. Orientation and size

- Enemies fly **down the screen**: the nose is at the **bottom** of the sprite. The player is
  below and shoots **up**, so the bottom edge of a sprite is the face it shows the player. A ship whose front is
  elsewhere says so with `"front"` (the Skew: its armoured blade, on the left; section 4).
- Current enemies are 120 x 120 px on a 960 x 540 screen, except the boss, the Lantern (90 x 90, the ship about 76), the Liner (74 x 74, the ship about 60), the links of the Serpent (56 x 56) the Hive's wasps (30 x 30) and each of the Gemini (56 x 100). Smaller reads as a fighter, bigger as
  a heavy. Mind the screen: a sprite much over ~200 px leaves the player little room.
- Light comes from the **top-left** (sprites, terrain and buildings all agree). Keep shading
  consistent.

## 2. Skeleton: parts, joints and tearing off

- The **first part is the core**. Every other part names a `parent`.
- A part **tears off** (taking all its children) when fewer than **30 %** of its joint pixels
  are left. Joint pixels are the part's pixels within 2 px of its parent
  (`JOINT_BREAK`, `destructible.gd`).
- Anything no longer connected to the core falls off as debris, so cutting a wing half-way
  drops the outer half.
- **Design rules**
  - Make joints **narrow on purpose** where you want a satisfying tear-off: a thin pylon or arm
    is a weak point the player can learn.
  - Make joints **wide** where a part should hang on: a wing root along the whole hull.
  - Children follow their parent: engines on a wing (Hammer) are lost with the wing. Use this
    for cascades.
  - Pixels that touch the ship only diagonally are cleaned away when the ship loads (up to 6 px
    each). A bigger loose island logs a warning (`... px at ... are not attached`). Fix the art.

## 3. Death: core and critical parts

A ship **dies** (blows apart; every pixel turns into debris) when either:

- less than **45 %** of the core is left (`CORE_DEATH`), or
- any part marked `"critical": f` has less than `f` of its pixels left (a cockpit at 0.5). One that comes off whole, with a piece of the
  hull around it, is lost too.

Design rules:

- Give every enemy **one obvious weak point** (critical cockpit, glass nose, exposed reactor),
  and make it reachable from below unless the ship is meant to be flanked.
- Do not put the core where a single tank crater wipes 55 % of it, unless that ship is meant to
  die to its own tank (see section 5).

## 4. Flight: lift, thrust, stall and fall

- `lift` and `thrust` per part are **shares**; they are summed and normalised, so any total works.
- Flight uses what is left of each part (pixels left / pixels at start).
  - Lost **thrust** slows the ship.
  - Lopsided losses **bank** it toward the weak side.
- Below **60 % lift**, or once all its fuel tanks have blown (section 5), the ship **stalls**
  (`STALL`, `enemy.gd`). It then:
  - becomes intangible (bullets pass over it) and its shield collapses;
  - spins, sinks toward ground size and meets its shadow over **2 s**, on a gravity curve;
  - crashes. The crash makes a splash on water, a dust cloud on sand, or a fire with a crater
    on land, flattens any buildings it lands on, and leaves a wreck in a crash site.
  - How it goes down depends on the stage (`stages/stages.gd`, rules `falls` and `fall`):
    - `ground` (ocean, Earth, alien wastes and city): as above. On the ocean every crash is a splash, 1.8 x as big as on land
      (`SEA_SPLASH`: we fly low over the sea); a wreck adds a broken foam ring, bursts of spray and an oil slick.
    - `far` (clouds): the fall takes 2.2 times as long and ends in a faint grey puff far below, with no crash site.
    - `burn` (edge of space, alien descent): it glows orange, trails glowing streaks and fades out before it would land.
      Nothing is left.
    - `drift` (space): it doesn't fall. It keeps flying at the speed it had, tumbling, and blows up at the end of the
      fall time.
- **Kamikaze**: 35 % of the armed ships that come in waves (`KAMIKAZE`, `main._launch`; more in later loops), never a Lantern, a Liner, a Hive, a
  Maw, a Serpent, a Lancer, a Gemini or the boss, don't stall when they lose their lift. Such a ship drops its shield, stops shooting and dives at the player at
  260 px/s, turning at most 1.5 rad/s, with red brackets round it and an alarm. It can be shot and grinds what it
  rams. Once it is past the player, or after 4 s, it falls like any other. Out of fuel, it just falls (`_dive`, `enemy.gd`).
- **How a ship turns** (`enemy._turn`). Velocity never comes from where the nose points: every ship flies wherever it is
  headed (its place in the formation, an attack run, the boss's sweep), in any direction.
  - Most ships (Kite, Liner, the Crescent) **bank** toward lost lift and fire at the player.
  - `"spin": [lo, hi]` (Lantern, Triskel, Warden, War Halo, Urchin, Hive, Lodestone, Colony): it **spins** all the time instead of banking, at a speed
    picked from that range (rad/s), either way round. Every 2 to 6 s (`SPIN_HOLD`) it eases round (`SPIN_ACCEL`,
    1.5 rad/s per s) to the other way, at a new speed from the range. Its guns fire at the player whatever way they point.
  - `"face": true` (Rift, Prism, Eclipse, Skew, Maw, Wraith, Facet): it **turns slowly to face the player** with its `"front"`, at most
    0.8 rad/s (`FACE_TURN`; the Maw 0.5, the Facet 0.4, a wasp 5; toward `Enemy.mark`, where main says the player is), and fires only **straight ahead**,
    along its front. A player who keeps moving stays out of its line of fire.
  - The Cyclone's hub stays upright; its rotors turn round it (section 11).
  - The Serpent's head flies the way it points, and its links trail it (section 14).
  - Lopsided losses swing a spinning or facing ship sideways instead of banking it (`WOBBLE`).
  - `"mirror": true` (Skew): half of them come x-mirrored (`main.spawn_enemy`; `flipped` in `destructible.gd` flips the
    sprite, mask, guns, tail and front at load and keeps that copy apart in the cache). Plates are styled after the flip,
    so they still look lit from the top-left; the rest of the sprite's shading flips with it.
  - The kamikaze dive turns the ship's front at its prey.
- **Design rules**
  - Spread lift over **2+ parts**, so shooting one side away banks the ship before it stalls.
  - Pods carrying both lift and thrust (Strider rotors, War Halo rims) make every loss visible
    in how it flies.
  - The test suite checks that cutting half of an enemy's lift parts makes it fall. Make sure
    that holds.

## 5. Fuel tanks (explosive parts)

`"explosive": r` makes a part a **tank**. The first time any of its pixels is hit it goes up:

- **How it shows**: a tank that can still blow has a soft orange glow over it, slowly breathing with a faint ring, so it reads as the
  thing to shoot (`Fx.tank`, drawn by `main._draw_fx` on enemies only). It needs no art, and ends when the tank blows.
- **Inside the ship**
  - It blows a crater of radius `r` around the tank's centre. Plate pixels in the crater take
    2 hits instead of vanishing.
  - A crater that reaches another tank sets that one off **in the same frame** (chains).
  - Whether the ship then dies is decided by the normal rules in section 3. **A tank is not an
    automatic kill.** Big ships survive losing one; a small ship whose core sits in the crater
    does not.
  - **Once every tank a ship carried has blown, it is out of fuel**: it stalls and goes down
    like a ship that lost its lift (`out_of_fuel()`, `enemy.gd`), even with its hull intact. A tank that falls off whole can't blow
    any more and counts like a blown one.
- **Outside the ship**
  - Its **force** is `sqrt(tank pixels)`: a bigger tank part hits harder, whatever `r` is.
  - The **fireball** has radius `max(r, force) x 1.4`.
  - A **shock ring** reaches `6 x force` px and does three things to every other ship in reach,
    falling off with distance (`SHOCK_*` in `main.gd`):
    - shoves it `22 x force` px/s and turns it a little;
    - drains its shield by `3 x force`;
    - blasts the part the shield can't soak into its near side as a dent.
  - **The hull shatters**: everything (but plates) out to `1.7 x r` from the tank breaks into
    real pieces of the ship (wedges with wavy cracks, inner and outer band). About **55 %** are
    thrown clear: they fly out at full height for 0.3 to 0.7 s at 160 to 320 px/s, smash into
    the first other ship in their way (a hole sized by the piece, or a shield hit), then fall.
    The rest just drop. All of them crash on the ground like debris (`FRACTURE`, `FLY_OFF`,
    `_fracture()` in `destructible.gd`). A ship that should keep flying after losing a tank
    needs more hull than that radius around it.
  - **Shrapnel**: `1.4 x force` hot fragments of the ship's own hull fly out at
    `240 + 13 x force` px/s. Each one holes the first ship it meets, the player included (their
    shield takes it if it is up), then drops to the ground. Fragments never hit their own ship.
  - Dents and fragments can set off **other ships' tanks**. Formations of tank-carriers chain.
- **Reference numbers**

  | Enemy part | Pixels | Force |
  |---|---|---|
  | Strider fuel | 168 | 13 |
  | Kite core | 200 | 14 |
  | Hammer bomb bay | 297 | 17 |
  | Warden reactor | 1,257 | 35 |
  | Skew fuel cell | 107 | 10 |
  | Eclipse drive | 190 | 14 |
  | Prism heart | 234 | 15 |
  | Maw throat | 349 | 19 |
  | Hive, each full cell | 498 or so | 22 |
  | Serpent tank link | 281 | 17 |
  | Lancer fuel | 191 | 14 |
  | Crescent, each of 4 | 508 to 525 | 23 |

  The War Halo, Rift, Triskel, Lantern, Liner, Urchin, Wraith, Lodestone, Facet, Gemini and Colony have no tank. Eclipse, Skew, Prism, Maw and Lancer have only one, so a
  single hit on it brings them down once the shield is gone. If that proves too easy, make it a plain part.

- **Design rules**
  - A tank is a **reward**: put it where a skilled player can reach it, and make it read as one
    (glowing, coloured, hatched).
  - Size the tank part for the blast you want around the ship. Size `r` for the damage you want
    inside it.
  - **Bosses**: use several small tanks spaced so one crater does not reach the next (or does, if
    you want a chain finale). Keep the core away from all of them.

## 6. Armor plates

`"armor": n` makes a part a **plate**: each of its pixels takes `n` hits (4 to 6 is typical).

- **Weapons against plates**

  | Weapon | Effect on a plate |
  |---|---|
  | Gun | 1 hit per round, no crater. The round stops dead and glances off (white sparks, a flash, a "ricochet" ping) |
  | Laser | Burns through slowly; each plate pixel eats `n` units of its 400 px/s |
  | Rocket / tank crater / shockwave | 2 hits per pixel in the blast |
  | Broadside / Tailgun / drones | Like the Gun: 1 hit per shot, and the shot stops |
  | Mines | 2 hits per pixel in the blast |
  | Nova | 1 hit per pixel it touches, per wave |
  | Ramming / shrapnel | 1 hit per pixel |

- **How plates look**
  - The game restyles plate pixels at load, so plates always read the same way: a dark outline,
    a bright steel face carrying the sprite's own shading, a lit top/left rim, a shaded
    bottom/right rim, rivets and faint rolling marks.
  - Each dent scuffs a plate pixel lighter.
- **Limits** (enforced when the ship loads; breaking one refuses to load the ship):
  - at most **35 %** of a ship's pixels may be plated (`MAX_ARMOR`);
  - the **core and critical parts can't be plates**.

  A plate is meant to protect something, never to make a ship unkillable.
- **Design rules**
  - Plate the **front** (bottom) to make the player flank, or the **sides** to make them come
    in head-on. Leave a clear unarmored path to the weak point.
  - A plate is a part: it needs a `parent`, and it tears off with its parent.
  - Never let a plate cut a joint between two other parts. A child whose only contact with its
    parent runs through a plate tears off at once.
    - `plate()` in `tools/gen_ships.py` keeps 3 px clear of other parts and absorbs host scraps
      it cuts off. Its arguments: shape, `armor` and `margin`; the host part is picked for you.
    - A plate over the whole side of its host leaves nothing there to hold on to. Hang what lies outside it on the plate, as
      the fins of the Serpent's gun links.
    - The test suite checks that no ship file, limbs included, drops anything while it is intact.
  - Current plates:

    | Enemy | Plate |
    |---|---|
    | War Halo | rim arcs at front, sides and rear; the diagonals between them are bare |
    | Warden | front, side and rear segments, and the deck beside the reactor (open from the front) |
    | Hammer | four engine cowlings |
    | Strider | body sides between the rotor arms |
    | Kite | wing leading edges, outer trailing edges, engine fronts |
    | Lantern | outside of both arms |
    | Liner | outer faces of all four containers, bow |
    | Triskel | leading edge of each arm |
    | Rift | outer edges, spines and tails of both blades |
    | Eclipse | front of the ring, and the outer half of its rear |
    | Skew | outer edge and spine of the blade, outside of the pod |
    | Prism | outer facets of all four shards |
    | Urchin | twelve wedges on the rim, between the spines; the roots of the spines are bare |
    | Hive | a shell round the outside of all six cells; the notches between them are bare |
    | Maw | brow; the outside of each jaw |
    | Serpent | brow and fins of the head; both sides of the gun and plate links; end of the tail; fins of every link. The body of the tank link is bare |
    | Lancer | both edges of the drill, outer edge of the shoulders |
    | Wraith | a trim along the trailing edge of the wings |
    | Lodestone | most of the ring, both cheeks of the shell; the poles are bare |
    | Facet | shoulders and keel, the upper end of each mirror |
    | Gemini | the whole outer edge of both |
    | Colony | a shell round every cell, the middle one between the necks; the necks are bare |
    | Cyclone | outer edges and tips of all six blades, blocks round the hub, a strip on each shutter; the eye has none |
    | Amethyst | the inner end of each arm, the front corners of the hub, a facet of each stone |
    | Zenith | short stretches of the rim, the cheeks of the triple turrets, the lips of the runways, the doors of the silos, the inner edge of the heart |
    | Phalanx | the ship's six corners, the front corners of each shield |
    | Gordian | the band where it crosses itself, the four claws of the core |
    | Nightfall | wing tips, front edge beside the nose, the doors of each silo; all its closed faces mirror |
    | Solstice | both front corners of each block, the cheeks of each spear; collar and magnets have none |
    | Vertigo | beside one slot of each corner, a strip on each side tower; the core has none |

    Most ships are 15 to 35 % plated (the Serpent's tank link 10 %, the Wraith 11 %, Maw's skull under 10 %); each keeps its weak point (core, eye, dome or tank) and some hull bare.

## 7. Shields

- Every enemy has a forcefield that hugs its outline 5 px out.
  - Strength: **40** (the player's is 100).
  - It starts recharging after 3 s without a hit and refills at 10/s (`enemy.gd`). Once it is down, every hit on the hull holds it off as
    well, be it a round, a blast or a flame (`_struck`). What hits a limb holds off the shield that limb has: its host's, or its own.
  - It always fits the hull that is left: every hole, torn-off part or regrown pixel changes it too. Only the damaged spot
    is redone (`_reshape_field`, `destructible.gd`); while the shield is down the changes add up until just before it returns.
  - It collapses when the ship stalls, and a wreck gets none back.
  - The Wraith and the Facet have none (section 14), so a Lantern can't feed them.
  - In later loops of a run it holds more ([`game-design.md`](game-design.md) section 4): every hit drains that much less off it
    (`enemy.shield_hit`; `shield_left()` is what it can still soak).
- A shot that hits the shield stops there; the hull takes nothing.

  | Weapon | Shield drain |
  |---|---|
  | Gun | 4 per round |
  | Rocket | 16 |
  | Laser | 90 per s |
  | Shockwave | `3 x force` |
  | Shrapnel | 6 |
  | Thrown hull piece | 4 + its size in px |

- **Design rules**
  - Shields and plates stack: a shield in front of a plate costs the player twice.
  - **Bosses** can set `shield_max`, `shield_delay` and `shield_regen` higher, and a
    `shield_color` of their own.
  - Keep the 3 s delay or longer. Constant pressure must be able to break a shield, and to keep it down.

**Shield links** (the Lantern). A part with `"field": r` is an emitter: every frame it links to each ship flying
within `r` px (150) of it and feeds that ship's own shield (`enemy._link_tick`).

- A fed shield is **2.5 x** as strong and recharges 2.5 x as fast (`LINK_BOOST`), and it takes the bearer's cyan
  (`LINK_COLOR`). The delay before it recharges stays. It goes back to the ship's own 0.2 s after the link breaks
  (`LINK_HOLD`), and loses what is over its own maximum. A diving or falling ship, or one without a shield, is not fed.
- **How it shows**: a faint cyan beam from the emitter to the edge of each fed ship, two pulses running out along
  every beam, a ring sent out from the emitter with each pulse and a small one where it lands (`Fx.links`, drawn by
  `main._draw_fx`). So it is plain which ship the shields come from.
- The links end for good when less than half of the emitter is left (`EMITTER_DEATH`) or it is cut off, and when the
  ship falls. Losing the emitter doesn't bring the ship down. Shots are not stopped by the links themselves: the
  way through is to break the emitter, or to wear a fed shield down.

## 8. Guns

- `"guns": [[x, y], ...]` in sprite pixels.
- A gun fires while more than half of the 3 x 3 pixels around its muzzle are intact, so a gun
  dies when it is shot away or its part is lost.
- Enemies fire bursts from all working guns every 1.2 to 2.6 s (faster in later loops): at the player, or straight ahead for a ship that
  faces it (section 4).
- **They warn**: for the last 0.4 s before a burst a pink light swells at every muzzle that is about to fire
  (`CHARGE_TIME`, `charge`, `charge_points()`; drawn by `Fx.warm_up`). A ship with an attack of its own glows longer (section 14).
- An Arc hit on bare hull silences all of a ship's guns for 1 s (`stun`). A ship dragged by
  Gravity (`pulled`) rams others instead of keeping its distance; the boss can't be dragged.
- **Refits**: in later loops of a run a ship may come with one gun, picked at random, swapped for another weapon (`main._refit`,
  `enemy.fit`, `REFITS`; how many ships and which kinds: [`game-design.md`](game-design.md) section 4). It fires together with the
  others:

  | Refit | Its light | What it fires |
  |---|---|---|
  | `FAN` | yellow | five rounds at once, 0.2 rad apart |
  | `REPEATER` | green | six rounds one after the other, 0.12 s apart |
  | `MORTAR` | orange | a shell that is seen flying to where the player is now: a marked circle of 32 px, and 1.3 s to leave it (`lobbed`; it hits like the bombs of the bosses, section 11) |
  | `SEEKER` | cyan | one of the Nightfall's missiles (section 11) |

  - The muzzle is painted in that colour and glows in it all the time, brighter just before it fires (`Fx.refit`).
  - It is a gun like any other: shot off, or lost with its part, the weapon is gone.
  - `takes_refit()` says who gets one: also the turrets of bosses (`battery.gd`), but no ship without guns, none whose guns have a way
    of their own (Urchin, Maw, Wraith), and no limb that isn't a turret. Wasps and cells never do. A new ship whose guns don't
    fire plain bursts has to override it.
- **Design rules**
  - At least **4 guns** (checked by the tests), except a shield bearer (the Lantern has 2), a cargo ship (the Liner has
    none) and ships with an attack of their own (section 14: Hive, Lancer and Gemini none, Maw 1, Serpent's head 2): list such a ship in `FEW_GUNS` in `tests/test_damage.gd`. The **first gun on a non-core part**.
  - Put guns on parts the player wants to tear off anyway (wing tips, turrets), so damage
    visibly weakens the ship.
  - A gun on a plate is hard to silence. Use that sparingly, for heavies and bosses.

## 9. Damage you see

- **Holes**: each hit removes the pixel and a ragged 1 px crater around it. The hull is charred
  3 px around every hole, darker with repeated hits, with bare-metal glints on the torn rim.
- **Later loops** of a run ([`game-design.md`](game-design.md) section 4): plain hull is tougher, so some hits only blacken their pixel
  (`enemy._damage`, on top of a boss's `hull`; plates stay as they are), and the whole hull is washed with the loop's colour (`enemy._paint`).
- **Smoke**: each hit heats a smoke spot (up to 10 per ship; when all are taken, new damage
  takes over the faintest). Light damage gives grey wisps; heavy damage gives black smoke and
  embers. Smoke streams down the screen in the air flow.
- **Debris**: torn-off parts and fragments fall with shrinking size and a shadow, then crash
  (a splash, dust, or a fire on land, scaled to their size). Like ships, they follow the stage's `falls`
  (section 4): they fall further through the clouds, burn up high in the air, and in space never fall but drift at a
  constant speed, with no drag, until they leave the screen. On the ocean every piece splashes, even the smallest, and
  bigger than on land.
- **Smoke and fire** follow the stage too: `smoke` scales how much smoke there is (thin air at the edge of space:
  hardly any), `fire` false (space) means no fire, no smoke and no embers from hits or blasts, and the player's Flamer won't light; there, hits throw off
  more small chips instead.
- **Lights**: everything painted in a glow colour of `tools/hs.py` (`LAMPS` in `destructible.gd` lists them) is a lamp. A pulse of
  light runs over them from the front of the ship to its rear, or round one that spins (`lights.gdshader`; found at load,
  no work per ship). They are tied to the pixels: a lamp that is shot off or charred is dark. All of them flicker and go
  out when the ship goes down, and while an Arc stuns it (`lamp_power`). The player's ship has them too, and engine
  fire that shrinks with every engine pixel lost (`exhausts()`).
- **Design rule**: big flat areas show this best. Pure detail with no parts behind it is just
  decoration. Make the readable silhouette match the skeleton.

## 10. Height and shadow

- Flying ships are at altitude 1 and full size. Their shadow is **ground-sized** (60 %) and
  offset by (26, 44) px.
- Falling ships and debris shrink to 60 % as they come down and meet the shadow on impact.
- The stage changes this (`stages/stages.gd`):
  - `shadow` scales the offset: 0.6 on the ocean (lower down), 0.45 over the clouds, 0 where there is no ground in
    reach (edge of space, space, alien descent: no shadow at all).
  - `dark` makes it darker (ocean), `tint` colours it (dark red on the alien wastes), `sink` is the size a falling
    ship shrinks to (smaller the further the ground is).
  - Over the clouds the shadows fall on the cloud tops: `stages/cloud_shadow.gdshader` shows a shadow only where a
    cloud lies under it, fainter on thin veils.
- **Design rule**: a clean silhouette makes a clean shadow. Thin details vanish in it.

## 11. Bosses

A boss is an ordinary enemy body with `hover_y` set (`enemy.gd`), so every mechanic above applies to it unchanged. It can
have a script of its own (`MINDS`) and limbs, like the ships of section 14. Each stage names its boss (`boss` in
`stages/stages.gd`). Every stage has its own, and an **alternate** one (`alt`), which comes only when called with the cheat-wheel. They are warships of the fleet grown to boss size: one simple, hard shape
each, one main metal and one glow, and mostly **one thing repeated many times** that is the weapon or the armour, so you see at once what
the ship does and where to shoot. Every heavy attack warns, leaves a way out and opens the ship. Aim: 1.5 to 3 minutes with the gun, the
last one 4 to 5.

| Stage | Boss | In short | Alternate boss | In short |
|---|---|---|---|---|
| Ocean | Solstice | a captive star in a ring of armour; stay out of its light and shoot its magnets | Trident | three warships on one pair of foils; torpedoes under the water, and hulls that sail on alone |
| Earth | Amethyst | nine cut stones that burn beams; break them from the outside in | Sunder | a gun with a ship around it; it ploughs up the land down a marked lane |
| Clouds | Nightfall | a black wing full of silos; hit what it opens | Thunderhead | an airship; lightning from three of its four coils, and gas cells that hold it up |
| Edge of space | Gordian | a band tied in a knot; cut it to bare its core | Helios | a lens in six sun mirrors that sweeps a beam; cut the sails that feed it |
| Space | Phalanx | 31 shields that fly as a wall, a spear or a ring; each one lost is a gap | Orrery | two rings that turn against each other; it catches asteroids and flings them |
| Alien descent | Cyclone | two rotors on one hub; shoot it to a standstill and its eye opens | Splinter | fourteen blades round an eye, thrown and called back |
| Alien wastes | Vertigo | a twisting tower; when its floors line up, a lane leads to its core | Crescent | the first boss of all: a wing of 46 parts to take to pieces |
| Alien city | Zenith | the mothership; it turns side after side to you, then its heart drops out | Black Sun | it puts the light out; holes in its shell let light through |

All but the Cyclone and the Crescent are a **`boss.gd`** with **`battery.gd`** limbs:

- `_act` runs the fight, `_place` puts every body in its place, `mid()` is the point they are placed from (the pivot of its own sprite).
- A battery fires all its guns at the player every few seconds (`every`), faster with the boss's `fury()`. Its first guns (`tips`) are for
  patterns: `spit()` fires them straight away from a point.
- A battery **comes loose** and drops whole once less than `holds` of its pixels are left: a big body can't be shot away pixel by pixel in the time a fight has.
- A battery with a `feeder` has a shield of its own as long as that body is up: 110 strong, back after 1.2 s without a hit (`GUARD`).
- Bodies that are `aloft` fly over the player and the other ships: shots hit them, but they touch and push nobody.
- A `bare` battery has no part in the shield of its host; a `dark` one has its lamps out.
- Every second battery lost leaves an **ammo crate**. No tank of theirs brings them down (`out_of_fuel`).
- A heart (`boss.Core`) shot in two stays where it is until too little of it is left.
- Bodies that lie on top of each other are `stacked`: a blast beside the pile hits only the nearest (`main._blast_near`).
- Heavy weapons: any number of `beams` at once, each like the Maw's (section 14), and `marked` circles where a bomb or shell bursts after a moment:
  whoever is still inside loses 35 shield, or gets a crater of 5 px (`BOMB` in `main.gd`); less in circles under 44 px.

### Cyclone

`cyclone.gd`, `blade.gd`, `enemies/cyclone/`, `tools/gen_warships.py`. A hub with an eye behind two shutters, and two rotors of
three blades each that turn against each other. About 420 px across.

- **Bodies:** ten: the hub, and as its limbs six blades, the eye and two shutters. Every plain hull pixel takes 3 hits (`hull: 3`),
  about a third of the hub and the blades is plated, and there are no tanks.
- **Attacks:**
  - Each front blade has three twin turrets. The two inner ones aim at the player. The outer one fires straight out in bursts, and
    the spin (0.9 rad/s, `SPIN`) bends them into spirals.
  - Every 9 to 13 s (`THROW`) it throws a front blade: a dashed line shows the path for 1.4 s, then the blade flies once
    round the screen in 4.6 s, lengthwise along that line, and returns to its place. Meanwhile the hub rises 45 px (`RISE`): inside
    the loop, below the boss, and in the corners you are safe from the blades.
- **The way in: hits push the front rotor** the way the shot flies (`pushed`). On the side where its blades come down toward
  the player they brake it, on the other side they speed it up, at most to 1.7 x; in the middle they do nothing. Braking throws sparks and
  grinds. Left alone for 1 s, it slowly comes back to speed.
- **Stopped**, both rotors settle with a gap in front of the hub, the shutters slide aside and the eye (critical) is bare for
  4 s (`OPEN_TIME`). Once it has lost 17 % in one opening (`FLINCH`) it goes dark, can't be hit, and the shutters close early: so it takes
  about six openings. Then the rotor starts again, the other way round.
- **The other way in: the blades.** A blade shot through leaves a stump that turns on until its root is gone. Each front blade cut
  short makes the others fire 30 % faster (`FURY`), and the boss lurches as it turns. With fewer than two front blades it can't shut its eye
  any more: the rear rotor races, and the eye itself glows, then fires three spirals for 1.6 of every 3 s.
- It goes down with its eye, with its hub, or without any blade left. The boss bar shows whichever is closer (`health()`).
- **Measured time to kill** (scripted, invulnerable player who aims almost perfectly; the script isn't in the repo). It varies with where the rotor stands:

  | Player | Time |
  |---|---|
  | gun only, braking | ~95 to 140 s |
  | gun, and rockets into the open eye | ~90 to 130 s |
  | gun only, sweeping or staying in the middle | not down after 120 s, eye hardly touched |

### Vertigo

`vertigo.gd`, `enemies/vertigo/`. A tower seen from above, about 640 px across: five floors of three corners each, every floor smaller and turned 12°
further than the one below, round a glowing core (critical). Two side towers on its arms turn the other way. 19 bodies; the arms and the core
take 3 hits per pixel, floors and side towers 2.

- **Twisted** (12 s): the corners of the lowest floor throw spirals while the tower turns, and the side towers' spirals run against them, for 4 of every
  6.4 s. The turrets on the three lowest floors and the side towers aim.
- **In line** (9 s): the floors turn on until the slots between their corners make one lane, straight down; lines show where the beams will go for 1.6 s. Then
  a beam burns out of each corner of the lowest floor, and the whole tower swings 0.5 rad to one side, to the other and back. The lane ends at the core. Once the core
  has lost 24 % (`FLINCH`) in one line-up, the floors twist shut again.
- **From the outside in**: each corner comes loose at 80 % and makes the rest turn and fire 5 % faster (`FASTER`). A beam or a spiral goes with its
  corner. With 5 corners left the core throws spirals of its own; with none left nothing covers it any more. A side tower comes loose at
  75 %, or falls with its arm.
- It goes down with its core, or with the middle of its arms.
- **Measured** (scripted players, as for the Cyclone): about 85 to 95 s with the gun, invulnerable and aiming almost perfectly; a simple dodging one survived the
  80 s it was given.

### Amethyst

`amethyst.gd`, `enemies/amethyst/`. A spine of 634 px with eight twin turrets, eight cut stones on mounts, and a great one in the middle (critical).
10 bodies: the spine and the great stone take 3 hits per pixel, the others 2.

- **Beams**: every other stone shows a thin line for 1.1 s, then burns a beam along it for 1.7 s; then the others. There is always room between two.
- **Feeding**: each stone feeds the shield of the next one in, the two inner ones that of the great one. So you work from the outside in, on one side or on both.
- **Three ways to lose a stone**: it comes loose at 84 %; shot through to its light (a tank) it shatters, and the blast cuts the others; or its mount is
  shot away and it falls whole. An arm of the spine falls once its armoured inner end is cut. Each loss makes the rest 10 % faster.
- **The star** (every 21 s, with at least four stones left): the stones fly over your head and close a star of light round where you were. It
  turns and shrinks from 215 to 165 px. Its lines show for 2 s before they burn, the turrets wait, and after 1.6 s the lines go out one after another.
  An Arc stun holds the stones where they are, and they go on from there.
- **The great one alone** burns for 5 s at a time and swings after you at 0.33 rad/s, at most 0.6 rad. The ship goes down with it, or with its hub.
- **Measured** (scripted): about 65 s with the gun, invulnerable and aiming almost perfectly; a simple dodging one survived the 60 to 80 s it was given.

### Nightfall

`nightfall.gd`, `missile.gd`, `enemies/nightfall/`. A black flying wing of 652 px. 25 bodies: the middle, two wings, sixteen silos and six
turrets; a silo or a turret is seen, and can be hit, only while it is open.

- **Shut, it mirrors** (`glass`, as the Facet's in section 14): rounds and lasers glance off all of its front. What explodes still hurts it.
- **Silos** open in waves of four to six, every 4.2 s, for 2.7 s. 1.4 s after opening each sends a **missile** (`missile.gd`): 165 px/s, curves at
  1.2 rad/s, bursts near you for about 20 shield, burns out after 5.5 s. A shot into its nose blows it up.
- **Shots fly over the wing's front to whatever is open** behind it (`over()`), so the back row can be hit too. An open silo's missile is a tank: hit, it
  tears a hole into the wing and can set off its open neighbours. In front of a broken silo nothing mirrors any more (`cracked()`).
- Three **turrets** at a time come up through trapdoors for 2.6 s. Every 7 s five **bombs** fall on marked circles, each where you were at that moment.
- **With ten silos gone, or a wing** (it comes loose at 50 %), blasts run along the seams and both wings fall, and with them mirrors and shield.
- **The middle dives**: it shows its lane for 1.3 s, the last 0.5 s of it fixed, dives down it at 390 px/s and out of the screen, and comes back from
  the top over the player. Two turrets and the bombs go with it. It goes down with 19 % of its hull gone, or rammed under INVULNERABLE.
- The boss bar shows the silos in its first half, the middle in the second.
- **Measured** (scripted): the wings go after 30 to 45 s. A simple dodging player survived the 80 s of one run and died after 28 to 55 s in others, so it is one of
  the harder ones.

### Gordian

`gordian.gd`, `enemies/gordian/`. One endless band of armour tied in a knot, 690 px across, with a core behind its nose. 27 bodies: the core (critical), fourteen
pieces of the band, one round each place where it crosses itself (even ones bridges, odd ones tunnels), and twelve gun cars.

- **The cars** race round at 78 px/s and fire aimed rounds from wherever they are; in a tunnel they are silent. They turn back when they meet.
- **Light feeds the core's shield** (260, back at 110 per s without a pause, also under fire: `SHIELD_FED`, `FEED`), so the gun gets nothing through to it.
  Only the core has it.
- **A cut**: a piece with less than 90 % left has a gap. Its light goes out, the shield is down for 5 s (`DOWN_TIME`), and cars that come along in that time run
  off the end; later they turn back in front of it. Then the light has found another way and the shield is back, but **after five cuts** (`CUTS`) it stays down.
- **What falls**: a piece comes loose at 76 %, and whatever no longer hangs together with the core falls too. The two pieces at the nose
  carry the core and don't come loose; without both the ship goes down.
- **The net** (every 13 s): the corners open, six lines show for 1.7 s, then beams burn along them for 3.2 s while the ship drifts to one side. Every cell
  has room for the ship and at least 20 px more. A cut piece has no beam.
- It goes down with 70 % of its core gone. The boss bar falls with each cut, and with the core.
- **Structure checks** (`resolve`) run per piece, so none costs more than for a common ship; one body for the whole knot would have been 240 000 px to search.
- **Measured** (scripted): 65 to 90 s with the gun, cutting the band and firing at the core whenever it is bare. Aimed only at the core, the gun gets nowhere:
  still up after 120 s. Rockets at its nose are much faster: 20 of them bring it down, or nearly, within 20 s. A simple dodging player stayed alive in all runs.

### Phalanx

`phalanx.gd`, `enemies/phalanx/`. A six-sided command ship (critical) and 31 shields of 59 x 68 px, each a body of its own: 17 plain, six turrets, four coils,
four bombs. Every shield has its place in each formation, so one that is lost leaves a gap for good.

- **The wall**: a honeycomb in front of the ship, 590 px wide. It slides up to 80 px to where the player is, and its turrets fire.
- **The spear**, after 8 s of wall (`WALL_TIME`): ten shields lock into a wedge above the player. Its lane shows, follows for 0.8 s, then stands still for 1.1 s
  (`AIM`), and the wedge charges down it at 440 px/s. It stays 225 px from the edge of the screen, so there is a way past on both sides.
- **The ring**, next: eleven shields take their places round the player, one of twelve empty, close from 240 to 172 px in 6 s and fire inwards.
- On their way to a place shields fly over the player (`aloft`); in it they can be rammed.
- **Coils**: each feeds the forcefield of two shields next to it, and 25 per s of the ship's own (200). With all four gone the ship has none.
- **Bombs** wreck the shields within 84 px, so they are worth most in the wall.
- **Masts**: one with less than half left lets its sixth of the shields fall.
- **The shell**: with ten or fewer left they close round the ship, turning, and fire outwards.
- It goes down with 18 % of its core gone. Half of the boss bar are the shields.
- **Measured** (scripted, invulnerable): about 100 s, for the gun and for gun and rockets. A simple dodging player lived through
  the 50 s of both runs; with less room beside the spear it had died to it often. 32 bodies cost no frame rate: few frames over 25 ms without a screen, most of them explosions.

### Solstice

`solstice.gd`, `enemies/solstice/`. A small star held by twelve magnets in a collar, a turning ring of eight blocks round it, and four spears across
it; about 640 px. 13 bodies: the collar with the magnets as its parts (3 hits per pixel), blocks and spears (2).

- **The star's light burns** (`glare`, `main._move_glare`): it gets out wherever no block and no spear is in the way, for 7 of every 10 s; the
  edges of its shafts flicker before it is back. In full light the shield loses 45 per s, then the hull burns. Nothing but the star itself is there to be hit
  by it: it doesn't hurt the ship.
- **The ring turns** at 0.24 rad/s, now one way, now the other (`TURN_EVERY`), so you fly along in the shade of a block, with its twin turret aiming at you.
- **Each block lost** (it comes loose at 80 %) bares the magnets behind it and lets much more light out. The spears don't turn: below the front one there is
  always shade, but it stands in the way of your own shots, and comes loose at 72 %. Every loss makes the rest 9 % faster.
- **The end**: with five magnets next to each other gone (less than 30 % of each left), the star breaks out on that side, melts what it touches and rolls off. Keep 105 px
  away from it. Without it the ship goes down. The boss bar shows how close the weakest five are.
- **Measured** (scripted): about 60 to 100 s with a simple dodging player, who stayed alive.

### Zenith

`zenith.gd`, `enemies/zenith/`. The last boss: a disc 1280 px across whose middle lies 378 px above the screen, so only its front fits. 71 bodies: eight sides
of three decks and a piece of the city each, 30 weapons, eight power cells, and in the middle, out of reach, this body: the heart (critical).

- **Eight sides, four kinds of weapons**, each kind twice. Only the side in front uses its weapons; the guns in the rim fire on every side in sight.
  - *Triple turrets* (two) shell three circles side by side where the player is, every 5.2 s. They glow for 1.8 s first (`LOADING`): 80 px shot off one
    in that time (`TOUCHY`) set off its shells.
  - *Runways* (three) send fighters (`wasp.gd` with their own sprite), at most four in the air. One with a hole of 9 % sends none.
  - *Silos* (six) open three at a time and send the Nightfall's missiles; those still inside are tanks.
  - *Stones* (four) burn beams two at a time that swing with the disc; the lines show for 1.2 s.
- **Shots fly over the rim** to a weapon of the front side that is open (`over()`), and hit the rim everywhere else.
- **It turns** a new side to the player every 20 s (`TURN_EVERY`), 14 s later when no more than half of its weapons are left (`LINGER`), and skips wrecked ones.
  What is broken stays broken and comes round again.
- **The power**: with all weapons of a side gone its cell in the lit trench lies open. Destroy it and the side is wrecked: dark and silent.
- **Four wrecked sides** (`WRECKS`) and the disc breaks up; all of it falls, two ammo crates drop, and the **heart** comes down with a shield of 200.
- **The heart** flies from side to side and turns, the other way round every 8 s. Its eight turrets fire outwards every 0.4 s, which makes spirals, and shells fall
  where the player is. A turret shot away leaves a gap in them. It goes down with 12 % of its ring or 20 % of its eye gone.
- The boss bar is 60 % disc (the four sides furthest gone) and 40 % heart.
- **Sides out of sight sleep**: hidden, `intangible`, no `_process`. Without a screen, a frame costs about 4 to 12 ms.
- **Measured** (scripted): 120 to 130 s, with the gun and with gun and 20 rockets, invulnerable and always under the nearest open weapon; a simple dodging player
  with both won in 251 s, one with only the gun was still alive at the heart after 200 s.

### The alternate bosses

Each `<name>.gd` with `enemies/<name>/`, made by `tools/gen_alternates.py` from the drawings of `tools/stage_boss_sketches.py`. Same rules, shield and
reward as the others. The times are scripted, gun only, invulnerable, aimed at the middle.

**Trident** (`trident.gd`, ocean, about 85 s). Four bodies: the middle ship with both foils, two outer hulls, the lid of the bridge.
- *Torpedoes* (every 5 s, two from each hull; `wakes`) run under the water and steer. All there is to see is the wake. Within 42 px of you, or after 5 s, they surface:
  a `marked` circle of 44 px that bursts 0.9 s later.
- *A foil* below 70 % (`FOIL`) lets its hull go. It sails on alone, without the shield, lines up over you, shows its lane for 1.3 s and rams, over and over.
- *Both off*: the middle ship throws its lid off, so the bridge lies bare, gets fast and launches the torpedoes itself. It goes down with the bridge.

**Sunder** (`sunder.gd`, Earth, about 50 s). Five bodies: the breech with the chamber, two wings with guns, two rails.
- *The slug* (`ploughed`, `main._on_ploughed`): it leans toward you, nine coils light up in 2.4 s, the lane shows for the last 1.5 s and stands still for 0.55 s. Then everything
  within 24 px of it is torn up: the ground (a trench that glows for 6 s), buildings, and you (55 shield, or a crater of 7 px: `SLUG` in `main.gd`).
- *One rail short* bends the lane by 0.24 rad to that side. *Without rails* it has no slugs, and the chamber throws four arms of shots for 3.6 of every 5.2 s.

**Thunderhead** (`thunderhead.gd`, clouds, about 65 s). Ten bodies: the keel with the gondola, five gas cells, four storm coils.
- *Lightning* (`beams` with `bolt`): three of the four coils strike for 2.2 s, 1.4 s after their lines show, and swing. Under the silent one it is safe, another one each time. With
  three cells or fewer all that are left strike. In between, 3 or more circles burst where you were, one more for each cell and coil lost.
- *Each cell* is lift and tank in one. An inner cell takes the outer one and its coil along. Each one lost sinks the ship by 7.5 % of its height.
- It goes down with four cells gone, or with the gondola, which has a plated bumper below it.

**Helios** (`helios.gd`, edge of space, about 54 s). Seven bodies: the lens in its hub and six sails.
- *The beam* sweeps across you from the side. How long, wide and strong it is depends on the sails left (`power`, `BURN`). In between, circles burn where you are.
- *The sails* are mirrors (`glass`): rounds and lasers glance off. The strut isn't: below 35 % the sail drops.
- *Without sails* the lens flies from side to side and throws rings of fire while it gathers light.

**Orrery** (`orrery.gd`, space, about 40 s). Six bodies: the heart with the eye, two pieces of an inner ring, three of an outer one with a moon each.
- *The rings* turn against each other, 12 % faster for each piece lost: shots reach the heart where the gaps line up.
- *Asteroids*: more come than usual (`rocks_wanted`). Up to six are caught in an orbit of 200 px, and every 2.8 s a moon flings one down a lane shown for 1.1 s.
  They can be shot, and big ones are left alone.
- *A piece shot off* doesn't fall: it drifts on as an asteroid (`adrift`), as cover. With no moon left, or when it goes down, it lets go of the rocks, and they
  drift on the way they went round. With no ring the heart throws spirals.

**Splinter** (`splinter.gd`, alien descent, 50 to 60 s). Fifteen bodies: the eye behind three plates, fourteen blades.
- *Three blades* at a time turn to you and to either side of you, show their lanes for 1.2 s, fly down them, hang there for 0.9 s and come back. Until then that side is open. One shot down on its way
  never returns. Those at home fire off their tips.
- *With five or fewer* (`LAST`) it folds them into a spear and dives down a lane itself, then hovers for 4.2 s with the eye firing.

**Black Sun** (`black_sun.gd`, `gloom.gdshader`, alien city, about 55 s). 27 bodies: the heart, twelve sectors of the shell, six caps, eight flares with a gun each.
- *Darkness* (`gloom`, `main._update_gloom`) falls over the screen in 2 s. What gives light: your lamp, crates, blasts, marked circles, and all shots, which are drawn above it. The HUD stays as it is.
- *Every hole* in a sector lets a shaft of light out, wider the more of it is gone. The shell turns, and so do the shafts.
- *With four sectors or fewer* (`OPEN`) the fire is loose: it gets lighter, and now the light burns like the Solstice's (`glare`), 4 of every 7.2 s, up to 292 px away. Stay further off, or behind
  what is left of the shell.

### Crescent

The first boss, now the alternate one of the alien wastes (`CRESCENT` in `stages/stages.gd`, `tools/gen_boss.py`, `enemies/crescent/`):

- **What it is:** a 560 x 250 px ship (~10x a normal enemy's area) made of 46 parts, with 12
  guns, 4 fuel tanks (crater radius 14, force ~23) and 16 % armor. Its plain hull takes 2 hits per pixel (`hull: 2`).
- **Armor:**
  - an armor belt along the main arc's front edge, with gaps in front of each tank (the fuel
    ports: the intended way in);
  - plates on the gun modules' front lips and on the claws;
  - an armored frame and visor around the canopy, so gunfire from below can't reach the glass;
    only blasts or a long laser burn can;
  - armored pylons holding the bridge to the arc, so the bridge can't simply be cut off.
- **How you take it apart:**
  - Each half of its main arc tears off in two stages, the outer one taking the claw.
  - 30 % of its lift sits in the centre, so losing a whole side cripples it but doesn't bring it
    down. Losing a side and a bit more does.
  - Each gun module hangs on its own girders, so cutting them drops it.
  - The canopy is critical (dies below 30 %), and losing all four tanks brings it down.
- **Measured time to kill** (scripted, invulnerable player; the script isn't in the repo):

  | Player | Time |
  |---|---|
  | gun only, sweeping | ~63 s |
  | gun + 6 rockets, sweeping | ~37 s |
  | gun only, aimed at the tanks | ~37 s |
  | gun + 6 rockets, aimed at the tanks | ~11 s |

### When a boss comes

`main._spawning`:

- After `WAVES_PER_STAGE` (10) waves, no new enemies spawn.
- Once the sky is clear, the boss comes down to its `hover_y` (`BOSS_Y`, unless it has its own, like the Cyclone's 190) and sweeps side to
  side, moving up and down a little as it goes (`BOSS_BOB`, 40 px, in `enemy.gd`; the newer ones 15). It never flies
  past; it stays until it is brought down (or the player dies).
- When it is gone, the player chooses one of three cards ([`weapon-design.md`](weapon-design.md) section 15). Once one is
  taken (or after `LEAVE_WAIT`, 25 s) the player's ship flies off the top of the screen, and a scene of the story leads to the
  next stage (`main._leave`, [`story-design.md`](story-design.md)); after the last stage back to the first, a loop further.
- It gets a shield, shared by all its bodies, of `BOSS_SHIELD` (500) that recharges at 30 per s after 2 s without hits,
  and fires every 1.2 to 2.2 s.
- It is built with its limbs on a thread of its own while the sky clears, because loading it takes ~0.3 s. A game that is restarted or quit
  before it comes takes it along (`main._drop_boss`).

**Design rules for big ships:**

- **Width:** keep it under the screen width minus some room to sweep (960 px screen). Big ships
  bank less (`enemy.gd` scales the bank by 120 / width).
- **Thin connections** (girders, struts) are great weak points, but each one cut through costs
  a full structure check, ~14 ms on the Crescent. Ordinary hits take a fast path
  (`destructible._still_whole`).
- **Armor rings:** a plate that surrounds a part cuts it off from its parent (parts connect only
  along skeleton joints). Parent the enclosed part to the plate, as the cockpit is to its frame.
- **Loose pixels:** nothing may touch the ship only by a corner. `gen_boss.py` shaves 1-px
  slivers, and the damage test checks the ship files of all bosses and their limbs too.
- **Shield outline:** redoing more than 3000 px of it at once (`BIG_STALE`) runs on a worker thread, and the old outline
  stays for the few frames that takes. A single hole costs under 1 ms, also on the boss.

## 12. Cargo ships

`"cargo"` makes a part a **container**. When it comes off with at least **70 %** of its pixels (`INTACT`,
`destructible.gd`), it turns into a crate instead of debris (`_unload`, then `main._on_unloaded`):

| `cargo` | Crate |
|---|---|
| `"ammo"` | ammo box |
| `"prize"` | a weapon case or a tier case, half the time each |

- A container shot up further than that is plain debris.
- A ship that dies because its **core** is shot out lets its intact containers go. One killed through a **critical part**
  takes its cargo with it.
- The **Liner** has four `ammo` containers outside that also carry its lift, and the `prize` in the middle,
  enclosed by the core. It flies on without one outer container and falls without two, so the prize has to come
  before the second.

## 13. Waves

Enemies come in formations of 2 to 5 ships, each with a job: attack, shield (Lantern) or cargo (Liner). They are in
`WAVES` in `main.gd`, each under a short name and numbered by its place there (add new ones at the end), as ship names and places around the middle of the formation.

- Each wave is picked at random, never the same twice in a row, and its ships share one speed (25 to 45 px/s; they
  fly up to 3 x that to keep their places).
- **One at a time**: the next comes only 1 s after every ship of the last one is gone (`WAVE_GAP`), shot down or
  crashed. A wave never flies past or leaves the screen.
- **It hunts the player** (`main._hunt`, `squad`): the whole formation comes in from the top together, fast (300 px/s, `ENTRY_SPEED`)
  until every ship is mostly in sight, then settles with its
  middle at a height of 100 to 170 px (`HOLD_Y`), and then follows the player across at up to 60 px/s
  (`SQUAD_SPEED`), always with all of it on screen. From then on it also wanders up and down: every 3 to 7 s
  (`ROAM_EVERY`) it picks a new height between 90 and 250 px (`ROAM_Y`), never lower than 60 % of the screen minus its
  depth. Each ship sways a little across and up and down around its place (`SWAY`, `enemy.gd`). Each ship keeps its place in the formation, so
  escorts stay by their Lantern and keep being fed.
- **Escorts**: in later loops of a run one or two fighters join every formation (`main._escorts`; `ESCORTS`: Kite, Rift, Eclipse, Skew, Prism,
  Triskel), 115 px beside its outermost ship, on one side and then the other. They belong to it like the rest.
- **Attack runs**: every 2 to 4.5 s (`RUN_EVERY`; more often in later loops) one armed ship that is not a shield bearer breaks formation and flies
  at a point 150 px above the player (`RUN_GAP`), beside it, following it and firing twice as often, for 3.5 s
  (`RUN_TIME`); then it flies back to its place. Kamikazes still dive when they lose their lift.
- A stage has `WAVES_PER_STAGE` (10) of them, then its boss (section 11). The HUD's BOSS bar counts them: full, the boss comes.
- **Picking one** (`main.send()`, only from the cheat-wheel, for testing): the formation takes the place of the one that is there (no kills, no
  loot) and doesn't count as a wave. The next wave comes once it is gone.
- **Calling a boss** (`main.call_boss()`, the middle of the cheat-wheel, for testing): counts all waves of the stage as done, so the boss, or with
  `call_boss(true)` the alternate one (`alternate`, only for this once), comes
  once the formation that is there is gone. A formation can still be sent in before it.
- **Asteroids** (`rock.gd`, space only, `rocks` in `stages/stages.gd`): each wave allows 0 to 4 at once (`rock_max`,
  `main._spawn_rocks`), one during the boss (more for the Orrery); a new one comes from above every 2 to 6 s while there is room. A rock is a
  pixel body made from a generated image (`Rock.image`), one part, 2 hits per pixel (`TOUGH`), drifting at a constant
  speed and turning slowly.
  - Shots from both sides stop on it and chip it (`main._shootable`), so it is cover until it is shot away. What the player's other weapons
    do to it: [`weapon-design.md`](weapon-design.md) sections 3 and 6.
  - Where it touches a ship, enemy or player, both lose pixels (`collide`; the player's `ram`, so a raised shield takes
    it), and the rock is nudged off. Enemies don't steer around rocks.
  - Pieces shot off are rocks of their own if they have `MIN_PX` (90) pixels, else small debris. Below `SPLIT` (55 %)
    of its pixels a rock breaks into 2 or 3 rocks that fly apart; one of `SCRAP_PX` (400) or more leaves a little
    scrap.
  - It is not a kill: no crate, and it doesn't count towards the waves.
- Wasps and cells of a Colony count as part of the wave: it is not over while one flies. Jaws and links are gone with their ship.
- **Design rules**
  - Every ship in `ENEMY_TYPES` is in at least one wave; the tests check it.
  - Ships need 0.9 x the sum of their half widths between them (`ENEMY_GAP`), or they push each other apart. Missiles push nobody.
  - Keep the ships a Lantern should feed within 150 px of it, and the whole wave under 130 px deep.

## 14. Ships with ways of their own

Most enemies are a plain `enemy.gd`. These have a script each (`MINDS` in `main.gd`), which overrides only what is special.

**Urchin** (`urchin.gd`): spins; twelve spines round a bare eye (critical). Its shots are pieces of itself.

- Every 2 to 3.2 s it flings up to 5 spines (`FLING`) that point to the player's side, at 200 px/s, leaning toward the player. Their tips
  glow for 0.6 s first.
- A flung spine is debris that flies tip first for 3 s (`SPINE_AIR`) and holes the first ship it meets, other enemies
  too, but not its own: a crater of 4, or 4 + its size off a shield. Then it drops.
- It grows back after 4 s, over 2 s, from the root out. A spine the player shot off doesn't.

**Hive** (`hive.gd`): spins, unarmed; six cells round the dome with the queen (critical). The cells carry the lift.

- A wasp in its cell is a tank: one hit blows the cell off. A launched one leaves only the ring, and nothing to blow.
- It launches the wasp nearest the player every 3 s, after a 0.8 s glow, with at most 3 in the air (`OUT_MAX`). With all
  six gone it hangs on, harmless.
- A **wasp** (`wasp.gd`) is quick (150 px/s), dances above the player and fires one gun straight ahead. It has no shield and is no
  kill: no crate, no scrap.

**Maw** (`maw.gd`): turns after the player at 0.5 rad/s. Its throat is its only tank, behind two plated jaws.

- Every 2 to 3.5 s it aims: a thin line for 1.1 s, a rising hum, and the jaws start to open. Then a beam burns for 1.5 s while it
  turns at only 0.22 rad/s, so stepping aside works.
- The beam (`BEAM`, `main._move_beams`) ends at the first asteroid or at the player. It drains 65 of the shield per s, then burns about 45
  craters of 1 px per s into the hull. It doesn't hurt other enemies. A Reflector or invulnerability stops it at no cost. Arc's stun breaks it off.
- The throat is open to fire while the jaws are, or for good once one is shot off.

**Serpent** (`serpent.gd`, `serpent_link.gd`): a head (critical) and six links: gun, plate, tank, gun, plate, tail.

- The head flies the way it points, at 130 px/s, winding to and fro round its place in the formation. Each link stays 35 px behind the one ahead.
- They share one shield of 80 (`CHAIN_SHIELD`), so any hit drains it.
- A link that is shot out splits it: the front flies on, the rest loses the shield and dives at the player like a kamikaze, once, led by its first
  link. The tank link is the easy place: one hit on its tank blows it up.
- Without its head all of it falls. Only the head is a kill.

**Lancer** (`lancer.gd`): no guns, a drill in front of three engines and a fuel tank.

- Every 2.5 to 4.5 s it turns to the player and marks its lane for 1 s (`lane`, drawn by `Fx.lane`); for the last 0.4 s it no longer turns.
  Then it charges down the lane at 500 px/s and grinds what it rams.
- It stops 95 px above the bottom edge, hangs there for 0.6 s and climbs back to its place at 90 px/s, tail up: the moment for the Tailgun,
  Broadside, Mines, or a shot from above it. An Arc stun makes it start over.

**Wraith** (`wraith.gd`): four guns, no shield. It fades to 13 % and is solid only from 0.7 s before a burst (three volleys) to 0.8 s after it.

- After each burst it slips to another spot up to 150 px off its place. It can be hit all the time.
- Damaged pixels never fade (`faded.gdshader` compares the hull with the undamaged one). Its shadow doesn't either; where a stage has no
  shadows its lamps glimmer instead.
- While it is faded (`unseen`), homing shots, drones, the aimed Tailgun and magnetic mines don't find it. Arc does.

**Lodestone** (`lodestone.gd`): spins; a core (critical) in a ring with a pole at each end, which carry its guns. Each pole is half of its pull (`lode`).

- Rounds and rockets within 160 px (`BEND_R`) turn toward it, the more the closer (`main._bend`). Beams, flames and the Railgun don't.
- Within 280 px it drags the player's ship off its cursor at up to 40 px/s, at most 110 px (`main._lure`, `player.lure`). It drifts back outside.
- Shoot the poles off, or stun it with an Arc, and the pull is gone.

**Facet** (`facet.gd`): turns after the player at 0.4 rad/s, fires straight ahead between two mirrors, and has no shield.

- A mirror is a part with `"glass": [x, y]`, the way it faces. A plain round or a laser that meets it from the front glances off, once, with half
  its energy left, and can then hit anyone, the player too (`main._glance`, `_bystanders`). The mirror takes nothing.
- What bursts or burns (rockets, flak, mines, flames, Nova) and the Railgun damage it like any hull, and so does a shot from behind.

**Gemini** (`gemini.gd`): two ships, two kills, the second made x-mirrored by the first. Side by side in their place they are harmless.

- Every 2.5 to 4 s they open to 260 px apart in 1.2 s, the wire between their emitters only sparking. Then it burns while they sweep down the
  screen at 115 px/s, following the player across at 45, and back up.
- The live wire (`WIRE`, `main._move_wires`) drains 65 of a shield per s, then cuts about 55 craters of 1 px per s into whatever lies across it,
  enemies and asteroids too. There is always room to pass beside it. A Reflector or invulnerability takes it at no cost.
- Without one emitter there is no wire. With one ship gone, the other comes for the player at 190 px/s and whips 90 px of loose wire about.

**Colony** (`colony.gd`, `cell.gd`): spins; seven cells on thin necks, each with a nucleus that is its gun. It has no lift, so it never stalls; it
dies with the nucleus in the middle (critical).

- A piece of 150 px or more that comes off with more than half of a nucleus flies on as a ship of its own (`budded`), made from its own pixels,
  damage and plates included. One without falls.
- When the middle dies, all the other live cells go free at once. A cell flies like a wasp, has no shield, fires at the player and dies with its
  nucleus. The Colony is one kill, its cells none.

**Bodies that belong to a ship** (jaws, links, the parts of a boss) are `limb.gd`: each has its own pixels, holes and tear-offs, takes shots like
any ship, and is put in its place by its `host` every frame. They share the host's shield and stun, don't push or grind their own ship (`kin`),
can't be dragged by Gravity (`led`), and fall when it is lost. `limbs()` makes them, `main._add_limbs` adds them, for a boss too. `hold()` pins one by its
`pivot`.

**Design rule**: such an attack warns first, can be dodged, and leaves the ship open while it lasts.

## 15. Pipeline

1. Design in `tools/gen_ships.py` (hard-surface renderer `tools/hs.py`).
   - Use `c.part()` for parts with their properties.
   - Use `c.assign()` to give regions to parts, `plate()` for armor and `turret()` for guns.
   - Save with `c.save(folder, name, guns)`; a second body in the same folder (a jaw, a link) with `own=True`.
   - Add it to `SHIPS`. What should shine goes in with `glow()`: it becomes a lamp (section 9).
2. Run `python tools/gen_ships.py <name>`, then reimport:
   `godot --headless --editor --quit-after 300 --path .`.
3. Add the json path to `ENEMY_TYPES` in `main.gd` and the ship to a formation in `WAVES` (section 13). The Hammer and the Strider are not in it: they are kept, but don't
   fit the alien style for now. The tests still check them (`UNUSED` in `tests/test_damage.gd`).
   Give it a line in `ABOUT` in `cheat.gd` for the cheat-wheel's tooltip.
   A ship that needs a script of its own goes in `MINDS` too (section 14), with tests in `ships_with_ways` (`tests/test_weapons.gd`), and
   says in `takes_refit()` whether its guns can be swapped (section 8).
4. Run the three test suites ([`technical.md`](technical.md) section 2). The damage test checks every enemy type for:
   - loading;
   - guns, and that a destroyed turret stops firing;
   - falling when half its lift parts are cut;
  - having at least one plate;
   - armor within the cap;
   - nothing dropping off when intact;
   - plates holding for exactly `armor` hits.

## 16. Checklist for a new enemy

- [ ] Nose at the bottom, light from the top-left, size fits its role.
- [ ] Core plus a clear skeleton. Narrow joints where tear-offs should happen.
- [ ] One readable weak point (critical part or tank) reachable by a skilled player.
- [ ] Lift spread over 2+ parts; losing half of them makes it fall (the Colony has none on purpose).
- [ ] At least 4 guns (fewer only for the ships named in section 8), the first on a non-core part, on parts worth shooting off.
- [ ] Tanks sized for the blast you want. For big ships, decide whether one tank kills or only
      wounds, and whether tanks chain. Remember: losing the last tank always brings it down.
- [ ] At least one plate (the tests require it), all plates together under 35 %, never on the core or critical parts, with an open line to the
      weak point and no joint cut.
- [ ] Shield values decided (default or boss).
- [ ] How it turns decided: banks, `spin` (with a range) or `face` (with its `front`), and whether it may come `mirror`ed
      (section 4).
- [ ] Looked at and fought in a later loop too (pause menu, LOOP): tougher, painted, with a refit.
- [ ] Generated, reimported, added to `ENEMY_TYPES` and `WAVES`, all three test suites pass.
