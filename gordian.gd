extends "res://boss.gd"
## The Gordian, boss of the edge of space: one endless band of armour tied in a knot, with a core (this body) in the loop at its nose. The
## band is fourteen pieces (battery.gd), one round each place where it crosses itself: even ones are bridges, odd ones tunnels. Twelve gun
## cars race round on it. The light that runs in the band feeds the core's shield, which nothing gets through. A piece with a gap is cut: its
## light is out, the shield is down for DOWN_TIME s, and cars that come along run off the end; then they turn back in front of it, and the light
## has found another way over the crossings. After CUTS cuts there is none left. What no longer hangs together with the core falls. Every
## NET_EVERY s the corners open and the light goes straight on: a net of beams, which moves with the ship.

const DIR := "res://enemies/gordian/"
const HOVER := 158.0
# as in tools/boss_max_sketches.py: its corners, how far along the band each is, and where it crosses itself
const KNOT := [Vector2(0, 148), Vector2(276, -124), Vector2(130, -80), Vector2(-106, 94), Vector2(-204, 94), Vector2(-296, 12), Vector2(-122, -128),
	Vector2(122, -128), Vector2(296, 12), Vector2(204, 94), Vector2(106, 94), Vector2(-130, -80), Vector2(-276, -124)]
const CROSS := [107.7, 293.5, 500.7, 701.5, 796.8, 1166.1, 1219.3, 1580.3, 1633.5, 2002.7, 2098.0, 2298.8, 2506.1, 2691.8]
const OUT := [[0, 12, 1, 13], [0, 0, -1, 0], [5, 4, 1, 5], [5, 5, -1, 5], [8, 7, 1, 8], [8, 8, -1, 8], [3, 2, 1, 4], [10, 10, -1, 9]]  # ways the
# light can leave: corner, the side of the knot it comes along, forward or back, the piece it leaves; only those that lead down are used
const CARS := 12
const PACE := 78.0  # px/s
const LOW := 52.0  # px from the middle of a tunnel a car is under the bridge
const CUT := 0.9  # a piece with less left has a gap
const HOLDS := 0.76  # ... and with less than this it comes loose
const CUTS := 5
const DOWN_TIME := 5.0  # s
const SHIELD_FED := 260.0
const FEED := 110.0  # of it the light restores per s, without a pause
const NET_EVERY := 13.0
const AIM_TIME := 1.7
const BURN_TIME := 3.2
const FASTER := 0.045
const COLOR := Color("ff5a4a")

var band := []
var cars := []
var cut := {}  # piece -> s since it was cut
var _long := 0.0
var _turns := []
var _mate := []  # the piece each one crosses
var _s := PackedFloat32Array()  # where each car is ...
var _way := PackedFloat32Array()  # ... and which way it goes: 1, -1
var _down := 0.0  # s the shield still stays down
var _net := NET_EVERY * 0.6  # s to the next


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 105.0
	shield_max = SHIELD_FED
	shield = SHIELD_FED
	for i in KNOT.size():
		_turns.append(_long)
		_long += KNOT[i].distance_to(KNOT[(i + 1) % KNOT.size()])


func limbs() -> Array:
	kin = get_instance_id()
	stacked = true
	for i in 14:
		var b := Battery.new(DIR + "band_%d.json" % i, self)
		b.holds = HOLDS if i % 13 else 0.0  # the two that carry the core don't come loose
		b.silent = true
		band.append(b)
		var best := -1
		for j in 14:
			if absi(i - j) > 1 and absi(i - j) < 13 and (best < 0 or at(CROSS[j]).distance_to(at(CROSS[i])) < at(CROSS[best]).distance_to(at(CROSS[i]))):
				best = j
		_mate.append(best)
	for k in CARS:
		var c := Battery.new(DIR + "car.json", self)
		c.holds = 0.6
		cars.append(c)
		_s.append(_long * (k + 0.5) / CARS)
		_way.append(1.0)
	for i in range(1, 14, 2):
		bodies.append(band[i])
	for i in range(0, 14, 2):
		bodies.append(band[i])
	bodies += cars
	prizes = band + cars
	for l in bodies:
		l.bare = true
		l.stacked = true
	for c in cars:
		c.above = true
	_place(0.0)
	return bodies


func reach() -> float:
	return 90.0


func fury() -> float:
	return 1.0 + FASTER * lost


## The bar falls with every cut as well as with the core.
func health() -> float:
	return 0.0 if falling else integrity() * (1.0 - 0.5 * minf(1.0, float(cut.size()) / CUTS))


## A place on the band, so many px from its first corner, from the middle of the ship.
func at(s: float) -> Vector2:
	s = fposmod(s, _long)
	var i := _side(s)
	return KNOT[i] + _dir(i) * (s - _turns[i])


func _side(s: float) -> int:
	var i := 0
	while i + 1 < _turns.size() and _turns[i + 1] <= s:
		i += 1
	return i


func _dir(i: int) -> Vector2:
	return (KNOT[i] as Vector2).direction_to(KNOT[(i + 1) % KNOT.size()])


## The piece of the band a place is on.
func piece(s: float) -> int:
	var best := 0
	for i in 14:
		if _apart(s, CROSS[i]) < _apart(s, CROSS[best]):
			best = i
	return best


func _apart(a: float, b: float) -> float:
	var d := fposmod(a - b, _long)
	return minf(d, _long - d)


func _act(delta: float) -> void:
	_check_band(delta)
	_drive(delta)
	_down -= delta
	var out := _down > 0.0 or cut.size() >= CUTS  # the light
	shield_max = SHIELD_FED
	shield_delay = 0.0
	shield_regen = 0.0 if out else FEED  # not a bit of it comes back meanwhile: it would swallow a shot every frame
	if out:
		shield = 0.0
	elif stun <= 0.0 and _down + delta > 0.0:
		shield = SHIELD_FED * 0.6
	shield = minf(shield, shield_max)
	_open_corners(delta)


func _check_band(delta: float) -> void:
	for i in cut:
		cut[i] += delta
	for i in 14:
		if not cut.has(i) and (not up(band[i]) or band[i].left() < CUT):
			cut[i] = 0.0
			_down = DOWN_TIME
			shield = 0.0
			var p := mid() + at(CROSS[i]).rotated(rotation)
			exploded.emit(p, 22.0)
			Sfx.play("shield_down", p)
			if up(band[i]):
				band[i].dark = true
	var held := {}  # what hangs together with the core
	var todo := [0, 13].filter(func(i): return up(band[i]))
	if todo.is_empty():
		_go_down()  # nothing holds it any more
		return
	while not todo.is_empty():
		var i: int = todo.pop_back()
		held[i] = true
		for j in [(i + 1) % 14, (i + 13) % 14, _mate[i]]:
			if not held.has(j) and up(band[j]):
				todo.append(j)
	for i in 14:
		if up(band[i]) and not held.has(i):
			band[i]._go_down(1.0 if i % 2 else -1.0)


func _drive(delta: float) -> void:
	for k in CARS:
		var c = cars[k]  # it may be freed
		if not up(c):
			continue
		var on := piece(_s[k])
		if not up(band[on]):
			c._go_down(_way[k])
			c.velocity = _dir(_side(_s[k])).rotated(rotation) * _way[k] * 120.0
			continue
		if stun > 0.0:
			continue
		var next := fposmod(_s[k] + _way[k] * (PACE * fury() * delta + 34.0), _long)
		var there := piece(next)
		if there != on and cut.has(there):
			if cut[there] < DOWN_TIME:  # it doesn't know yet
				c._go_down(_way[k])
				c.velocity = _dir(_side(_s[k])).rotated(rotation) * _way[k] * 160.0
				continue
			_way[k] *= -1.0
		else:
			for j in CARS:  # they don't run into each other
				if j != k and up(cars[j]) and _way[j] != _way[k] and _apart(_s[j], _s[k]) < 58.0 and fposmod((_s[j] - _s[k]) * _way[k], _long) < 58.0:
					_way[k] *= -1.0
					_way[j] *= -1.0
					break
		_s[k] = fposmod(_s[k] + _way[k] * PACE * fury() * delta, _long)


func _open_corners(delta: float) -> void:
	if mid().y < HOVER * 0.6 or stun > 0.0:
		shine([])
		return
	_net -= delta
	still = _net < AIM_TIME * 0.3
	if _net > AIM_TIME:
		return
	if _net < -BURN_TIME:
		_net = NET_EVERY / fury()
		still = false
		shine([])
		return
	if beams.is_empty():
		Sfx.play("beam_up", position)
	var now := []
	for o in OUT:
		var dir: Vector2 = _dir(o[1]) * o[2]
		if dir.y > 0.3 and up(band[o[3]]) and not cut.has(o[3]):
			now.append({"key": o, "from": mid() + (KNOT[o[0]] + dir * 14.0).rotated(rotation), "dir": dir.rotated(rotation), "on": _net <= 0.0,
				"charge": clampf(1.0 - _net / AIM_TIME, 0.0, 1.0), "color": COLOR})
	shine(now)


func _course(delta: float, f: Vector3) -> Vector2:
	if _net <= 0.0:  # the net sweeps slowly along with it
		return velocity.lerp(Vector2(22.0 * (1.0 if mid().x < view().x / 2.0 else -1.0), 0.0), eased(0.05, delta))
	return super(delta, f)


func _place(_delta: float) -> void:
	for i in 14:
		if up(band[i]):
			band[i].hold(mid(), rotation)
			if i % 2:
				band[i].z_index = z_index - 1
	for k in CARS:
		var c = cars[k]  # it may be freed
		if not up(c):
			continue
		c.hold(mid() + at(_s[k]).rotated(rotation), rotation + _dir(_side(_s[k])).angle() + (0.0 if _way[k] > 0.0 else PI))
		var low := false
		for i in range(1, 14, 2):
			low = low or _apart(_s[k], CROSS[i]) < LOW
		c.silent = low
		if low:
			c.z_index = z_index - 1
