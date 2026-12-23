# Eight more bosses

A second set of boss ideas, one per stage, to pick from beside the ones in [`bosses.md`](bosses.md). **Nothing here is
built or decided.** None of them repeats a concept from there, or a trick an enemy already has
([`enemy-design.md`](../enemy-design.md) section 14).

The concepts in `bosses.md` differ mostly in shape. Each boss here is built around **one rule the game doesn't have
yet**, and that rule comes from the damage model: what a hole, a cut joint or a falling piece does.

| Stage | Boss | What is new | Work |
|---|---|---|---|
| Ocean | [Dredger](#1-dredger-ocean) | wears the wrecks of the ships you shot down | medium |
| Earth | [Bombard](#2-bombard-earth) | a hole in a gun barrel makes the next shell burst inside it | small to medium |
| Clouds | [Thunderhead](#3-thunderhead-clouds) | lightning strikes whatever is nearest to its mark, the boss included | medium |
| Edge of space | [Ascender](#4-ascender-edge-of-space) | flies away from you: a wall of exhaust, and a race against its climb | medium to large |
| Space | [Orrery](#5-orrery-space) | moons on orbits; cut one loose and it flies off the way it was going | medium |
| Alien descent | [Medusa](#6-medusa-alien-descent) | a curtain of tendrils to fly through; they can grab you | large |
| Alien wastes | [Stilt](#7-stilt-alien-wastes) | walks: its feet stand on the scrolling ground | large |
| Alien city (final) | [Echo](#8-echo-alien-city-the-final-boss) | your own ship and weapons, then a duel at your size | large, its second half small |

The rules in `bosses.md`, "What every boss keeps", hold here too; where a boss breaks one, it says so. All numbers are
first guesses to tune in play.

![The eight bosses, each in its stage at game size, with its parts](sketches/boss_concepts_extra.png)

Drawn by `tools/boss_extra_sketches.py`. Each scene shows the boss's rule at work, not a moment of a real fight.

## 1. Dredger (Ocean)

A long, low salvage ship: 560 px wide, an open well in the middle, four crane arms over its sides.

- **Attack**: every 6 s a crane drops a line into the sea. Foam boils there for 2 s, then a wreck comes up and is
  clamped to the hull: **a ship you sank in this stage**, holes and all, and its guns that still work fire again. It
  carries up to four at once and hauls up eight in all.
- **Take it apart**: each wreck hangs in front of one of the Dredger's own tanks. Shoot the wreck to pieces, cut the
  crane arm that holds it, or hit a tank the wreck still has: it goes off against the Dredger's hull. While a line is
  out, the winch behind it is bare.
- **What you did before counts**: only ships that stalled and crashed leave a wreck. One that blew apart leaves nothing
  to haul up. The sea always holds three old wrecks, so the fight works either way.
- **Uses**: `limb.gd` for the wrecks, each made from its enemy's own json; the `crashed` signal to remember what sank.
- **Watch out**: a wreck must not bring its ship's special attack along (section 14 ships come up as plain hulls). Four
  more 120 px bodies next to a boss: measure the frame time.

## 2. Bombard (Earth)

Three siege guns side by side on one broad carriage, barrels pointing down the screen, the middle one the biggest. Lift
pods at both ends, the control cabin (critical) behind the middle breech, six small turrets.

- **Attack**: one gun after the other. The breech glows for 1.2 s, a light runs down the barrel, and a shell 28 px
  across flies out at 160 px/s toward a ring that marks where it will burst. The shell has pixels of its own: shoot it
  down and it bursts there, near the Bombard if you are quick.
- **Take it apart**: **a barrel with a hole in it is a bomb.** Where less than 60 % of its width is left, the next shell
  bursts inside, and the barrel, the breech and what stands beside them go with it. The barrels are plated in front and
  bare on their sides, so shoot at them from an angle. A loaded breech is a tank, and with all three gone it goes down.
- **Recoil**: each shot kicks that side of the ship back. With only a side gun left, every shot swings it round and the
  next one goes wide.
- **Uses**: tanks and `_shockwave` for the shell, `knock` for the recoil. The only new rule is the check of the barrel's
  width.
- **Watch out**: the player has to see that the burst came from their hole: show the light stopping at the hole, then a
  short beat before the bang.

## 3. Thunderhead (Clouds)

A broad, flat storm-maker: five tall coil masts on thin necks along a 560 px hull. Its whole front edge is plated, and
its four capacitors (tanks) sit behind that, out of reach of a gun fired from below.

- **Attack**: a mast charges and a circle 60 px in radius follows you for 1.5 s. It stops for 0.4 s, then lightning
  strikes **whatever lies nearest to its middle**: you, a piece still falling, or the Thunderhead itself. With nothing
  in the circle it goes into the clouds.
- **Take it apart**: lead the circle to its hull and slip out before the strike. The bolt goes through its own shield
  and plates and blows a crater of 16 px: the way to the capacitors. Masts are easy to cut, and each one lost makes the
  strikes rarer, but also takes away a bolt you could have used.
- **Lightning rods**: a mast you cut off draws the bolts while it falls. Falls take 2.2 times as long in this stage.
- **Uses**: the Arc's bolts in `weapon_fx.gd`, `blast()`, the list of debris still in the air.
- **Watch out**: it has to be beatable without the trick: a rocket's blast wears the plates down, and with enough lift
  gone it falls anyway. The first strike should come while you are far away, to show the circle harmlessly.

## 4. Ascender (Edge of space)

A launcher on its way to orbit: a slender core between six boosters, seven engines in a row, **nose up**. It is the only
boss that shows you its back, and the only one that can get away.

- **Attack**: its exhaust. Each engine burns a plume 150 px long down the screen that drains the shield and then cuts
  the hull. The engines throttle in turn, so the gap in the wall of fire wanders. Burnt-out boosters are dropped on you,
  tumbling and glowing.
- **The race**: it starts low, with little room under the plumes, and climbs at about 4 px/s. After some 80 s it is out
  of the top of the screen: the stage is over, without the three crates. Each engine you shoot out drops it 30 px back
  toward you and leaves a lasting gap to stand in.
- **Take it apart**: the engines are bare, the tank above each is not until its engine is gone. With three of seven
  engines lost it no longer holds and falls, burning up. Cut the strut of a booster that is still running and it breaks
  away on its own thrust, corkscrewing, and may hit the core.
- **Uses**: the Maw's beam (`_move_beams`) for the plumes, which must take more than one beam per ship; the stage's
  `burn`.
- **Watch out**: every other boss stays until it falls. `main._spawning` already ends the stage once the boss is gone,
  and the crates come only with a kill, but the player has to understand that it got away, and the HUD has to show how
  high it is.

## 5. Orrery (Space)

A small sun (critical, guns round its rim) with eight moons on three oval orbits, the widest 560 px across. The inner
ones go round in 4 s, the outer ones in 12 s. No hull ties them together: each moon hangs on a beam that holds it by a
clasp.

- **The moons**: three small ones with guns inside, two big plated ones in the middle, three full of fuel outside. They
  keep passing in front of the sun, so a line to it opens and closes.
- **Attack**: the gun moons fire in turn as they come round to the front. Every 5 s the sun flares: a glow for 0.8 s,
  then a ring of shots with a gap wherever a moon stands in the way. Hide behind its own moons.
- **Take it apart**: shoot the clasp and the moon is **free: it flies off straight ahead, at the speed it had**, and
  grinds what it meets. When you cut decides where it goes: into another moon, out into space, or at you. A fuel moon
  blows up at the first thing it hits.
- **Uses**: `limb.gd` for moons on their orbit; `add_rock`, which already turns an image into a drifting asteroid, for a
  loose one. A fuel moon needs to keep its tank on top of that.
- **Watch out**: no lift and no joints, so its health is the sun's alone, and the boss bar should count moons too.
  Asteroids of the stage must not strip it before the player does.

## 6. Medusa (Alien descent)

A glassy bell 360 px wide, sinking through the haze with you. Five tendrils of five links each hang from its rim, down
to about two thirds of the screen: a curtain between you and it.

- **Attack**: the tendrils sway, and their barbs drain what touches them. Every 3 s the bell contracts, jumps up 40 px
  and whips the tendrils apart: the moment to fly in between. The tips are the danger: one glows for 0.6 s, then closes
  on your ship if you are within reach and **pulls you up** toward the bell's mouth.
- **Getting free**: shoot any link above the grip, or dash. The dash always works, but the pixels in the grip stay
  behind.
- **Take it apart**: at the root of each tendril sits a gland (a tank), covered while the tendril hangs there. Cut the
  tendril at its top link, hit the gland, and with all five gone it falls. Cut further down, it grows back a link every
  4 s. The knot of nerves in the bell is critical, but there is a lot of bell in front of it.
- **Uses**: `serpent_link.gd` for the tendrils, `player.lure` for the pull. A link that grows back is a new body.
- **Watch out**: 25 links are 25 bodies with a shield outline each; try four links per tendril if that is slow. Being
  pulled must stay fair: one grip at a time, and none for 3 s after you got free. Smaller than 560 x 250 as a hull, but
  it fills more of the screen than any other.

## 7. Stilt (Alien wastes)

The only enemy that doesn't fly. A plated body 300 px wide stands on six long legs that reach out to both sides. The
body and the knees are as high as you and can be shot; the shins go down to feet that **stand on the ground and scroll
with it**.

- **Attack**: it has to keep walking to stay on the screen. Each foot that comes down cracks the crust in a star of
  violet light, and 1.2 s later a jet shoots up out of it, 40 px wide, that burns whatever flies over it. Its turrets
  keep you moving meanwhile.
- **Take it apart**: the knees are the weak joints. Every leg lost makes it slower, and once it is slower than the
  ground (22 px/s) it is **carried down toward you**: you win, but your room shrinks. With two neighbouring legs gone,
  or any three, it tips over that way and crashes. The cockpit on top is critical, its tanks hang under the body behind
  the prow.
- **Uses**: `limb.gd` for thighs and shins, `lift_to` for how high each one is, the stage's `scroll`, the crash site it
  leaves.
- **Watch out**: legs instead of lift means its own check for when it falls, as `flight()` only sees the body. A shin
  gets smaller toward the foot, which one flat sprite can't do: draw it that way, or split it in two. It must stop above
  the lowest third of the screen, or it walks over the player with no way out.

## 8. Echo (Alien city, the final boss)

The city has watched you since the ocean, and this is what it made of it: **your own ship**, 480 px wide, built from the
city's black plates and cyan light. It comes as the Classic or the Talon, whichever you fly.

**First half, the giant**
- **Attack**: it fires **what you carry**, at your tier: big, slow, well announced versions. It side-dashes when you
  line up under its cockpit, and spends its whole shield on a ram boost, as you can. What you took from the seventh
  boss's three crates is what you meet here.
- **Take it apart**: you know where it breaks, because yours breaks there: wings, engines, the cockpit, the reactor. The
  hull carries some of the lift, so one wing cripples it without bringing it down. After its boost the shield is at 0:
  hit it then.

**Second half, the duel**
- Out of the wreck comes a copy **at your size, with your holes**: the same pixels missing, the same guns lost, the same
  shield, dash and ram boost. A battered ship meets a battered twin, so the end is a fair fight however the run went.
- **Uses**: for the duel, `player/player.json` flown by an `enemy.gd` with `face` and its front up: the file format is
  the same.
- **Watch out**: thirteen weapons in enemy hands are too many. Build three kinds (a beam, a shell that bursts, a spread)
  and give each weapon one of them. Good weapons must not feel like a punishment: the giant fires them slower than you
  do. The giant has to be redrawn, once per ship; scaling the sprite up would show huge pixels.

## What they need first

- `main._spawning` builds every boss as a plain `enemy.gd`. It has to use `_mind()` and add the boss's `limbs()`, as
  `spawn_enemy` does. All eight need this.
- `health()` (the boss bar) sees only the boss's own body. Dredger, Orrery, Medusa and Stilt are made of several.
- A picture of each new rule in `docs/mechanics/` before it is built ([`game-design.md`](../game-design.md) section 1).

## Where to start

- **Bombard**: the least work, and its rule explains itself the first time a barrel bursts.
- **Dredger**: the best first boss of a run. It makes the ten waves before it matter.
- **Echo's duel**: small on its own, and could follow any final boss, also the Monolith or Ziggurat from `bosses.md`.

## Open questions

- Which of these replace a proposal in `bosses.md`, and which stage keeps the Crescent?
- If the Ascender escapes, is it gone, or does it come back in space with the damage it had?
- Does the Dredger remember only this stage's wrecks, or those of a whole run (if it came later than the first stage)?

## Steps

- [x] Eight ideas written down.
- [x] Concept sheet of all eight.
- [ ] Pick the ones to go on with.
- [ ] Bosses with a script and limbs of their own in `main._spawning`; a boss bar that counts all of a boss.
- [ ] Build them one by one: generator in `tools/`, picture of the rule, time to kill measured, `boss` set in
      `stages/stages.gd`, the documents named in the [index](../index.md) updated.
