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
- Current enemies are 120 x 120 px on a 960 x 540 screen, except the boss, the Lantern (90 x 90, the ship about 76), the Liner (74 x 74, the ship about 60), the links of the Serpent (56 x 56) and the Hive's wasps (30 x 30). Smaller reads as a fighter, bigger as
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
- any part marked `"critical": f` has less than `f` of its pixels left (a cockpit at 0.5).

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
- **Kamikaze**: 35 % of the armed ships that come in waves (`KAMIKAZE`, `main._launch`), never a Lantern, a Liner, a Hive, a
  Maw, a Serpent or the boss, don't stall when they lose their lift. Such a ship drops its shield, stops shooting and dives at the player at
  260 px/s, turning at most 1.5 rad/s, with red brackets round it and an alarm. It can be shot and grinds what it
  rams. Once it is past the player, or after 4 s, it falls like any other. Out of fuel, it just falls (`_dive`, `enemy.gd`).
- **How a ship turns** (`enemy._turn`). Velocity never comes from where the nose points: every ship flies wherever it is
  headed (its place in the formation, an attack run, the boss's sweep), in any direction.
  - Most ships (Kite, Liner, the boss) **bank** toward lost lift and fire at the player.
  - `"spin": [lo, hi]` (Lantern, Triskel, Warden, War Halo, Urchin, Hive): it **spins** all the time instead of banking, at a speed
    picked from that range (rad/s), either way round. Every 2 to 6 s (`SPIN_HOLD`) it eases round (`SPIN_ACCEL`,
    1.5 rad/s per s) to the other way, at a new speed from the range. Its guns fire at the player whatever way they point.
  - `"face": true` (Rift, Prism, Eclipse, Skew, Maw): it **turns slowly to face the player** with its `"front"`, at most
    0.8 rad/s (`FACE_TURN`; the Maw 0.5, a wasp 5; toward `Enemy.mark`, where main says the player is), and fires only **straight ahead**,
    along its front. A player who keeps moving stays out of its line of fire.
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
    like a ship that lost its lift (`out_of_fuel()`, `enemy.gd`), even with its hull intact.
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
  | Crescent, each of 4 | 508 to 525 | 23 |

  The War Halo, Rift, Triskel, Lantern, Liner and Urchin have no tank. Eclipse, Skew, Prism and Maw have only one, so a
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
    - The test suite checks that an intact ship drops nothing.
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

    Most ships are 15 to 35 % plated (the Serpent's tank link 10 %, Maw's skull under 10 %); each keeps its weak point (core, eye, dome or tank) and some hull bare.

## 7. Shields

- Every enemy has a forcefield that hugs its outline 5 px out.
  - Strength: **40** (the player's is 100).
  - It starts recharging after 3 s without a hit and refills at 10/s (`enemy.gd`).
  - It always fits the hull that is left: every hole, torn-off part or regrown pixel changes it too. Only the damaged spot
    is redone (`_reshape_field`, `destructible.gd`); while the shield is down the changes add up until just before it returns.
  - It collapses when the ship stalls.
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
  - Keep the 3 s delay or longer. Constant pressure must be able to break a shield.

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
- Enemies fire bursts from all working guns every 1.2 to 2.6 s: at the player, or straight ahead for a ship that
  faces it (section 4).
- **They warn**: for the last 0.4 s before a burst a pink light swells at every muzzle that is about to fire
  (`CHARGE_TIME`, `charge`, `charge_points()`; drawn by `Fx.warm_up`). A ship with an attack of its own glows longer (section 14).
- An Arc hit on bare hull silences all of a ship's guns for 1 s (`stun`). A ship dragged by
  Gravity (`pulled`) rams others instead of keeping its distance; the boss can't be dragged.
- **Design rules**
  - At least **4 guns** (checked by the tests), except a shield bearer (the Lantern has 2), a cargo ship (the Liner has
    none) and ships with an attack of their own (section 14: Hive none, Maw 1, Serpent's head 2): list such a ship in `FEW_GUNS` in `tests/test_damage.gd`. The **first gun on a non-core part**.
  - Put guns on parts the player wants to tear off anyway (wing tips, turrets), so damage
    visibly weakens the ship.
  - A gun on a plate is hard to silence. Use that sparingly, for heavies and bosses.

## 9. Damage you see

- **Holes**: each hit removes the pixel and a ragged 1 px crater around it. The hull is charred
  3 px around every hole, darker with repeated hits, with bare-metal glints on the torn rim.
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

The boss is an ordinary enemy body with `hover_y` set (`enemy.gd`), so every mechanic above
applies to it unchanged. Each stage names its boss (`boss` in `stages/stages.gd`); today every stage uses the
**Crescent** (`tools/gen_boss.py`, `enemies/crescent/`):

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

**When it comes** (`main._spawning`):

- After `WAVES_PER_STAGE` (10) waves, no new enemies spawn.
- Once the sky is clear, the boss comes down to `BOSS_Y` and sweeps side to side, moving up and down up to 40 px
  around it as it goes (`BOSS_BOB`, `enemy.gd`). It never flies
  past; it stays until it is brought down (or the player dies).
- When it is gone, it leaves a choice of three crates ([`weapon-design.md`](weapon-design.md) section 15). Once one is
  taken (or after `LEAVE_WAIT`, 25 s) the player's ship flies off the top of the screen, and an intermezzo leads to the
  next stage (`main._leave`); after the last stage, the outro.
- It gets a shield of `BOSS_SHIELD` (500) that recharges at 30 per s after 2 s without hits,
  and fires every 1.2 to 2.2 s.
- It is built on a worker thread while the sky clears, because loading it takes ~0.3 s.

**Design rules for big ships:**

- **Width:** keep it under the screen width minus some room to sweep (960 px screen). Big ships
  bank less (`enemy.gd` scales the bank by 120 / width).
- **Thin connections** (girders, struts) are great weak points, but each one cut through costs
  a full structure check. It takes ~20 ms on the boss, because ordinary hits take a fast path
  (`destructible._still_whole`).
- **Armor rings:** a plate that surrounds a part cuts it off from its parent (parts connect only
  along skeleton joints). Parent the enclosed part to the plate, as the cockpit is to its frame.
- **Loose pixels:** nothing may touch the ship only by a corner. `gen_boss.py` shaves 1-px
  slivers, and the damage test checks the boss too.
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
`WAVES` in `main.gd`, as ship names and places around the middle of the formation.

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
- **Attack runs**: every 2 to 4.5 s (`RUN_EVERY`) one armed ship that is not a shield bearer breaks formation and flies
  at a point 150 px above the player (`RUN_GAP`), beside it, following it and firing twice as often, for 3.5 s
  (`RUN_TIME`); then it flies back to its place. Kamikazes still dive when they lose their lift.
- A stage has `WAVES_PER_STAGE` (10) of them, then its boss (section 11). The HUD's BOSS bar counts them: full, the boss comes.
- **One of every ship** (`main.parade()`, only from the cheat-wheel, for testing): all of `ENEMY_TYPES` in rows of 7
  (`PARADE_ROW`), 115 px apart (`PARADE_GAP`). It replaces the formation that is there (no kills, no loot), is not in `WAVES`, so it never
  comes by itself, and doesn't count as a wave. The next wave comes once it is gone.
- **Asteroids** (`rock.gd`, space only, `rocks` in `stages/stages.gd`): each wave allows 0 to 4 at once (`rock_max`,
  `main._spawn_rocks`), one during the boss; a new one comes from above every 2 to 6 s while there is room. A rock is a
  pixel body made from a generated image (`Rock.image`), one part, 2 hits per pixel (`TOUGH`), drifting at a constant
  speed and turning slowly.
  - Shots from both sides stop on it and chip it (`main._shootable`), so it is cover until it is shot away.
  - Where it touches a ship, enemy or player, both lose pixels (`collide`; the player's `ram`, so a raised shield takes
    it), and the rock is nudged off. Enemies don't steer around rocks.
  - Pieces shot off are rocks of their own if they have `MIN_PX` (90) pixels, else small debris. Below `SPLIT` (55 %)
    of its pixels a rock breaks into 2 or 3 rocks that fly apart; one of `SCRAP_PX` (400) or more leaves a little
    scrap.
  - It is not a kill: no crate, and it doesn't count towards the waves.
- Wasps count as part of the wave: it is not over while one flies. Jaws and links are gone with their ship.
- **Design rules**
  - Every ship in `ENEMY_TYPES` is in at least one wave; the tests check it.
  - Ships need 0.9 x the sum of their half widths between them (`ENEMY_GAP`), or they push each other apart.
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
  link. The tank link is the easy place. If the link right behind the head goes, the rest just falls.
- Without its head all of it falls. Only the head is a kill.

**Bodies that belong to a ship** (jaws, links) are `limb.gd`: each has its own pixels, holes and tear-offs, takes shots like
any ship, and is put in its place by its `host` every frame. They share the host's shield and stun, don't push or grind their own ship (`kin`),
can't be dragged by Gravity (`led`), and fall when it is lost. `limbs()` makes them, `main.spawn_enemy` adds them.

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
   A ship that needs a script of its own goes in `MINDS` too (section 14), with tests in `ships_with_ways` (`tests/test_weapons.gd`).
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
- [ ] Lift spread over 2+ parts; losing half of them makes it fall.
- [ ] At least 4 guns (fewer only for the ships named in section 8), the first on a non-core part, on parts worth shooting off.
- [ ] Tanks sized for the blast you want. For big ships, decide whether one tank kills or only
      wounds, and whether tanks chain. Remember: losing the last tank always brings it down.
- [ ] At least one plate (the tests require it), all plates together under 35 %, never on the core or critical parts, with an open line to the
      weak point and no joint cut.
- [ ] Shield values decided (default or boss).
- [ ] How it turns decided: banks, `spin` (with a range) or `face` (with its `front`), and whether it may come `mirror`ed
      (section 4).
- [ ] Generated, reimported, added to `ENEMY_TYPES` and `WAVES`, all three test suites pass.
