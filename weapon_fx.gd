extends RefCounted
## How the special weapons look: fire, lightning, the railgun's discharge, gravity wells, mines, novas, drones,
## enemy shots, the light on fuel tanks and shield bearers' links. Static functions drawing on an additive canvas (main.gd's fx
## layer; mine, drone and enemy_shot are solid and go on the normal one); ci is untyped so that a recorder can stand in for it.
## The bending of the picture behind railgun shots, wells and novas is distort.gdshader.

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


## Enemy shot: a solid ball with a dark rim, so it stands out on bright ground too, where light alone washes out.
static func enemy_shot(ci, p: Vector2, col: Color) -> void:
	ci.draw_circle(p, 4.0, Color("1a1c2c"))
	ci.draw_circle(p, 3.0, col)


## ... and its light on top: tail, halo and a white-hot core.
static func enemy_shot_glow(ci, p: Vector2, vel: Vector2, col: Color) -> void:
	ci.draw_line(p - vel * 0.05, p, Color(col, 0.45), 3.0)
	ci.draw_circle(p, 6.0, Color(col, 0.25))
	ci.draw_circle(p, 1.5, Color.WHITE)


## A gun about to fire: a point of light swelling at its muzzle. k: 0..1.
static func warm_up(ci, p: Vector2, k: float, col: Color) -> void:
	ci.draw_circle(p, 2.0 + 5.0 * k, Color(col, 0.35 * k))
	ci.draw_circle(p, 0.5 + 1.8 * k, Color(col.lightened(0.6), k))


## A gun that was swapped for another weapon (enemy.REFITS): a steady light in its colour, brighter before it fires.
static func refit(ci, p: Vector2, col: Color, k: float, time: float) -> void:
	var r := 5.0 + sin(time * 5.0) + 6.0 * k
	ci.draw_circle(p, r, Color(col, 0.22 + 0.25 * k))
	ci.draw_circle(p, r * 0.5, Color(col, 0.35 + 0.3 * k))


## A mortar's shell on its way from a gun to its mark, k: 0..1. It is biggest at the top of its arc.
static func shell(ci, from: Vector2, to: Vector2, k: float, col: Color) -> void:
	var p := from.lerp(to, k)
	var h := sin(k * PI)
	ci.draw_line(p - (to - from) * 0.05, p, Color(col, 0.4), 2.0 + 2.0 * h)
	ci.draw_circle(p, 3.0 + 4.0 * h, Color(col, 0.35))
	ci.draw_circle(p, 1.5 + 2.0 * h, Color(col.lightened(0.6), 0.95))


## The Maw's beam: while it aims (on = false) a thin blinking line, brighter as k nears 1; then the burning thing.
static func maw_beam(ci, a: Vector2, b: Vector2, on: bool, k: float, col: Color, time: float, power := 1.0) -> void:
	if not on:
		ci.draw_line(a, b, Color(col, (0.25 + 0.6 * k) * (1.0 if fmod(time, 0.12) < 0.08 else 0.4)), 2.0)
		return
	var w := (1.0 + 0.15 * sin(time * 50.0)) * power
	ci.draw_line(a, b, Color(col.darkened(0.3), 0.25), 22.0 * w)
	ci.draw_line(a, b, Color(col, 0.55), 13.0 * w)
	ci.draw_line(a, b, Color(col.lightened(0.85), 1.0), 6.0 * w)
	for q in [[a, 11.0], [b, 9.0]]:
		ci.draw_circle(q[0], q[1] * w, Color(col, 0.5))
		ci.draw_circle(q[0], q[1] * 0.5, Color.WHITE)


## A torpedo of the Trident under the water (enemy.wakes): foam where it went, and a dim light where it is.
static func wake(ci, w: Dictionary, col: Color, time: float) -> void:
	for i in w.trail.size():
		var p: Array = w.trail[i]
		var k: float = 1.0 - p[1] / 2.2
		var side: Vector2 = Vector2(sin(i * 2.4), cos(i * 3.7)) * (1.0 + 4.0 * (1.0 - k))
		ci.draw_rect(Rect2((p[0] + side).floor() - Vector2.ONE, Vector2.ONE * (3 if (i % 3) == 0 else 2)), Color(0.8, 0.93, 1.0, 0.55 * k))
	if not w.up:
		ci.draw_circle(w.pos, 7.0, Color(0.02, 0.05, 0.1, 0.5))
		ci.draw_circle(w.pos, 2.5, Color(col, 0.6 + 0.4 * sin(time * 14.0)))
		ci.draw_arc(w.pos, 9.0, 0.0, TAU, 20, Color(col, 0.6), 1.0)


## The way a Lancer is about to charge: its edges in dashes, and arrows running down it. half: px to each side. k: 0..1, how soon.
static func lane(ci, a: Vector2, b: Vector2, half: float, k: float, col: Color, time: float) -> void:
	var dir := a.direction_to(b)
	var side := dir.orthogonal() * half
	var l := a.distance_to(b)
	var c := Color(col, 0.35 + 0.55 * k)
	for d in range(0, int(l), 14):
		for s in [side, -side]:
			ci.draw_line(a + dir * d + s, a + dir * minf(d + 7.0, l) + s, c, 1.0)
	var at := fmod(time * 260.0, 60.0)
	while at < l:
		var q := a + dir * at
		for s in [side, -side]:
			ci.draw_line(q + s * 0.45, q + dir * 8.0, c, 2.0)
		at += 60.0


## The way a blade of the Cyclone is about to fly: dashes running along it, brighter the sooner (k 0..1).
static func path(ci, pts: PackedVector2Array, k: float, col: Color, time: float) -> void:
	var c := Color(col, 0.35 + 0.55 * k)
	var run := int(time * 16.0)
	for i in pts.size() - 1:
		if posmod(i - run, 4) < 2:
			ci.draw_line(pts[i], pts[i + 1], c, 2.0)


## The Solstice's star (enemy.glare): its shafts of light, only their edges while it is dim, and the star itself, drawn out into points
## toward the magnets that hold it.
static func glare(ci, g: Dictionary, col: Color, time: float) -> void:
	var c: Vector2 = g.from
	for s in g.shafts:
		var n := maxi(1, ceili((s.y - s.x) / 0.12))
		if g.on:
			var pts := PackedVector2Array()
			var cols := PackedColorArray()
			for i in n + 1:
				pts.append(c + Vector2.from_angle(lerpf(s.x, s.y, float(i) / n)) * g.r)
				cols.append(Color(col.lightened(0.5), 0.5 + 0.06 * sin(time * 31.0)))
			for i in range(n, -1, -1):
				pts.append(c + Vector2.from_angle(lerpf(s.x, s.y, float(i) / n)) * g.reach)
				cols.append(Color(col, 0.2))
			ci.draw_polygon(pts, cols)
		var a: float = (0.9 if g.on else 0.15 + 0.7 * g.k * (1.0 if fmod(time, 0.14) < 0.09 else 0.4))
		for q in [s.x, s.y] if s.y - s.x < TAU - 0.01 else []:
			ci.draw_line(c + Vector2.from_angle(q) * g.r, c + Vector2.from_angle(q) * g.reach, Color(col.lightened(0.3), a * 0.7), 1.5)
	var r := (g.get("size", 52.0) as float) * (1.0 + 0.03 * sin(time * 23.0))
	ci.draw_circle(c, r * 1.35, Color(col, 0.16))
	for q in g.held:
		var d := Vector2.from_angle(q)
		var o := d.orthogonal() * r * 0.2
		ci.draw_colored_polygon(PackedVector2Array([c + d * r * 0.9 + o, c + d * r * (1.32 + 0.05 * sin(time * 17.0 + q * 5.0)), c + d * r * 0.9 - o]), Color(col, 0.8))
	ci.draw_circle(c, r, Color(1.0, 0.45, 0.1, 0.95))
	ci.draw_circle(c, r * 0.86, Color(1.0, 0.7, 0.25, 0.8))
	for i in 7:  # it boils
		ci.draw_circle(c + Vector2.from_angle(i * 2.4 + time * 0.5) * r * (0.45 + 0.2 * sin(time * 1.3 + i)), r * 0.24, Color(1.0, 0.9, 0.6, 0.35))
	ci.draw_circle(c, r * (0.5 + 0.2 * (g.k if not g.on else 1.0)), Color(1.0, 0.97, 0.85, 0.8))


## Where a bomb or a shell is about to burst, k: 0..1 how soon: its circle, and a ring closing in on the middle.
static func bomb_mark(ci, p: Vector2, r: float, k: float, col: Color) -> void:
	ci.draw_circle(p, r, Color(col, 0.08 + 0.12 * k))
	ci.draw_arc(p, r, 0, TAU, 32, Color(col, 0.5 + 0.5 * k), 1.5)
	ci.draw_arc(p, maxf(1.0, r * (1.0 - k)), 0, TAU, 24, Color(col, 0.8), 1.0)
	for d in [Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT, Vector2.UP]:
		ci.draw_line(p + d * (r - 4.0), p + d * (r + 5.0), col, 1.5)


## Gemini's wire from a to b: only sparks while it is not live, k: 0..1 how soon; then it burns.
static func wire(ci, a: Vector2, b: Vector2, on: bool, k: float, col: Color, time: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(time * 24.0)
	if not on and rng.randf() > 0.25 + 0.6 * k:
		return
	var pts := PackedVector2Array([a])
	var n := maxi(2, int(a.distance_to(b) / 16.0))
	var off := a.direction_to(b).orthogonal()
	for i in range(1, n):
		pts.append(a.lerp(b, float(i) / n) + off * rng.randf_range(-3.0, 3.0))
	pts.append(b)
	if not on:
		ci.draw_polyline(pts, Color(col, 0.25 + 0.4 * k), 1.0)
		return
	ci.draw_polyline(pts, Color(col, 0.25), 9.0)
	ci.draw_polyline(pts, Color(col, 0.7), 4.0)
	ci.draw_polyline(pts, Color.WHITE, 1.5)


## A Lodestone's pull, k: 0..1: rings closing in on it from r px out.
static func lode(ci, p: Vector2, r: float, k: float, col: Color, time: float) -> void:
	for i in 3:
		var u := fposmod(i / 3.0 - time * 0.35, 1.0)
		ci.draw_arc(p, lerpf(45.0, r, u), 0, TAU, 48, Color(col, 0.3 * k * sin(u * PI)), 1.0)


## The light on a flung spine: its tip, and a streak behind it. half: from its middle to the tip.
static func spine(ci, p: Vector2, dir: Vector2, half: float) -> void:
	var col := Color("b4ff6a")
	ci.draw_line(p - dir * (half + 16.0), p + dir * half, Color(col, 0.3), 4.0)
	ci.draw_circle(p + dir * half, 5.0, Color(col, 0.35))
	ci.draw_circle(p + dir * half, 1.5, Color.WHITE)


## The player's engine fire at p, blowing along dir. k: thrust left in that engine, more when it climbs.
static func exhaust(ci, p: Vector2, dir: Vector2, k: float, time: float) -> void:
	var l := (5.0 + 2.0 * float(int(time * 24.0) % 3)) * k
	ci.draw_line(p, p + dir * l * 1.6, Color(0.2, 0.5, 1.0, 0.45), 4.0)
	ci.draw_line(p, p + dir * l, Color(0.5, 0.9, 1.0, 0.8), 2.0)


## A turning propeller, seen from above and so edge on: a faint disc r px to each side of its hub, and the blades across it.
static func prop(ci, p: Vector2, r: float, time: float) -> void:
	var l: float = r * [1.0, 0.35, 0.75, 0.15][int(time * 30.0) % 4]
	ci.draw_rect(Rect2(p - Vector2(r, 1), Vector2(r * 2.0, 2)), Color(0.8, 0.9, 1.0, 0.28))
	ci.draw_rect(Rect2(p - Vector2(l, 1), Vector2(l * 2.0, 1)), Color(0.95, 0.97, 1.0, 0.85))
	ci.draw_rect(Rect2(p - Vector2(l, 0), Vector2(l * 2.0, 1)), Color(0.1, 0.11, 0.17, 0.7))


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


## Nova: force waves, one behind the other, each a crest with its pressure fading out behind it. gone: px the first
## has travelled, they all end at `reach`; u: 0 = just fired, 1 = over. mirror: turning purple shards that throw
## shots back. distort.gdshader bends the picture along the first wave.
static func nova(ci, p: Vector2, gone: float, reach: float, u: float, col: Color, mirror: bool) -> void:
	var k := 1.0 - u * u  # stays strong until it is nearly over
	var front := minf(gone, reach)
	var flash := maxf(0.0, 1.0 - u * 3.0)
	ci.draw_circle(p, 24.0 + front * 0.45, Color(col, 0.3 * flash))
	ci.draw_circle(p, 12.0 + front * 0.2, Color(1, 1, 1, 0.5 * flash))
	ci.draw_circle(p, front, Color(col, 0.06 * k))
	for i in 4:
		var r := minf(gone - i * 34.0, reach * (1.0 - 0.15 * i))
		if r < 4.0:
			break
		var a := k * (1.0 - 0.24 * i)
		var deep := 12 if i == 0 else 6
		for j in deep:  # pressure behind the crest
			if r > j * 3.0:
				ci.draw_arc(p, r - j * 3.0, 0, TAU, 80, Color(col, 0.6 * a * pow(1.0 - float(j) / deep, 2.0)), 3.5)
		var crest := PackedVector2Array()
		var cols := PackedColorArray()
		for j in 97:  # brighter in places that run round it
			var ang := j * TAU / 96
			crest.append(p + Vector2.from_angle(ang) * r)
			cols.append(Color(1, 1, 1, a * (0.65 + 0.35 * sin(ang * 3.0 - u * 14.0 + i))))
		ci.draw_polyline_colors(crest, cols, 3.0 if i == 0 else 1.5)
	for i in 70:  # air torn along, some of it thrown ahead of the first wave
		var dir := Vector2.from_angle(i * 2.4)
		var v := fposmod(i * 0.755, 1.0)
		var to := front * (0.55 + 0.5 * v)
		ci.draw_line(p + dir * to * (0.97 - 0.14 * fposmod(i * 0.414, 1.0)), p + dir * to, Color(col.lightened(0.5), 0.55 * k * v), 1.0)
	if mirror:
		for i in 8:
			var ang := i * TAU / 8 + u * 2.5
			ci.draw_arc(p, front * 0.9, ang, ang + 0.55, 10, Color(Color("b55cff"), 0.9 * k), 4.0)
			ci.draw_arc(p, front * 0.9, ang, ang + 0.55, 10, Color(1.0, 0.85, 1.0, 0.9 * k), 1.0)


## Drone (the Puck): a flat hexagonal disc, lights chasing round its rim, a dome on top whose twin barrels point
## along dir and kick back when it fires. kick: 1 = just fired.
static func drone(ci, p: Vector2, dir: Vector2, kick: float, time: float) -> void:
	var hex := func(r: float, col: Color) -> void:
		var pts := PackedVector2Array()
		for k in 6:
			pts.append(p + Vector2.from_angle(k * PI / 3) * r)
		ci.draw_colored_polygon(pts, col)
	hex.call(8.5, Color("1a1c2c"))
	hex.call(7.5, Color("566c86"))
	for k in [3, 4]:  # the rim's edges toward the light, top-left
		ci.draw_line(p + Vector2.from_angle(k * PI / 3) * 7.0, p + Vector2.from_angle((k + 1) * PI / 3) * 7.0, Color("94b0c2"), 1.0)
	hex.call(5.6, Color("1a1c2c"))
	hex.call(4.8, Color("333c57"))
	var lit := int(time * 8.0)
	for k in 6:
		var q := (p + Vector2.from_angle(k * PI / 3) * 6.5).floor()
		ci.draw_rect(Rect2(q, Vector2.ONE), Color("73eff7") if (k + lit) % 3 == 0 else Color("3b5dc9"))
	var s := dir.orthogonal()
	for x: float in [-1.0, 1.0]:
		var from := p + s * x + dir * 1.5
		var to := p + s * x + dir * (7.5 - kick * 1.5)
		ci.draw_line(from, to + dir, Color("1a1c2c"), 3.0)
		ci.draw_line(from, to, Color("94b0c2") if x < 0.0 else Color("566c86"), 1.0)
	ci.draw_circle(p, 3.2, Color("1a1c2c"))
	ci.draw_circle(p, 2.6, Color("566c86"))
	ci.draw_circle(p + Vector2(-0.8, -0.8), 1.2, Color("94b0c2"))


## What glows on a drone: a soft halo and the lit rim lights.
static func drone_glow(ci, p: Vector2, col: Color, time: float) -> void:
	ci.draw_circle(p, 15.0, Color(col, 0.06 + 0.04 * sin(time * 5.0)))
	var lit := int(time * 8.0)
	for k in 6:
		if (k + lit) % 3 == 0:
			ci.draw_circle(p + Vector2.from_angle(k * PI / 3) * 6.5 + Vector2(0.5, 0.5), 2.0, Color(col, 0.45))


## Light over a fuel tank that can still blow, r: about its radius. A slow, soft glow with a faint ring, so it
## reads as the thing to shoot without drawing the eye all the time.
static func tank(ci, p: Vector2, r: float, time: float) -> void:
	var k := 0.5 + 0.5 * sin(time * 3.5)
	var hot := Color(1.0, 0.5, 0.1)
	ci.draw_circle(p, r * 1.4 + 2.0 * k, Color(hot, 0.04 + 0.05 * k))
	ci.draw_circle(p, r * 0.8, Color(hot, 0.1 + 0.12 * k))
	ci.draw_circle(p, r * 0.4, Color(1.0, 0.85, 0.45, 0.2 + 0.25 * k))
	var u := fposmod(time * 3.5 / TAU, 1.0)
	ci.draw_arc(p, r * (0.8 + 0.8 * u) + 1.0, 0, TAU, 24, Color(1.0, 0.75, 0.3, 0.3 * (1.0 - u)), 1.0)


## A shield bearer's links: a faint beam from its emitter to where each fed ship's shield or hull begins, pulses
## running out along every beam, and a ring sent out from the emitter with each one, so the source is plain.
static func links(ci, from: Vector2, ends: Array, col: Color, time: float) -> void:
	var u0 := fposmod(time * 1.2, 1.0)
	ci.draw_circle(from, 3.0, Color(col.lightened(0.5), 0.6 + 0.3 * (1.0 - u0)))
	ci.draw_arc(from, 4.0 + 16.0 * u0, 0, TAU, 20, Color(col, 0.7 * (1.0 - u0)), 1.5)
	for to in ends:
		ci.draw_line(from, to, Color(col, 0.1), 3.0)
		ci.draw_line(from, to, Color(col, 0.35), 1.0)
		for i in 2:
			var u := fposmod(time * 1.2 - i * 0.5, 1.0)
			var q: Vector2 = from.lerp(to, u)
			ci.draw_circle(q, 3.0, Color(col, 0.25 * (1.0 - 0.5 * u)))
			ci.draw_circle(q, 1.3, Color(col.lightened(0.6), 0.9 * (1.0 - 0.5 * u)))
		ci.draw_arc(to, 3.0 + 4.0 * u0, 0, TAU, 12, Color(col, 0.5 * u0), 1.0)  # each pulse lands
