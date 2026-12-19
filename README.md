# F.F.F.S v2

A top-down pixel-art shooter where **every pixel of every ship can be shot away**. Ships are built
from parts: wings, engines, turrets, armor plates, fuel tanks. Cut through what holds a part on and it
tears off, and the ship flies and fights worse without it. Yours too.

It is a proof of concept, made in Godot 4.8.

![Gameplay](docs/screens/gameplay.png)

## How it is played

You fly over an endless landscape while enemy ships come down the screen in formations, shooting at you. There
are ten enemy types. After ten kills the sky clears and the boss arrives: the **Crescent**, a ship
about ten times their size. Bring it down, pick your reward, and the waves start over. The game ends when your ship is
destroyed.

| Input | Action |
|---|---|
| Mouse | fly: the ship follows the cursor, which stays inside the window until you pause |
| Left mouse button | fire the primary weapon |
| Right mouse button | fire the secondary weapon |
| Space | dash the way you are moving |
| Shift | barrel roll: a slower dash, but the ship turns edge-on and is hard to hit |
| E | ram boost: spend your whole shield on a charge straight through whatever is ahead |
| Esc | pause menu: resume, volume, ship, restart, exit |
| Q (hold) | cheat wheel: the game pauses; click a weapon to take it, click it again to raise its tier (after 3 it starts over). The inner ring switches power-ups on and off |

Your ship is the Classic or the Talon, a violet flying wing: pick it in the pause menu under SHIP. The new one
flies after a restart.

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
- **Fuel tanks explode.** The blast tears a hole in the ship and throws burning pieces into the ships
  around it, which can set off their tanks too. An enemy that has lost all its tanks goes down.
- **Armor plates** stop gun rounds dead. Shoot around them, or use a rocket or the laser.

### Shields

Every ship has a shield that takes hits before its hull does. It recharges after a short time without
being hit, so keep up the pressure. Once it is down, the hull is exposed.

The **Lantern**, a ring around a big cyan orb, also puts a field over every ship near it. The field stops all shots
from outside. Wear it down, or fly inside it, and shoot the orb: without it the field is gone for good.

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
| Flamer | primary | setting the hull on fire; fire finds fuel tanks | short range, fuel, doesn't burn armor |
| Flak | secondary | groups: the shell blows up beside a ship and sprays fragments | limited ammo |
| Railgun | secondary | a shot through a whole line of ships, armor included | hold to charge, let go to fire; shields stop it |
| Arc | secondary | draining shields and silencing guns; aims itself | medium range, overheats, barely hurts the hull |
| Gravity | secondary | pulling ships into each other | very little ammo |
| Broadside | secondary | heavy shells out of both wings: fly between two ships | nothing ahead; slow reload; a lost wing takes its side along |
| Tailgun | secondary | ships that slipped past you | only shoots backward, overheats |
| Mines | secondary | blowing up whatever follows you; they never hurt you | limited ammo, they stay where you drop them |
| Wire | secondary | a cutting wire from a post to your tail: sweep it through ships | one at a time; a shield snaps it |
| Nova | secondary | a ring in all directions when you are surrounded | short range; costs 40 of your own 100 shield |
| Drones | secondary | a wingman that shoots at the nearest ship on its own | weak; can be shot down, a new one takes 6 seconds |

You start with the gun and the rocket. Destroyed enemies sometimes drop a crate; fly over it to open it:

- **Ammo box** (olive, common): ammo for the weapons you carry.
- **Weapon case** (rare): a new weapon. It replaces the one in the same slot, which drops beside you for
  four seconds in case you want it back. If you already carry that weapon, it goes up a tier.
- **Power-up**: works for a few seconds (below).
- **Repair crate** (green cross): regrows part of what your ship has lost.
- **Tier case** (rare): raises your primary (yellow) or secondary (cyan) by a
  tier, up to three. Once your secondary is at tier three, you get a different secondary weapon instead.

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
| Wire | press again for a second post: the wire stays without you | three posts close into a fence |
| Nova | wider, and throws ships into each other | also turns enemy shots back |
| Drones | two, and they block shots | three; press to send them out to circle enemies, again to call them back |

### Power-ups

| Power-up | For | What it does |
|---|---|---|
| Pointer | 15 s | a line shows where your nose gun will hit |
| X-ray | 15 s | shows fuel tanks (orange), joints (cyan) and critical parts (red) |
| Invulnerable | 5 s | your hull can't be damaged, and ramming cuts deep |
| Overdrive | 8 s | no ammo, heat, fuel or shield used |
| Slow time | 8 s | enemies and their shots crawl, you don't |
| Magnet | 15 s | crates and scrap fly to you |
| Reflector | 12 s | your shield throws shots back |

### Repairs

Lost pixels can grow back, from the edges of the holes inward; a lost wing takes several repair crates. Parts you tear
off enemies also leave yellow **scrap**, and every piece regrows a few pixels. Ships that simply blow up leave none.

When the boss is down, three crates wait for you: a full repair, a tier, or a random new weapon. You get only one.

## Running and changing the game

Open the folder in Godot 4.8 and press F5. Setup, code structure and tests are in
[docs/technical.md](docs/technical.md); all documentation is listed in
[docs/index.md](docs/index.md).
