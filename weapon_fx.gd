extends RefCounted
## How the special weapons look: fire, lightning, the railgun's discharge, gravity wells, mines, the wire, novas
## and drones. Static functions drawing on an additive canvas (main.gd's fx layer; mine, post and drone are solid
## and go on the normal one); ci is untyped so that a recorder can stand in for it.
## The bending of the picture behind railgun shots and wells is distort.gdshader.

static var _puff: ImageTexture


## A soft-edged pixel disc, drawn scaled: far cheaper than draw_circle for hundreds of flames.
static func puff() -> ImageTexture:
	if _puff == null:
		var img := Image.create(9, 9, false, Image.FORMAT_RGBA8)
		for y in 9:
			for x in 9:
				var d := Vector2(x - 4, y - 4).length()
				img.set_pixel(x, y, Color(1, 1, 1, 1.0 if d < 3.2 else (0.5 if d < 4.4 else 0.0)))
		_puff = ImageTexture.create_from_image(img)
	return _puff


## flames: {pos, vel, t, life, size}. White-hot when young, then yellow, orange and a thin dark red.
static func flames(ci, list: Array) -> void:
	for f in list:
		var u: float = f.t / f.life
		var col := Color(1.0, 0.4, 0.1).lerp(Color(0.5, 0.08, 0.05), (u - 0.66) * 3.0)
		if u < 0.33:
			col = Color(1.0, 0.95, 0.75).lerp(Color(1.0, 0.75, 0.25), u * 3.0)
		elif u < 0.66:
			col = Color(1.0, 0.75, 0.25).lerp(Color(1.0, 0.4, 0.1), (u - 0.33) * 3.0)
		col.a = 0.38 * (1.1 - u)
		var r: float = 1.2 + f.size * u
		ci.draw_texture_rect(puff(), Rect2(f.pos - Vector2(r, r), Vector2(r, r) * 2.0), false, col)


## Jagged lightning from a to b: wide halo, coloured sheath, white core, side branches, and a claw of small
## forks where it strikes. The same s gives the same bolt, so it can stand still for a few frames.
static func bolt(ci, a: Vector2, b: Vector2, col: Color, s: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = s
	var pts := _jag(rng, a, b, 6.0)
	_strand(ci, pts, col, 1.0)
	for i in int(a.distance_to(b) / 55.0):  # branches leave the bolt at an angle and die out
		var from := pts[rng.randi_range(1, pts.size() - 2)]
		var dir := (b - a).normalized().rotated(rng.randf_range(0.4, 1.0) * (1 if rng.randf() < 0.5 else -1))
		_strand(ci, _jag(rng, from, from + dir * rng.randf_range(12.0, 30.0), 4.0), col, 0.45)
	for i in 5:
		var tip := b + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(6.0, 13.0)
		_strand(ci, _jag(rng, b, tip, 3.0), col, 0.7)
	for q in [[a, 5.0], [b, 4.0]]:
		ci.draw_circle(q[0], q[1] * 2.2, Color(col, 0.18))
		ci.draw_circle(q[0], q[1], Color(col, 0.6))
		ci.draw_circle(q[0], q[1] * 0.5, Color.WHITE)


static func _jag(rng: RandomNumberGenerator, a: Vector2, b: Vector2, jag: float) -> PackedVector2Array:
	var n := maxi(3, int(a.distance_to(b) / 7.0))
	var side := (b - a).normalized().orthogonal()
	var pts := PackedVector2Array([a])
	for i in range(1, n):
		pts.append(a.lerp(b, float(i) / n) + side * rng.randf_range(-jag, jag))
	pts.append(b)
	return pts


static func _strand(ci, pts: PackedVector2Array, col: Color, k: float) -> void:
	ci.draw_polyline(pts, Color(col, 0.13 * k), 9.0)
	ci.draw_polyline(pts, Color(col, 0.5 * k), 3.0)
	ci.draw_polyline(pts, Color(1, 1, 1, 0.95 * k), 1.0)


## Railgun: what a slug leaves behind on its way from a to z. u: 0 = just fired, 1 = gone. A core that fades
## fast, two strands winding round it that unwind outward, and shock rings.
static func rail(ci, a: Vector2, z: Vector2, u: float, col: Color) -> void:
	var k := 1.0 - u
	var along := z - a
	var length := along.length()
	if length < 2.0:
		return
	var dir := along / length
	var side := dir.orthogonal()
	ci.draw_line(a, z, Color(col, 0.28 * k), 18.0 * k + 2.0)
	ci.draw_line(a, z, Color(col, 0.95 * k), 6.0 * k + 1.0)
	ci.draw_line(a, z, Color(1, 1, 1, maxf(0.0, 0.8 - u * 4.0)), 2.0)
	for strand in 2:
		var pts := PackedVector2Array()
		for i in int(length / 4.0) + 1:
			var at := i * 4.0
			var swing := sin(at * 0.13 + u * 9.0 + strand * PI) * (4.0 + 9.0 * u) * minf(1.0, at / 24.0)
			pts.append(a + dir * at + side * swing)
		if pts.size() > 1:
			ci.draw_polyline(pts, Color(col.lightened(0.2 * strand), 0.9 * k), 2.0)
	var d := 30.0
	while d < length:  # seen edge-on: flat ellipses across the path
		var ring := PackedVector2Array()
		for i in 13:
			var q := Vector2.from_angle(i * TAU / 12)
			ring.append(a + dir * (d + q.x * (2.0 + 3.0 * u)) + side * q.y * (5.0 + 14.0 * u))
		ci.draw_polyline(ring, Color(col.lightened(0.25), 0.7 * k), 1.0)
		d += 58.0


## Charging: motes rush into a growing ball that flickers once it is full. c: 0 to 1.
static func charge(ci, at: Vector2, c: float, col: Color, time: float) -> void:
	for i in 10:
		var u := fposmod(time * 2.2 + i * 0.37, 1.0)
		var q := Vector2.from_angle(i * 2.4 + time) * (1.0 - u) * (14.0 + 14.0 * c)
		ci.draw_line(at + q, at + q * 1.25, Color(col.lightened(0.3), u * c), 1.0)
	var flick := 1.5 * sin(time * 60.0) if c >= 1.0 else 0.0
	ci.draw_circle(at, 5.0 + 7.0 * c + flick, Color(col, 0.2))
	ci.draw_circle(at, 2.0 + 4.0 * c + flick * 0.5, Color(col, 0.6))
	ci.draw_circle(at, 1.0 + 2.0 * c, Color.WHITE)


## Wormhole of radius r; k: how far it is open, 0 to 1. Spiral arms turning into a bright rim round the black
## throat (distort.gdshader blacks it out), matter streaking in, rings closing in on it. rim > 0: the mirror's
## radius, with the shots it has eaten circling inside.
static func well(ci, p: Vector2, r: float, k: float, col: Color, time: float, rim := 0.0, eaten := 0) -> void:
	r *= k
	if r < 3.0:
		return
	var hot := col.lightened(0.55)
	ci.draw_circle(p, r * 1.05, Color(col, 0.12))
	ci.draw_circle(p, r * 0.62, Color(col, 0.16))
	for i in 3:
		var u := fposmod(time * 0.8 + i / 3.0, 1.0)
		ci.draw_arc(p, r * (1.65 - 1.2 * u), 0, TAU, 40, Color(col, 1.4 * u * (1.0 - u)), 1.0)
	for arm in 6:
		var pts := PackedVector2Array()
		var cols := PackedColorArray()
		var c: Color = [col, hot, Color("4d6bff")][arm % 3]
		for i in 24:
			var f := i / 23.0
			var d := r * lerpf(1.15, 0.27, f)
			pts.append(p + Vector2.from_angle(arm * TAU / 6 + time * 3.2 + 3.2 * log(r * 1.15 / d)) * d)
			cols.append(Color(c, 0.9 * pow(f, 1.3) + 0.08))
		ci.draw_polyline_colors(pts, cols, 4.0 if arm % 3 == 0 else 2.0)
	for i in 34:  # matter falling in, faster the closer it gets
		var u := fposmod(time * (0.5 + 0.35 * fposmod(i * 0.618, 1.0)) + i * 0.377, 1.0)
		var ang := i * 2.4 + time * 0.8 + 3.5 * u * u
		var d := r * (0.3 + 1.5 * pow(1.0 - u, 0.8))
		ci.draw_line(p + Vector2.from_angle(ang - 0.1 - 0.25 * u) * d * 1.08, p + Vector2.from_angle(ang) * d,
			Color(hot, 0.15 + 0.75 * u), 1.0)
	for i in 28:  # the rim: one side outshines the other, and that side turns
		var ang := i * TAU / 28
		var lit := 0.5 + 0.5 * sin(ang - time * 5.0)
		var q1 := p + Vector2.from_angle(ang) * r * 0.29
		var q2 := p + Vector2.from_angle(ang + TAU / 28) * r * 0.29
		ci.draw_line(q1, q2, Color(col, 0.5 + 0.4 * lit), 4.0)
		ci.draw_line(q1, q2, Color(1, 1, 1, 0.25 + 0.75 * lit), 1.5)
	if rim > 0.0:
		for i in 6:  # glass shards of a turning mirror
			var ang := i * TAU / 6 - time * 1.1
			ci.draw_arc(p, rim * k, ang, ang + 0.8, 10, Color(0.85, 0.9, 1.0, 0.8), 2.0)
			ci.draw_arc(p, rim * k - 4.0, ang + 0.15, ang + 0.65, 8, Color(hot, 0.4), 1.0)
		for i in mini(eaten, 16):
			var q := p + Vector2.from_angle(i * 2.4 + time * 6.0) * rim * k * (0.55 + 0.06 * (i % 5))
			ci.draw_circle(q, 3.0, Color(1.0, 0.3, 0.4, 0.4))
			ci.draw_circle(q, 1.2, Color(1.0, 0.75, 0.75))


## Mine: a dark ball with eight spikes.
static func mine(ci, p: Vector2) -> void:
	for i in 8:
		ci.draw_line(p, p + Vector2.from_angle(i * TAU / 8) * 6.0, Color("94b0c2"), 1.0)
	ci.draw_circle(p, 4.0, Color("1a1c2c"))
	ci.draw_circle(p, 3.0, Color("566c86"))


## Its light: dim until armed, then blinking inside a ring; fast once it is latched onto a hull.
static func mine_light(ci, p: Vector2, col: Color, time: float, armed: bool, latched: bool) -> void:
	var on := fmod(time, 0.16 if latched else 0.8) < (0.08 if latched else 0.4)
	ci.draw_circle(p, 1.5, Color(col.lightened(0.3), 1.0 if on else 0.35))
	if armed or latched:
		ci.draw_circle(p, 6.0, Color(col, 0.3 if on else 0.1))
		ci.draw_arc(p, 14.0, 0, TAU, 24, Color(col, 0.4 if on else 0.2), 1.0)


static func post(ci, p: Vector2, col: Color) -> void:
	ci.draw_circle(p, 4.0, Color("1a1c2c"))
	ci.draw_circle(p, 3.0, Color("94b0c2"))
	ci.draw_circle(p, 1.5, col)


## The wire from a to b: a white line in a humming glow, with glints running along it. k: fades as it ends.
static func wire(ci, a: Vector2, b: Vector2, col: Color, time: float, k: float) -> void:
	ci.draw_line(a, b, Color(col, (0.16 + 0.05 * sin(time * 40.0)) * k), 7.0)
	ci.draw_line(a, b, Color(col, 0.5 * k), 3.0)
	ci.draw_line(a, b, Color(1, 1, 1, 0.9 * k), 1.0)
	for i in 3:
		ci.draw_circle(a.lerp(b, fposmod(time * 1.4 + i / 3.0, 1.0)), 2.0, Color(1, 1, 1, 0.7 * k))


## Nova ring at radius r; u: 0 = just fired, 1 = gone. mirror: a second, purple ring that turns shots back.
static func nova(ci, p: Vector2, r: float, u: float, col: Color, mirror: bool) -> void:
	var k := 1.0 - u
	ci.draw_circle(p, r, Color(col, 0.1 * k))
	ci.draw_arc(p, r, 0, TAU, 64, Color(col, 0.35 * k), 8.0)
	ci.draw_arc(p, r, 0, TAU, 64, Color(1, 1, 1, 0.95 * k), 2.0)
	ci.draw_arc(p, r * 0.92, 0, TAU, 64, Color(col, 0.6 * k), 2.0)
	ci.draw_arc(p, r * 0.8, 0, TAU, 64, Color(col, 0.3 * k), 3.0)
	if mirror:
		ci.draw_arc(p, r * 0.68, 0, TAU, 48, Color(Color("b55cff"), 0.9 * k), 2.0)


## Drone: a small dart pointing along dir.
static func drone(ci, p: Vector2, dir: Vector2) -> void:
	var s := dir.orthogonal()
	ci.draw_colored_polygon(PackedVector2Array([p + dir * 8.0, p + s * 7.0 - dir * 5.0, p - dir * 2.0, p - s * 7.0 - dir * 5.0]), Color("1a1c2c"))
	ci.draw_colored_polygon(PackedVector2Array([p + dir * 6.0, p + s * 5.0 - dir * 4.0, p - dir * 1.0, p - s * 5.0 - dir * 4.0]), Color("94b0c2"))
	ci.draw_circle(p, 1.5, Color("73eff7"))
