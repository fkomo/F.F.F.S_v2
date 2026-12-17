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
## - an explosive part blows a crater of its radius the first time it is hit
## - it blows apart when < CORE_DEATH of the core is left, or when any part marked
##   "critical": f (cockpit, pilot...) has less than f of its pixels left
## - a gun stops firing once over half of the pixels around its muzzle are destroyed
##   (shot away, or gone with its part)
## - bodies that touch grind each other: overlapping pixels are destroyed on both (collide())
##
## flight() sums the surviving lift/thrust of parts for the subclass to fly with.

signal debris(img: Image, pos: Vector2, vel: Vector2, rot: float)
signal exploded(pos: Vector2, radius: float)
signal destroyed(pos: Vector2)  # blown apart or crashed

const JOINT_BREAK := 0.3
const SHADOW := Vector2(8, 14)
const CORE_DEATH := 0.45
const N4 := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
const JOINT_REACH := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
	Vector2i(2, 0), Vector2i(-2, 0), Vector2i(0, 2), Vector2i(0, -2)]

var load_error := ""
var W := 0
var H := 0
var img: Image
var tex: ImageTexture
var part := PackedByteArray()  # per pixel: 0 = empty, else part index + 1
var skeleton := PackedInt32Array()  # per part: parent part index, -1 for the core
var count := PackedInt32Array()  # alive pixels per part
var total := PackedInt32Array()  # original pixels per part
var lift := PackedFloat32Array()
var thrust := PackedFloat32Array()
var explosive := PackedInt32Array()  # explosion radius in px, 0 = not explosive / already blown
var critical := PackedFloat32Array()  # per part: dies below this fraction left, 0 = not critical
var side := PackedFloat32Array()  # -1 left of centre, +1 right
var centroid := PackedVector2Array()
var joints := []  # per part: Array of pixel indices touching the parent
var dirty := false
var intangible := false  # bullets pass (e.g. falling below them)
var velocity := Vector2.ZERO  # debris inherits it
var guns := PackedVector2Array()  # sprite pixel positions
var gun_px := PackedInt32Array()  # solid pixels around each muzzle at load
var _lift0 := 0.0
var _thrust0 := 0.0
var _seen := PackedByteArray()


func _init(def_path: String) -> void:
	load_error = _load(def_path)
	if load_error:
		push_error("%s: %s" % [def_path, load_error])
		W = 0
		H = 0
		return
	tex = ImageTexture.create_from_image(img)
	texture = tex
	var shadow := Sprite2D.new()  # on the ground below; shares the texture so damage shows in it
	shadow.texture = tex
	shadow.position = SHADOW
	shadow.modulate = Color(0, 0, 0, 0.35)
	shadow.show_behind_parent = true
	add_child(shadow)


func _ready() -> void:
	if load_error:
		queue_free()


func _process(delta: float) -> void:
	if dirty:
		dirty = false
		resolve()
		tex.update(img)
	_tick(delta)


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


## World positions of guns that still work.
func gun_positions() -> PackedVector2Array:
	var out := PackedVector2Array()
	for g in guns.size():
		if _gun_solid(guns[g]) * 2 > gun_px[g]:
			out.append(to_global(guns[g] + Vector2(0.5, 0.5) - Vector2(W, H) / 2.0))
	return out


## Solid pixels in the 3x3 around a muzzle.
func _gun_solid(v: Vector2) -> int:
	var n := 0
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			if _part_at(int(v.x) + dx, int(v.y) + dy) >= 0:
				n += 1
	return n


## Pixel-perfect contact with another body: every pixel of ours that lands on a solid pixel of
## `o` destroys that pixel, and ours too unless protect_self (the player's shield is up).
## Returns [overlapping pixel count, their mean global position].
func collide(o: Node2D, protect_self := false) -> Array:
	var xf: Transform2D = o.get_global_transform().affine_inverse() * get_global_transform()
	var half := Vector2(W, H) / 2.0
	var ohalf := Vector2(o.W, o.H) / 2.0
	var n := 0
	var sum := Vector2.ZERO
	for i in W * H:
		if part[i] == 0:
			continue
		var lp := Vector2(i % W, i / W) + Vector2(0.5, 0.5) - half
		var q: Vector2 = xf * lp + ohalf
		if o._part_at(int(floor(q.x)), int(floor(q.y))) < 0:
			continue
		o._clear(int(floor(q.x)), int(floor(q.y)))
		if not protect_self:
			_clear(i % W, i / W)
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
	_clear(x, y)
	for dy in range(-crater, crater + 1):
		for dx in range(-crater, crater + 1):
			if dx * dx + dy * dy <= crater * crater and randf() < 0.6:
				_clear(x + dx, y + dy)
	dirty = true
	return true


## Colour of the solid pixel at a local position (transparent if none), for hit effects.
func color_at(local: Vector2) -> Color:
	var x := int(floor(local.x + W / 2.0))
	var y := int(floor(local.y + H / 2.0))
	return img.get_pixel(x, y) if _part_at(x, y) >= 0 else Color.TRANSPARENT


## Explosion centred on a local position (rockets). Tank / joint / core rules apply on resolve.
func blast(local: Vector2, radius: int) -> void:
	_explode(local + Vector2(W, H) / 2.0, radius)
	dirty = true


## 1 = intact, 0 = dead: how far the most damaged critical part (core included) is from its limit.
func integrity() -> float:
	var k := 1.0
	for p in skeleton.size():
		if critical[p] > 0.0:
			k = minf(k, (float(count[p]) / total[p] - critical[p]) / (1.0 - critical[p]))
	return maxf(k, 0.0)


## Recomputes structure after damage: tank blasts, severed pieces drop, or the whole thing blows up.
## shortcut: full-grid flood fill per damaged frame (~10k px in GDScript); move to C#/GDExtension or
## per-part dirty regions if many big enemies get hit at once.
func resolve() -> void:
	for p in skeleton.size():
		if explosive[p] > 0 and count[p] < total[p]:
			_explode(centroid[p], explosive[p])
			explosive[p] = 0

	var dying := integrity() <= 0.0
	var holds := []
	for p in skeleton.size():
		var alive := 0
		for i in joints[p]:
			if part[i] != 0:
				alive += 1
		holds.append(not dying and (p == 0 or alive >= JOINT_BREAK * joints[p].size()))

	_seen.fill(0)
	var pieces := []
	var best := -1
	var best_core := 0
	for i in W * H:
		if part[i] == 0 or _seen[i]:
			continue
		var piece := _flood(i, holds)
		var core := 0
		for j in piece:
			if part[j] == 1:
				core += 1
		if core > best_core:
			best_core = core
			best = pieces.size()
		pieces.append(piece)

	for k in pieces.size():
		if dying or k != best:
			_drop(pieces[k], 90.0 if dying else 40.0)
	if dying:
		exploded.emit(global_position, 20.0)
		destroyed.emit(global_position)
		queue_free()


func _explode(c: Vector2, r: int) -> void:
	for y in range(int(c.y) - r, int(c.y) + r + 1):
		for x in range(int(c.x) - r, int(c.x) + r + 1):
			if Vector2(x, y).distance_to(c) <= r * randf_range(0.75, 1.0):  # ragged edge
				_clear(x, y)
	exploded.emit(to_global(c - Vector2(W, H) / 2.0), float(r))


## Connected pixels from start; crossing between parts only along intact skeleton joints.
func _flood(start: int, holds: Array) -> PackedInt32Array:
	var out := PackedInt32Array([start])
	_seen[start] = 1
	var k := 0
	while k < out.size():
		var i := out[k]
		k += 1
		var p := part[i] - 1
		var x := i % W
		var y := i / W
		for o in N4:
			var nx: int = x + o.x
			var ny: int = y + o.y
			if nx < 0 or ny < 0 or nx >= W or ny >= H:
				continue
			var n := ny * W + nx
			if _seen[n] or part[n] == 0:
				continue
			var q := part[n] - 1
			if q != p and not ((skeleton[q] == p and holds[q]) or (skeleton[p] == q and holds[p])):
				continue
			_seen[n] = 1
			out.append(n)
	return out


## Cuts pixels out into a separate debris image and emits it.
func _drop(px: PackedInt32Array, power: float) -> void:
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
	var local := Vector2(lo) + Vector2(size) / 2.0 - Vector2(W, H) / 2.0
	var vel := local.rotated(rotation).normalized() * randf_range(0.5, 1.0) * power + velocity
	debris.emit(chunk, to_global(local), vel, rotation)


func _clear(x: int, y: int) -> void:
	var p := _part_at(x, y)
	if p < 0:
		return
	part[y * W + x] = 0
	count[p] -= 1
	img.set_pixel(x, y, Color.TRANSPARENT)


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
	for g in def.get("guns", []):
		var v := Vector2(g[0], g[1])
		var p := _part_at(int(v.x), int(v.y))
		if p < 0:
			return "gun at %s is not on a part" % v
		guns.append(v)
		gun_px.append(_gun_solid(v))
	return ""


func _image(dir: String, file: String) -> Image:
	var path := file if file.contains("://") else dir.path_join(file)
	if file == "" or not ResourceLoader.exists(path):
		return null
	var i: Image = load(path).get_image()
	if i.is_compressed():
		i.decompress()
	i.convert(Image.FORMAT_RGBA8)
	return i
