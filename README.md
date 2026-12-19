# F.F.F.S v2

A top-down pixel-art shooter where **every pixel of every ship can be shot away**. Ships are built
from parts: wings, engines, turrets, armor plates, fuel tanks. Cut through what holds a part on and it
tears off, and the ship flies and fights worse without it. Yours too.

It is a proof of concept, made in Godot 4.8.

![Gameplay](docs/screens/gameplay.png)

## How it is played

You fly over an endless landscape while enemy ships come down the screen, shooting at you. There
are five enemy types. After ten kills the sky clears and the boss arrives: the **Crescent**, a ship
about ten times their size. Bring it down and the waves start over. The game ends when your ship is
destroyed.

| Input | Action |
|---|---|
| Mouse | fly: the ship follows the cursor |
| Left mouse button | fire the primary weapon |
| Right mouse button | fire the secondary weapon |
| Esc | pause menu: resume, volume, restart, exit |

![The Crescent boss](docs/screens/boss.png)

## Core mechanics

### Taking ships apart

- **Every hit removes pixels.** Where you hit matters, not how often: there are no hit points.
- **Parts tear off** once most of their joint is shot through, and take everything attached to them
  along. A ship can be cut in half.
- **Weak points kill.** A ship blows up when its cockpit or its core is shot to pieces.
- **Wings and engines keep it flying.** A ship that loses them slows down and tilts to the damaged
  side. An enemy that loses too much lift stalls and crashes.
- **Guns can be shot off.** A destroyed gun stops firing.
- **Fuel tanks explode.** The blast tears a hole in the ship and throws burning pieces into the ships
  around it, which can set off their tanks too. An enemy that has lost all its tanks goes down.
- **Armor plates** stop gun rounds dead. Shoot around them, or use a rocket or the laser.

![Laser cutting a War Halo apart](docs/screens/laser.png)

### Shields

Every ship has a shield that takes hits before its hull does. It recharges after a short time without
being hit, so keep up the pressure. Once it is down, the hull is exposed.

### Your ship

Your ship follows the same rules. Lost engines make it slower, lost wings make it pull to one side,
and lost guns stop firing. Damage stays for the rest of the run; only the shield comes back. Touching
an enemy grinds pixels off both ships, or drains your shield while it is up.

### Weapons

You carry one primary and one secondary weapon, and can fire both at once.

| Weapon | Slot | Good at | Limit |
|---|---|---|---|
| Gun | primary | precise cuts through joints, picking off guns | bounces off armor |
| Rocket | secondary | blowing out big chunks | limited ammo; ammo boxes hold more |
| Laser | secondary | burning through anything, armor included | overheats, then has to cool down completely |
| Flamer | primary | setting the hull on fire; fire finds fuel tanks | short range, fuel, doesn't burn armor |
| Flak | secondary | groups: the shell bursts into fragments | limited ammo, weak against one tough ship |
| Railgun | secondary | a shot through a whole line of ships, armor included | hold to charge, let go to fire; shields stop it |
| Arc | secondary | draining shields and silencing guns; aims itself | short range, overheats, barely hurts the hull |
| Saw | secondary | grinding parts off | slow disc, bounces off armor, one out at a time |
| Harpoon | secondary | hooking a part and ripping it off | one target at a time |
| Gravity | secondary | pulling ships into each other | very little ammo |

You start with the gun and the rocket. Destroyed enemies sometimes drop a crate; fly over it to open it:

- **Ammo box** (olive, common): ammo for the weapons you carry.
- **Weapon case** (rare): a new weapon. It replaces the one in the same slot, which drops beside you for
  four seconds in case you want it back. If you already carry that weapon, it goes up a tier.
- **Tier case** (rare, and always from the boss): raises your primary (yellow) or secondary (cyan) by a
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
| Saw | two discs | two discs circle your ship and block shots; fire again to fling them |
| Harpoon | hook two ships and drag them together | hooks every ship in a line |
| Gravity | stronger and longer | swallows enemy shots and throws them back |

## Running and changing the game

Open the folder in Godot 4.8 and press F5. Setup, code structure and tests are in
[docs/technical.md](docs/technical.md); all documentation is listed in
[docs/index.md](docs/index.md).
