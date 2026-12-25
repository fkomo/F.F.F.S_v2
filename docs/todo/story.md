# Story and loops: review

The story, its scenes and the loops after the last boss are built, as a first draft. What they are now is in
[`story-design.md`](../story-design.md) and [`game-design.md`](../game-design.md) section 4; the text is in `story/script.gd`.
To look at a scene, pick the stage it leads to in the pause menu under STAGE, and the loop under LOOP.

## Steps

- [x] Write the story: a scene before every stage, and the way from the last stage back to the first.
- [x] Full-screen pictures, portraits, talk box; a click for the next line.
- [x] The ship goes on as it is; take or keep the boss's random weapon.
- [x] Harder enemies in every later loop.
- [ ] Review the draft, settle the questions below, and change what doesn't fit. Then delete this file.

## Questions

**Story**
- Is it the right story and tone: a dry pilot, a worried voice at home, an enemy that turns back the day?
- What does F.F.F.S stand for? Nobody explains it yet; it could be the name of the ship or the squadron, or the last line of a loop.
- From the third loop on only the way back to the ocean has lines of its own; the rest is that of the second. More of it? An end after some
  number of loops, when the heart breaks for good?
- Lines go on by themselves after a reading time. Or should they wait for the click?

**Loops**
- The numbers in `stages/loops.gd` are a first guess, only tried by scripts. How hard should the second loop feel?
- A defeat restarts the stage in the same loop with a new ship and the starting weapons. In the third loop that is a steep climb. Keep the weapons,
  or start the loop over?

**Weapons**
- Only the boss's random weapon asks TAKE or KEEP. A weapon case found during a stage still swaps at once, with 4 s to fly back over the old one.
  With the MAGNET it even comes to the ship by itself. Should it ask as well, or the magnet leave it alone?
