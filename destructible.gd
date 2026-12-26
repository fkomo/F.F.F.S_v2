extends Sprite2D
## Pixel-destructible body shared by enemies and the player, loaded from a sprite + part mask +
## skeleton json (format: enemies/README.md). Subclasses add movement in _tick().
##
## Damage model:
## - every pixel belongs to a part; parts form a skeleton (tree, root = first part = core)
## - a bullet removes the pixels it touches
## - a part tears off (taking its children) when < JOINT_BREAK of its joint pixels
##   (pixels touching the parent part) remain
## - anything no longer connected to the core falls off as debris, so slicing a wing
##   half-way drops the outer half
## - an explosive part (fuel tank) blows a crater of its radius the first time it is hit; one tank's
##   crater can set off the next. Whether that kills the ship is up to the usual rules below
## - armor plates (parts with "armor": n) take n hits per pixel, don't crater, and are drawn as
##   bevelled, riveted steel so they read as plates. At most MAX_ARMOR of a ship may be plated,
##   and never the core or a critical part
## - it blows apart when < CORE_DEATH of the core is left, or when any part marked
##   "critical": f (cockpit, pilot...) has less than f of its pixels left
## - a gun stops firing once over half of the pixels around its muzzle are destroyed
##   (shot away, or gone with its part)
## - bodies that touch grind each other: overlapping pixels are destroyed on both (collide())
##
## flight() sums the surviving lift/thrust of parts for the subclass to fly with; out_of_fuel()
## says a ship that had tanks has lost every one (enemy.gd then stalls it).
##
## Height: `altitude` 1 = flying, 0 = on the ground. Lower things look smaller (top-down
## perspective, GROUND_SCALE at 0) and sit closer to their shadow, which is always ground-sized.
## Shield: an optional forcefield SHIELD_GAP px around whatever hull is left, see shield_covers().
## Fire: ignite() sets hull pixels burning; each burns away after a while and may light its neighbours.
## Repair: regrow() brings lost pixels back from the edges of the holes (the player only).
## Smoke: damaged spots (`smoke`) that main.gd trails smoke from, thicker the more hits they took.
## Stages (stages/stages.gd `now`) set where shadows fall and how dark, and how small a thing on the ground
## looks (`sink`); in the clouds a shadow shows only on a cloud (shadow_material).
## Lights: the pixels in the ship painters' glow colours (LAMPS) pulse, drawn by lights.gdshader on a sprite over the
## hull; a lamp that is shot off or charred goes dark, and `lamp_power` 0 puts them all out.
## A body can also be made from a bare image (rock.gd): one core part, no shield, never "dying" on its own.

const Stages := preload("res://stages/stages.gd")

signal debris(img: Image, pos: Vector2, vel: Vector2, rot: float)
signal fragment(img: Image, pos: Vector2, vel: Vector2, rot: float, air: float)  # thrown by a tank: air = s aloft
signal exploded(pos: Vector2, radius: float)
signal tank_blew(source: Node2D, pos: Vector2, radius: float, size: int)  # a tank went up; size: its pixels
signal destroyed(pos: Vector2)  # blown apart or crashed
signal unloaded(kind: String, pos: Vector2)  # a container ("cargo" part) came off intact

const JOINT_BREAK := 0.3
const LOCAL := 6  # px around fresh holes searched for a way round them
const LOCAL_HOLES := 600  # more fresh holes than this (blasts): skip the fast path
const LOCAL_AREA := 8000  # nor when one window around a cluster of holes grows past this many px
const SHADOW := Vector2(26, 44)  # shadow offset on the ground at full altitude
const GROUND_SCALE := 0.6  # apparent size of something lying on the ground
const SHADOW_Z := -8  # above crash sites, below debris and ships
const SHIELD_GAP := 5
const FLASH_TIME := 0.3
const SMOKE_SPOTS := 10
const SCORCH := 3  # px of charred hull around every hole
const CHAR := Color(0.07, 0.05, 0.04)
const FRACTURE := 1.7  # a blown tank shatters the hull out to this x its crater radius
const FLY_OFF := 0.55  # share of those pieces thrown clear through the air (the rest drop)
const MAX_ARMOR := 0.35  # share of a ship's pixels that may be plated
const MAX_HULL := 3  # tougher plain hull would make plates pointless
const PLATE_DARK := Color(0.36, 0.4, 0.47)  # plate steel ramp, dark to light
const PLATE_LIGHT := Color(0.78, 0.82, 0.87)
const CORE_DEATH := 0.45
const INTACT := 0.7  # a container that comes off with this share of its pixels is still good
const CRUMB := 400  # px: a piece cut loose that is smaller than this is found without a full flood
const DETOUR := 6000  # px searched for the way round a groove before paying for a full flood
const BIG_STALE := 3000  # px: a shield with more than this to re-shape (~4 ms) does it on a worker thread
const FIELD_AHEAD := 0.25  # s before a shield comes back that it is fitted to the hull
const FIRE_TICK := 0.1  # s between burning steps
const FIRE_MAX := 600  # burning px per body
const FIRE_STEP := 0.3  # s less burning for each pixel the fire has spread
const FLAMES := [Color("ffcd75"), Color("ef7d57"), Color("f4f4f4"), Color("b13e53")]
# The glow colours of tools/hs.py (GLOWS): whatever is painted in them is a light
const LAMPS := ["0a3a5a", "1278b0", "2ab8f0", "7ae4ff", "e8fcff", "1a4a08", "3a9a12", "6cd828", "b4ff6a", "f4ffd8",
	"4a0840", "9a1488", "e030c8", "ff7ae8", "ffe0fa", "5a1404", "b03a08", "f07418", "ffb860", "fff4d0",
	"4a0408", "a00c14", "e82a24", "ff7a5a", "ffe0d0"]
const N4 := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
const JOINT_REACH := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
	Vector2i(2, 0), Vector2i(-2, 0), Vector2i(0, 2), Vector2i(0, -2)]

var load_error := ""
var W := 0
var H := 0
var img: Image
var img0: Image  # undamaged colours, for scorching
var burn := PackedFloat32Array()  # per pixel 0..0.85: how charred it is
var knock := Vector2.ZERO  # px/s shove from a shockwave, dies off
var tex: ImageTexture
var part := PackedByteArray()  # per pixel: 0 = empty, else part index + 1
var part0 := PackedByteArray()  # `part` of the undamaged ship, for regrow()
var grafted := PackedByteArray()  # per part: 1 = growing back on, holds until its joint is strong enough again
var skeleton := PackedInt32Array()  # per part: parent part index, -1 for the core
var count := PackedInt32Array()  # alive pixels per part
var total := PackedInt32Array()  # original pixels per part
var lift := PackedFloat32Array()
var thrust := PackedFloat32Array()
var explosive := PackedInt32Array()  # explosion radius in px, 0 = not explosive / already blown
var armor := PackedInt32Array()  # per part: hits each pixel takes, 0 = plain hull
var hp := PackedByteArray()  # per pixel: hits left on armor pixels (and on tough hull, see hull)
var hull := 1  # hits each plain hull pixel takes ("hull" in the def; bosses)
var last_armored := false  # the last hit() landed on a plate (main picks ricochet effects)
var critical := PackedFloat32Array()  # per part: dies below this fraction left, 0 = not critical
var _tank0 := []  # per part: was a tank at load
var cargo := []  # per part: what it holds ("" = it is no container)
var emitter := -1  # part that projects a field over other ships (see enemy.gd), -1 = none
var field_r := 0.0  # px that field reaches from the ship's centre
var spin := Vector2.ZERO  # rad/s range it turns at as it flies, either way round (enemy.gd); zero = it doesn't
var faces := false  # turns slowly to face the player with its front (enemy.gd)
var front := Vector2.DOWN  # where its front points in the sprite: the way it faces, dives and fires straight
var mirrors := false  # comes x-mirrored half the time (main.spawn_enemy)
var flipped := false  # this one is the x-mirrored copy
var glass := PackedVector2Array()  # per part: the way a mirror faces ("glass"), zero = it is none
var side := PackedFloat32Array()  # -1 left of centre, +1 right
var centroid := PackedVector2Array()
var joints := []  # per part: Array of pixel indices touching the parent
var dirty := false
var intangible := false  # bullets pass (e.g. falling below them)
var velocity := Vector2.ZERO  # debris inherits it
var guns := PackedVector2Array()  # sprite pixel positions
var gun_px := PackedInt32Array()  # solid pixels around each muzzle at load
var pivot := Vector2.ZERO  # sprite point its ship holds it by (limb.hold); the middle unless the def says so
var tail := Vector2.INF  # muzzle at the stern (player only); not a gun, but dies like one
var tail_px := 0
var props := PackedVector3Array()  # propellers: hub in sprite px, and how far the blades reach (player.gd)
var altitude := 1.0
var shadow: Sprite2D
var shield_max := 0.0  # 0 = no shield
var shield := 0.0
var shield_cost := 12.0  # default drain per absorbed hit
var shield_delay := 1.0  # s without a hit before it recharges
var shield_regen := 35.0  # per s
var shield_color := Color(0.45, 0.85, 1.0)
var flashes := []  # shield impacts: [local position, age]
var smoke := PackedVector2Array()  # damaged spots: x, y in sprite px
var smoke_heat := PackedFloat32Array()  # hits taken around each spot
var _since_hit := 99.0
var lights: Sprite2D  # the pulsing lamps over the hull, null if it has none
var lamp_power := 1.0  # 0..1: how much of the lamps' light is on
var _lamps: ImageTexture  # which pixels are lamps (red) and when each is brightest (green), shared by all of one def
var _field: Array  # [mask: PackedByteArray, texture, width, height, image], shared by all of one def until damaged
var _stale := Rect2i()  # sprite px that came or went since the shield was last shaped
static var _fields := {}
static var _lock := Mutex.new()  # for _fields and _loaded: ships are built on threads, too (main.gd)
static var shadow_material: Material  # set for every new shadow (main.gd: the clouds stage), else none
# What _load and _drop_specks fill in, kept per def: reading a ship pixel by pixel takes ~50 ms
const LOADED := ["W", "H", "img", "part", "skeleton", "count", "total", "lift", "thrust", "explosive", "armor", "hp",
	"hull", "critical", "_tank0", "cargo", "emitter", "field_r", "spin", "faces", "front", "mirrors", "glass", "side", "centroid",
	"joints", "guns", "gun_px", "pivot", "tail", "tail_px", "props", "_lift0", "_thrust0", "_seen", "_holes", "_lamps"]
static var _loaded := {}
var _lift0 := 0.0
var _thrust0 := 0.0
var _seen := PackedByteArray()
var _holes := PackedInt32Array()  # pixels cleared since the last resolve()
var _holds_last := []  # joint state at the last full flood
var _flooded := false
var _field_task := -1  # WorkerThreadPool task rebuilding the shield shape
var _field_new := []  # its result
var fire := {}  # burning pixels: index -> s left
var _fire_spread := 0.0  # chance per step that a burning pixel lights a neighbour
var _burn_t := 0.0


func _init(def_path: String, image: Image = null, flip := false) -> void:
	flipped = flip
	var key := def_path + (" flipped" if flip else "")  # the mirrored copy is loaded and kept on its own
	var known: Dictionary = _recall(_loaded, key, {}) if image == null else {}
	if known.is_empty():
		load_error = _load(def_path) if image == null else _from_image(image)
		if load_error:
			push_error("%s: %s" % [def_path, load_error])
			W = 0
			H = 0
			return
		_drop_specks(image != null)
		if image == null and def_path.begins_with("res://"):  # these files don't change while the game runs
			for k in LOADED:
				known[k] = _copy(get(k))
			_keep(_loaded, key, known)
	else:
		for k in LOADED:
			set(k, _copy(known[k]))
	tex = ImageTexture.create_from_image(img)
	texture = tex
	img0 = img.duplicate()
	part0 = part.duplicate()
	grafted.resize(skeleton.size())
	burn.resize(W * H)
	shadow = make_shadow(self)
	if _lamps != null:
		lights = Sprite2D.new()
		lights.texture = _lamps
		lights.material = ShaderMaterial.new()
		lights.material.shader = preload("res://lights.gdshader")
		lights.material.set_shader_parameter("hull", tex)
		lights.material.set_shader_parameter("shift", randf())  # two of a kind don't blink as one
		add_child(lights)
	if image != null:
		_field = []  # no shield
	else:
		_field = _recall(_fields, key, [])
		if _field.is_empty():
			_field = _build_field(part, W, H)
			_keep(_fields, key, _field)
	_stale = Rect2i()  # loading drops specks
	lift_to(self, shadow, altitude)


static func _recall(table: Dictionary, key: String, none: Variant) -> Variant:
	_lock.lock()
	var v: Variant = table.get(key, none)
	_lock.unlock()
	return v


static func _keep(table: Dictionary, key: String, v: Variant) -> void:
	_lock.lock()
	table[key] = v
	_lock.unlock()


## Its own copy of a loaded value; numbers are copies anyway.
static func _copy(v: Variant) -> Variant:
	return v.duplicate() if v is Image or typeof(v) >= TYPE_ARRAY else v


## Ground shadow of a sprite; shares its texture so damage shows in it.
static func make_shadow(owner: Sprite2D) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = owner.texture
	s.z_as_relative = false
	s.z_index = SHADOW_Z
	s.material = shadow_material
	owner.add_child(s)
	return s


## Puts owner at height h (0..1): its apparent size, and where/how big/dark its shadow falls, as the
## stage has it: how far the shadow falls (none at all high up or in space), how dark, and how small
## something is by the time it gets down (`sink`, GROUND_SCALE on the Earth).
static func lift_to(owner: Node2D, s: Sprite2D, h: float) -> void:
	var low: float = Stages.now.sink
	owner.scale = Vector2.ONE * lerpf(low, 1.0, h)
	s.visible = Stages.now.shadow > 0.0
	s.position = (SHADOW * Stages.now.shadow * h).rotated(-owner.rotation) / owner.scale.x
	s.scale = Vector2.ONE * GROUND_SCALE / owner.scale.x
	s.modulate = Color(Stages.now.tint, minf(1.0, lerpf(0.6, 0.42, h) * Stages.now.dark))


## Forcefield shape: every cell within SHIELD_GAP px of the hull (3-4 chamfer distance), drawn as
## a bright rim over a faint scanlined fill. Shared per ship type until a ship is damaged; then
## _reshape_field() redoes it for that ship alone. box, old: only the pixels in box changed since
## `old` was built, so the rest is copied from it.
static func _build_field(part: PackedByteArray, W: int, H: int, box := Rect2i(), old := []) -> Array:
	var g := SHIELD_GAP
	var fw := W + 2 * g
	var fh := H + 2 * g
	var all := Rect2i(0, 0, fw, fh)
	var out := all  # cells to set
	var mask := PackedByteArray()
	var im: Image
	if old.is_empty():
		mask.resize(fw * fh)
		im = Image.create(fw, fh, false, Image.FORMAT_RGBA8)
	else:
		out = Rect2i(box.position, box.size + Vector2i(2 * g, 2 * g)).intersection(all)
		mask = old[0].duplicate()
		im = old[4].duplicate()
	var win := out.grow(g).intersection(all)  # hull in here reaches them
	var w := win.size.x
	var h := win.size.y
	var d := PackedInt32Array()
	d.resize(w * h)
	d.fill(99999)
	for y in range(maxi(win.position.y, g), mini(win.end.y, H + g)):
		for x in range(maxi(win.position.x, g), mini(win.end.x, W + g)):
			if part[(y - g) * W + x - g] != 0:
				d[(y - win.position.y) * w + x - win.position.x] = 0
	for pass_ in 2:
		var ys := range(h) if pass_ == 0 else range(h - 1, -1, -1)
		var xs := range(w) if pass_ == 0 else range(w - 1, -1, -1)
		var s := 1 if pass_ == 0 else -1
		for y in ys:
			for x in xs:
				var v := d[y * w + x]
				if v == 0:
					continue
				if x - s >= 0 and x - s < w:
					v = mini(v, d[y * w + x - s] + 3)
				if y - s >= 0 and y - s < h:
					for dx in [-1, 0, 1]:
						if x + dx >= 0 and x + dx < w:
							v = mini(v, d[(y - s) * w + x + dx] + (3 if dx == 0 else 4))
				d[y * w + x] = v
	var reach := 3 * g
	for y in range(out.position.y, out.end.y):
		for x in range(out.position.x, out.end.x):
			var v := d[(y - win.position.y) * w + x - win.position.x]
			mask[y * fw + x] = int(v <= reach)
			var a := 0.08  # faint glaze over the hull
			if v > reach:
				a = 0.0
			elif v > reach - 3:
				a = 0.95  # rim
			elif v > 0:
				a = (0.1 + 0.3 * v / reach) * (1.0 if y % 2 else 0.55)  # scanlined fill, brighter outward
			im.set_pixel(x, y, Color(1, 1, 1, a))
	return [mask, ImageTexture.create_from_image(im), fw, fh, im]


## Fits the shield to the hull as it is now. A lot of it at once is done in the background, and
## the old shape stays for the few frames that takes.
func _reshape_field() -> void:
	if _field_task >= 0:
		return
	var box := _stale
	_stale = Rect2i()
	if box.get_area() <= BIG_STALE:
		_field = _build_field(part, W, H, box, _field)
		return
	var copy := part.duplicate()
	var old := _field
	var out := _field_new
	var w := W
	var h := H
	_field_task = WorkerThreadPool.add_task(func(): out.append(_build_field(copy, w, h, box, old)))


## Sprite pixel (x, y) came or went: the shield has to follow.
func _mark_stale(x: int, y: int) -> void:
	var px := Rect2i(x, y, 1, 1)
	_stale = _stale.merge(px) if _stale.has_area() else px


func _exit_tree() -> void:
	if _field_task >= 0:  # a task must be collected before its data goes
		WorkerThreadPool.wait_for_task_completion(_field_task)
		_field_task = -1


## True if the shield is up and global point p lies inside it.
func shield_covers(p: Vector2) -> bool:
	if shield <= 0.0 or intangible or _field.is_empty():
		return false
	var l := to_local(p) + Vector2(W, H) / 2.0 + Vector2.ONE * SHIELD_GAP
	var x := int(floor(l.x))
	var y := int(floor(l.y))
	return x >= 0 and y >= 0 and x < _field[2] and y < _field[3] and _field[0][y * _field[2] + x] == 1


## A hit at global p reaching the shield: drains it (cost < 0: shield_cost). Returns true if absorbed.
func shield_hit(p: Vector2, cost := -1.0) -> bool:
	if shield <= 0.0:
		return false
	shield = maxf(0.0, shield - (shield_cost if cost < 0.0 else cost))
	_since_hit = 0.0
	if flashes.is_empty() or flashes[-1][1] > 0.08:  # a beam or a grind flashes every ~5 frames
		flashes.append([to_local(p), 0.0])
	return true


## How much its shield can still soak.
func shield_left() -> float:
	return shield


## Recharge after shield_delay s without hits; ages impact flashes. Subclasses call it from _tick.
func _shield_tick(delta: float) -> void:
	_since_hit += delta
	if _since_hit >= shield_delay:
		shield = minf(shield_max, shield + shield_regen * delta)
	for fl in flashes:
		fl[1] += delta
	flashes = flashes.filter(func(fl): return fl[1] < FLASH_TIME)
	queue_redraw()


func _draw() -> void:
	if shield > 0.0 and not _field.is_empty():
		var k := shield / shield_max
		var pulse := 0.85 + 0.15 * sin(Time.get_ticks_msec() * 0.006)
		draw_texture(_field[1], -Vector2(W, H) / 2.0 - Vector2.ONE * SHIELD_GAP,
			Color(shield_color, (0.3 + 0.7 * k) * pulse))
	for fl in flashes:
		var t: float = fl[1] / FLASH_TIME
		draw_arc(fl[0], 3.0 + 9.0 * t, 0, TAU, 16, Color(shield_color.lightened(0.5), 1.0 - t), 1.0)
		draw_circle(fl[0], 2.0 + 3.0 * (1.0 - t), Color(1, 1, 1, 1.0 - t))


func _ready() -> void:
	if load_error:
		queue_free()


func _process(delta: float) -> void:
	if _field_task >= 0 and WorkerThreadPool.is_task_completed(_field_task):
		WorkerThreadPool.wait_for_task_completion(_field_task)
		_field_task = -1
		_field = _field_new.pop_back()
	if not fire.is_empty():
		_burn(delta)
	_refresh()
	_tick(delta)
	if _stale.has_area() and not intangible and (shield > 0.0 or shield_max > 0.0 and _since_hit > shield_delay - FIELD_AHEAD):  # else changes just add up
		_reshape_field()
	if knock != Vector2.ZERO:
		position += knock * delta
		knock = knock.move_toward(Vector2.ZERO, maxf(knock.length() * 4.0, 60.0) * delta)
	lift_to(self, shadow, altitude)
	if lights:
		lights.material.set_shader_parameter("power", lamp_power)


## What came off or grew back since the last time: works out what it does, and shows it.
func _refresh() -> void:
	if dirty:
		dirty = false
		resolve()
		tex.update(img)
		_cool_smoke()


## Sets plain hull within r px of a local position burning for `secs`; plates don't burn. spread: chance
## per FIRE_TICK that a burning pixel lights a neighbour.
func ignite(local: Vector2, r: int, secs: float, spread: float) -> void:
	_fire_spread = maxf(_fire_spread, spread)
	var c := (local + Vector2(W, H) / 2.0).floor()
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			if dx * dx + dy * dy <= r * r:
				_light(int(c.x) + dx, int(c.y) + dy, secs * randf_range(0.7, 1.0))


func _light(x: int, y: int, secs: float) -> void:
	var p := _part_at(x, y)
	if p >= 0 and armor[p] == 0 and not fire.has(y * W + x) and fire.size() < FIRE_MAX:
		fire[y * W + x] = secs


## One burning step every FIRE_TICK: burning pixels flicker (drawn into the sprite itself), light
## neighbours, and go when their time is up. That sets off tanks and cuts joints like any other hole.
func _burn(delta: float) -> void:
	_burn_t += delta
	if _burn_t < FIRE_TICK:
		return
	_burn_t = fmod(_burn_t, FIRE_TICK)
	for i in fire.keys():
		var x: int = i % W
		var y: int = i / W
		if part[i] == 0:  # shot away or torn off
			fire.erase(i)
			continue
		fire[i] -= FIRE_TICK
		if fire[i] <= 0.0:
			fire.erase(i)
			_damage(x, y, MAX_HULL)
			if randf() < 0.15:
				_add_smoke(Vector2(x, y))
			continue
		img.set_pixel(x, y, FLAMES.pick_random())
		if randf() < _fire_spread:
			var o: Vector2i = N4.pick_random()
			_light(x + o.x, y + o.y, fire[i] - FIRE_STEP)
	if fire.is_empty():
		_fire_spread = 0.0
	dirty = true


## Damage at sprite pixel v: heats the smoke spot it falls in, or starts a new one.
func _add_smoke(v: Vector2) -> void:
	for i in smoke.size():
		if smoke[i].distance_to(v) < 7.0:
			smoke_heat[i] += 1.0
			return
	if smoke.size() < SMOKE_SPOTS:
		smoke.append(v)
		smoke_heat.append(1.0)
		return
	var cool := 0  # all spots taken: the faintest one moves here, so fresh damage always smokes
	for i in smoke.size():
		if smoke_heat[i] < smoke_heat[cool]:
			cool = i
	smoke[cool] = v
	smoke_heat[cool] = maxf(1.0, smoke_heat[cool] * 0.5)


## Moves each smoke spot onto the nearest solid pixel within 10 px (the hole's edge); drops it
## when there is none (torn off with its part).
func _cool_smoke() -> void:
	for i in range(smoke.size() - 1, -1, -1):
		var v := smoke[i]
		var best := Vector2(-1, -1)
		var best_d := 101
		for dy in range(-10, 11):
			for dx in range(-10, 11):
				var d2 := dx * dx + dy * dy
				if d2 < best_d and _part_at(int(v.x) + dx, int(v.y) + dy) >= 0:
					best_d = d2
					best = Vector2(int(v.x) + dx, int(v.y) + dy)
		if best_d > 100:
			smoke.remove_at(i)
			smoke_heat.remove_at(i)
		else:
			smoke[i] = best


func _tick(_delta: float) -> void:
	pass


## x = lift left (0..1), y = thrust left (0..1), z = turn: > 0 when the left side lost more.
func flight() -> Vector3:
	var l := 0.0
	var th := 0.0
	var turn := 0.0
	for p in skeleton.size():
		var h := float(count[p]) / total[p]
		l += lift[p] * h
		th += thrust[p] * h
		turn += (lift[p] - lift[p] * h + 0.5 * (thrust[p] - thrust[p] * h)) * -side[p]
	return Vector3(l / _lift0 if _lift0 > 0.0 else 1.0, th / _thrust0 if _thrust0 > 0.0 else 1.0, turn)


## True once a ship that carried fuel tanks has had all of them blow.
func out_of_fuel() -> bool:
	var had := false
	for p in skeleton.size():
		if explosive[p] > 0:
			return false
		had = had or _tank0[p]
	return had


## World positions of guns that still work.
func gun_positions(first := 0) -> PackedVector2Array:
	var out := PackedVector2Array()
	for g in range(first, guns.size()):
		var at := gun_at(g)
		if at.is_finite():
			out.append(at)
	return out


## World position of gun number g, INF once it is destroyed.
func gun_at(g: int) -> Vector2:
	if _gun_solid(guns[g]) * 2 <= gun_px[g]:
		return Vector2.INF
	return to_global(guns[g] + Vector2(0.5, 0.5) - Vector2(W, H) / 2.0)


## World position of the tail muzzle, empty once it is shot away.
func tail_position() -> PackedVector2Array:
	if tail == Vector2.INF or _gun_solid(tail) * 2 <= tail_px:
		return PackedVector2Array()
	return PackedVector2Array([to_global(tail + Vector2(0.5, 0.5) - Vector2(W, H) / 2.0)])


## Solid pixels in the 3x3 around a muzzle.
func _gun_solid(v: Vector2) -> int:
	var n := 0
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			if _part_at(int(v.x) + dx, int(v.y) + dy) >= 0:
				n += 1
	return n


## Pixel-perfect contact with another body: every pixel of `o` that one of ours lands on takes `power` hits, and ours `own`
## unless protect_self (the player's shield is up).
## Returns [overlapping pixel count, their mean global position].
func collide(o: Node2D, protect_self := false, power := 1, own := 1) -> Array:
	var xf: Transform2D = o.get_global_transform().affine_inverse() * get_global_transform()
	var half := Vector2(W, H) / 2.0
	var ohalf := Vector2(o.W, o.H) / 2.0
	var n := 0
	var sum := Vector2.ZERO
	# only our pixels inside the other sprite's box can touch it
	var box := Rect2i((xf.affine_inverse() * Rect2(-ohalf, ohalf * 2.0)).grow(1.0))
	box.position += Vector2i(half)
	box = box.intersection(Rect2i(0, 0, W, H))
	var idx := PackedInt32Array()
	for y in range(box.position.y, box.end.y):
		for x in range(box.position.x, box.end.x):
			if part[y * W + x] != 0:
				idx.append(y * W + x)
	for i in idx:
		var lp := Vector2(i % W, i / W) + Vector2(0.5, 0.5) - half
		var q: Vector2 = xf * lp + ohalf
		if o._part_at(int(floor(q.x)), int(floor(q.y))) < 0:
			continue
		o._damage(int(floor(q.x)), int(floor(q.y)), power)
		if not protect_self:
			_damage(i % W, i / W, own)
		n += 1
		sum += lp
	if n > 0:
		o.dirty = true
		dirty = dirty or not protect_self
	return [n, to_global(sum / maxi(n, 1))]


## Called by bullets with a position local to this sprite. Returns true if it hit a solid pixel.
## crater: radius of the ragged hole around the hit pixel (0 = just that pixel).
func hit(local: Vector2, crater := 1) -> bool:
	if intangible:
		return false
	var x := int(floor(local.x + W / 2.0))
	var y := int(floor(local.y + H / 2.0))
	if _part_at(x, y) < 0:
		return false
	last_armored = armor[_part_at(x, y)] > 0
	if last_armored:  # a plate: one dent, no crater
		_damage(x, y, 1)
		dirty = true
		return true
	_damage(x, y, 1)
	for dy in range(-crater, crater + 1):
		for dx in range(-crater, crater + 1):
			if (dx or dy) and dx * dx + dy * dy <= crater * crater and randf() < 0.6:  # centre already hit
				_damage(x + dx, y + dy, 1)
	_scorch(Vector2(x, y), crater + 0.5)
	_add_smoke(Vector2(x, y))
	dirty = true
	return true


## Part index at a local position, -1 if there is no solid pixel.
func part_at(local: Vector2) -> int:
	return _part_at(int(floor(local.x + W / 2.0)), int(floor(local.y + H / 2.0)))


## The way the mirror at global point p faces (global), zero if there is none.
func glass_at(p: Vector2) -> Vector2:
	var i := part_at(to_local(p))
	return Vector2.ZERO if intangible or i < 0 or i >= glass.size() else glass[i].rotated(rotation)


## Colour of the solid pixel at a local position (transparent if none), for hit effects.
func color_at(local: Vector2) -> Color:
	var x := int(floor(local.x + W / 2.0))
	var y := int(floor(local.y + H / 2.0))
	return img.get_pixel(x, y) if _part_at(x, y) >= 0 else Color.TRANSPARENT


## Explosion centred on a local position (rockets). Tank / joint / core rules apply on resolve.
func blast(local: Vector2, radius: int) -> void:
	_explode(local + Vector2(W, H) / 2.0, radius)
	for i in 4:  # a blast hole smokes like four hits
		_add_smoke(local + Vector2(W, H) / 2.0)
	dirty = true


## 1 = intact, 0 = dead: how far the most damaged critical part (core included) is from its limit.
func integrity() -> float:
	var k := 1.0
	for p in skeleton.size():
		if critical[p] > 0.0:
			k = minf(k, (float(count[p]) / total[p] - critical[p]) / (1.0 - critical[p]))
	return maxf(k, 0.0)


## Recomputes structure after damage: tank blasts, severed pieces drop, or the whole thing blows up.
## The full-grid flood only runs when a joint broke, after a blast, or when this frame's holes may have
## split the ship in two (see _still_whole and _crumbs); ordinary hits and small crumbs skip it.
## shortcut: the full flood still costs ~14 ms on the Crescent (560x250); move to C#/GDExtension if
## bodies grow further or many big ones get cut apart at once.
func resolve() -> void:
	var blew := true
	while blew:  # one tank's crater may reach the next
		blew = false
		for p in skeleton.size():
			if explosive[p] > 0 and count[p] < total[p]:
				var r := explosive[p]
				explosive[p] = 0
				blew = true
				_explode(centroid[p], r)
				_fracture(centroid[p], r)
				tank_blew.emit(self, to_global(centroid[p] - Vector2(W, H) / 2.0), float(r), total[p])

	var dying := integrity() <= 0.0
	var holds := []
	for p in skeleton.size():
		var alive := 0
		for i in joints[p]:
			if part[i] != 0:
				alive += 1
		if alive >= JOINT_BREAK * joints[p].size():
			grafted[p] = 0
			holds.append(not dying)
		else:
			holds.append(not dying and (p == 0 or grafted[p] == 1))

	if not dying and _flooded and holds == _holds_last and _still_whole(holds):
		_holes.clear()
		return
	_seen.fill(0)
	var pieces := []
	var left := _alive_px()
	for i in W * H:
		if left == 0:
			break
		if part[i] == 0 or _seen[i]:
			continue
		pieces.append(_flood(i, holds))
		left -= pieces[-1].size()
	var best := _with_core(pieces)

	var burst := dying and float(count[0]) / total[0] > critical[0]  # killed by a critical part: the cargo goes with it
	for k in pieces.size():
		if dying or k != best:
			if burst or not _unload(pieces[k]):
				_drop(pieces[k], 90.0 if dying else 40.0)
	_flooded = true
	_holds_last = holds
	_holes.clear()
	if dying:
		exploded.emit(global_position, 20.0)
		destroyed.emit(global_position)
		queue_free()
	else:
		_shed()


## Which of the pieces is the ship: the one with most of the core, -1 without any. The biggest one's share is what
## the others leave of it.
func _with_core(pieces: Array) -> int:
	var biggest := 0
	for k in pieces.size():
		if pieces[k].size() > pieces[biggest].size():
			biggest = k
	var best := -1
	var most := 0
	var rest := count[0]
	for k in pieces.size():
		if k != biggest:
			var core := 0
			for j in pieces[k]:
				core += int(part[j] == 1)
			rest -= core
			if core > most:
				most = core
				best = k
	return biggest if rest > 0 and rest >= most else best


func _alive_px() -> int:
	var n := 0
	for c in count:
		n += c
	return n


## Whole parts may have gone with a piece that came off: such a tank can't blow any more, and without a critical
## part the ship goes down, in the next resolve.
func _shed() -> void:
	for p in skeleton.size():
		if count[p] == 0:
			explosive[p] = 0
	if integrity() <= 0.0:
		dirty = true


func _explode(c: Vector2, r: int) -> void:
	for y in range(int(c.y) - r, int(c.y) + r + 1):
		for x in range(int(c.x) - r, int(c.x) + r + 1):
			if Vector2(x, y).distance_to(c) <= r * randf_range(0.75, 1.0):  # ragged edge
				_damage(x, y, 2)
	_scorch(c, r, SCORCH + 2)
	exploded.emit(to_global(c - Vector2(W, H) / 2.0), float(r))


## Fast path for resolve(): the ship was one piece after the last full flood, so it still is if, around
## every cluster of fresh holes, the surviving pixels next to the holes reach each other within a
## small window, or are crumbs that drop (clusters whose windows touch are merged, so each window is
## checked on its own). false = can't tell cheaply, do the full flood.
func _still_whole(holds: Array) -> bool:
	if _holes.size() > LOCAL_HOLES:
		return false
	var boxes: Array[Rect2i] = []
	for i in _holes:
		boxes.append(Rect2i(i % W - LOCAL, i / W - LOCAL, 2 * LOCAL + 1, 2 * LOCAL + 1))
	var merged := true
	while merged:
		merged = false
		var out: Array[Rect2i] = []
		for b in boxes:
			var joined := false
			for k in out.size():
				if out[k].grow(1).intersects(b):
					out[k] = out[k].merge(b)
					joined = true
					merged = true
					break
			if not joined:
				out.append(b)
		boxes = out
	var grid := Rect2i(0, 0, W, H)
	for b in boxes:
		b = b.intersection(grid)
		if (b.get_area() > LOCAL_AREA or not _reconnects(b, holds)) and not _crumbs(b, holds):
			return false
	return true


## Second fast path, for one cluster of holes: floods CRUMB px from each pixel beside them. A flood that ends
## sooner is a crumb cut loose and drops; the first that goes on is the ship, and any other must run into
## it within DETOUR px. false = the ship itself may be in two: do the full flood.
func _crumbs(box: Rect2i, holds: Array) -> bool:
	if _alive_px() < CRUMB * 4:  # too small a ship to tell crumb from hull
		return false
	_seen.fill(0)
	var loose := []
	var body := false
	for i in _holes:
		if not box.has_point(Vector2i(i % W, i / W)):
			continue
		for o in N4:
			var x: int = i % W + o.x
			var y: int = i / W + o.y
			if x < 0 or y < 0 or x >= W or y >= H or part[y * W + x] == 0 or _seen[y * W + x]:
				continue
			var r := _flood_some(y * W + x, holds, DETOUR if body else CRUMB)
			if r[0] == 0 and r[1].size() < CRUMB:
				loose.append(r[1])
			elif r[0] < 2:
				if body:
					return false
				body = true
	for px in loose:
		if not _unload(px):
			_drop(px, 40.0)
	if not loose.is_empty():
		_shed()
	return true


## Flood from start that stops early. Marks the ship's pixels 2 in _seen, crumbs 1. Returns [0, pixels] for
## a loose piece, [1, ...] after `limit` px, [2, ...] when it met pixels already known to be ship.
func _flood_some(start: int, holds: Array, limit: int) -> Array:
	var out := PackedInt32Array([start])
	_seen[start] = 1
	var kind := 0
	var k := 0
	while k < out.size() and kind == 0:
		var i := out[k]
		k += 1
		var p := part[i] - 1
		for o in N4:
			var nx: int = i % W + o.x
			var ny: int = i / W + o.y
			if nx < 0 or ny < 0 or nx >= W or ny >= H:
				continue
			var n := ny * W + nx
			if part[n] == 0 or _seen[n] == 1:
				continue
			if not _joined(p, part[n] - 1, holds):
				continue
			if _seen[n] == 2:
				kind = 2
				break
			_seen[n] = 1
			out.append(n)
		if kind == 0 and out.size() >= limit:
			kind = 1
	if kind > 0:
		for i in out:
			_seen[i] = 2
	return [kind, out]


## Surviving 4-neighbours of the holes inside box all reach each other without leaving it?
func _reconnects(box: Rect2i, holds: Array) -> bool:
	var edge := PackedInt32Array()
	for i in _holes:
		var x := i % W
		var y := i / W
		if not box.has_point(Vector2i(x, y)):
			continue
		for o in N4:
			var nx: int = x + o.x
			var ny: int = y + o.y
			if box.has_point(Vector2i(nx, ny)) and part[ny * W + nx] != 0:
				edge.append(ny * W + nx)
	if edge.size() < 2:
		return true
	_seen.fill(0)
	_flood(edge[0], holds, box)
	for i in edge:
		if not _seen[i]:
			return false
	return true


## Connected pixels from start (inside box, if there is one); crossing between parts only along intact skeleton
## joints. Goes by runs, the px of one part side by side in a row: px by px the biggest hulls take 35 ms.
func _flood(start: int, holds: Array, box := Rect2i()) -> PackedInt32Array:
	if not box.has_area():
		box = Rect2i(0, 0, W, H)
	var out := PackedInt32Array()
	var todo := PackedInt32Array([start])  # a px of every run found
	_seen[start] = 1
	while todo:
		var i := todo[-1]
		todo.remove_at(todo.size() - 1)
		var p := part[i]
		var y := i / W
		var left := y * W + box.position.x
		var right := left + box.size.x - 1
		var a := i
		while a > left and part[a - 1] == p and not _seen[a - 1]:
			a -= 1
			_seen[a] = 1
		var b := i
		while b < right and part[b + 1] == p and not _seen[b + 1]:
			b += 1
			_seen[b] = 1
		for j in range(a, b + 1):
			out.append(j)
		var beside: Array[Vector2i] = []  # what the run touches, from px x up to y: its ends, the rows over and under it
		if a > left:
			beside.append(Vector2i(a - 1, a))
		if b < right:
			beside.append(Vector2i(b + 1, b + 2))
		if y > box.position.y:
			beside.append(Vector2i(a - W, b + 1 - W))
		if y < box.end.y - 1:
			beside.append(Vector2i(a + W, b + 1 + W))
		for r in beside:
			var last := 0
			for j in range(r.x, r.y):
				var q := part[j]
				if q == last:  # the same run
					continue
				last = q
				if q != 0 and not _seen[j] and _joined(p - 1, q - 1, holds):
					_seen[j] = 1
					todo.append(j)
	return out


## Pixels of parts p and q hold on to each other: the same part, or a joint that holds.
func _joined(p: int, q: int, holds: Array) -> bool:
	return p == q or (skeleton[q] == p and holds[q]) or (skeleton[p] == q and holds[p])


## A piece that came off with an intact container in it turns into that container's load: emits
## `unloaded` and clears the piece. false = nothing worth keeping, it is debris.
func _unload(px: PackedInt32Array) -> bool:
	var good := false
	for p in skeleton.size():
		if cargo[p] == "":
			continue
		var n := 0
		var mid := Vector2.ZERO
		for i in px:
			if part[i] == p + 1:
				n += 1
				mid += Vector2(i % W, i / W)
		if n >= INTACT * total[p]:
			good = true
			unloaded.emit(cargo[p], to_global(mid / n + Vector2(0.5, 0.5) - Vector2(W, H) / 2.0))
	if good:
		for i in px:
			_clear(i % W, i / W)
	return good


## Cuts pixels out into a separate debris image and emits it.
func _drop(px: PackedInt32Array, push: float, throw := Vector2.ZERO, air := -1.0) -> void:
	var cut := _cut_out(px)
	var local: Vector2 = cut[1]
	if air >= 0.0:  # a tank fragment: thrown along `throw`
		fragment.emit(cut[0], to_global(local), throw + velocity, rotation, air)
		return
	var vel := local.rotated(rotation).normalized() * randf_range(0.5, 1.0) * push + velocity
	debris.emit(cut[0], to_global(local), vel, rotation)


## Takes pixels off the ship into an image of their own. Returns [image, its middle (local)].
func _cut_out(px: PackedInt32Array) -> Array:
	var lo := Vector2i(W, H)
	var hi := Vector2i(-1, -1)
	for i in px:
		var v := Vector2i(i % W, i / W)
		lo = lo.min(v)
		hi = hi.max(v)
	var size := hi - lo + Vector2i.ONE
	var chunk := Image.create(size.x, size.y, false, Image.FORMAT_RGBA8)
	for i in px:
		var x := i % W
		var y := i / W
		chunk.set_pixel(x - lo.x, y - lo.y, img.get_pixel(x, y))
		_clear(x, y)
	return [chunk, Vector2(lo) + Vector2(size) / 2.0 - Vector2(W, H) / 2.0]


## A tank just blew a crater of radius r at sprite pixel c: the hull around it, out to FRACTURE x r,
## shatters into chunks (wedges around the crater, split into an inner and an outer band, with
## wavy cracks). FLY_OFF of them are thrown clear through the air, the rest drop. Plates hold.
func _fracture(c: Vector2, r: float) -> void:
	var reach := r * FRACTURE
	var n := randi_range(5, 8)
	var a0 := randf() * TAU
	var buckets := {}
	for y in range(int(c.y - reach), int(c.y + reach) + 1):
		for x in range(int(c.x - reach), int(c.x + reach) + 1):
			var p := _part_at(x, y)
			if p < 0 or armor[p] > 0:
				continue
			var off := Vector2(x, y) - c
			var d := off.length()
			if d > reach * (0.85 + 0.15 * sin(off.angle() * 5.0 + a0)):  # ragged outer edge
				continue
			var a := fposmod(off.angle() - a0 + 0.3 * sin(d * 0.45 + a0), TAU)  # wavy cracks
			var key := int(a / TAU * n) * 2 + (1 if d > (r + reach) * 0.5 else 0)
			if not buckets.has(key):
				buckets[key] = []
			buckets[key].append(y * W + x)
	for key in buckets:
		var px := PackedInt32Array(buckets[key])
		if px.size() < 3:  # crumbs burn away
			for i in px:
				_clear(i % W, i / W)
			continue
		var mid := Vector2.ZERO
		for i in px:
			mid += Vector2(i % W, i / W)
		var dir := (mid / px.size() - c).normalized().rotated(rotation)
		if randf() < FLY_OFF:
			_drop(px, 0.0, dir * randf_range(160.0, 320.0), randf_range(0.3, 0.7))
		else:
			_drop(px, 0.0, dir * randf_range(25.0, 70.0), 0.0)


## Clears loose specks of a few pixels that only touch the ship diagonally (art leftovers);
## they would otherwise fall off as debris on the first hit. Bigger loose pieces are warned about, unless
## `all` (a body made from an image, such as a split asteroid): then every loose piece goes.
func _drop_specks(all := false) -> void:
	var holds := []
	holds.resize(skeleton.size())
	holds.fill(true)
	_seen.fill(0)
	if all:  # keep the biggest piece
		var pieces := []
		for i in W * H:
			if part[i] != 0 and not _seen[i]:
				pieces.append(_flood(i, holds))
		pieces.sort_custom(func(a, b): return a.size() > b.size())
		for k in range(1, pieces.size()):
			for j in pieces[k]:
				_clear(j % W, j / W)
		for p in skeleton.size():
			total[p] = count[p]
		return
	var core_piece := PackedInt32Array()
	for i in W * H:
		if part[i] == 1 and not _seen[i]:
			core_piece = _flood(i, holds)
			break
	for i in W * H:
		if part[i] == 0 or _seen[i]:
			continue
		var piece := _flood(i, holds)
		if piece.size() <= 6:
			for j in piece:
				_clear(j % W, j / W)
			for p in skeleton.size():
				total[p] = count[p]
		else:
			push_warning("%d px at %s are not attached to the ship" % [piece.size(), Vector2i(i % W, i / W)])


## Chars the hull in a band `band` px wide outside radius r around sprite pixel c (darker nearer the
## hole, stacking with earlier hits) and catches a few bare-metal glints on the torn rim.
func _scorch(c: Vector2, r: float, band := SCORCH) -> void:
	var reach := r + band
	for y in range(maxi(int(c.y - reach), 0), mini(int(c.y + reach) + 1, H)):  # most of what a hit costs: no calls it can do without
		for x in range(maxi(int(c.x - reach), 0), mini(int(c.x + reach) + 1, W)):
			var i := y * W + x
			if part[i] == 0:
				continue
			var d := Vector2(x, y).distance_to(c)
			if d > reach:
				continue
			burn[i] = minf(0.85, burn[i] + clampf(1.0 - (d - r) / band, 0.0, 1.0) * randf_range(0.25, 0.6))
			var was := img0.get_pixel(x, y)
			if d <= r + 1.0 and randf() < 0.12:
				img.set_pixel(x, y, was.lightened(0.35))  # torn edge catching the light
			else:
				img.set_pixel(x, y, was.lerp(Color(CHAR, was.a), burn[i]))


## n hits on pixel (x, y): plain hull goes at once, a plate pixel only once its hits run out
## (each dent scuffs it lighter).
func _damage(x: int, y: int, n: int) -> void:
	var p := _part_at(x, y)
	if p < 0:
		return
	var i := y * W + x
	if hp[i] > n:
		hp[i] -= n
		if armor[p] > 0:
			img.set_pixel(x, y, img0.get_pixel(x, y).lerp(PLATE_LIGHT, 0.5 * (1.0 - float(hp[i]) / armor[p])))
		else:  # tough hull
			_dent(x, y)
		return
	_clear(x, y)


## A hit that hull holds: it is blackened before it gives.
func _dent(x: int, y: int) -> void:
	img.set_pixel(x, y, img.get_pixel(x, y).lerp(Color(CHAR, img.get_pixel(x, y).a), 0.45))


func _clear(x: int, y: int) -> void:
	var p := _part_at(x, y)
	if p < 0:
		return
	part[y * W + x] = 0
	_mark_stale(x, y)
	_holes.append(y * W + x)
	count[p] -= 1
	img.set_pixel(x, y, Color.TRANSPARENT)


## Pixels lost since the ship was whole.
func missing() -> int:
	var n := 0
	for p in skeleton.size():
		n += total[p] - count[p]
	return n


## The same as a share of all it had, 0..1.
func share_lost() -> float:
	return float(missing()) / maxi(1, part0.size() - part0.count(0))


## Brings back up to n lost pixels, inward from the edges of the holes; a part that was torn off grows out
## of its joint again. A blown tank comes back empty. Returns how many it restored.
func regrow(n: int) -> int:
	var grown := 0
	while grown < n:
		var edge := []
		for i in part0.size():
			if part0[i] != 0 and part[i] == 0 and _touches(i):
				edge.append(i)
		if edge.is_empty():
			break
		edge.shuffle()
		for i in edge.slice(0, n - grown):
			_restore(i)
			grown += 1
	if grown == 0:
		return 0
	dirty = true
	if missing() == 0:
		smoke.clear()
		smoke_heat.clear()
	return grown


## Lost pixel i lies next to a surviving one it was joined to: same part, or parent and child.
func _touches(i: int) -> bool:
	var p := part0[i] - 1
	for o in N4:
		var q := _part_at(i % W + o.x, i / W + o.y)
		if q >= 0 and (q == p or skeleton[q] == p or skeleton[p] == q):
			return true
	return false


func _restore(i: int) -> void:
	var p := part0[i] - 1
	if count[p] == 0:
		grafted[p] = 1
	part[i] = part0[i]
	_mark_stale(i % W, i / W)
	count[p] += 1
	hp[i] = armor[p] if armor[p] > 0 else (hull if hull > 1 else 0)
	var x := i % W
	var y := i / W
	for dy in range(-SCORCH, SCORCH + 1):  # cleans the charred rim as well
		for dx in range(-SCORCH, SCORCH + 1):
			if _part_at(x + dx, y + dy) >= 0:
				burn[(y + dy) * W + x + dx] = 0.0
				img.set_pixel(x + dx, y + dy, img0.get_pixel(x + dx, y + dy))


func _part_at(x: int, y: int) -> int:
	if x < 0 or y < 0 or x >= W or y >= H:
		return -1
	return part[y * W + x] - 1


## Hand-drawn input: returns an error message, "" when fine.
func _load(def_path: String) -> String:
	var def = JSON.parse_string(FileAccess.get_file_as_string(def_path))
	if not def is Dictionary or not def.get("parts") is Array or def.parts.is_empty():
		return "not valid JSON or no \"parts\" list"
	var dir := def_path.get_base_dir()
	img = _image(dir, def.get("sprite", ""))
	var mask := _image(dir, def.get("mask", ""))
	if img == null or mask == null:
		return "sprite/mask not found (open the project in the Godot editor once so it imports new PNGs)"
	if mask.get_size() != img.get_size():
		return "mask is %s but sprite is %s" % [mask.get_size(), img.get_size()]
	if flipped:  # left for right: plates are styled after this, so their light still comes from the top left
		img.flip_x()
		mask.flip_x()
	W = img.get_width()
	H = img.get_height()

	var by_name := {}
	var by_color := {}
	for p in def.parts.size():
		var d = def.parts[p]
		if not d is Dictionary or not d.get("name") is String or not d.get("color") is String:
			return "part #%d needs \"name\" and \"color\"" % p
		by_name[d.name] = p
		by_color[d.color.trim_prefix("#").to_lower()] = p
	if by_name.size() > 255:
		return "too many parts (max 255)"
	for p in def.parts.size():
		var d: Dictionary = def.parts[p]
		var par: int = by_name.get(d.get("parent", ""), -1)
		if p == 0 and d.has("parent"):
			return "first part (\"%s\") is the core and must not have a parent" % d.name
		if p > 0 and par < 0:
			return "part \"%s\" needs a parent that exists" % d.name
		skeleton.append(par)
		lift.append(float(d.get("lift", 0.0)))
		thrust.append(float(d.get("thrust", 0.0)))
		explosive.append(int(d.get("explosive", 0)))
		_tank0.append(explosive[p] > 0)
		cargo.append(str(d.get("cargo", "")))
		var gl: Array = d.get("glass", [0, 0])
		glass.append(Vector2(-gl[0] if flipped else gl[0], gl[1]).normalized())
		if d.has("field"):
			emitter = p
			field_r = float(d.field)
		armor.append(clampi(int(d.get("armor", 0)), 0, 255))
		if armor[p] > 0 and (p == 0 or d.has("critical")):
			return "part \"%s\": the core and critical parts can't be armored" % d.name
		critical.append(float(d.get("critical", CORE_DEATH if p == 0 else 0.0)))
		_lift0 += lift[p]
		_thrust0 += thrust[p]

	part.resize(W * H)
	_seen.resize(W * H)
	count.resize(skeleton.size())
	centroid.resize(skeleton.size())
	for y in H:
		for x in W:
			if img.get_pixel(x, y).a < 0.5:
				img.set_pixel(x, y, Color.TRANSPARENT)  # no half-solid ghost pixels
				continue
			var key := mask.get_pixel(x, y).to_html(false)
			if mask.get_pixel(x, y).a < 0.5 or not by_color.has(key):
				return "pixel (%d, %d) is visible in the sprite but its mask colour #%s is not a part" % [x, y, key]
			var p: int = by_color[key]
			part[y * W + x] = p + 1
			count[p] += 1
			centroid[p] += Vector2(x, y)

	total = count.duplicate()
	joints = []
	for p in skeleton.size():
		if total[p] == 0:
			return "part \"%s\" has no pixels in the mask" % def.parts[p].name
		centroid[p] /= total[p]
		side.append(signf(centroid[p].x + 0.5 - W / 2.0))
		joints.append([])
	for i in W * H:
		var p := part[i] - 1
		if p > 0:
			for o in JOINT_REACH:
				if _part_at(i % W + o.x, i / W + o.y) == skeleton[p]:
					joints[p].append(i)
					break
	var s = def.get("spin", 0.0)
	spin = Vector2(s[0], s[1]) if s is Array and s.size() == 2 else Vector2.ONE * float(s)
	faces = bool(def.get("face", false))
	mirrors = bool(def.get("mirror", false))
	var f = def.get("front", [0, 1])
	front = Vector2(f[0], f[1]).normalized() if f is Array and f.size() == 2 else Vector2.DOWN
	if flipped:
		front.x = -front.x
	hp.resize(W * H)
	hull = clampi(int(def.get("hull", 1)), 1, MAX_HULL)
	if hull > 1:
		for i in W * H:
			hp[i] = hull if part[i] != 0 else 0  # plates overwrite theirs in _style_plates
	var plated := 0
	var solid := 0
	for p in skeleton.size():
		solid += total[p]
		if armor[p] > 0:
			plated += total[p]
	if plated > MAX_ARMOR * solid:  # a ship must stay killable
		return "%d%% of the ship is armored, max %d%%" % [100 * plated / solid, int(MAX_ARMOR * 100)]
	_find_lamps()
	_style_plates()
	for g in def.get("guns", []):
		var v := Vector2(W - 1 - g[0] if flipped else g[0], g[1])
		var p := _part_at(int(v.x), int(v.y))
		if p < 0:
			return "gun at %s is not on a part" % v
		guns.append(v)
		gun_px.append(_gun_solid(v))
	var h: Array = def.get("pivot", [W / 2.0, H / 2.0])
	pivot = Vector2(W - h[0] if flipped else h[0], h[1])
	if def.has("tail"):
		tail = Vector2(W - 1 - def.tail[0] if flipped else def.tail[0], def.tail[1])
		if _part_at(int(tail.x), int(tail.y)) < 0:
			return "tail at %s is not on a part" % tail
		tail_px = _gun_solid(tail)
	for q in def.get("props", []):
		props.append(Vector3(W - 1 - q[0] if flipped else q[0], q[1], q[2]))
	return ""


## A body of one part, the core, from the opaque pixels of an image: no guns, no lift, nothing critical.
func _from_image(image: Image) -> String:
	img = image.duplicate()
	img.convert(Image.FORMAT_RGBA8)
	W = img.get_width()
	H = img.get_height()
	skeleton.append(-1)
	for a in [lift, thrust]:
		a.append(0.0)
	explosive.append(0)
	_tank0.append(false)
	cargo.append("")
	armor.append(0)
	critical.append(0.0)
	part.resize(W * H)
	_seen.resize(W * H)
	hp.resize(W * H)
	count.resize(1)
	centroid.resize(1)
	for y in H:
		for x in W:
			if img.get_pixel(x, y).a < 0.5:
				img.set_pixel(x, y, Color.TRANSPARENT)
				continue
			part[y * W + x] = 1
			count[0] += 1
			centroid[0] += Vector2(x, y)
	if count[0] == 0:
		return "the image has no opaque pixels"
	total = count.duplicate()
	centroid[0] /= total[0]
	side.append(0.0)
	joints = [[]]
	return ""


## Marks the pixels painted in a glow colour, before plates are restyled. A light runs from the front of the ship to
## its rear, or round the middle of one that spins.
func _find_lamps() -> void:
	var glow := {}
	for c in LAMPS:
		glow[Color(c).to_rgba32()] = true
	var im: Image
	for y in H:
		for x in W:
			var p := part[y * W + x] - 1
			if p < 0 or armor[p] > 0 or not glow.has(img.get_pixel(x, y).to_rgba32()):
				continue
			if im == null:
				im = Image.create(W, H, false, Image.FORMAT_RGBA8)
			var at := Vector2(x + 0.5, y + 0.5) - Vector2(W, H) / 2.0
			var k := at.angle() / TAU if spin != Vector2.ZERO else -at.dot(front) / maxf(W, H)
			im.set_pixel(x, y, Color(1.0, fposmod(k, 1.0), 0.0))
	_lamps = ImageTexture.create_from_image(im) if im != null else null


## Plate look for armored pixels, so plates read as plates at a glance: a dark outline, a bright
## steel face (the sprite's shading remapped onto PLATE_DARK..PLATE_LIGHT), a highlight on the
## inner top/left rim and shade on the bottom/right, rivets along the rim. Also fills hp.
func _style_plates() -> void:
	var src: Image = img.duplicate()
	for y in H:
		for x in W:
			var p := _part_at(x, y)
			if p < 0 or armor[p] == 0:
				continue
			hp[y * W + x] = armor[p]
			var c: Color = src.get_pixel(x, y)
			var same := func(dx: int, dy: int) -> bool: return _part_at(x + dx, y + dy) == p
			var col := PLATE_DARK.lerp(PLATE_LIGHT, clampf(0.35 + c.get_luminance() * 0.9, 0.0, 1.0))
			if not (same.call(0, -1) and same.call(-1, 0) and same.call(0, 1) and same.call(1, 0)):
				col = Color(0.1, 0.11, 0.15)  # outline
			elif not same.call(0, -2) or not same.call(-2, 0):
				col = Color(0.95, 0.97, 1.0) if (x * 3 + y * 5) % 6 == 0 else col.lightened(0.35)  # lit rim, rivets
			elif not same.call(0, 2) or not same.call(2, 0):
				col = Color(0.95, 0.97, 1.0) if (x * 3 + y * 5) % 6 == 0 else col.darkened(0.3)  # shaded rim, rivets
			elif (x + y) % 4 == 0:
				col = col.darkened(0.1)  # faint diagonal rolling marks
			img.set_pixel(x, y, Color(col, c.a))


func _image(dir: String, file: String) -> Image:
	var path := file if file.contains("://") else dir.path_join(file)
	if file == "":
		return null
	var i: Image
	if ResourceLoader.exists(path):
		i = load(path).get_image().duplicate()  # another thread that reads it now gets the very same image, and both paint in theirs
	elif FileAccess.file_exists(path):  # not imported (e.g. written to user:// by a test): read the file
		i = Image.load_from_file(path)
	if i == null:
		return null
	if i.is_compressed():
		i.decompress()
	i.convert(Image.FORMAT_RGBA8)
	return i
