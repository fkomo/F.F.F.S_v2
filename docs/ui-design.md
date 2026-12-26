# UI design manual

How the HUD, the pause menu, the choice after a boss and the story screens look, why, and what a new UI element has to follow. Companion to
[`enemy-design.md`](enemy-design.md), [`weapon-design.md`](weapon-design.md) and [`story-design.md`](story-design.md).

| File | What it holds |
|---|---|
| `pixui.gd` | the UI kit: colours, fonts, icons, frames, gauges, tier stars. All screens draw only with it |
| `icons/large.png`, `icons/small.png` | the icons of the weapons and power-ups, rendered by `tools/gen_icons.py` |
| `main.gd` | `_draw_hud()` (layout of every HUD frame), `_hud_weapon()` (the weapon block), `KIND`, pickup messages (`toast`) |
| `menu.gd` | the Esc pause menu: layout, backdrop shader, input |
| `cheat.gd` | the cheat-wheel (hold Q) |
| `reward.gd` | the choice after a boss: its cards |
| `story.gd` | the story screens: talk box, title, the stage's name |

Numbers are the current values in those files, in **viewport pixels** (the 960 x 540 screen, shown
at 2x in the 1920 x 1080 window). On a bigger or differently shaped screen the field grows to fill it (`technical.md`
section 3): the HUD keeps to the corners and the top middle, the pause menu and cheat-wheel stay in the middle. The story screens
have bigger pixels of their own (section 8).

---

## 1. Style rules

1. **Cockpit hardware, not web UI.** Dark glass screens in bright outlined frames. Everything is
   drawn by hand from `pixui.gd`; no Godot Controls, themes or font files. The only picture files are the two sheets of icons.
2. **Whole pixels only.** Positions are floored and slopes are built from 1-px rows. No
   anti-aliasing, no rotated or fractionally scaled text.
3. **Upright lettering only.** No slanted text and no slanted boxes behind text. Gauge segments and
   hazard stripes may slant: they aren't text.
4. **No titles on frames.** The icon, weapon name or big number says what a frame is. The raised tab
   on the top edge is decoration and stays empty.
5. **Text never touches or crosses a border.** Keep at least 4 px to the edge of the content area.
   Key caps are the exception, at 2 px or more.
6. **Corners are for information, the middle is for playing.** Only the boss bar and the
   short pickup message (both top centre), the death panel and the choice after a boss leave the corners.

## 2. Colours

The Sweetie 16 palette, as constants in `pixui.gd`. Contrast is measured against the frame's dark
glass (`10121e`).

| Constant | Hex | Contrast | Used for |
|---|---|---|---|
| `WHITE` | `f4f4f4` | 16.9 | weapon names, rocket count, selected menu item |
| `CYAN` | `73eff7` | 13.7 | shield, status frame |
| `GREEN` | `a7f070` | 13.6 | healthy hull, volume, laurel |
| `YELLOW` | `ffcd75` | 12.6 | kills, hull at 50 % or less, titles, cursors, hazard stripes |
| `MIST` | `94b0c2` | 8.2 | help text, icons, key caps, lower half of white lettering |
| `BLUE` | `41a6f6` | 7.1 | menu frame and selected button |
| `ORANGE` | `ef7d57` | 6.9 | wave progress, boss hull, laser heat, lower half of yellow lettering |
| `STEEL` | `566c86` | 3.4 | secondary labels (KINETIC, BOSS), unselected menu items |
| `RED` | `b13e53` | 3.3 | danger: hull at 25 % or less, boss, overheat, no ammo |
| `SLATE` | `333c57` | 1.7 | lines, empty cells, lamp off. Too dark for text on its own |
| `NAVY`, `INK` | `29366f`, `1a1c2c` | - | scanlines; text on light key caps |

- A weapon frame takes the weapon's own `color` from `WEAPONS`, the talk box that of who speaks (`CAST` in `story/script.gd`).
- `STEEL` and `RED` are weak on the dark glass. Use `STEEL` only for text the player can ignore, and
  never let `RED` carry a warning alone: pair it with blinking, a number or a word.

## 3. Lettering and icons

| Kind | Call | Size | Characters | Use |
|---|---|---|---|---|
| Small | `text()` | 5 x 7, 6 px per letter | A-Z 0-9 `: / . - ! > < + , ( ) ' %` | values, labels, help |
| Bold | `big()` | 9 high, width varies | A-Z 0-9 `- . : ! < >` | weapon names, buttons, titles |
| Counter | `lcd()` | bold, 2x by default | as bold | kills; unlit 8s glow behind the digits |
| Speech | `speech()` | capitals 7 high, small letters 5, tails 2 below; every letter as wide as it is drawn | A-Z a-z 0-9 `. , : ! ? ' " -` and a long dash | what is said in the story, nothing else |
| Icon | `icon()` | 7 x 7 | `ICONS` | shield, hull, skull, heat |
| Weapon icon | `pic()` | 64 x 64 on the cards (`PIC_CARD`), 30 x 30 on the HUD and the cheat-wheel (`PIC_HUD`) | `PICS`, one cell each on `icons/large.png` and `icons/small.png` | weapons, power-ups and the sealed case of a random weapon |
| Crate icon | `icon13()` | 13 x 13 | `ICONS13`, one palette letter per pixel (`PAL13`) | what is in a crate, and the heart that is a life; has its own colours and dark outline |

- A character missing from a font raises no error, it just isn't drawn. Add it to `GLYPHS`, `BIG` or, for speech, `SMALL`.
- `speech_lines()` breaks speech into as few rows as fit, about as long as each other, so no single word is left on the last
  one. Rows are 12 px apart (`SPEECH_H`). `text_lines()` does the same for small text; its rows are 10 px apart.
- Scale by whole numbers: 1x in rows, 2x for the kill counter, skull and death title, 3x for PAUSED.
- **Weapon icons are hardware**: the weapon itself as a machine seen from above, muzzle up (the Tailgun's down), out of the renderer and metals of the
  ships (`tools/hs.py`). Dark steel, little paint, and light only where it is live: a muzzle, a lens, a lamp. No cartoon: no thick outlines, no round
  toy shapes, no symbols where the real thing can be shown. They are never scaled: each size is rendered on its own, the small one with fewer and
  thicker parts. What is on a crate is the same thing, drawn by hand for 13 x 13.
- Bold text can be two-tone (`col2` colours the lower rows). Big titles also get a black outline.
- Centre with `text_centered()` / `big_centered()`. Right-align values with `text_width()`, so they
  don't jump when the digit count changes.

## 4. The blade frame

`UI.frame(canvas, rect, accent, lamp)` draws the housing and returns the **content rect**, which is
`RIM` (8 px) in from each side. Lay everything out from that returned rect.

From the outside in:
- a black edge, with the top-left and bottom-right corners cut by 12 px and the other two by 3 px;
- a 2-px line in the accent colour, its inner pixel darker;
- a dark gap, then a thin inner line in the accent colour at 45 %;
- dark glass with scanlines and one faint glare streak.

Details: a raised 34-px tab that sticks out **3 px above** the rect, three slashes by the lower-right
cut, and an optional status lamp in the top rim. Leave at least 4 px free above a frame for the tab.

| Other parts | Use |
|---|---|
| `slot()` | recessed plate: buttons, the picture on a grey card. Lit = filled with the colour |
| `well()` | dark bay for a weapon icon or the picture on a card, with an edge and a faint glow in the colour |
| `gauge()` | bar of `n` segments, `n * (bw + 1) + 3` px wide, with a tick ruler below. Any value above 0 lights at least one segment |
| `keycap()` | keyboard / mouse key, 13 px high; returns its width |
| `crate()` | armored case, 21 x 23: steel with two colour bands and a 13 x 13 icon in a dark window; the ammo box is olive with stencil stripes, the case with a life golden with red bands (`CASES`). Drawn in the world, not on the HUD |
| `stripes()` | hazard stripes, only on full-stop panels (pause, death) |

## 5. HUD layout

Every frame sits 6 px from the screen edge and is 58 px high, which leaves 42 px of content. Only the status frame has
70 px, for the lives under the hull. The stage and the loop are not on the HUD: the stage's name comes before it begins, and the pause menu shows both.

| Frame | Place | Width | Accent | Content |
|---|---|---|---|---|
| Status | top left | 178 | cyan | shield and hull: icon, 16 segments, number; under them a heart for each life, number |
| Kills | top right | 138 | yellow | skull, 5-digit counter, BOSS bar (`WAVES_PER_STAGE` segments, one per wave launched: when it is full, the boss comes) |
| Running down | under the status frame, no frame | - | each its own | each power-up: 8 segments and its name |
| Boss | top centre, boss fight only | 346 | red | boss hull and shield: icon, 40 segments, number |
| Primary | bottom left | 182 | weapon | weapon block, type word |
| Secondary | bottom right | 232 | weapon | weapon block, ammo readout |
| Pickup | top centre (under the boss bar), 2 s after a weapon or tier case | 232 | weapon | weapon block, what happened (TIER UP, ROCKET DROPPED) |
| Death | middle, 94 high | 326 | red | SHIP DESTROYED, 2 LIVES LEFT, LMB RESTART STAGE; after the last life GAME OVER, NO LIVES LEFT, LMB NEW GAME |

Two bars in a frame (status, boss) are 20 px apart, the first 7 px down, with a divider between. The number of lives follows
14 px below that of the hull. The hearts have no word in front of them and touch each other: 13 px wide, 12 px apart, so nine (`LIVES_MAX`) just fit.

An ammo box, a repair crate, a power-up or a life only shows a line of small yellow text in the same place (ROCKET +5).

**Weapon block** (`_hud_weapon`), left to right:
- a 34 x 34 `well()` in the weapon's colour, with its 30 x 30 icon;
- the name in bold, and under it a free strip, which the function returns;
- the 28 x 34 tier badge.

The strip shows a readout for **the throttle that weapon has** in `WEAPONS` (`_hud_throttle`), in either
slot. A weapon without one, the Gun, shows its type word from `KIND`.
- **Ammo up to 20** (Rocket, Flak, Gravity, Mines, Nova): a rack of little rounds in rows of ten, spent
  ones dark, plus the count.
- **Fuel, charge** (Flamer, Railgun): 10 segments in the weapon's colour with a number or
  a word: CHARGE / READY. Fuel under 20 % turns red.
- **Drones** get the same 10-segment bar and a word (`_readout`): how many fly (2/3) with the next one being built, and OUT while they hunt.
- **Heat** (Laser, Arc, Broadside, Tailgun): heat icon, 12 segments and a percentage; OVERHEAT while it is locked.

## 6. Tier badge

`UI.insignia(canvas, rect, tier, time)`. Each tier has to look like a reward at a glance, so the
metal, the shape and the motion all step up:

| Tier | Metal | Badge | Motion |
|---|---|---|---|
| 1 | bronze | one big star | none |
| 2 | silver | big star and two small ones | a twinkle hops between the stars |
| 3 | gold | big star in a green laurel | twinkle, plus a pulsing gold glow |

What each tier does is in [`weapon-design.md`](weapon-design.md) section 3.
The pickup message uses the same badge; use it anywhere else a tier appears.

## 7. States and motion

Motion means "look here", so a healthy ship's HUD is still apart from the tier badge.

| State | What changes |
|---|---|
| hull at 50 % or less | hull bar, number and lamp turn yellow |
| hull at 25 % or less | they turn red; the bar and lamp blink |
| one life left | their number turns yellow; with none it is a red 0 with no heart |
| boss fight | boss frame appears; the steel BOSS label blinks red and its bar turns full red |
| no ammo in the secondary | count and lamp blink red |
| no drone left | lamp blinks red |
| Flamer in space (no air) | the primary's lamp blinks red |
| heat at 70 % or more | heat bar turns red |
| overheated | OVERHEAT in red; bar and lamp blink |
| enemy diving at you | red brackets turn round it |
| an enemy's gun that is another weapon (later loops) | a steady light in its colour on the muzzle |
| crate on the ground | glow and ring in its colour, blinking frame; a swapped-out weapon's ring runs down over its 4 s |
| ship destroyed | death panel; its lamp blinks, and its LMB key too as soon as a click counts (after 0.6 s, `DEFEAT_WAIT`) |

HUD blinking is 0.2 s on, 0.2 s off (`blink` in `_draw_hud`). Use that one flag, so everything blinks
together.

## 8. Pause menu, choice after a boss, cheat-wheel, story

![Pause menu](screens/menu.png)

- **Esc** opens it and pauses the game. The mouse is kept inside the window while playing and can only
  leave it while this menu is open. The frozen game shows through as a 4 x 4 px mosaic, darkened,
  tinted navy and scanlined.
- One 334 x 345 frame in blue: PAUSED, eight buttons (192 x 19, 24 px apart), then the controls.
- The selected button is lit blue with white text and two nudging yellow cursors, so the selection
  doesn't rely on colour alone.
- Everything works with both mouse and keyboard: hover / click, or Up / Down and Enter / Space. Volume
  also takes Left / Right, the wheel, or a click on its bar.
- SCREEN shows WINDOW or FULL (borderless, over the whole screen) and switches with Left / Right, the wheel, Enter
  or a click. The field's size, and so where everything is, changes with it, so it only takes effect by a restart: the
  line under PAUSED says NEW SCREEN: RESUME RESTARTS, and leaving the menu then restarts the stage in the new mode, without costing a life. It is saved
  for the next run; the game starts in a 1920 x 1080 window (not resizable), and leaving full screen goes back to it,
  centred.
- SHIP shows the chosen player ship and switches it with Left / Right, the wheel, Enter or a click. The line under PAUSED
  says NEW SHIP AFTER RESTART while it isn't the one flying. While the row is selected, a cyan frame to the right of the box shows that ship at 2x.
- STAGE works the same way through the stages in their order (`Stages.ORDER`), and LOOP through the loops of a run (1 to 9, `LOOPS`),
  for testing. The line under PAUSED says NEW STAGE: RESUME RESTARTS while they aren't the ones being played, and leaving the menu
  then begins a new run there, with the scene of the story that leads to it. These restart notices are yellow; the usual line is steel.
- RESTART begins the stage again and shows in yellow what comes of it: -1 LIFE, or NEW GAME if none is left then. It shows nothing when it costs
  nothing: after a defeat, which took one already, and with another stage or loop picked.
- Sounds: `menu_move` when the selection or volume changes, `menu_select` on opening and activating.
- The controls list (`HELP`) is the **only** place that names LMB and RMB while there is fighting. The death panel and the cards after a boss
  show LMB on what a click does. Update the list whenever controls change.

**Choice after a boss** (`reward.gd`, drawn over the field and under the HUD; what there is to choose: [`weapon-design.md`](weapon-design.md) section 15)

![The choice after a boss, and take or keep](screens/reward.png)

- It comes 1.2 s after the boss is gone (`BOOM`), so that its end is seen. A dark band 272 px high opens across the whole screen, with a cyan
  line along each edge. The game goes on behind it.
- **Heading**: OCEAN CLEARED, 2x in yellow over orange, with CHOOSE ONE BEFORE YOU FLY ON under it; then A NEW WEAPON, TAKE IT, OR KEEP YOURS. Under that a
  bar of 20 segments with the seconds left (`LEAVE_WAIT`), orange for the last 6 (`HURRY`) and blinking red.
- **Cards**: blade frames of 178 x 186, 14 px apart, that drop in one after the other. Each has a colour of its own, and from the top: a 70 x 70 well with
  the picture (a weapon's icon in 64 x 64), the name in bold with nothing under it, a rule, what you get in one to three short rows, and a button with
  one word (`VERBS`).
  - Full repair, green: your ship as it is, with what it lost in blinking green.
  - Tier up, yellow for the primary and cyan for the secondary: the weapon's icon between the badge it has and the one it gets, and what the next tier does (`ABOUT`).
  - Random weapon, purple: a sealed case with a question mark, and while it is lit the icons of what it may be, one after the other.
  - Take and keep: each weapon's icon and badge, and what it does at that tier.
- **States**: the card under the pointer rises 4 px, glows, gets yellow brackets and lights its button with an LMB key. One with nothing to gain is grey
  with no button, and says why. The one taken flashes for 0.4 s, then the band closes.
- **Input**: point and click, nothing else. The pointer is drawn (`POINTER`), since the ship would cover what it points at: it waits below the band and follows only
  sideways (`steer`). A click in the first 0.6 s (`DEAF`) was still meant to fire and does nothing.

**Cheat-wheel** (`cheat.gd`): holding Q pauses the game and shows every weapon of `WEAPONS` as a wedge with its
icon, name and three tier pips. Primaries are yellow, secondaries cyan; carried ones have a coloured outline.
An inner ring holds the power-ups of `POWERS`, icons only: a click starts one with its full time, another ends it, and
a running one has an outline in its colour. The wedge under the cursor is lit, and the hub says what a click does (and
names the power-up). Letting go of Q, or the window losing
focus, resumes. New weapons, power-ups and formations appear on their own. Esc does nothing while it is open.
The outer ring holds the formations of `WAVES` by number (their place in `WAVES`, from 1) and short name (at most 9 letters, or they leave their wedge): a click sends one in
(`main.send()`, `enemy-design.md` section 13), a tooltip at the cursor lists its ships and what each does (`ABOUT`), and the one on screen has an orange outline. While the boss is there
or the stage is won, the ring is grey, the hub says NOT NOW and a click does nothing. While a story scene plays Q does nothing.
With the cursor in the middle, or off every ring, the hub is two half-circle buttons, each with a boss's name: the upper one calls the stage's boss (BOSS), the lower one its
alternate (ALT BOSS, `main.call_boss(true)`), which comes no other way. It comes once the formation on screen is gone. The half under the cursor is lit and says CALL; the one that was called has a thick orange
outline and says COMING, and the HUD's BOSS bar fills when play goes on. Until the boss is being built, a click on the other half changes your mind.

**Story screens** (`story.gd`, a CanvasLayer over the HUD and under the menu; what is told in them, and how to add one: [`story-design.md`](story-design.md))

![Story screens](screens/story.png)

- They fill the whole screen, on **480 x 270 px**: everything in them, the frame and the letters too, has pixels twice as big as the HUD's
  (more on a screen with room for it).
- **Talk box**: 464 x 60 in the colour of who speaks, 8 px from the sides. On the left their 48 x 48 portrait; next to it their name in bold
  with five little bars that dance while they talk, and under it the words in white, typed out, 2 rows as a rule and 3 at most. A `>` in the
  lower right corner blinks once the line is complete.
- **Hint** under the box, in mist, since nothing goes on without it: CLICK: NEXT. It is the only place in the game that tells it.
- The Zenith speaks in capitals, its rows twitch a pixel now and then, and the picture flickers a little.
- **Title**: F.F.F.S five times as big in yellow over orange, over the first picture. **The stage's name**: twice as big in white over
  mist, on black, with STAGE n in steel under it and, from the second loop on, LOOP n in orange over it.
- **Fades** are dots in an ordered pattern as big as the picture's pixels (`story/veil.gdshader`), never see-through: 0.8 s to and from black, slower and
  white when the heart breaks.
- What a click and the keys do: `story-design.md` section 5. No fighting while one plays.

## 9. Adding something

**A weapon**
1. Draw its icon (section 3): a function in `tools/gen_icons.py`, which draws both sizes, and an entry in `DRAW`, and the weapon's name in `PICS` in `pixui.gd`. Then run
   `python tools/gen_icons.py` and reimport. For its crate, add a 13 x 13 one to `ICONS13` (the format is explained above the table).
   A power-up needs both, too.
2. Add a type word to `KIND`.
3. Every throttle in the table already has a readout. A new kind, or another look, needs its own branch
   in `_readout` (a bar and a word) or `_hud_throttle`. It gets the strip only: 134 x 19 px.
   Show how much is left, and make "empty" blink red with the lamp.
4. Add its three texts to `ABOUT` in `reward.gd`, one per tier: at most three rows of 25 letters.

**Something else to choose after a boss**: a crate with a new `kind` in `main._offer` (`_crate`, `_open`), its card in `reward._card` and its button in
`VERBS`. At most five cards fit on 960 px.

**A HUD frame**
1. Ask first whether it fits in a frame that is already there.
2. Call `UI.frame()`, then place everything relative to the rect it returns.
3. Keep the 6-px margin and 58-px height, and check it against the boss bar, which takes the top centre.

**A menu button**: add it to `ITEMS` and to the `match` in `_activate()`, then make `BOX` taller by
`ROW_H`. A row that steps through values also goes in `_picks()` and `_step()`, and its value in `_draw_ui()`. The `..._ROW` constants
are indexes into `ITEMS`: adjust them if the button goes above those rows.

## 10. Tried and dropped

So they don't come back by accident:
- slanted title tabs, with upright or italic text; then upright name plates; then no titles (current);
- plain "T1" text with three dots; chevron, winged and gemstone tier badges;
- riveted, glass-with-brackets and armoured frames;
- several weapons per slot with keys 1 / 2 and the wheel to switch;
- the word LIVES with a small ship for each; the stage's name and LOOP n under the BOSS bar;
- weapon icons of 13 x 13 blown up to 2x and 4x (too coarse for the cards); a cartoon rocket, cartridges and flames in bold flat colours with
  thick outlines (childish);
- crates to fly into for the choice after a boss; the ship itself as the pointer on its cards (it hides what they say).

## 11. Checklist

- [ ] Drawn with `pixui.gd` calls and palette colours, on whole pixels.
- [ ] Text is upright, in characters the font has, and clear of every border, also at its longest
      ("100", "OVERHEAT", "00000").
- [ ] Readable over bright sand and dark sea, at real size and not only zoomed in.
- [ ] Warnings use more than colour: blinking, a number or a word.
- [ ] Looked at in a running game in every state from section 7 it can be in, at tiers 1, 2 and 3, and
      with the boss bar showing.
- [ ] `HELP` matches the controls.
- [ ] All three test suites pass.
