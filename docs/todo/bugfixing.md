# Bug list

Bugs and possible problems in the game as it is now, each with a proposed fix. **28 are left**: 23 to fix, 5 to decide. 16 are fixed and listed at the
end. The numbers stay as they were. Move an entry down there once it is fixed, and delete this file when all are done or decided.

They were found by reading all the scripts and by letting scripts play: every stage, boss, weapon and player ship, loops 1 to 9, random clicks and
keys, restarts at bad moments. Those scripts aren't in the repo.

- **Seen**: it happened in a test. **Read**: only found in the code.
- **Fix tried**: it works in a copy of the game.
- The milliseconds are from a cloud machine that draws nothing. Compare them with each other, not with a real PC. 60 fps leave 16.7 ms per frame.
- In each part the worst come first.

## Breaks a fight or the program

- [ ] **44. Gordian: you can shoot its core without cutting the band.** Seen, fix tried. Found while the others were fixed.
  - Its shield is meant to hold 260 and to refill 110 per s without a pause, so that nothing gets through while the band is whole. In the game it refills
    30 per s after 2 s. With the gun alone, aimed at nothing but the core, it goes down in about 50 s.
  - Cause: `main._spawning()` (`main.gd:667`) gives every boss the same values, after `gordian.gd:47` has set its own.
  - Fix: set `shield_delay` and `shield_regen` in `_act()` (`gordian.gd:135`), as the Phalanx does, and `shield_regen = 0.0` while the shield is meant to be
    down. Without that a little comes back every frame and swallows the shots. Then the gun gets nowhere at the core, and cutting the band wins in 60 to 72 s.
  - Rockets at its nose end it in about 11 s with or without the fix: one cut bares the core for 5 s, and that is nearly enough for them. If that is too fast,
    make the core tougher.
- [ ] **9. Back from full screen, everything is half as big.** Field measured, the rest read: try it on a 1920 x 1080 monitor with a taskbar.
  - `set_fullscreen(false)` (`sfx.gd:67`) makes the window as high as the screen without the taskbar, say 1920 x 1032. `main._fit()` only takes whole
    scales, so it falls from 2 to 1: the field is 1920 x 1032 instead of 960 x 540, with tiny ships and letters.
  - Also: on a monitor smaller than 1920 x 1080 the first window is bigger than the screen, because `set_fullscreen(false)` returns at once.
  - Fix: take 1920 x 1080 whenever the whole monitor has room for it (`screen_get_size()`), and start in full screen on a smaller one.

## Wrong, but the game goes on

- [ ] **15. You can fly into the ends of long ships.** Measured.
  - `_rams()` (`main.gd:1978`) only looks as far as a body is wide. Nothing happens up to 64 px deep in the Amethyst's great stone, 55 in the Sunder's rails,
    50 in the Thunderhead's coils, 30 in the Orrery's inner ring and 28 in the Cyclone's blades.
  - Fix: `maxf(e.W, e.H)`, as `_move_rocks()` does. The same in `_crashes_between()` (line 1814).
- [ ] **16. Debris in space vanishes in mid-screen on bigger monitors.** Seen (2560 x 1440, 3440 x 1440, 1366 x 768).
  - `debris.gd:63` has the size of the small field written in. Fix: `get_viewport_rect().grow(60)`.
- [ ] **17. No pause when the window loses the focus.** Read. After Alt+Tab the fight goes on without you.
  - Fix: open the pause menu on `NOTIFICATION_APPLICATION_FOCUS_OUT`.
- [ ] **19. The Serpent's gun links lose their fins at the first hit.** Seen.
  - In `enemies/serpent/gun.json` two pieces of 8 x 17 px don't touch the rest. The log warns about it.
  - Fix: join them in `tools/gen_ships.py`.
- [ ] **20. Orrery: the asteroids it holds hang still in the air after its end.** Seen.
  - Fix: let them go in `_go_down()`, as at `orrery.gd:124`.
- [ ] **21. Falling wrecks get their shield back.** Seen (5 of 40, half a second into the fall). It is only drawn; shots pass over them.
  - Fix: no recharge while `falling`.
- [ ] **22. A new weapon can start locked.** Seen: an overheated Laser, swapped for a Broadside.
  - Fix: reset `heat` and `overheated` in `_swap()` (`main.gd:1390`) and `pick()` (`cheat.gd:143`) when the secondary changes.
- [ ] **23. Arc, Gravity, Mines and Nova do nothing to asteroids**, and Drones don't aim at them. Seen.
  - `weapon-design.md` section 6 says every weapon chips them. Fix: `_shootable()` there instead of the enemies alone, or correct the document.

## Depends on the frame rate

- [ ] **24. How fast you shoot.** Measured. What is left over of a frame is lost with every shot (`main.gd:924`, the drones at 1221).

  | Shots per second | Meant | 60 fps | 100 fps | 144 fps |
  |---|---|---|---|---|
  | Gun | 16 | 15.0 | 14.3 | 16.0 |
  | Flamer | 10 | 8.6 | 9.1 | 9.6 |
  | Broadside | 12 | 9.7 | 10.6 | 11.8 |
  | Tailgun | 12 | 10.0 | 11.2 | 12.0 |

  - Fix: add `1.0 / w.rate` to what is left of the cooldown instead of setting it. At 60 fps they all get faster then, the Broadside by a quarter:
    check the balance.
- [ ] **25. How ships grind and move.** Read.
  - A ram takes pixels per frame (`collide()`, `player.ram()`), so 144 fps can hurt up to 2.4 x as much as 60. Fix: so many per second.
  - Some movements are smoothed per frame, and SLOW TIME doesn't slow that: `boss.gd:109`, `cyclone.gd:240`, `gordian.gd:232`, `nightfall.gd:290`,
    `splinter.gd:187` and `234`, `sunder.gd:137`, `zenith.gd:425` and `452`, `wasp.gd:27`, `gemini.gd:123` and `130`.
    Fix: `1.0 - pow(1.0 - k, delta * 60.0)` instead of `k`.

## Speed

- [ ] **28. The first ship of each kind stops the game for a moment.** Measured: 30 to 68 ms (Maw 68, Urchin 49, Serpent 44, Hive 43, War Halo 42).
  - It is read pixel by pixel on the main thread. Fix: load the ships of a stage in the background during the scene before it, on a
    `Thread` as the boss is (`technical.md` section 3). Needs 31.
- [ ] **29. The later loops are close to the limit.** Measured in loop 3 with gun and rockets: 7 to 14 ms for Nightfall, Gordian, Zenith and Vertigo, depending on
  how fast the machine was at that moment. In the slow runs up to 27 % of the Nightfall's frames were over 16.7. Loop 1 takes about half as long.
  - Fix: look on a real PC first whether it matters. About a fifth of it is `_move_bullets()`, most of the rest the damage of the bodies.
- [ ] **30. Nothing limits small debris.** Read. On the ocean every spent Flak fragment becomes a body with a splash (`main.gd:2553`), and in space debris
  never lands. Fix: measure it, and cap the number.

## Found in the code, not seen

- [ ] **31. Two threads fill the same tables.** The thread that builds a boss and the main thread both write `_loaded` and `_fields` (`destructible.gd:144`).
  A ship that is loaded in that moment (a wasp, a cell, one from the cheat-wheel) could crash the game. Fix: a `Mutex`.
- [ ] **32. Missiles push ships aside** in `_separate()` (`main.gd:1951`). Fix: leave them out there.
- [ ] **33. Orrery: a piece of a ring without a pixel left** asks for an empty picture as it breaks off (`orrery.gd:30`). Fix: only if `box.has_area()`.

## To decide

These work as they are written. The question is whether they are meant.

- [ ] **34. Serpent: which link splits it?** `enemy-design.md` section 14 calls the tank link the easy place. But hit in its tank it falls and takes the
  rest along (12 of 12), and nothing dives at you. When the link behind the head goes, the rest dives, where the document says it just falls.
  - Either correct the document, or let the rest dive as long as the head still flies (`serpent_link.gd:45`).
- [ ] **35. The Flamer in space.** It doesn't burn there, as intended, but that leaves you without a primary weapon for a whole stage and its boss.
  - Idea: don't offer it when the next stage has no fire (`_weapon_case()`, `main.gd:1322`), or hand out the Gun for that stage.
- [ ] **36. Power-ups run out during the scenes and the card choice.** Idea: stop their clock while there is no fight (`_update_powers()`).
- [ ] **37. A free way out of a defeat.** Changing SCREEN restarts the stage without costing a life, RESTART costs one.
  - Idea: let it cost the same, or let it wait for the next stage.
- [ ] **38. An Arc stun puts out the Black Sun's light, but not the Solstice's** (`black_sun.gd:136`, `solstice.gd:102`).

## Small things

- [ ] **39.** A charged Railgun fires by itself when the boss falls or a scene begins.
- [ ] **40.** Your Laser and the beams, wires and light of the enemies share one humming sound (`laser`), so two at once are heard as one.
- [ ] **41.** The Amethyst's stones and the Phalanx's shields jump after an Arc stun, because `_phase_t` runs on (`amethyst.gd:100`).
- [ ] **42.** When you and the boss go down together, the cards stay open behind the defeat panel.
- [ ] **43.** `technical.md` section 2 names only `bad.json` as an intended error of the damage test; `armored.json` is one too. The comment at `main.gd:635`
  isn't true: a freed node does equal null.

## Tests to add

- [ ] Hit the Serpent's tank link in its tank. The test only clears the hull around it (34).
- [ ] Check limbs for loose pixels, too (19).
- [ ] Shoot at the Gordian's core while its band is whole, in a fight that `main._spawning()` started (44).

## Fixed

All but 18 have a test that fails without their fix.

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
- [x] **10.** Ships shot down that left the screen before they landed were no kill.
- [x] **11.** Crates could land out of reach.
- [x] **12.** Amethyst: it stood still for good if its last stones were lost while they formed the star.
- [x] **13.** Asteroids wiped out whole stayed on, unseen, with a script error every frame.
- [x] **14.** Enemy shields came back while the hull was being hit. Blasts and flames hold them off now, too.
- [x] **18.** Every restart from the pause menu wrote a script error. Checked with real key presses, which the suites don't send.
- [x] **26.** The Laser halved the frame rate against big bosses. Zenith at tier 3: 41 ms per frame before, 26 after, measured side by side.
- [x] **27.** Every Nova made the game stutter near a boss. Rings let off beside the Gordian: the longest frame took 320 to 390 ms before and 80 to 145 after. What
  is left of it are structure checks, debris and effects.

## Checked, nothing wrong

- An exported game starts, and a stage can be played in it.
- All scenes of the story play through in loops 1 to 4, and those of 5, 7 and 9. No letter is missing in the fonts, and every line fits its box.
- Scripts beat every boss, and nothing stays behind afterwards. All seven player ships, and loops 5 to 9, ran without a script error.
