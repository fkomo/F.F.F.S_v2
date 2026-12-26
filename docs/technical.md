# Technical guide

How to run, test and change the game, and how the code is put together. What the game is and how it
plays: [`README.md`](../README.md). All other documentation: [`index.md`](index.md).

---

## 1. What you need

- **Godot 4.8** (GDScript, no plugins). `godot` below stands for your Godot binary.
- **Python 3 with Pillow**, only for regenerating art and sound. `tools/boss_max_sketches.py` also needs NumPy.

## 2. Commands

Run these from the project folder:

```powershell
# run the game (or press F5 in the editor)
godot --path .
# self-tests; each prints "<name> tests OK". A failed assert prints a SCRIPT ERROR and the run goes on,
# so look for those too; an error that isn't an assert can leave the run hanging
godot --headless --path . -s res://tests/test_damage.gd
godot --headless --path . -s res://tests/test_weapons.gd
godot --headless --path . -s res://tests/test_player.gd
# import new or changed PNGs and WAVs: needed before the game or tests can load them
# (plain --import hangs; opening the project in the editor once does the same)
godot --headless --editor --quit-after 300 --path .
```

Two errors in the damage test are bad input on purpose: `user://bad.json: part "w" needs a parent that exists` and
`user://armored.json: 72% of the ship is armored, max 35%`. Messages about leaked objects or Vulkan can be ignored.

Generators (they overwrite their output; reimport afterwards):

```powershell
python tools/gen_ships.py     # all enemies but the bosses (names as arguments: only those)
python tools/gen_sprites.py   # Classic player ship + old test plane
python tools/talon.py         # the Talon, the second player ship
python tools/planes.py        # the other player ships: Warbird, Biplane, Jumbo, Seaplane, Shuttle (names as arguments: only those)
python tools/gen_boss.py enemies/crescent   # the Crescent boss (without the folder: preview only)
python tools/gen_warships.py  # the bosses since: Cyclone, Vertigo, Solstice, Amethyst, Nightfall, Gordian, Phalanx, Zenith (needs NumPy)
python tools/gen_alternates.py  # the alternate bosses: Trident, Sunder, Thunderhead, Helios, Orrery, Splinter, Black Sun (names as arguments: only those; needs NumPy)
python tools/gen_story.py     # story portraits, lighthouse and pieces of the bosses -> story/*.png
python tools/gen_sfx.py       # sound effects -> sfx/*.wav (no Pillow needed)
```

`gen_sfx.py` writes another `flamer.wav` than the one in the repo: put that back afterwards (`git checkout -- sfx/flamer.wav`), unless
it is the sound you are changing.

Sketch tools, not used by the game. The weapon sheets go into `docs/weapons/`, the mechanics into `docs/mechanics/`; how
to run each of the others, and where it draws, is at the top of its script:

| Tool | Draws |
|---|---|
| `tools/weapon_sketches.py` | sheets of the last five weapons, Broadside to Nova (names as arguments draw only those); the sheets of the first eight are kept as pictures only |
| `tools/mechanic_sketches.py` | one picture per mechanic ([`game-design.md`](game-design.md)); names as arguments draw only those |
| `tools/boss_sketches.py`, `tools/crescent_sketches.py`, `tools/stage_boss_sketches.py`, `tools/boss_max_sketches.py` | concept art of bosses |

The weapon and mechanic sheets take their ground from `docs/screens/sketch_ground.png`, a piece of an old screenshot without ships.

## 3. Architecture

- **`destructible.gd`** (extends Sprite2D) is the shared pixel body for enemies and the player.
  Loaded from a json def (`_init(def_path)`; errors go to `load_error`, the node frees itself).
  Holds the image, a per-pixel `part` byte array (0 = empty, else part index + 1), the skeleton
  (`skeleton[p]` = parent part, part 0 = core) and per-part `lift`, `thrust`, `explosive`,
  `critical`, `count`/`total`. Damage marks `dirty`; `resolve()` (next `_process`) blows explosive
  parts, decides death via `integrity()` (core below 45% or any `critical` part below its fraction),
  then flood-fills across intact joints (`_flood`; a joint breaks below 30% of its pixels), keeps the piece with most of the core (`_with_core`) and
  emits the others as `debris` (a tank or a critical part that went with one whole is lost: `_shed`). `flight()` returns (lift ratio, thrust ratio, turn). Guns stop
  when over half of the 3x3 around the muzzle is gone; so does the optional `tail` muzzle (`tail_position()`). `altitude` (1 flying, 0 ground) sets apparent
  size and the ground shadow's offset (`lift_to`, also used by `debris.gd`). Def keys `hull` (hits
  per plain pixel) and `armor` make pixels tougher. Shields live here too: a hull-shaped forcefield
  (chamfer distance, `shield_covers`/`shield_hit`), fitted to the hull after every change (`_stale`, `_reshape_field`). Hits leave
  `smoke` spots that `main.gd` trails smoke from (the faintest is recycled when all are taken) and
  char the hull around the hole (`_scorch`, from `img0`; most of what a hit costs). An explosive part going up emits
  `tank_blew` (with its pixel count: force = sqrt of it); `main._shockwave` shoves (`knock`) and
  dents nearby ships, overflowing their shields, and flings `shrapnel` that holes other ships. `share_lost()` is how much of the ship is gone.
  `_fracture()` breaks the hull around the tank into chunks emitted as `fragment` (some thrown
  aloft: `main.flying` checks them against ships). Tank craters chain within one `resolve()`. Armor
  plates: parts with `armor` (hits per pixel, `hp`), restyled at load (`_style_plates`), capped at
  `MAX_ARMOR`; `hit()` sets `last_armored` so `main._impact` plays a ricochet. All pixel damage goes
  through `_damage()`. `regrow()` brings lost pixels back (`part0` is the undamaged ship; `grafted` parts hold until
  their joint is strong enough). What `_load` reads is kept per def (`_loaded`), so only the first ship of a type is slow. Ships are built on threads too,
  so these tables are only used through `_recall` / `_keep` (a lock), and `_image` returns a copy: two threads that load one picture get the same `Image`.
  `_init(def_path, null, true)` loads the def x-mirrored (`flipped`; kept in `_loaded` under its own key).
  `_init(def_path, image)` with an image builds a body from it instead (`_from_image`: one core part, nothing loose kept;
  the asteroids). Shadows follow the stage's rules (`Stages.now`: offset, darkness, tint, how far a fall shrinks), and
  `shadow_material` (static) is put on every new shadow (the cloud-top shadows). A container (`cargo`) that comes off intact is emitted as `unloaded` instead of debris (`_unload`). `collide()` is pixel-exact overlap between two bodies. `_find_lamps()` marks the pixels in a glow colour once per def, and a child sprite (`lights`, `lights.gdshader`) pulses them, scaled by
  `lamp_power`. Subclasses implement
  `_tick(delta)`. The flood fill goes over the whole ship, in runs of pixels side by side, but only when a joint broke, after a blast,
  or when the pixels around a cluster of fresh holes can't reach each other nearby (`_still_whole`;
  small loose crumbs drop without it, `_crumbs`). Ordinary hits skip it. It costs ~14 ms on the Crescent, the biggest body, and ~5 on the big ones of the other bosses:
  still a perf risk (marked `shortcut:`). Of the shield outline only the box around fresh damage is
  redone, on a worker thread if that is big, and not while the shield is down. `ignite()` / `_burn()` burn hull pixels, at most `FIRE_MAX` per
  body.
- **`enemy.gd`** flies down using `flight()`, banks toward lost lift, stalls/falls below 60% lift
  (becomes `intangible`, then crashes), and emits `shoot` from surviving guns. With `hover_y` set
  (the boss) it comes down to that height and sweeps side to side instead of flying past. It also
  goes down once every fuel tank it carried has blown (`out_of_fuel()`), and is a kill also when it leaves the screen on the way; `health()` feeds the boss
  bar. `_struck()`: a hit on its hull holds its shield off. `eased(k, delta)` is for whatever glides to its place: the share k of the way in a 60th of a
  second, at every frame rate and in SLOW TIME. `_turn` points it: a ship with `spin` spins (`turn_rate`, now
  one way, now the other), one with `faces` turns its `front` toward `mark` (static, where main says the player is) and
  fires along it (`shoot` carries the direction; zero means aimed at the player), the rest bank. With `prey` set it dives instead of stalling
  (`_dive`). How it goes down follows the stage's `falls` (`fallen()` is how far along). `slow` (static) is the speed of time for all enemies. A wave's ship has `squad` (the formation, shared) and `slot` (its place in it) and flies there; `run` / `run_to` send it on an attack run, and it is never removed for leaving the screen while it flies. A shield bearer feeds the shields of its neighbours (`links`, `fed`, `_link_tick`).
  In later loops (`Loops.now`) its hull and shield hold more (`_damage`, `shield_hit`), its paint is another (`_paint`), and `fit()` swaps one gun
  (`refit`, `refit_gun`; `_volley` fires them all, `lobbed` is a mortar's shell); `takes_refit()` says whether it may.
  Ships with ways of their own override `_course`, `_turn`, `_fire`, `limbs` or `charge_points`: `urchin.gd` (flings spines, `flung`),
  `hive.gd` (`launched`) and its `wasp.gd`, `maw.gd` (sets `beam`), `serpent.gd`, `lancer.gd` (`lane`), `wraith.gd` (`unseen`, `faded.gdshader`), `lodestone.gd` (`lode`), `facet.gd`,
  `gemini.gd` (`wire`), `colony.gd` (`budded`) and its `cell.gd`, a body made from the piece that came off. `charge` and `charge_points()` are the glow before firing.
- **`limb.gd`** (extends `enemy.gd`): a body of its own that belongs to a `host` and goes where that puts it: the Maw's jaws
  (`maw._place` pins them), the Serpent's links (`serpent_link.gd` trails the link `ahead`). It shares the host's shield, and passes `_struck()` on to it.
  `minor` bodies are no kill, `led` ones are not pushed or dragged, bodies of one `kin` ignore each other.
- **`cyclone.gd`** (extends `enemy.gd`): the boss Cyclone, its hub; it turns its rotors (`turns`, `rate`), takes `pushed()` from their
  hits and goes through its phases (`TURNING`, `OPEN`, `BARE`). Its blades are **`blade.gd`** (extends `limb.gd`), pinned by their `pivot`
  (`hold()`), or on their way round the screen (`state`, `path`). `spat` is a shot with an exact direction, `strained` the grinding.
- **`boss.gd`** (extends `enemy.gd`): what the later bosses share (`_act`, `_place`, `bodies`, `prizes`, `mid()`), and **`battery.gd`** (extends
  `limb.gd`): a limb with guns of its own that comes loose. On them: `vertigo.gd`, `solstice.gd` (`glare`), `amethyst.gd`, `nightfall.gd` (with `missile.gd`), `gordian.gd`, `phalanx.gd`, `zenith.gd`, and the alternate ones `trident.gd` (`wakes`),
  `sunder.gd` (`ploughed`), `thunderhead.gd`, `helios.gd`, `orrery.gd` (`adrift`), `splinter.gd`, `black_sun.gd` (`gloom`). [`enemy-design.md`](enemy-design.md) section 11.
- **`player.gd`** follows a target point, is slowed/pulled by lost parts, and has a regenerating
  shield; with the shield up, shots and rams drain it instead of hull pixels. It also has the moves (`dash`, `charge`; their keys are off, `MOVES` in `main.gd`), turns the propellers (`props`) and
  regrows what `repair()` was given. `settle()` readies it for the next stage (full shield, no fire, what still grew back is done; the damage
  stays); with `away` set it flies off the top of the screen by itself. Enemies get a weaker
  shield (`enemy.SHIELD`); each weapon's `shield` value is its drain on it.
- **`main.gd`** is the whole game loop: input (LMB primary, RMB secondary; one weapon per slot, no
  switching; `slots` holds each one's weapon, tier and cooldown), weapons table `WEAPONS`
  (data-driven: `_trigger` checks the throttles an entry has, then calls the method in its `fire`:
  `_fire` for projectiles (steered by `_home`, ending in `_go_off`), `_fire_laser` / `_ray` for the beam (which only asks the bodies near its line, `_along`),
  `_fire_arc`; `_release` fires what was charged; what stays in play has its own list and function: `wells`, `mines`,
  `novas` (each eats into the ships it has met as its ring goes on: `_meet`, `_strip`), `drones` (`_move_wells` and so on); `_outlets` says where a weapon's shots leave the ship; `_tiered` merges a tier's overrides),
  projectiles moved 1 px per step (no tunnelling) with energy/crater/blast, heat, ammo,
  shields (`_absorb` for what moves in steps, `_soak` for what strikes from afar), crates (`_crate`, `_open`: ammo, weapon swap, tier up, power-up, repair, a life; `_offer`: the three after a boss, `_offer_swap`: take the new weapon or keep the old, both shown by `reward.gd`;
  `_on_unloaded`: containers), the player's ship (`PLAYER_SHIPS`; `ship` is static, so the choice survives a restart), power-ups (`POWERS`, `_on`, `_update_powers`), scrap (`_move_scrap`), stages (`_enter` sets up one: its shader, ground script, rules (`rules`, also in `Stages.now`), an empty sky and the ship back at the bottom as it was; `level` is the one played, `stage` and `loop` (static) where a restart begins; `_leave` flies the ship off after the boss and has `story` play the scene that leads to the next stage; `_fighting()` is false while a scene plays or the ship leaves), lives (`lives`; `_keep` notes what a restart begins with: `due`, the stage and loop, and `begun`, the weapons and ammo; `restart()` hands them, the lives and the kills over to the next game in `again` (static), or, without lives left, sets everything back to the very start: `_hand_over`; `picked()` is true while the menu has another stage or loop chosen, which makes it a new run), loops (`Loops.now`, set by `_enter`; `_refit`, `_escorts`), asteroids (`_spawn_rocks`, `add_rock`, `_on_rock_piece`, `_move_rocks`; `_shootable()` is what player shots can hit), spawning (`WAVES_PER_STAGE` formations from `WAVES`, one at a time, then the stage's boss, or its `alternate`: `_spawning`, `_next_wave`, `_launch`; the boss is built on a `Thread`, which `_drop_boss` collects when the game goes before it comes (not in a `WorkerThreadPool` task: each `load()` in one leaves a second loading task behind that runs later, and quitting in that moment hangs or crashes; and wait for such a thread only with `_join`, as it gets its pictures from the main thread); another one, `_reader`, builds every ship of the formations once during the title or the first scene (`_read_ships`), or the first of each kind would stop the game for 30 to 70 ms; `_add_limbs` adds a ship's other bodies; `_hunt` moves the formation (`squad`) after the player and sends ships on attack runs; `MINDS` says which script flies a ship), flung spines (`_on_flung`, in `flying`), wasps (`_on_launched`), the Maw's beams (`_move_beams`, `_beam_end`), Gemini's wires (`_move_wires`), the Lodestone's pull (`_bend`, `_lure`), mirrors (`_glance`, `_bystanders`) + enemy
  separation, what grinds where it touches (`_touch`: `_rams`, `_crashes_between`, `_move_rocks`), particles/explosions on an additive `fx` layer, debris
  (`_add_debris`; from `MAX_DEBRIS` pieces on `_on_debris` drops the specks), terrain, and the HUD drawn on
  its own CanvasLayer. Tests call its private methods directly (`_trigger`, `_fire`,
  `_fire_laser`, `_impact`, `_separate`, `_update_pickups`...).
  - **Nothing may depend on the frame rate.** What comes so many times a second keeps what is left over of a frame (`_trigger`: the new cooldown starts
    from the old one, not from 0), what touches takes its hits every 60th of a second (`TOUCH`), what glides goes by `Enemy.eased`.
- **`sfx.gd`** (autoload `Sfx`): `play(name, pos, db, pitch_var, pitch)` from a pool of AudioStreamPlayer2D (pans by
  position), per-sound `GAP` rate limits, `loop()` for the sounds in `LOOPS` that hum on: weapons, and `beam` for what the enemies burn with (the Laser's sound, a
  little lower). Runs while paused.
  `set_volume()` drives the Master bus and saves to `user://settings.cfg`; the pause menu has a
  VOLUME row for it. The same file keeps the SCREEN choice (`set_fullscreen()`); `window_rect()` says where the window goes. Weapons name their sound in `WEAPONS` (`sound`). New sounds: add to
  `tools/gen_sfx.py` and `NAMES`.
- **`menu.gd`**: Esc pause menu, a CanvasLayer with `PROCESS_MODE_ALWAYS` that pauses the tree, also when the window loses the focus (`_notification`);
  drawn by hand (no Controls) over a mosaic + scanline backdrop shader. Its SHIP row shows the ship picked beside the box (`_draw_ship`). Its STAGE and LOOP rows set `main.stage` and `main.loop`; RESTART takes a life
  (`_give_up`). Every restart goes through `main.restart()`.
- **`reward.gd`**: the choice after a boss, a Node2D over the `fx` layer. `open()` shows crates (dictionaries from `main._crate`) as cards, `click()` hands the one
  pointed at to `main._open`, `steer()` says where the ship goes meanwhile; `main._process` runs its `update()`, and `_leave` waits while it has `cards`.
- **`story.gd`**: plays the scenes of the story ([`story-design.md`](story-design.md)). A scene is a list of `steps`: pictures fading in and
  out, the card with the stage's name, both for a set time, and lines, which last until a click (`t` is INF). `begin()` starts a run, `leave()` goes from one stage to the next and runs
  `main._enter` behind the card, `_next()` goes on, `busy()`; `told` (static) is the stage and loop the last scene led to. It draws into a SubViewport of 480x270 px
  (more on a differently shaped screen), which `story/screen.gdshader` shows in whole pixels and breaks up when the radio does;
  `story/veil.gdshader` is the fade.
  - **`story/script.gd`**: the text, the speakers (`CAST`) and which picture goes with it; `scene(stage, loop)`, `words()` (by the state of the ship).
  - **`story/pictures.gd`**: the pictures: one shader each for the place (`story/<name>.gdshader`, on `common.gdshaderinc`) and, where wrecks lie about, a
    `_paint_<name>` that draws them over it. `told` and `voice` drive what happens in them.
- **`rock.gd`** (extends `destructible.gd`): an asteroid. `image(r)` draws a fresh one; it drifts, turns, and splits
  into 2 or 3 pieces (`broke`) once worn down below `SPLIT`.
- **`weapon_fx.gd`**: how fire, lightning, railgun shots, wells, mines, novas, drones, enemy shots, the glow before they fire, beams, marked circles, torpedo wakes, the Solstice's star, the Lancer's lane, the path of the Cyclone's blade, Gemini's wire, the Lodestone's rings, spines, propellers, engine fire and the light on fuel tanks are drawn. Static functions that draw on
  the canvas they are given, so a stand-in can record them without a window.
- **`distort.gdshader`**: bends ships and ground around wells, along railgun shots and under nova waves, below the `fx` layer.
  `main._update_distort` feeds it and hides it when nothing bends. Headless runs report its compile errors.
- **`gloom.gdshader`**: the dark the Black Sun makes, over the ships and below the `fx` layer: lamps, and the shafts of light from the holes in its shell. `main._update_gloom` feeds it and
  hides it when no body has a `gloom`.
- **`cheat.gd`**: cheat-wheel, also a CanvasLayer that pauses the tree; open while Q is held, changes
  `main.slots`, `main.ammo` and `main.powers` directly, and calls `main.send()` (a formation of `WAVES`) and `main.call_boss()` (the stage's boss or its alternate).
- **`pixui.gd`**: the oldschool UI kit for HUD, menu and story: built-in 5x7 bitmap font (`GLYPHS`, add
  missing characters there) plus a bold proportional 9-px `BIG` font for headings, `speech()` with small letters (`SMALL`), `text_lines()` / `speech_lines()` that break a text into rows, 7x7 `ICONS`,
  13x13 colour `ICONS13` for the weapons, crates and lives, `crate()`,
  `shape()` (cut corners / slants on the pixel grid), blade `frame()`s (chamfered, double accent
  outline), tier `insignia()` stars, gauges, key caps; Sweetie 16. Letters and icons are drawn as a few rectangles, worked out once (`_rects`); px by px they
  took four times as long.
- **`debris.gd`**: a torn-off piece: falls, shrinks, meets its shadow and crashes (`landed`); or, by the stage's
  `falls`, burns up on the way or drifts off without falling.
- **`stages/stages.gd`**: the stages: `ORDER`, and for each its rules on top of `BASE` (`rules()`; `after()` gives the
  next). A rule is a shader and ground script, scroll speed, shadows (`shadow`, `dark`, `tint`, `on_clouds`), how
  things fall (`falls`: ground / far / burn / drift; `fall`, `sink`, `drag`), smoke and fire, `air` (how fast smoke
  is carried), `splash_all`, `buildings`, `rocks`, `boss` and `alt` (the alternate boss). `Stages.now` (static) holds the current stage's, so
  `destructible.gd`, `enemy.gd` and `debris.gd` can read them.
- **`stages/loops.gd`**: what a loop of the run changes about the enemies ([`game-design.md`](game-design.md) section 4): `rules(loop)`, and `now`
  (static) for the loop being played, so that `enemy.gd` and `battery.gd` can read it.
- **Backgrounds**: one full-screen ColorRect whose shader `_enter` swaps; each takes `size`, `scroll`, `dim` and `seed`
  and draws every pixel from noise. `terrain.gdshader` (Earth) and in `stages/`: `ocean`, `clouds`, `edge`, `space`,
  `descent`, `wastes`, `city`. What they share is in includes: `noise.gdshaderinc` (hash, value noise, fbm, Bayer
  dither `tone()`, Voronoi, `glide()`: a slow far layer moves in steps of one screen pixel rather than one game
  pixel, so it doesn't jump), `earth.gdshaderinc` (the Earth ground, also seen far below from the clouds and the edge of
  space), `wastes.gdshaderinc` (also under the alien descent), `clouds.gdshaderinc` (cloud cover, also used by
  `cloud_shadow.gdshader`, which shows shadows only on the cloud tops), `city.gdshaderinc`.
- **Ground scripts**: the CPU side of a ground shader, for what lies under a point: `kind()` gives water / sand /
  land / woods / road under a crash (splash, dust cloud or fire), `site()` a building to put there. `terrain.gd` is
  the Earth's (and the base); `stages/ocean.gd` (all water), `stages/wastes.gd` (sand or crust),
  `stages/city.gd` (the canal is water; towers and domes beside the streets). They repeat the shader's hash and noise
  exactly: keep both in sync. Buildings are not in the shaders: `main._grow_buildings` places them via `site()` as the
  ground scrolls in (stages with `buildings`), draws them on the crash-site layer, and crashes flatten them.
- Rendering: base viewport 960x540, window 1920x1080, stretch mode `canvas_items` (so text is
  crisp), integer scale, nearest filtering. `main._fit` picks the largest whole scale that fits 960x540 and
  grows the field to fill the whole window at that scale (`content_scale_size`): `main.VIEW` is a var, at
  least 960x540, so any screen shape gets a bigger field with square pixels and no black bars (3440x1440:
  1720x720 at 2x). It is polled every frame, by the pause menu too, because once the game sets
  `content_scale_size` a window resize fires no `size_changed`. Everything placed on screen goes by `VIEW`;
  the pause menu, cheat-wheel and story lines are laid out for 960x540 and shifted to the middle. Full screen is the borderless kind
  (`WINDOW_MODE_FULLSCREEN`), picked in the pause menu and applied by a restart (`Sfx.set_fullscreen`, which saves it);
  the window can't be resized, so the field only changes size then. It is 1920x1080 wherever the screen has room for that: a few px less, and the scale
  drops from 2x to 1x. Enemies fly down: sprite "front" is the bottom of the image.
- `main.tscn` is only the root node with `main.gd`; everything else is built in code.

## 4. Ships and art

Each ship is a folder with three files:
- `sprite.png`;
- `parts.png`, with a flat exact colour per part;
- `<name>.json`, with the parts, their parents and properties, and the gun positions.

The full format is in [`enemies/README.md`](../enemies/README.md), the design rules in
[`enemy-design.md`](enemy-design.md).

| Folder | What |
|---|---|
| `enemies/<name>/` | enemies; the ones in play are listed in `ENEMY_TYPES` in `main.gd` |
| `enemies/cyclone/` | the boss of the alien descent |
| `enemies/solstice/`, `enemies/amethyst/`, `enemies/nightfall/`, `enemies/gordian/`, `enemies/phalanx/`, `enemies/vertigo/`, `enemies/zenith/` | the bosses of the ocean, the Earth, the clouds, the edge of space, space, the alien wastes and the alien city |
| `enemies/trident/`, `enemies/sunder/`, `enemies/thunderhead/`, `enemies/helios/`, `enemies/orrery/`, `enemies/splinter/`, `enemies/crescent/`, `enemies/black_sun/` | the alternate bosses, in the order of the stages; the Crescent is the first boss of all |
| `enemies/plane/` | an old plane, kept only because the tests use it |
| `enemies/hammer/`, `enemies/strider/` | kept but not spawned |
| `player/` | the player ship Classic |
| `player/talon/` | the player ship Talon |
| `player/warbird/`, `player/biplane/`, `player/jumbo/`, `player/seaplane/`, `player/shuttle/` | the other player ships; all seven are listed in `PLAYER_SHIPS` in `main.gd` |

Sprites and their part masks:

![Sprites and part masks](screens/parts.png)

`tools/hs.py` is the current "hard-surface" renderer: shapes raise/sink a height map, lighting adds
shadows, AO, specular, rim light and glow spill; `assign()` maps regions to parts and `save()` writes
all three files (snapping guns onto solid pixels). New enemies go in `tools/gen_ships.py`.
`tools/gen_sprites.py` is the older pillow-shaded generator still used for the Classic player ship; `tools/talon.py` makes the Talon and
`tools/planes.py` the other five.
`tools/gen_boss.py` builds the Crescent with the same renderer; `tools/gen_warships.py` the bosses since, from the height maps of
`tools/boss_max_sketches.py`, and `tools/gen_alternates.py` the alternate ones from the drawings of `tools/stage_boss_sketches.py`, so keep those two.

## 5. Tests

Test scripts extend SceneTree: set up in `_initialize()`; anything needing `get_tree()` or a node
inside the tree must run on the first `_process` frame. Nodes added during `_initialize` get
`_ready` (which re-enables processing) later, so disable processing again in `_process` when
driving `main`/`player` manually (as the screenshot harnesses did).

`main.stage`, `main.loop`, `main.again`, `story.told` and `Loops.now` are static: a test that needs a particular stage sets it before instantiating
`main.tscn` (`test_weapons.gd` uses the Earth), and one that changes them puts them back. `main._ready` starts a scene of the story, so a
test that runs `_leave` or the story clears `story.steps` first. In `test_weapons.gd`, `_stages()` checks every stage's background, ground
and rules, falling debris, asteroids, the way to the next stage and the STAGE row; `_story()` that every scene of every loop can be
shown (pictures, speakers, letters, lengths), that lines wait and only clicks go on, and the way from the last stage to the first; `_loops()` what a
loop changes, every refit, and the LOOP row; `_lives()` what a defeat, RESTART and the last life do, what the next game takes over, the golden crate, and
that a game takes a boss along that is still being built.
The choice after a boss is tested by driving `main.reward` (`update()`, `click()`). `_frame_rates()` runs what fires, grinds and glides at 30 to 144 fps, `_read_ahead()`
checks that no ship is left to be read in a fight. `test_damage.gd` takes every ship file there is, limbs and the player's too, and compares the flood fill with a plain
one, pixel by pixel. `test_player.gd` runs through every ship in `PLAYER_SHIPS`.

Chance is part of most damage, and the suites don't repeat exactly, as threads take part: let such a test add up enough hits, instead of asking for a result that is only likely.
