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
| Rocket | secondary | blowing out big chunks | limited ammo; destroyed enemies sometimes drop crates with more |
| Laser | secondary | burning through anything, armor included | overheats, then has to cool down completely |

You start with the gun and the rocket. The laser works, but there is no way to pick it up in the game
yet. More weapons, upgrade tiers and weapon crates are [planned](docs/weapon-arsenal.md).

## Running and changing the game

Open the folder in Godot 4.8 and press F5. Setup, code structure and tests are in
[docs/technical.md](docs/technical.md); all documentation is listed in
[docs/index.md](docs/index.md).
