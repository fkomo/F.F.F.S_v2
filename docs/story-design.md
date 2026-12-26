# Story design manual

What the story is about, who tells it, how a scene works, and how to change or add one. Every spoken line is in
`story/script.gd` and only there; this document doesn't repeat them.

| File | What it holds |
|---|---|
| `story/script.gd` | all lines: who says them, over which picture, before which stage and in which loop |
| `story.gd` | plays a scene: pictures, talk box, typing, clicks, fades, the stage's name |
| `story/pictures.gd`, `story/*.gdshader` | the nine pictures |
| `story/*.png`, made by `tools/gen_story.py` | portraits, and the bosses' pieces that lie about in the pictures |

![Nine pictures, one line of each](screens/story.png)

---

## 1. What happens (spoilers)

- **The day.** Hundreds of lights fall into the sea at night. All squadrons on the coast are gone, one pilot gets off the
  ground: **Wren**. A voice on the radio, **Lighthouse**, guides them.
- **The way up.** Wren beats the attack over the sea, over the towns, above the clouds and at the edge of space, and finds the
  ring the invaders come out of. Behind it the radio ends, and somebody else answers: the **Zenith**. It says YOU AGAIN.
- **The secret.** On the alien world Wren finds a wreck: their own ship, with their own number. Its **recorder** still runs. An
  earlier Wren broke the Zenith's heart, but the light that came out of it began the day again, without them. The advice: *when the light
  comes, fly into it*.
- **The loop.** Whenever the aliens lose, their heart turns the day back and they try again with what they learned. That is why
  every loop is harder ([`game-design.md`](game-design.md) section 4), and why they come in new paint with new guns. Wren
  flies into the light, so they remember, and their ship comes along as it is: with its weapons, and with its holes.
- **Afterwards.** From the second loop on Wren knows what comes, and Lighthouse still knows nothing. From the third on the heart takes
  longer to heal every time: there is hope that one day it will be the last.

## 2. Who speaks

| Name | Who | How they talk |
|---|---|---|
| WREN | the pilot, the player's ship | few words, dry, never boasts, jokes when it gets bad |
| LIGHTHOUSE | whoever is at the radio in the lighthouse on the coast | warm, worried, practical; sees what happens on the ground. Never remembers an earlier loop |
| ZENITH | the mothership, the last boss | CAPITALS, "we", short and calm. It learns, and it remembers too |
| RECORDER | the recorder in the wreck | Wren's own words from an earlier day |

Nobody says how old Wren and Lighthouse are, or whether they are men or women: keep it that way.

## 3. Scenes

A scene belongs to the stage it **leads to**. It plays after the boss before it, or when a run starts.

| Leads to | Picture | What it tells the first time | The second time |
|---|---|---|---|
| Ocean, start of a run | `night`: coast, lighthouse, falling lights | the attack begins, Wren is the only one in the air | the heart breaks in white light (`heart`), and it is the same night again |
| Earth | `star`: the Solstice's star sinks into the sea | one is down, the others are over land | Wren knows what comes next |
| Clouds | `town`: ruined town, the Amethyst's splinters; a black wing takes the sun | people come out of the cellars, bombs are on their way | the enemy has new paint and guns |
| Edge of space | `dusk`: the Nightfall's wings fall through the evening clouds | they come from above the sky | "You say that every time." |
| Space | `orbit`: over the Earth, cut pieces of the Gordian, the ring far off | Wren sees where they come from | twice the guards |
| Alien descent | `gate`: the ring, right in front | goodbye to Lighthouse; the Zenith's first words | the Zenith notices that Wren remembers |
| Alien wastes | `moons`: red desert, one of the Cyclone's blades; one of the moons is an eye | the Zenith hears everything | it is losing patience |
| Alien city | `wreck`: Wren's own ship in the sand, the city behind | the recorder explains the loop | Wren knows the message by heart |

From the third loop on the scenes of the second play again, but for those that `SCENES` gives the third: so far the way
back to the ocean.

## 4. Rules for the text

- **Few lines**: 2 to 5 a picture. A line is one thought, at most two rows of 64 letters; three rows are the limit.
- **They name what they see**, never the game's names: a star, a crystal, a black wing, a knot, a ring. No boss names, no "stage",
  "wave" or "loop", no buttons.
- **It fits what was just played.** The line after a boss is about that boss, the last one points at the next. Nobody needs the
  story to play.
- **Every line is worth its click**: it waits for one, and a scene can't be skipped as a whole. One that adds nothing goes.
- **The ship is what it is.** A line can come in three versions, `whole`, `hurt` and `torn`, for a ship without damage, with some
  (from 3 % of its pixels), or with a lot (from 35 %). Don't claim anything about the ship in a line that has only one.
- Only what somebody in the scene can know: Lighthouse sees the coast, hears the radio and has no idea of the loops.
- Every letter must be in the font ([`ui-design.md`](ui-design.md) section 3); `--` becomes a long dash. The tests check
  letters, speakers, pictures and lengths.

## 5. How a scene plays

- After a boss the ship flies off, the game fades into dots, and the scene starts: one picture after another, each with its lines,
  then the name of the stage on black, then the stage. A run that starts goes the same way without a ship flying off, and the
  first one after opening the game, or after the last life is lost, begins with the title. F.F.F.S is a working title.
- A line is typed at 45 letters/s (`TYPING`) and **stays until the player clicks**, however long that takes.
- **A click**, with any button, goes on to the next line, also while one is still being typed. Nothing skips a whole scene: Esc pauses, all other
  keys and the wheel do nothing. A click in the first 0.3 s of a line (`DEAF`) doesn't count, so nothing is skipped by accident out of a fight.
- Only the title (3 s, `TITLE`), the stage's name (2.4 s, `CARD`) and the fades go on by themselves. A click cuts them short too, but for the fade out of
  the game.
- After a defeat only the stage's name comes, not the scene again (`told`). Picking another stage or loop in the pause menu plays the
  scene that leads there: the way to look at one.
- **Endings of a line** (its third value in `script.gd`): `"static"`, the radio breaks up and cuts the speaker off, for 0.9 s (`BREAK`); then a
  crackle is left (`CRACKLE`), so that the line can be read for as long as it stays. `"light"`: at the click everything goes white, and the
  next picture comes out of the white.

How it looks: [`ui-design.md`](ui-design.md) section 8, story screens.

## 6. Pictures

- Laid out on **480 x 270 px**, half the game's resolution, and shown in whole pixels at least twice as big. A bigger or differently
  shaped screen shows more on every side, so the place goes on beyond the frame, but nothing that matters is out there.
- The **talk box** covers what is below y = 196. What matters is above it.
- The **place** is a shader (`story/<name>.gdshader` on `story/common.gdshaderinc`): every pixel from noise, few levels a channel and an
  ordered dither (`crush`), like the stages' backgrounds. **Wrecks and pieces** that lie about are drawn over it by `_paint_<name>` in
  `pictures.gd`, from the game's own sprites, in four layers: far, far glow, near, near glow.
- **The player's ship is in none of them.** Only `wreck` shows one, because its lines are about it: the picked ship, long after it went
  down (`_rust`).
- A picture moves and changes with the talk: `told` runs from 0 to 1 over its lines (the wing takes the sun, the heart breaks open).
  `voice` rises while the Zenith speaks (its eye opens in the moon).
- It may stay up for minutes: what moves goes round for ever, or slows down before it is gone (`_drift`).
- Pictures in `FRONTS` draw a second time, only what stands in front of the wrecks: roofs, clouds, dunes.

## 7. Changing it

- **A line**: edit it in `story/script.gd`. Nothing else.
- **A scene for a later loop**: add the stage to that loop's dictionary in `SCENES`, or add a dictionary for one more loop. What it
  doesn't list comes from the loop before.
- **A speaker**: a row in `CAST` (frame colour, pitch of the voice) and a 48 x 48 portrait in `tools/gen_story.py`, saved under the name in
  small letters. Reimport.
- **A picture**: a shader with the uniforms of `common.gdshaderinc`, the name in a scene, and, if something lies about in it, `_paint_<name>` in
  `pictures.gd` (add the name to `FRONTS` if something stands in front of that).

Then run the tests, look at the scene in the game (pause menu, STAGE and LOOP), and retake `docs/screens/story.png` if one of its nine
pictures changed.

## 8. Checklist

- [ ] The scene fits the boss before it and the stage after it, in every loop it plays in.
- [ ] Lines follow section 4; said out loud they sound like the one who says them.
- [ ] Looked at in the running game, at 960 x 540 and on a wide and a tall screen; with a whole, a hurt and a torn ship if a line changes with it.
- [ ] Clicking through it fast works, and the picture still holds after a line has stood there for two minutes.
- [ ] All three test suites pass.
