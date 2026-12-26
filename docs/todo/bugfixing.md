# Bug list

Bugs and possible problems in the game as it is now. **No known bug is left.** What remains are 5 questions to decide and 3 fixes to look at on a real PC. The other
entries are fixed and listed at the end. The numbers stay as they were. Move an entry down there once it is decided and built, and delete this file when
none is left.

They were found by reading all the scripts and by letting scripts play: every stage, boss, weapon and player ship, loops 1 to 9, random clicks and
keys, restarts at bad moments. Those scripts aren't in the repo.

The milliseconds are from a cloud machine that draws nothing. Compare them with each other, not with a real PC. 60 fps leave 16.7 ms per frame.

## To decide

These work as they are written. The question is whether they are meant.

- [ ] **35. The Flamer in space.** It doesn't burn there, as intended, but that leaves you without a primary weapon for a whole stage and its boss.
  - Suggestion: in a stage without fire that slot fires as a Gun of the same tier, and is a Flamer again after it.
- [ ] **36. Power-ups run out during the scenes and the card choice.**
  - Suggestion: stop their clock while there is no fight (`_update_powers()` in `main.gd`).
- [ ] **37. A free way out of a defeat.** Changing SCREEN restarts the stage without costing a life, RESTART costs one. The README says so, too.
  - Suggestion: leave it. It harms nobody, and a setting that costs a life would be worse.
- [ ] **38. An Arc stun puts out the Black Sun's light, but not the Solstice's** (`black_sun.gd:136`, `solstice.gd:102`). So once the shield is down, the Arc can
  keep the Black Sun's light out for as long as it holds it.
  - Suggestion: let neither of them mind.
- [ ] **45. Gordian: rockets at its nose are too fast.** One cut bares its core for 5 s. 20 rockets, as many as you can carry, bring it down in 9 s or leave
  0 to 3 % of its bar after 20 s. The gun needs 65 to 90 s.
  - Suggestion: a limit for each opening, as the Cyclone and the Vertigo have it (`FLINCH`): once the core has lost 20 %, the shield is back. Tried in a copy: 20
    rockets then take about half of the bar, and the gun needs as long as before.

## To look at on a real PC

Fixed, but a cloud machine without a monitor can't show everything.

- [ ] **9. The window on a 1920 x 1080 monitor.** Start the game, switch SCREEN to FULL and back to WINDOW: everything must be as big as before. The window now
  covers the whole monitor there, because one that leaves room for the taskbar would show everything at half the size. Look whether the taskbar hides the
  lower edge of the HUD. If it does, FULL is the better choice there. On a bigger monitor nothing changes.
- [ ] **28. The first ship of each kind.** They are now read during the title or the first scene. If you click through that very fast, the first one may still come
  with a hitch.
- [ ] **29. The later loops.** Fights with the biggest bosses in loop 3 take up to a third less time per frame. If they still stutter, note in which fight.

## Fixed

All but 18 and 43 have a test that fails without their fix. What the tests don't cover: the real window (9) and the speed itself (28, 29).

- [x] **1.** Zenith: a side that had lost a deck couldn't be wrecked, so the last boss could become unbeatable.
- [x] **2.** Vertigo: its floors never lined up, so the second half of its fight never came.
- [x] **3.** Sunder: it stopped in mid-air, sometimes for good.
- [x] **4.** Nightfall: it could dive off the side of the screen and be gone.
- [x] **5.** Tanks that had fallen off still blew up, the player's own reactor among them.
- [x] **6.** Ships flew on without their cockpit.
- [x] **7.** The ship could still be shot down after the stage was won.
- [x] **8.** Quitting while a boss was built hung the program, and a restart left the boss in memory. It needed more than the proposed fix: the boss is now
  built on a `Thread`, because pictures loaded in a `WorkerThreadPool` task made half of the quits hang all the same. 36 of 36 are clean now; the suites
  only test that the boss goes along, as they can't quit in the middle.
- [x] **9.** Back from full screen everything was half as big, and on a small monitor the first window was bigger than the screen.
- [x] **10.** Ships shot down that left the screen before they landed were no kill.
- [x] **11.** Crates could land out of reach.
- [x] **12.** Amethyst: it stood still for good if its last stones were lost while they formed the star.
- [x] **13.** Asteroids wiped out whole stayed on, unseen, with a script error every frame.
- [x] **14.** Enemy shields came back while the hull was being hit. Blasts and flames hold them off now, too.
- [x] **15.** You could fly into the ends of long ships, up to 64 px deep. They grind you now.
- [x] **16.** Debris in space vanished in mid-screen on bigger monitors.
- [x] **17.** The fight went on while another window had the focus. Now the pause menu opens, and the click that brings the game back does nothing else.
- [x] **18.** Every restart from the pause menu wrote a script error. Checked with real key presses, which the suites don't send.
- [x] **19.** The Serpent's gun links lost their fins at the first hit.
- [x] **20.** Orrery: the asteroids it held hung still in the air after its end.
- [x] **21.** Falling wrecks got their shield back.
- [x] **22.** A new weapon could start overheated and locked.
- [x] **23.** Arc, Gravity, Mines and Nova did nothing to asteroids. What aims itself still looks for ships only; the Arc takes an asteroid when there is none.
- [x] **24.** How fast you shot depended on the frame rate. Now it is what the weapon table says, at 30 to 144 fps. At 60 fps that makes the Gun 7 % faster, and the
  Flamer, the Broadside and the Tailgun about a fifth. The boss fights with the Gun don't get measurably shorter.
- [x] **25.** Ramming and some movements depended on the frame rate, too.
- [x] **26.** The Laser halved the frame rate against big bosses. Zenith at tier 3: 41 ms per frame before, 26 after, measured side by side.
- [x] **27.** Every Nova made the game stutter near a boss. Rings let off beside the Gordian: the longest frame took 320 to 390 ms before and 80 to 145 after. What
  is left of it are structure checks, debris and effects.
- [x] **28.** The first ship of each kind stopped the game for 20 to 140 ms. Now it takes under 1 ms.
- [x] **29.** The later loops were close to the limit. In loop 3, before and after: Zenith 14.0 and 9.6 ms in the middle, one frame in twenty over 26.4 and 14.5;
  Gordian 12.5 and 8.7, over 23.1 and 14.1. Faster are the search for loose pieces (a quarter of the time), shrapnel (a tenth) and the letters of the HUD (a quarter).
- [x] **30.** Nothing limited small debris: up to 640 pieces at once. From 400 on (`MAX_DEBRIS`) specks just vanish.
- [x] **31.** Two threads filled the same tables while a boss was built, which could have crashed the game. They were also given the very same picture to paint in.
- [x] **32.** Missiles pushed ships aside.
- [x] **33.** Orrery: a piece of a ring without a pixel left asked for an empty picture.
- [x] **34.** Serpent: hit in the tank of its glowing link, all of the rear just fell. It was listed as a question, but the README and the design documents say that it
  dives at you, so now it does. About the link behind the head `enemy-design.md` was wrong: without that one the rest dives, too.
- [x] **39.** A charged Railgun fired by itself when the boss fell or a scene began.
- [x] **40.** Your Laser and the beams of the enemies shared one humming sound.
- [x] **41.** The Amethyst's stones jumped after an Arc stun. (The Phalanx was listed here too, but its shields never did.)
- [x] **42.** When you and the boss went down together, the cards stayed open behind the defeat panel.
- [x] **43.** `technical.md` named only one of the two intended errors of the damage test, and a comment in `main.gd` wasn't true.
- [x] **44.** Gordian: you could shoot its core without cutting the band. Now the gun gets nothing through while the light is on.

## Checked, nothing wrong

- An exported game starts, and a stage can be played in it.
- All scenes of the story play through in loops 1 to 4, and those of 5, 7 and 9. No letter is missing in the fonts, and every line fits its box.
- Scripts beat every boss, and nothing stays behind afterwards. All seven player ships, and loops 5 to 9, ran without a script error.
