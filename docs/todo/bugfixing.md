# Bug list

Bugs and possible problems in the game as it is now, each with a proposed fix. **Nothing here is fixed yet.** Tick an entry once it is, and delete
this file when all are done or decided.

They were found by reading all the scripts and by letting scripts play: every stage, boss, weapon and player ship, loops 1 to 9, random clicks and
keys, restarts at bad moments. Those scripts aren't in the repo.

- **Seen**: it happened in a test. **Read**: only found in the code.
- **Fix tried**: it works in a copy of the game. With all the tried fixes together the three test suites still pass.
- The milliseconds are from a cloud machine that draws nothing. Compare them with each other, not with a real PC. 60 fps leave 16.7 ms per frame.
- In each part the worst come first. Most fixes of the first part are one to five lines.

## Breaks a fight, a reward or the program

- [ ] **1. Zenith: the last boss can become unbeatable.** Seen, fix tried.
  - Shoot a deck off its rim and later wreck that side: a script error stops the wrecking half-way. It came in both normal fights that were played.
  - The wrecked side then stays in front for up to 34 s with nothing to shoot. If it is the fourth, the disc doesn't break up. With a deck lost on
    every side the fight never ends.
  - Cause: `_wreck()` (`zenith.gd:278`) darkens all decks of the side, also those that are gone already.
  - Fix: `for b in (side.decks + [side.city]).filter(up):`
- [ ] **2. Vertigo: the second half of its fight never comes.** Seen, fix tried.
  - Its floors never line up, so there are no swinging beams and no lane to the core. It only throws spirals.
  - Cause: `vertigo.gd:117` waits for `position.y > HOVER * 0.7` (115). But `position` is the middle of the picture, 66 px above `mid()`, and stops at
    112. The test doesn't notice, because it puts the boss lower by hand.
  - Fix: `mid().y` instead of `position.y`. Then it lines up after 12 s, as `enemy-design.md` says.
  - Needed with it: clear `_flinched` once no corner is left (`ground_floor() >= 5`), or the core can stay untouchable for good.
  - Time the fight again afterwards.
- [ ] **3. Sunder: it stops in mid-air, sometimes for good.** Seen, fix tried.
  - Left alone it stood still and did nothing for 40 s and more in 2 of 4 fights, until the test ended. Under fire it stops for up to 3 s, again and
    again.
  - Cause: the same mix-up. `sunder.gd:96` does nothing while `position.y < HOVER * 0.5`, and `position` is 78 px above `mid()`. If it gets above
    that line while it loads, `_course()` holds it there.
  - Fix: `mid().y`.
- [ ] **4. Nightfall: it can dive off the side of the screen and be gone.** Seen, fix tried (36 dives at the edge, none lost).
  - No kill and no cards, but the stage counts as won. It takes a dive that starts near a side, with you high up at the same side.
  - Cause: `enemy._tick()` (`enemy.gd:282`) frees whatever is far off the side, and `main._spawning()` takes a freed boss for a beaten one.
  - Fix: `led = to == PLUNGE` in `_next()`, as the Splinter does. Safer still: never free a boss there unless it is falling.
- [ ] **5. Repairing can blow up your own ship.** Seen, fix tried.
  - Lose the tail with the reactor in one piece (TALON, WARBIRD, BIPLANE, JUMBO, SEAPLANE) and the ship flies on. The next hit, or the first repaired
    pixel, sets off the reactor that isn't there any more and destroys the ship.
  - Enemies have it too: tanks that fell off explode where they used to be (Hive, Eclipse, Maw, Kite, Skew).
  - Cause: `resolve()` (`destructible.gd:658`) takes a tank without any pixels for one that was just hit.
  - Fix: after loose pieces have dropped, `explosive[p] = 0` for every tank with `count[p] == 0`.
- [ ] **6. Ships fly on without their cockpit.** Seen, fix tried.
  - A critical part that is cut off in one piece ends the ship only at the next hit. All seven player ships do it (the HUD shows 0 % hull), and Crescent,
    Kite, Eclipse, Liner, War Halo, Wraith, Facet and Urchin.
  - Cause: `resolve()` asks for `integrity()` (`destructible.gd:666`) before the loose pieces drop (line 700). The same in `_crumbs()`.
  - Fix: ask again after they dropped: `if integrity() <= 0.0: dirty = true`.
- [ ] **7. You can still be shot down after you have won.** Seen, fix tried.
  - While the cards are up, whatever is still in the air hits you, and while the ship flies off, shots, shrapnel and hull pieces still do. You can't shoot
    back. It costs a life, and the stage and its boss have to be played again.
  - The test sent shots at the ship on purpose, so it can happen. How often it does wasn't measured.
  - Fix: `player.invulnerable = _on("INVULNERABLE") or cleared` (`main.gd:857`).
- [ ] **8. Quitting or restarting while a boss is built or waits.** Seen, fix tried.
  - Quitting while it is built (up to about a second) hangs the program (3 of 3).
  - A restart then, or any restart during the last wave, leaves the finished boss in memory: up to 213 nodes each time.
  - Cause: nobody collects `_boss_task`, `_boss_next` and `_boss_limbs` (`main.gd:643`) when the scene goes.
  - Fix: a function that waits for the task and frees them, called in `_exit_tree()`, before `quit()` in `menu.gd` and when the window is closed. While
    it waits it has to call `RenderingServer.force_sync()`: the task gets its pictures from the main thread, so just waiting hangs as well.
- [ ] **9. Back from full screen, everything is half as big.** Field measured, the rest read: try it on a 1920 x 1080 monitor with a taskbar.
  - `set_fullscreen(false)` (`sfx.gd:67`) makes the window as high as the screen without the taskbar, say 1920 x 1032. `main._fit()` only takes whole
    scales, so it falls from 2 to 1: the field is 1920 x 1032 instead of 960 x 540, with tiny ships and letters.
  - Also: on a monitor smaller than 1920 x 1080 the first window is bigger than the screen, because `set_fullscreen(false)` returns at once.
  - Fix: take 1920 x 1080 whenever the whole monitor has room for it (`screen_get_size()`), and start in full screen on a smaller one.

## Wrong, but the game goes on

- [ ] **10. Kills that don't count.** Seen, fix tried.
  - Ships that were shot down and leave the screen while they fall give no kill and no crate: 14 of 62 kamikazes in space, 4 of 7 in ALIEN DESCENT, others
    now and then.
  - Fix: `enemy.gd:283` has to emit `destroyed` before it frees a falling ship. Do 11 with it, or their crates land below the screen.
- [ ] **11. Crates out of reach.** Seen (2 of 175), fix tried.
  - `_crate()` (`main.gd:1278`) keeps them away from the sides, but not from the bottom. Fix: `minf(pos.y, VIEW.y - 60.0)`, as in `_swap()`.
- [ ] **12. Amethyst: it stands still for good** when its last stones are shot off while they form the star. Seen, fix tried.
  - Fix: `still = false` where it goes to `ALONE` (`amethyst.gd:103`).
- [ ] **13. Invisible asteroids.** Seen, fix tried.
  - A rocket that wipes out a small one whole leaves an empty body: a script error every frame, and no new asteroid comes in its place.
  - Fix: in `_split()` (`rock.gd:72`) free it when no pixel is left.
- [ ] **14. Enemy shields come back while you hit the hull.** Seen (they ate 17 of 165 shots), fix tried (0 of 165).
  - Only hits on the shield hold it off. `enemy-design.md` section 7 says "3 s without a hit", and `player.gd:177` does it that way.
  - Fix: the same `hit()` in `enemy.gd`, for limbs on their host. It makes all enemies a little easier.
- [ ] **15. You can fly into the ends of long ships.** Measured.
  - `_rams()` (`main.gd:1922`) only looks as far as a body is wide. Nothing happens up to 64 px deep in the Amethyst's great stone, 55 in the Sunder's rails,
    50 in the Thunderhead's coils, 30 in the Orrery's inner ring and 28 in the Cyclone's blades.
  - Fix: `maxf(e.W, e.H)`, as `_move_rocks()` does. The same in `_crashes_between()` (line 1760).
- [ ] **16. Debris in space vanishes in mid-screen on bigger monitors.** Seen (2560 x 1440, 3440 x 1440, 1366 x 768).
  - `debris.gd:63` has the size of the small field written in. Fix: `get_viewport_rect().grow(60)`.
- [ ] **17. No pause when the window loses the focus.** Read. After Alt+Tab the fight goes on without you.
  - Fix: open the pause menu on `NOTIFICATION_APPLICATION_FOCUS_OUT`.
- [ ] **18. Every restart from the pause menu writes a script error.** Seen, fix tried.
  - Harmless in the game, but it stops the debugger in the editor. `menu.gd:177` uses the viewport after the restart took the menu away.
  - Fix: `if is_inside_tree():` before it.
- [ ] **19. The Serpent's gun links lose their fins at the first hit.** Seen.
  - In `enemies/serpent/gun.json` two pieces of 8 x 17 px don't touch the rest. The log warns about it.
  - Fix: join them in `tools/gen_ships.py`.
- [ ] **20. Orrery: the asteroids it holds hang still in the air after its end.** Seen.
  - Fix: let them go in `_go_down()`, as at `orrery.gd:124`.
- [ ] **21. Falling wrecks get their shield back.** Seen (5 of 40, half a second into the fall). It is only drawn; shots pass over them.
  - Fix: no recharge while `falling`.
- [ ] **22. A new weapon can start locked.** Seen: an overheated Laser, swapped for a Broadside.
  - Fix: reset `heat` and `overheated` in `_swap()` (`main.gd:1335`) and `pick()` (`cheat.gd:143`) when the secondary changes.
- [ ] **23. Arc, Gravity, Mines and Nova do nothing to asteroids**, and Drones don't aim at them. Seen.
  - `weapon-design.md` section 6 says every weapon chips them. Fix: `_shootable()` there instead of the enemies alone, or correct the document.

## Depends on the frame rate

- [ ] **24. How fast you shoot.** Measured. What is left over of a frame is lost with every shot (`main.gd:892`, the drones at 1166).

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
  - Some movements are smoothed per frame, and SLOW TIME doesn't slow that: `boss.gd:109`, `cyclone.gd:240`, `gordian.gd:232`, `nightfall.gd:289`,
    `splinter.gd:187` and `234`, `sunder.gd:137`, `zenith.gd:425` and `452`, `wasp.gd:27`, `gemini.gd:123` and `130`.
    Fix: `1.0 - pow(1.0 - k, delta * 60.0)` instead of `k`.

## Speed

- [ ] **26. The Laser halves the frame rate against big bosses.** Measured, fix tried.
  - Milliseconds per frame against the Zenith: 15.1 at tier 1, 30.8 at tier 3. Flak takes 14.6, all other weapons 9 to 11. Against the Nightfall 15.3 at tier 3.
  - Cause: `_ray()` (`main.gd:1985`) follows the beam in steps of 1 px and asks every body of the boss twice at each. At tier 3 there are more beams.
  - Fix: first leave out the bodies the beam can't reach. That brought it down to 8.5 and 11.7.
- [ ] **27. Every Nova makes the game stutter near a boss.** Measured, first half of the fix tried.
  - One body takes up to 79 ms in one frame, and a ring reaches up to seven. Against the Gordian 35 of 2300 frames took over 34 ms, the longest 107.
  - Cause: `_strip()` (`main.gd:1101`) sends up to 350 rays through each body and calls `_impact()` at every pixel of them, hull or not.
  - Fix: ask `part_at()` first (that halves it), and spread the rays over the frames in which the ring grows.
- [ ] **28. The first ship of each kind stops the game for a moment.** Measured: 30 to 68 ms (Maw 68, Urchin 49, Serpent 44, Hive 43, War Halo 42).
  - It is read pixel by pixel on the main thread. Fix: load the ships of a stage in the background during the scene before it. Needs 31.
- [ ] **29. The later loops are close to the limit.** Measured in loop 3 with gun and rockets: Nightfall 10.5 to 14.2 ms (up to 27 % of the frames over 16.7),
  Gordian 10.7 to 14.0, Zenith 10.3 to 12.4, Vertigo 11.8. In loop 1 it is about 6.
  - Fix: look on a real PC first whether it matters. About a fifth of it is `_move_bullets()`, most of the rest the damage of the bodies.
- [ ] **30. Nothing limits small debris.** Read. On the ocean every spent Flak fragment becomes a body with a splash (`main.gd:2491`), and in space debris
  never lands. Fix: measure it, and cap the number.

## Found in the code, not seen

- [ ] **31. Two threads fill the same tables.** The thread that builds a boss and the main thread both write `_loaded` and `_fields` (`destructible.gd:144`).
  A ship that is loaded in that moment (a wasp, a cell, one from the cheat-wheel) could crash the game. Fix: a `Mutex`.
- [ ] **32. Missiles push ships aside** in `_separate()` (`main.gd:1890`). Fix: leave them out there.
- [ ] **33. Orrery: a piece of a ring without a pixel left** asks for an empty picture as it breaks off (`orrery.gd:30`). Fix: only if `box.has_area()`.

## To decide

These work as they are written. The question is whether they are meant.

- [ ] **34. Serpent: which link splits it?** `enemy-design.md` section 14 calls the tank link the easy place. But hit in its tank it falls and takes the
  rest along (12 of 12), and nothing dives at you. When the link behind the head goes, the rest dives, where the document says it just falls.
  - Either correct the document, or let the rest dive as long as the head still flies (`serpent_link.gd:45`).
- [ ] **35. The Flamer in space.** It doesn't burn there, as intended, but that leaves you without a primary weapon for a whole stage and its boss.
  - Idea: don't offer it when the next stage has no fire (`_weapon_case()`, `main.gd:1267`), or hand out the Gun for that stage.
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

- [ ] Let every boss come down to its place by itself, and check that all phases of its fight come (2, 3).
- [ ] Wreck a side of the Zenith that has lost a deck (1).
- [ ] Cut off a part with a tank, and a critical part, in one piece (5, 6).
- [ ] Wipe out an asteroid whole (13).
- [ ] Restart and quit while a boss is built, and while it waits (8).
- [ ] Hit the Serpent's tank link in its tank. The test only clears the hull around it (34).
- [ ] Check limbs for loose pixels, too (19).

## Checked, nothing wrong

- The three test suites pass. An exported game starts, and a stage can be played in it.
- All scenes of the story play through in loops 1 to 4, and those of 5, 7 and 9. No letter is missing in the fonts, and every line fits its box.
- Scripts beat every boss, and nothing stays behind afterwards. All seven player ships, and loops 5 to 9, ran without a script error.
