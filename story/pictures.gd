extends Node2D
## The pictures behind the talk (story.gd). Each is a shader for the place (story/<name>.gdshader) and, drawn over it here, the
## ships and wrecks, out of the game's own sprites. The player's ship is the real one, with every hole it has. In some pictures
## the shader draws a second time, only what stands in front of the wrecks.
## All of it is laid out on 480 x 270 px: a larger field shows more on every side.

const FRAME := Vector2(480, 270)
const FRONTS := ["town", "dusk", "moons", "wreck"]  # pictures with something in front
const ART := {"tower": "res://story/tower.png", "arch": "res://story/arch.png", "wing": "res://story/wing.png",
	"band_a": "res://story/band_a.png", "band_b": "res://story/band_b.png", "shard": "res://story/shard.png",
	"stone": "res://enemies/amethyst/stone_2.png", "shield": "res://story/shield.png", "blade": "res://enemies/cyclone/blade.png"}
enum {FAR, FAR_GLOW, NEAR, NEAR_GLOW}  # what is drawn, back to front; the front of the shader comes before NEAR
const AIRLESS := ["orbit", "gate"]  # nothing smokes there
const SMOKE := Color("2c2830")

var main: Node
var shown := ""  # the picture, "" = none: black
var told := 0.0  # 0..1: how much of its talk is over
var voice := 0.0  # 0..1: the Zenith speaks
var _t := 0.0  # s it has been up
var _back := ColorRect.new()
var _front := ColorRect.new()
var _layers: Array[Node2D] = []
var _art := {}
var _wreck: ImageTexture  # the flown ship, long after it went down


func _ready() -> void:
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	for r: ColorRect in [_back, _front]:
		r.material = ShaderMaterial.new()
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_back)
	for l in 4:
		var n := Node2D.new()
		n.material = add if l in [FAR_GLOW, NEAR_GLOW] else null
		n.draw.connect(_draw_layer.bind(l))
		_layers.append(n)
		if l == NEAR:
			add_child(_front)
		add_child(n)
	for n in ART:
		_art[n] = load(ART[n])


## The field it fills, px.
func fit(size: Vector2) -> void:
	for r: ColorRect in [_back, _front]:
		r.size = size
		r.material.set_shader_parameter("size", size)
	for n in _layers:
		n.position = ((size - FRAME) / 2.0).floor()


func put(picture: String) -> void:
	if picture == shown:
		return
	shown = picture
	_t = 0.0
	told = 0.0
	voice = 0.0
	visible = picture != ""
	if not visible:
		return
	for r: ColorRect in [_back, _front]:
		r.material.shader = load("res://story/%s.gdshader" % picture)
		r.material.set_shader_parameter("size", r.size)
	_front.material.set_shader_parameter("front", true)
	_front.visible = picture in FRONTS
	if picture == "wreck":
		_wreck = _rust(main.player.img0)
	run(0.0)


func run(delta: float) -> void:
	if not visible:
		return
	_t += delta
	for r: ColorRect in [_back, _front]:
		r.material.set_shader_parameter("time", _t)
		r.material.set_shader_parameter("told", told)
		r.material.set_shader_parameter("voice", voice)
	for n in _layers:
		n.queue_redraw()


func _draw_layer(l: int) -> void:
	if shown:
		call("_paint_" + shown, l)


func _paint_night(l: int) -> void:
	if l == FAR:
		_layers[l].draw_texture(_art.tower, Vector2(52, 21))
	_shade(l, Vector2(262, 188), 0.35)
	_ship(l, Vector2(254 + 10.0 * told, 166 - 12.0 * told), 0.5)


func _paint_star(l: int) -> void:
	if l == FAR:  # what is left of the ring that held it
		var y := 25.0 + 9.0 * told
		_mirrored(l, "arch", Vector2(51, y), 134.0)
	elif l == FAR_GLOW:
		for i in 3:
			_fire(l, Vector2(166 + 3 * i, 30 + 9.0 * told), 3.0, i)
	_shade(l, Vector2(330, 190), 0.4)
	_ship(l, Vector2(312 + 26.0 * told, 168 - 14.0 * told), 0.5, 0.16)


func _paint_town(l: int) -> void:
	var gloom := Color.WHITE.lerp(Color(0.5, 0.56, 0.78), smoothstep(0.42, 0.74, told))  # under the wing
	if l == FAR:  # pieces of the crystal, stuck in the ruins
		for q in [["shard", Vector2(150, 142), 0.42], ["stone", Vector2(392, 136), -0.36], ["shard", Vector2(60, 146), -0.7]]:
			_put(l, q[0], q[1], q[2], 1.0, Color.WHITE.lerp(gloom, 0.7))
			var foot: Vector2 = q[1] + Vector2(0, _art[q[0]].get_height() * 0.42).rotated(q[2])
			for x in range(-13, 14):  # the rubble they threw up
				var high := roundf((1.0 - x * x / 200.0) * 8.0 + 4.0 * _r(int(foot.x) + x))
				_layers[l].draw_rect(Rect2((foot + Vector2(x, 7 - high)).round(), Vector2(1, high)), Color("4d3f38").lerp(Color("76645a"), _r(x * 3 + 5)) * gloom)
	elif l == FAR_GLOW:
		for q in [[Vector2(150, 138), 16.0], [Vector2(392, 132), 26.0]]:
			_halo(l, q[0], q[1], Color(1.0, 0.35, 0.9, 0.2 + 0.08 * sin(_t * 2.0 + q[1])))
	_ship(l, Vector2(222 - 6.0 * told, 160 - 26.0 * told), 0.62, -0.08, 1.0, gloom)


func _paint_dusk(l: int) -> void:
	var fall := Vector2(352 + 6.0 * told, 62 + 34.0 * told + 3.0 * _t / (1.0 + 0.1 * _t))
	var turn := 0.35 + 0.05 * _t / (1.0 + 0.03 * _t)
	if l == FAR:
		_put(l, "wing", Vector2(82, 162), -1.15, 1.0, Color(0.75, 0.5, 0.55))  # one is down already
		for i in 22:  # the other trails its smoke
			var k := i / 22.0
			_puff(l, fall + Vector2(56, 20).rotated(turn) + Vector2(18.0 * k + 5.0 * sin(i * 2.1 + _t), -110.0 * k), 3.0 + 11.0 * k, Color(0.13, 0.07, 0.14, 0.75 * (1.0 - k)))
		_put(l, "wing", fall, turn, 1.0, Color(0.85, 0.62, 0.66))
	elif l == FAR_GLOW:
		for i in 9:
			_fire(l, fall + Vector2(62 - 14.0 * _r(i), -28 + i * 9.5).rotated(turn), 2.5 + 4.0 * _r(i + 20), i)
		_halo(l, fall + Vector2(56, 10).rotated(turn), 44.0, Color(1.0, 0.4, 0.12, 0.25))
	_ship(l, Vector2(204, 160 - 10.0 * told), 0.5)


func _paint_orbit(l: int) -> void:
	if l == NEAR:  # what is left of the knot
		_put(l, "band_a", Vector2(66 - 1.2 * _t, 58 + 0.5 * _t), 0.5 + 0.03 * _t)
		_put(l, "band_b", Vector2(424 + 0.9 * _t, 150 + 0.4 * _t), 2.1 - 0.04 * _t)
		_put(l, "band_b", Vector2(20 + 0.5 * _t, 158 - 0.7 * _t), 1.0 + 0.05 * _t, 1.0, Color(0.6, 0.6, 0.75))
	_ship(l, Vector2(236 + 14.0 * told, 128 - 10.0 * told), 0.55, 0.06)


func _paint_gate(l: int) -> void:
	if l == NEAR:  # what is left of the wall in front of it
		var at := [Vector2(-172, -44), Vector2(-150, 52), Vector2(-206, 14), Vector2(168, -34), Vector2(142, 66), Vector2(212, 30)]
		for i in at.size():
			_put(l, "shield", Vector2(240, 96) + at[i] * (1.0 + 0.012 * _t), i + _t * (0.12 + 0.05 * (i % 2)), 1.0, Color(0.75, 0.62, 0.85))
	_ship(l, Vector2(240, 166 - 52.0 * told), 0.62, 0.0, 1.0 - 0.55 * told, Color(0.78, 0.68, 0.88))


func _paint_moons(l: int) -> void:
	if l == FAR:
		_put(l, "blade", Vector2(92, 118), 0.32, 1.0, Color(0.85, 0.62, 0.62))
	_shade(l, Vector2(268, 190), 0.4)
	_ship(l, Vector2(262 + 8.0 * told, 158 - 8.0 * told), 0.5)


func _paint_wreck(l: int) -> void:
	var at := Vector2(190, 144)
	var landed := Vector2(356, 168)
	if l == FAR:
		_layers[l].draw_set_transform(at, 2.7)
		_layers[l].draw_texture(_wreck, Vector2(-32, -32))
		_layers[l].draw_set_transform(Vector2.ZERO)
	elif l == FAR_GLOW:  # the ship's light on it
		for i in 4:
			var w := (16.0 + 9.0 * i) * smoothstep(0.0, 1.2, _t)
			var warm := Color(1.0, 0.85, 0.6, 0.13)
			_layers[l].draw_polygon(PackedVector2Array([landed + Vector2(-30, -4), at + Vector2(-80, -w), at + Vector2(-80, w * 0.6)]),
				PackedColorArray([warm, Color(warm, 0.0), Color(warm, 0.0)]))
	elif l == NEAR:
		_lander(landed)
		var box := Vector2(238, 178)  # the recorder
		_layers[l].draw_rect(Rect2(box + Vector2(-7, 3), Vector2(16, 3)), Color(0.1, 0.03, 0.08, 0.5))
		_layers[l].draw_rect(Rect2(box + Vector2(-5, -4), Vector2(11, 8)), Color("3a1018"))
		_layers[l].draw_rect(Rect2(box + Vector2(-4, -3), Vector2(9, 6)), Color("ab2d3b"))
		_layers[l].draw_rect(Rect2(box + Vector2(-4, -3), Vector2(9, 1)), Color("ee8a74"))
		_layers[l].draw_rect(Rect2(box + Vector2(-3, -1), Vector2(4, 3)), Color("0d2016"))
		_layers[l].draw_line(box + Vector2(4.5, -4), box + Vector2(4.5, -12), Color("7a879d"), 1.0)
	elif l == NEAR_GLOW and fmod(_t, 1.0) < 0.55:
		_halo(l, Vector2(237, 178), 14.0, Color(0.35, 1.0, 0.4, 0.3))
		_layers[l].draw_rect(Rect2(235, 177, 4, 3), Color(0.5, 1.0, 0.45))


func _paint_heart(l: int) -> void:
	var into := told * told
	_ship(l, Vector2(240, 170).lerp(Vector2(240, 100), into), 0.62, 0.0, 1.0 - 0.7 * into, Color(0.8, 0.62, 0.6).lerp(Color(0.35, 0.2, 0.2), told))


## The ship on the ground, its nose to the left.
func _lander(at: Vector2) -> void:
	var p: Node2D = main.player
	var c := _layers[NEAR]
	for q in [[Vector2(3, 5), Color(0.08, 0.02, 0.08, 0.55)], [Vector2.ZERO, Color(0.82, 0.68, 0.78)]]:
		c.draw_set_transform_matrix(Transform2D(Vector2(0, -0.5), Vector2(1, 0), at + q[0]))
		c.draw_texture(p.tex, -Vector2(p.W, p.H) / 2.0, q[1])
	c.draw_set_transform_matrix(Transform2D.IDENTITY)


## The ship's picture as a wreck: holes eaten into it, burnt, its colours gone, sand in the seams.
func _rust(from: Image) -> ImageTexture:
	var im: Image = from.duplicate()
	var n := FastNoiseLite.new()
	n.seed = 4
	n.frequency = 0.11
	for y in im.get_height():
		for x in im.get_width():
			var c := im.get_pixel(x, y)
			if c.a == 0.0:
				continue
			var v := n.get_noise_2d(x, y)
			var fine := n.get_noise_2d(x * 5 + 90, y * 5)
			if v + fine * 0.35 > 0.4:
				im.set_pixel(x, y, Color(0, 0, 0, 0))
				continue
			var g := c.get_luminance()
			c = Color(g, g, g).lerp(c, 0.65).lerp(Color("5a2c33"), 0.3).darkened(0.2)
			if v + fine * 0.35 > 0.31:
				c = Color("1a0f18")  # charred round the holes
			elif fine > 0.42:
				c = Color("a85a60")
			im.set_pixel(x, y, c)
	return ImageTexture.create_from_image(im)


## What the player flies, from behind and above, its nose into the picture. flat: how low we look at it (1 = from right above),
## roll: rad to the right.
func _ship(l: int, at: Vector2, flat: float, roll := 0.0, size := 1.0, tint := Color.WHITE) -> void:
	if l != NEAR and l != NEAR_GLOW:
		return
	var p: Node2D = main.player
	at = (at + Vector2(1.5 * sin(_t * 0.7), 2.0 * sin(_t * 1.1))).round()
	roll += 0.05 * sin(_t * 0.6)
	var m := Transform2D(Vector2(cos(roll), sin(roll)) * size, Vector2(0, flat) * size, at)
	if l == NEAR:
		var lost: float = p.share_lost()
		if lost > 0.03 and shown not in AIRLESS:
			for i in 16:  # it trails smoke, toward us
				var k := fposmod(_t * 0.5 + i / 16.0, 1.0)
				_puff(l, at + Vector2(8.0 * _r(i) - 4.0 + 16.0 * k * k, 2.0 + 34.0 * k) * size, (2.0 + 8.0 * k) * size, Color(SMOKE, minf(0.6, 0.25 + lost) * (1.0 - k)))
		_layers[l].draw_set_transform_matrix(m)
		_layers[l].draw_texture(p.tex, -Vector2(p.W, p.H) / 2.0, tint)
		_layers[l].draw_set_transform_matrix(Transform2D.IDENTITY)
		return
	for q in p.exhausts():
		var e: Vector2 = (m * p.to_local(q[0])).floor()
		var far := (6.0 + 2.0 * (int(_t * 24.0) % 3)) * minf(q[1], 1.0) * size
		for y in int(far):  # a flame that thins out
			var k := y / far
			var w := 4.0 if k < 0.3 else 3.0 if k < 0.55 else 2.0 if k < 0.8 else 1.0
			_layers[l].draw_rect(Rect2(e + Vector2(-floorf(w / 2.0), y - 1), Vector2(w, 1)), Color(0.75, 0.95, 1.0).lerp(Color(0.1, 0.3, 0.9), minf(1.0, k * 1.3)))
		_halo(l, e, 10.0 * size, Color(0.2, 0.55, 1.0, 0.35))


## Its shadow on what is below.
func _shade(l: int, at: Vector2, dark: float) -> void:
	if l != FAR:
		return
	var p: Node2D = main.player
	_layers[l].draw_set_transform_matrix(Transform2D(Vector2(0.9, 0), Vector2(0, 0.2), at.round()))
	_layers[l].draw_texture(p.tex, -Vector2(p.W, p.H) / 2.0, Color(0, 0, 0, dark))
	_layers[l].draw_set_transform_matrix(Transform2D.IDENTITY)


func _put(l: int, what: String, at: Vector2, turn := 0.0, size := 1.0, tint := Color.WHITE) -> void:
	var tex: Texture2D = _art[what]
	_layers[l].draw_set_transform(at.round(), turn, Vector2(size, size))
	_layers[l].draw_texture(tex, -(tex.get_size() / 2.0).floor(), tint)
	_layers[l].draw_set_transform(Vector2.ZERO)


## A sprite standing in water whose surface is at y = sea, with its broken mirror image.
func _mirrored(l: int, what: String, at: Vector2, sea: float) -> void:
	var tex: Texture2D = _art[what]
	at = at.round()
	var size := tex.get_size()
	var out := minf(size.y, sea - at.y)
	_layers[l].draw_texture_rect_region(tex, Rect2(at, Vector2(size.x, out)), Rect2(Vector2.ZERO, Vector2(size.x, out)))
	for i in mini(int(out), 46):
		if (i + int(_t * 5.0)) % 3 != 0:
			var x := roundf(sin(i * 0.9 + _t * 3.0) * (1.0 + i * 0.08))
			_layers[l].draw_texture_rect_region(tex, Rect2(at.x + x, sea + i, size.x, 1), Rect2(0, out - 1 - i, size.x, 1), Color(0.7, 0.45, 0.4, 0.55 * (1.0 - i / 46.0)))


## Flames about 2 r wide at the foot, licking up.
func _fire(l: int, at: Vector2, r: float, i: int) -> void:
	for x in range(-int(r), int(r) + 1):  # columns of it, each as high as it flickers just now
		var k := absf(x) / (r + 1.0)
		var high := r * 3.4 * (1.0 - k * k) * (0.35 + 0.65 * _wave(x * 0.55 + i * 3.1, _t * 7.0))
		var foot := (at + Vector2(x + roundf(sin(_t * 3.0 + i)), 0)).floor()
		_layers[l].draw_rect(Rect2(foot - Vector2(0, high), Vector2(1, high)), Color(0.75, 0.2, 0.03))
		_layers[l].draw_rect(Rect2(foot - Vector2(0, high * 0.65), Vector2(1, high * 0.65)), Color(0.3, 0.3, 0.05))
		_layers[l].draw_rect(Rect2(foot - Vector2(0, high * 0.3), Vector2(1, high * 0.3)), Color(0.1, 0.35, 0.3))


func _puff(l: int, at: Vector2, r: float, col: Color) -> void:
	_layers[l].draw_circle(at.round(), roundf(r), col)


## A glow, strongest in its middle.
func _halo(l: int, at: Vector2, r: float, col: Color) -> void:
	var ring := PackedVector2Array()
	var fade := PackedColorArray()
	for i in 24:
		ring.append(at + Vector2.from_angle(i * TAU / 24.0) * r)
		fade.append(Color(col, 0.0))
	for i in 24:
		_layers[l].draw_polygon(PackedVector2Array([at, ring[i], ring[(i + 1) % 24]]), PackedColorArray([col, fade[i], fade[i]]))


## Smooth noise 0..1 of x that changes with t.
func _wave(x: float, t: float) -> float:
	return 0.5 + 0.25 * sin(x * 2.3 + t) + 0.25 * sin(x * 5.1 - t * 1.7 + 1.3)


## Always the same "random" number 0..1 for i.
func _r(i: int) -> float:
	return fposmod(sin(i * 127.1 + 3.7) * 43758.5453, 1.0)
