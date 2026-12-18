# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Top-down pixel-art shooter proof of concept in **Godot 4.8 (GDScript)** whose core is a per-pixel
damage model: every sprite pixel can be destroyed, ships are made of parts that tear off, and lost
parts change how they fly. Work proceeds step by step with the user's approval.

## Commands

Godot binary (Steam build), used below as `$G`:
`"C:\Program Files (x86)\Steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"`

```powershell
# run the game
& $G --path .
# headless self-tests (one SceneTree script each; prints "<name> tests OK" or a SCRIPT ERROR / assertion)
& $G --headless --path . -s res://tests/test_damage.gd
& $G --headless --path . -s res://tests/test_weapons.gd
& $G --headless --path . -s res://tests/test_player.gd
# import new/changed PNGs (required before the game or tests can load them; plain --import hangs)
& $G --headless --editor --quit-after 300 --path .
# regenerate sprites + part masks + skeleton json (Python 3 + Pillow, no numpy)
python tools/gen_ships.py     # enemies (War Halo, Warden, Hammer, Strider, Kite)
python tools/gen_sprites.py   # player ship + old test plane
python tools/gen_sfx.py       # synthesized retro sound effects -> sfx/*.wav (stdlib only)
python tools/gen_boss.py enemies/crescent   # the Crescent boss (no folder: preview only)
```

The expected `ERROR: user://bad.json: part "w" needs a parent that exists` in test_damage output is
an intentional bad-input case. Engine noise about leaked objects / Vulkan can be ignored.

## Architecture

- **`destructible.gd`** (extends Sprite2D) is the shared pixel body for enemies and the player.
  Loaded from a json def (`_init(def_path)`; errors go to `load_error`, the node frees itself).
  Holds the image, a per-pixel `part` byte array (0 = empty, else part index + 1), the skeleton
  (`skeleton[p]` = parent part, part 0 = core) and per-part `lift`, `thrust`, `explosive`,
  `critical`, `count`/`total`. Damage marks `dirty`; `resolve()` (next `_process`) blows explosive
  parts, decides death via `integrity()` (core below 45% or any `critical` part below its
  fraction), then flood-fills from the core across intact joints (a joint breaks below 30% of its
  pixels) and emits severed pieces as `debris`. `flight()` returns (lift ratio, thrust ratio, turn).
  Guns stop when over half of the 3x3 around the muzzle is gone. `altitude` (1 flying, 0 ground)
  sets apparent size and the ground shadow's offset (`lift_to`, also used by `debris.gd`). Shields
  live here too: a hull-shaped forcefield (chamfer distance, `shield_covers`/`shield_hit`), rebuilt
  when a piece tears off. Hits leave `smoke` spots that `main.gd` trails smoke from (the faintest
  is recycled when all are taken) and char the hull around the hole (`_scorch`, from `img0`).
  An explosive part going up emits `tank_blew` (with its pixel count: force = sqrt of it);
  `main._shockwave` shoves (`knock`) and dents nearby ships, overflowing their shields, and
  flings `shrapnel` that holes other ships. `_fracture()` breaks the hull around the tank into
  chunks emitted as `fragment` (some thrown aloft: `main.flying` checks them against ships). Tank craters chain within one `resolve()`.
  Armor plates: parts with `armor` (hits per pixel, `hp`), restyled at load (`_style_plates`),
  capped at `MAX_ARMOR`; `hit()` sets `last_armored` so `main._impact` plays a ricochet.
  All pixel damage goes through `_damage()`. `collide()` is pixel-exact
  overlap between two bodies. Subclasses implement `_tick(delta)`.
  The flood fill scans the whole grid, but only when a joint broke, after a blast, or when the
  pixels around this frame's holes can't reach each other locally (`_holes_local`); ordinary hits
  skip it. The shield outline is rebuilt only when 60+ px tear off. Both are the perf risks on
  big bodies (marked `shortcut:`).
- **`enemy.gd`** flies down using `flight()`, banks toward lost lift, stalls/falls below 60% lift
  (becomes `intangible`, then crashes), and emits `shoot` from surviving guns. With `hover_y` set
  (the boss) it comes down to that height and sweeps side to side instead of flying past.
  **`player.gd`** follows a target point, is slowed/pulled by lost parts, and has a regenerating
  shield; with the shield up, shots and rams drain it instead of hull pixels. Enemies get a weaker
  shield (`enemy.SHIELD`); each weapon's `shield` value is its drain on it.
- **`main.gd`** is the whole game loop: input (LMB primary, RMB secondary; one weapon per slot,
  no switching; `primary_tier`/`secondary_tier` 1-3 shown on the HUD), weapons table `WEAPONS` (data-driven; only the laser has its own code), projectiles
  moved 1 px per step (no tunnelling) with energy/crater/blast, laser heat, rocket ammo and crate
  pickups, spawning + enemy separation, rams, particles/explosions on an additive `fx` layer,
  terrain, and the HUD drawn on its own CanvasLayer. Tests call its private methods directly
  (`_fire`, `_fire_laser`, `_fire_rocket`, `_impact`, `_separate`, `_update_pickups`...).
- **`sfx.gd`** (autoload `Sfx`): `play(name, pos, db)` from a pool of AudioStreamPlayer2D (pans
  by position), per-sound `GAP` rate limits, `loop()` for the laser hum. Runs while paused. `set_volume()` drives the Master bus and saves to
  `user://settings.cfg`; the pause menu has a VOLUME row for it.
  Weapons name their sound in `WEAPONS` (`sound`). New sounds: add to `tools/gen_sfx.py` and `NAMES`.
- **`menu.gd`**: Esc pause menu, a CanvasLayer with `PROCESS_MODE_ALWAYS` that pauses the tree;
  drawn by hand (no Controls) over a mosaic + scanline backdrop shader.
- **`pixui.gd`**: the oldschool UI kit for HUD and menu: built-in 5x7 bitmap font (`GLYPHS`, add
  missing characters there) plus a bold proportional 9-px `BIG` font for headings, 7x7 `ICONS`,
  `shape()` (cut corners / slants on the pixel grid), blade `frame()`s (chamfered, double accent outline), tier `insignia()` stars, gauges, key caps; Sweetie 16.
- **`terrain.gd`**: CPU copy of the shader's biome logic; `kind()` says water / sand / land under a
  crash (splash, dust cloud or fire). Keep it in sync when editing `terrain.gdshader`.
- **`terrain.gdshader`**: endless scrolling ground generated per pixel from noise (biomes, rivers,
  lakes, roads on two noise contours, bridges where they cross rivers); `main.gd` feeds it `scroll`.
  Buildings are not in the shader: `main._grow_buildings` places them beside roads via
  `terrain.site()` as ground scrolls in, draws them on the crash-site layer, and crashes flatten them.
- Rendering: base viewport 960x540, window 1920x1080, stretch mode `canvas_items` (so text is crisp),
  nearest filtering. Enemies fly down: sprite "front" is the bottom of the image.

## Content pipeline

**Before designing or changing an enemy, read `docs/enemy-design.md`** (every mechanic, its numbers
and the checklist). **Before adding or changing a weapon, read `docs/weapon-design.md`** (the
`WEAPONS` keys, how a shot meets shields / plates / hull, feedback, balance rules, checklist). **Before
changing the HUD or menu, read `docs/ui-design.md`** (style rules, colours, layout, states, checklist).

Each ship is a folder with `sprite.png`, `parts.png` (flat exact colour per part) and `<name>.json`
(parts with `color`, `parent`, optional `lift`/`thrust`/`explosive`/`critical`, plus `guns` pixel
coords; the player's first gun is the laser nose gun). Format details: `enemies/README.md`.
Enemy types in play are listed in `ENEMY_TYPES` in `main.gd`; `enemies/plane` is kept only because
older tests use it. The boss (`BOSS` in `main.gd`, generated by `tools/gen_boss.py`) comes after
`BOSS_AFTER` kills once the sky is clear (`main._spawning`); see `docs/enemy-design.md` section 11.

`tools/hs.py` is the current "hard-surface" renderer: shapes raise/sink a height map, lighting adds
shadows, AO, specular, rim light and glow spill; `assign()` maps regions to parts and `save()` writes
all three files (snapping guns onto solid pixels). New enemies go in `tools/gen_ships.py`.
`tools/gen_sprites.py` is the older pillow-shaded generator still used for the player.
After regenerating PNGs, reimport (command above) before running.

## Testing notes

Test scripts extend SceneTree: set up in `_initialize()`; anything needing `get_tree()` or a node
inside the tree must run on the first `_process` frame. Nodes added during `_initialize` get
`_ready` (which re-enables processing) later, so disable processing again in `_process` when
driving `main`/`player` manually (as the screenshot harnesses did).
