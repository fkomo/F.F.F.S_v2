# F.F.F.S v2

A top-down pixel-art shooter where **every pixel of every ship can be shot away**. Ships are built
from parts: wings, engines, turrets, armor plates, fuel tanks. Cut through what holds a part on and it
tears off, and the ship flies and fights worse without it. Yours too.

It is a proof of concept, made in Godot 4.8.

![Gameplay](docs/screens/gameplay.png)

## How it is played

A run is eight stages, each a level of its own: **ocean, Earth, clouds, edge of space, space, alien descent, alien
wastes, alien city**. In each one enemy ships come in formations, shooting at you; there are twenty enemy
types. A formation doesn't fly past: it stays, follows you around the top of the screen and sends ships out to attack you, and the
next one comes only when all of it is shot down. After 10 waves the sky clears and the stage's boss arrives.

  - **Ocean: the Solstice**, a captured star. Its light burns, so stay in the shade while you shoot the magnets that hold it.
  - **Earth: the Amethyst**, nine cut stones that burn beams. Each shields the next one in, so shoot them from the outside, and stay off
    the lines when they close a star round you.
  - **Clouds: the Nightfall**, a black wing that mirrors your shots while it is shut. Hit its silos in the moment they open, and get out of
    its lane once it has dropped its wings.
  - **Edge of space: the Gordian**, a band of armour tied in a knot. Light in the band feeds the shield of its core, so shoot gaps into the
    band, and find a cell to hide in when its corners open.
  - **Space: the Phalanx**, 31 shields that fly as a wall, as a spear down a marked lane, or as a ring round you. Every one you destroy is a
    gap for good; the golden coils feed the ship's shield.
  - **Alien descent: the Cyclone**, two rotors of blades on one hub. Shoot the side where its blades come down toward you to brake it; once it
    stands still, its eye opens for a few seconds. When a dashed line shows, it is about to throw a blade: stay inside the loop.
  - **Alien wastes: the Vertigo**, a twisting tower. When its floors line up, beams burn, and a lane leads to its core.
  - **Alien city: the Zenith**, the mothership. It turns side after side to you, each with other weapons, and what you break stays broken. Hit
    the big turrets while they glow. Wreck a side down to its power; after four of them it breaks up, and its heart drops out.

Every stage also has an **alternate boss**, which you only meet if you call it with the cheat-wheel (hold Q, the lower button in the middle): the
**Trident** (ocean: watch for the wakes of its torpedoes), the **Sunder** (Earth: leave the lane before its slug ploughs it up), the **Thunderhead** (clouds: fly
where its lightning leaves a gap), the **Helios** (edge of space: cut its mirror sails to weaken its beam), the **Orrery** (space: shoot through the gaps in its
rings), the **Splinter** (alien descent: strike while its blades are away), the **Crescent** (alien wastes: go for the fuel) and the **Black Sun** (alien city: it
puts the light out, and every hole you shoot into its shell lets some out).

![The alternate bosses](docs/screens/alternate-bosses.png)

Bring the boss down and choose your reward; then your ship flies off the top of the screen, a short scene tells how the
story goes on, and the next stage begins. **Nothing is repaired on the way**: your ship arrives with the damage it has, and with its
weapons and ammo.

**You have three lives**, the hearts at the top left. A defeat takes one and starts the stage again, in a new ship with the weapons and ammo
you began the stage with. When none is left the game is over, and the next one begins at the very start. Very rarely a destroyed enemy
leaves a golden crate: one more life.

![The eight stages](docs/screens/stages.png)

Every stage plays by its own rules:

- **Ocean**: you fly low, so shadows are close and dark, and everything that falls makes a big splash; wrecks leave
  oil slicks. The sea goes from calm to a heavy swell and back.
- **Earth**: hills, woods, rivers and towns. Wrecks splash, raise dust or burn where they land, and flatten the
  buildings they hit.
- **Clouds**: high up, so wrecks fall a long way and vanish below; shadows fall on the cloud tops.
- **Edge of space** and **alien descent**: too high for the ground to matter. No shadows, and whatever falls burns
  up on the way. At the edge of space fire leaves hardly any smoke.
- **Space**: nothing falls. No shadows, no fire, no smoke, and no air for the Flamer to burn: pieces drift off at the speed they had, and a ship that
  goes down tumbles on and blows up. **Asteroids** drift through: they stop shots from both sides until they are shot
  away, break into smaller rocks, and grind any ship they touch, yours too. Enemies don't steer around them.
- **Alien wastes** and **alien city**: the Earth's rules on an alien ground; the city has buildings too.

### The story

One night hundreds of lights fall into the sea. You are **Wren**, the only pilot who got off the ground, and **Lighthouse** is the voice
on the radio that is left to talk to. Before every stage there is a scene of a few lines, and they notice what state your ship is in. Every line
waits until you click. (All of it, with spoilers: [docs/story-design.md](docs/story-design.md).)

### Again, and harder

The last boss isn't the end. After it the run starts over at the ocean with the ship and the lives you have, and the enemies are harder every time: LOOP 2, LOOP 3
and so on. They come in another paint, their hulls and shields hold more, they shoot faster and attack more often, and extra fighters join their formations.

**A gun that glows all the time is another weapon.** Yellow fires a fan of five, green a long burst, orange a shell at the place where
you are now (leave the marked circle), cyan a missile. Shoot that gun off, and the weapon is gone.

### Controls

| Input | Action |
|---|---|
| Mouse | fly: the ship follows the cursor, which stays inside the window until you pause |
| Left mouse button | fire the primary weapon |
| Right mouse button | fire the secondary weapon |
| Esc | pause menu: resume, volume, screen (window or full screen), ship, stage, loop, restart, exit. It also opens when you switch to another window |
| click | in a story scene: the next line; after a boss: the reward you point at |
| Q (hold) | cheat-wheel: the game pauses; click a weapon to take it, click it again to raise its tier (after 3 it starts over). The inner ring switches power-ups on and off. The outer ring sends in the numbered enemy formation you click, in place of the one on screen; point at one to see what is in it. The two buttons in the middle call a boss: above the stage's own, below its alternate one, which you meet no other way. It comes once the wave on screen is gone |

**Seven ships** to choose from: the Classic, a jet; the Talon, a violet flying wing; the Warbird, an old propeller fighter; the Biplane; the
Jumbo, an airliner with four engines; the Seaplane on its floats; and the Shuttle. Pick one in the pause menu under SHIP, where a picture shows it. All of
them are as fast and as well armed, but they have their guns and their weak spots in other places, and shape and size decide what gets hit. The new one
flies after a restart.

![The seven ships](docs/screens/player-ships.png)

RESTART begins the stage again, but costs a life like a defeat. Under STAGE and LOOP you pick which stage to play, and in which loop; a new
run, with three lives and the weapons of the start, begins there when you leave the menu. SCREEN switches between a 1920 x 1080 window and full screen; the stage
begins again when you leave the menu, which costs no life, and the game remembers the choice. On a screen too small for that window the game starts in
full screen. On a wide, ultrawide or tall screen the battlefield simply grows to fill it, with no black bars.

## Core mechanics

### Taking ships apart

- **Every hit removes pixels.** Where you hit matters, not how often: there are no hit points.
- **Parts tear off** once most of their joint is shot through, and take everything attached to them
  along. A ship can be cut in half.
- **Weak points kill.** A ship blows up when its cockpit or its core is shot to pieces.
- **Wings and engines keep it flying.** A ship that loses them slows down and tilts to the damaged
  side. An enemy that loses too much lift stalls and crashes,
  or makes a last dive at you: watch for the red brackets.
- **Guns can be shot off.** A destroyed gun stops firing.
- **Watch how a ship turns.** Some spin all the time, now one way, now the other, and fire at you whichever way they
  face. Others turn slowly to face you and fire only straight ahead: keep moving and they can't keep up. Skews come
  facing either way.
- **Fuel tanks explode.** They glow softly orange: aim there. The blast tears a hole in the ship and throws burning pieces into the ships
  around it, which can set off their tanks too. An enemy that has lost all its tanks goes down.
- **Armor plates** stop gun rounds dead. Shoot around them, or use a rocket or the laser.

### Shields

Every ship has a shield that takes hits before its hull does. It recharges after a short time without
being hit, so keep up the pressure. Once it is down, the hull is exposed.

The **Lantern**, a ring around a big cyan orb, links to every ship near it with cyan beams and pulses, and makes their
shields much stronger (they turn cyan). Shoot the orb: without it the links are gone for good.

### Watch the lights

Lights on a ship run and pulse while it is healthy, and go out where it is shot up. **Guns glow pink just before they
fire**: that is your moment to move.

### Ships with tricks of their own

- The **Urchin** flings its own spines at you. They hole any ship they meet, its friends too, and grow back after a few
  seconds unless you shot them off. While they are gone, its green eye is bare: hit it.
- The **Hive** has no guns but launches six wasps, one by one. Hit a cell with a wasp still inside and it blows up. Armour covers its outside:
  aim for the notches between the cells.
- The **Maw** turns slowly after you. A thin line means it is aiming: get out of it, because then the jaws open and a beam burns.
  While they are open, shoot down its glowing throat.
- The **Serpent** is a chain of links behind a head. Shoot out a link, the glowing one is easiest, and the rear half dives at
  you. Shoot the head and all of it goes down.
- The **Lancer** marks a lane with dashed lines, then charges down it with its drill. Get out of the lane: once it is below you, its tail is bare.
- The **Wraith** is almost invisible until it fires. Follow its shadow, and keep hitting it: holes never fade.
- The **Lodestone** pulls your shots toward itself, and your ship too. Use a laser, or shoot off the two balls on its ring.
- The **Facet** hides behind two mirrors that throw rounds and lasers back out, maybe at you. Get beside it, or break them with a blast.
- The **Gemini** are two ships that sweep a burning wire down the screen. Go round an end. Shoot one down and the other comes for you.
- The **Colony** is seven cells on thin necks. Cut one off and it flies on by itself, unless you hit its glowing nucleus first.

### Cargo

The **Liner**, a small cluster of hexagons, has no guns. Cut a container off it without shooting it up and it becomes a
crate. The four dark ones outside hold ammo, the one in the middle a weapon or a tier. With two of the outer ones gone
the ship crashes. Shoot its window and the cargo is lost with it.

### Your ship

Your ship follows the same rules. Lost engines make it slower, lost wings make it pull to one side,
and lost guns stop firing. The shield comes back by itself, the hull only with
repairs (below). Touching
an enemy grinds pixels off both ships, or drains your shield while it is up.

### Weapons

You carry one primary and one secondary weapon, and can fire both at once.

| Weapon | Slot | Good at | Limit |
|---|---|---|---|
| Gun | primary | precise cuts through joints, picking off guns | bounces off armor |
| Rocket | secondary | blowing out big chunks | limited ammo; ammo boxes hold more |
| Laser | secondary | burning through anything, armor included | overheats, then has to cool down completely |
| Flamer | primary | setting the hull on fire; fire finds fuel tanks | medium range, fuel, doesn't burn armor, won't light in space |
| Flak | secondary | groups: the shell blows up beside a ship and sprays fragments | limited ammo |
| Railgun | secondary | a shot through a whole line of ships, armor included | hold to charge, let go to fire; shields stop it |
| Arc | secondary | draining shields and silencing guns; aims itself | medium range, overheats |
| Gravity | secondary | pulling ships into each other | very little ammo |
| Broadside | secondary | streams of heavy shells out of both wings: fly between two ships | nothing ahead; overheats; a lost wing takes its side along |
| Tailgun | secondary | ships that slipped past you | only shoots backward, overheats |
| Mines | secondary | blowing up whatever follows you; they never hurt you | limited ammo, they stay where you drop them |
| Nova | secondary | force waves in all directions when you are surrounded | short range, limited ammo |
| Drones | secondary | a wingman that shoots at the nearest ship on its own | weak; can be shot down, a new one takes 6 seconds |

You start with the gun and the rocket. Destroyed enemies sometimes drop a crate; fly over it to open it:

- **Ammo box** (olive, common): ammo for the weapons you carry.
- **Weapon case** (rare): a new weapon. It replaces the one in the same slot, which drops beside you for
  four seconds in case you want it back. If you already carry that weapon, it goes up a tier.
- **Power-up**: works for a few seconds (below).
- **Repair crate** (green cross): regrows part of what your ship has lost.
- **Tier case** (rare): raises your primary (yellow) or secondary (cyan) by a
  tier, up to three. Once your secondary is at tier three, you get a different secondary weapon instead.
- **Golden crate** (very rare): one more life, up to nine.

| Weapon | Tier 2 | Tier 3 |
|---|---|---|
| Gun | two streams, one from each wing | a fan of five |
| Rocket | two rockets at once for the price of one | four small rockets that seek out enemies |
| Laser | a wide, deep cut, but it overheats sooner | splits inside the target into three short beams |
| Flamer | wider, longer flame; the fire spreads | throws blobs of napalm that set a big patch on fire |
| Flak | a bigger burst | splits into three shells first |
| Railgun | its wake tears the hull too | three shots at full charge |
| Arc | jumps to two more ships | jumps five times, even through wreckage |
| Gravity | stronger and longer | swallows enemy shots and throws them back |
| Broadside | three shells per side | five per side, fanned out |
| Tailgun | aims itself | two barrels, two targets, wider angle |
| Mines | four in a row for one round | fly to a hull, latch on and go off together |
| Nova | wider, and throws ships into each other | also turns enemy shots back |
| Drones | two, and they block shots | three; press to send them out to circle enemies, again to call them back |

### Power-ups

| Power-up | For | What it does |
|---|---|---|
| Pointer | 15 s | a line shows where your nose gun will hit |
| Invulnerable | 5 s | your hull can't be damaged, and ramming cuts deep |
| Slow time | 8 s | enemies and their shots crawl, you don't |
| Magnet | 15 s | crates and scrap fly to you |
| Reflector | 12 s | your shield throws shots back |

### Repairs

Lost pixels can grow back, from the edges of the holes inward; a lost wing takes several repair crates. Parts you tear
off enemies also leave yellow **scrap**, and every piece regrows a few pixels. Ships that simply blow up leave none.

When the boss is down, three cards come up: a full repair, a tier, or a random new weapon. Point at one and click; you get only one, and you have 25
seconds. The new weapon shows what it is first: take it, or keep the one you have. The repair is the only big one there is, so think about
how your ship will get through the next stage.

![The choice after a boss](docs/screens/reward.png)

## Running and changing the game

Open the folder in Godot 4.8 and press F5. Setup, code structure and tests are in
[docs/technical.md](docs/technical.md); all documentation is listed in
[docs/index.md](docs/index.md).
