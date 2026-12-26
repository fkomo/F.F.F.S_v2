extends "res://destructible.gd"
## An asteroid in the space stage: a lumpy rock made of pixels like a ship (destructible.gd, built from an
## image: one part, a little tougher than plain hull). It drifts at a constant speed and turns slowly.
## Shots from both sides chip it, so it is cover until it is shot away; ships that touch it grind pixels
## off it and lose their own (main._move_rocks). Worn below SPLIT of its pixels it splits into 2 or 3
## smaller rocks that fly apart (`broke`, one per piece; main makes the small ones debris). Not a kill:
## no crate, no wave count; main gives a little scrap for big pieces.

signal broke(img: Image, pos: Vector2, vel: Vector2, rot: float)

const SPLIT := 0.55  # splits once less than this share of its pixels is left
const MIN_PX := 90  # a piece smaller than this is no rock, just debris
const SCRAP_PX := 400  # a piece this big breaking off leaves scrap
const TOUGH := 2  # hits per pixel
const COLORS := [Color("2e2725"), Color("4a403b"), Color("685b52"), Color("8a7c70")]  # dark to lit

var turn := 0.0  # rad/s
var big := false  # spawned whole (not a piece of another)
var _seen_screen := false


func _init(image: Image) -> void:
	super("", image)
	hull = TOUGH
	for i in W * H:
		hp[i] = TOUGH if part[i] != 0 else 0
	turn = randf_range(-0.5, 0.5)


## A fresh rock of about radius r px: a lumpy outline, four dithered tones lit from the top-left, a few craters.
static func image(r: float) -> Image:
	var n := int(ceil(r * 1.35)) * 2 + 2
	var im := Image.create(n, n, false, Image.FORMAT_RGBA8)
	var c := Vector2(n, n) / 2.0
	var ph := [randf() * TAU, randf() * TAU, randf() * TAU]
	var craters := []
	for i in randi_range(2, 5):
		craters.append([c + Vector2.from_angle(randf() * TAU) * randf() * r * 0.6, randf_range(2.0, r * 0.3)])
	for y in n:
		for x in n:
			var d := Vector2(x + 0.5, y + 0.5) - c
			var a := d.angle()
			var edge := r * (1.0 + 0.14 * sin(a * 2.0 + ph[0]) + 0.09 * sin(a * 3.0 + ph[1]) + 0.05 * sin(a * 7.0 + ph[2]))
			if d.length() > edge:
				continue
			var lit := clampf(0.55 - d.dot(Vector2(0.7, 0.7)) / edge * 0.55 + randf_range(-0.08, 0.08), 0.0, 0.999)
			for cr in craters:
				var q: Vector2 = Vector2(x + 0.5, y + 0.5) - cr[0]
				if q.length() < cr[1]:  # a bowl: its far (lower-right) wall catches the light
					lit = clampf(0.35 + q.dot(Vector2(0.7, 0.7)) / cr[1] * 0.35, 0.0, 0.999)
			var t := clampi(int(lit * 4.0 + (0.25 if (x + y) % 2 == 0 else -0.25)), 0, 3)
			if d.length() > edge - 1.0:
				t = maxi(t - 1, 0)  # darker rim
			im.set_pixel(x, y, COLORS[t])
	return im


func _tick(delta: float) -> void:
	position += velocity * delta
	rotation += turn * delta
	if count[0] < SPLIT * total[0] and not is_queued_for_deletion():
		_split()
		return
	var view := get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)
	var inside := Rect2(Vector2(-W, -H), view + Vector2(W, H) * 2.0).has_point(position)
	_seen_screen = _seen_screen or inside
	if _seen_screen and not inside:
		queue_free()


## Splits what is left into 2 or 3 pieces around random seeds, thrown apart from the middle.
func _split() -> void:
	var px := PackedInt32Array()
	for i in W * H:
		if part[i] != 0:
			px.append(i)
	if px.is_empty():  # wiped out whole
		queue_free()
		return
	var seeds := []
	for k in (2 if px.size() < 700 else 3):
		var i: int = px[randi() % px.size()]
		seeds.append(Vector2(i % W, i / W))
	var groups := []
	for k in seeds.size():
		groups.append(PackedInt32Array())
	for i in px:
		var v := Vector2(i % W, i / W)
		var best := 0
		for k in seeds.size():
			if v.distance_squared_to(seeds[k]) < v.distance_squared_to(seeds[best]):
				best = k
		groups[best].append(i)
	var mid := Vector2(W, H) / 2.0
	for g in groups:
		if g.is_empty():
			continue
		var lo := Vector2i(W, H)
		var hi := Vector2i(-1, -1)
		for i in g:
			lo = lo.min(Vector2i(i % W, i / W))
			hi = hi.max(Vector2i(i % W, i / W))
		var piece := Image.create(hi.x - lo.x + 1, hi.y - lo.y + 1, false, Image.FORMAT_RGBA8)
		for i in g:
			piece.set_pixel(i % W - lo.x, i / W - lo.y, img.get_pixel(i % W, i / W))
		var local := Vector2(lo) + Vector2(piece.get_size()) / 2.0 - mid
		var out := local.rotated(rotation).normalized() if local.length() > 0.1 else Vector2.from_angle(randf() * TAU)
		broke.emit(piece, to_global(local), velocity + out * randf_range(20.0, 45.0), rotation)
	queue_free()
