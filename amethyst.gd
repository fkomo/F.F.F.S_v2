extends "res://boss.gd"
## The Amethyst, boss of the Earth: eight turrets on a spine (this body), eight cut stones (battery.gd) and a great one in the middle.
## Every other stone at a time draws its line down the screen, then burns along it (`beams`). Each stone feeds the shield of the next one in
## (battery.gd, `feeder`), so only the outermost on each side is bare. Shot loose, a stone falls whole; shot through to its light (a tank)
## it shatters, and its shards cut the others. Every STAR_EVERY s the stones that are left fly out round the player and close a star of
## light, whose lines go out one after another. The great one alone burns on and on, swinging after the player. It goes down with that.

const DIR := "res://enemies/amethyst/"
const HOVER := 134.0
const PLACES := [Vector2(-84, 4), Vector2(-162, -10), Vector2(-236, -30), Vector2(-302, -56)]  # from the middle out
const TURNS := [0.105, 0.209, 0.314, 0.436]  # rad they lean outward
const MOUNTS := [22.0, 19.0, 16.0, 12.0]  # px: how big their mounts are
const GREAT_AT := Vector2(0, 22)
const AIM_TIME := 1.1  # s the lines show ...
const BURN_TIME := 1.7  # ... the beams burn ...
const REST_TIME := 0.7  # ... and nothing does
const STAR_EVERY := 21.0
const STAR_MIN := 4  # stones it takes
const FLY_TIME := 2.0  # s out, and back, over the player's head; on the way out thin lines show the star
const STAR_TIME := 5.0  # s
const STAR_R := Vector2(215.0, 165.0)  # px from its middle to the stones: at first, at last
const STAR_TURN := 0.22  # rad/s
const OUT_AFTER := 1.6  # s until the first of its lines goes out; the others follow in the time left
const SWING := 0.33  # rad/s the great stone follows the player at, alone ...
const SWING_MAX := 0.6  # ... and how far
const ALONE_BURN := 5.0
const FASTER := 0.1  # for each stone lost
const COLOR := Color("ff7ae8")

enum { SALVO, FLYING, STAR, RETURN, ALONE }
var phase := SALVO
var stones := []  # left then right, from the middle out: stones[side * 4 + k]
var great: Node2D
var _phase_t := 0.0
var _star_t := STAR_EVERY * 0.7
var _half := 0  # which half burns
var _mid := Vector2.ZERO  # of the star
var _ring := []  # the stones in it, in order round it
var _from := []  # polar: where each of them started
var _spin_to := 0.0
var _lean := 0.0  # of the great stone


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 120.0


func limbs() -> Array:
	kin = get_instance_id()
	for side in 2:
		for k in 4:
			var s := Battery.new(DIR + "stone_%d.json" % k, self, side == 1)
			s.tips = 1
			s.holds = 0.84
			stones.append(s)
	great = Battery.new(DIR + "great.json", self)
	great.tips = 1
	great.holds = 0.82
	for side in 2:
		for k in 3:
			stones[side * 4 + k].feeder = stones[side * 4 + k + 1]
	great.feeder = stones[0]
	bodies = stones.duplicate()
	bodies.reverse()
	bodies.append(great)
	prizes = stones.duplicate()
	for l in bodies:
		l.above = true
	_place(0.0)
	return bodies


func reach() -> float:
	return 210.0


func fury() -> float:
	return 1.0 + FASTER * lost


func integrity() -> float:
	if bodies.is_empty():  # not built yet; not `great == null`, which is true for a freed one too
		return super()
	return minf(super(), clampf((great.left() - great.holds) / (1.0 - great.holds), 0.0, 1.0) if up(great) else 0.0)


func _act(delta: float) -> void:
	if not up(great):
		dirty = true  # resolve() finds it dying
		beams = []
		return
	if not up(great.feeder):  # whichever of the two inner ones is left
		great.feeder = stones[4] if great.feeder == stones[0] and up(stones[4]) else null
	for s in stones:
		if up(s) and not _mounted(s):
			s._go_down()
	var there := stones.filter(up)
	if stun <= 0.0 or phase in [SALVO, ALONE]:  # the star waits out a stun, or its stones would jump
		_phase_t += delta * (minf(fury(), 1.5) if phase == SALVO else 1.0)
	_star_t -= delta
	if there.is_empty() and phase != ALONE:
		phase = ALONE
		_phase_t = 0.0
		beams = []
		still = false  # it may have held its place for the star
	if stun > 0.0:
		beams = []
		return
	match phase:
		SALVO: _salvo(there)
		FLYING, STAR, RETURN: _star(delta)
		ALONE: _alone(delta)


## Every other stone from left to right, the great one among them: first the lines, then the beams.
func _salvo(there: Array) -> void:
	if position.y <= 0.0:
		return
	if _phase_t >= AIM_TIME + BURN_TIME + REST_TIME:
		_phase_t = 0.0
		_half = 1 - _half
		beams = []
		if _star_t <= 0.0 and there.size() >= STAR_MIN and mark.is_finite() and position.y > HOVER * 0.7:
			_begin_star(there)
			return
	if _phase_t >= AIM_TIME + BURN_TIME:
		beams = []
		return
	if beams.is_empty():
		if _phase_t < 0.1:
			Sfx.play("beam_up", position)
		for i in 9:  # from left to right
			var s = great if i == 4 else (stones[3 - i] if i < 4 else stones[i - 1])
			if i % 2 == _half and up(s):
				beams.append({"key": s})
	_shine(_phase_t >= AIM_TIME, clampf(_phase_t / AIM_TIME, 0.0, 1.0))


## Keeps the beams at the points of their stones, and drops those whose stone is gone.
func _shine(on: bool, k: float) -> void:
	var now := []
	for b in beams:
		if up(b.key) and not b.key.gun_positions().is_empty():
			var dir := Vector2.DOWN.rotated(b.key.rotation)
			now.append({"key": b.key, "from": b.key.gun_positions()[0] + dir * 4.0, "dir": dir, "on": on, "charge": k, "color": COLOR})
	shine(now)


func _begin_star(there: Array) -> void:
	phase = FLYING
	_phase_t = 0.0
	still = true
	_mid = Vector2(clampf(mark.x, 230.0, view().x - 230.0), view().y - 225.0)
	_ring = there.duplicate()
	_ring.sort_custom(func(a, b): return _around(_at(a)) < _around(_at(b)))
	_from = _ring.map(func(s): return [_around(_at(s)), _at(s).distance_to(_mid), s.rotation])
	_spin_to = randf() * TAU / _ring.size()
	Sfx.play("overheat", position)


## The angle p lies at from the star's middle, counted from straight down.
func _around(p: Vector2) -> float:
	return fposmod((p - _mid).angle() - PI / 2.0, TAU)


func _star(delta: float) -> void:
	_fire_t = maxf(_fire_t, 0.8)  # its turrets wait
	var n := _ring.size()
	_spin_to += STAR_TURN * delta if phase == STAR else 0.0
	var k := 1.0
	match phase:
		FLYING: k = smoothstep(0.0, FLY_TIME, _phase_t)
		RETURN: k = 1.0 - smoothstep(0.0, FLY_TIME, _phase_t)
	var r := lerpf(STAR_R.x, STAR_R.y, _phase_t / STAR_TIME) if phase == STAR else (STAR_R.y if phase == RETURN else STAR_R.x)
	for i in n:
		if not up(_ring[i]):
			continue
		var at := lerpf(_from[i][0], _spin_to + TAU * i / n, k)
		var p := _mid + Vector2.DOWN.rotated(at) * lerpf(_from[i][1], r, k)
		_ring[i].hold(p, lerp_angle(_from[i][2], (_mid - p).angle() - PI / 2.0, k))
	var now := []
	if phase != RETURN:  # on the way out its lines show where they are going to burn
		var skip := 2 if n >= 5 else 1
		var out := int(maxf(0.0, _phase_t - OUT_AFTER) / (STAR_TIME - OUT_AFTER) * n + 0.999) if phase == STAR and _phase_t > OUT_AFTER else 0
		for i in range(out, n):
			var j := (i + skip) % n
			if up(_ring[i]) and up(_ring[j]):
				var a := _mid + Vector2.DOWN.rotated(_spin_to + TAU * i / n) * r
				var b := _mid + Vector2.DOWN.rotated(_spin_to + TAU * j / n) * r
				now.append({"key": i, "from": a, "dir": a.direction_to(b), "len": a.distance_to(b),
					"on": phase == STAR, "charge": clampf(_phase_t / FLY_TIME, 0.0, 1.0), "color": COLOR})
	shine(now)
	if _phase_t >= (STAR_TIME if phase == STAR else FLY_TIME):
		_phase_t = 0.0
		if phase == RETURN:
			phase = SALVO
			still = false
			_ring = []
			_star_t = STAR_EVERY
		elif phase == STAR:  # it stood still: their places are where they were
			phase = RETURN
			_from = _ring.map(func(s): return [_around(_home(s)), _home(s).distance_to(_mid), _lean_of(s)])
		else:
			phase = STAR


func _alone(delta: float) -> void:
	if mark.is_finite():
		var to := clampf(wrapf((mark - great.position).angle() - PI / 2.0, -PI, PI), -SWING_MAX, SWING_MAX)
		_lean = move_toward(_lean, to, SWING * delta)
	if beams.is_empty():
		beams = [{"key": great}]
		Sfx.play("beam_up", position)
	_phase_t = fmod(_phase_t, AIM_TIME + ALONE_BURN)
	_shine(_phase_t >= AIM_TIME, clampf(_phase_t / AIM_TIME, 0.0, 1.0))


## Where it is held: its pivot, global.
func _at(s: Node2D) -> Vector2:
	return s.to_global(s.pivot - Vector2(s.W, s.H) / 2.0)


func _home(s) -> Vector2:
	var i := stones.find(s)
	var at: Vector2 = PLACES[i % 4]
	return mid() + (at if i < 4 else Vector2(-at.x, at.y)).rotated(rotation)


## Shoot its mount away and a stone has nothing to hang on.
func _mounted(s) -> bool:
	var i := stones.find(s)
	var at: Vector2 = PLACES[i % 4] + Vector2(0, -6)
	var on := 0
	for k in 8:
		var p: Vector2 = pivot + Vector2(at.x if i < 4 else -at.x, at.y) + Vector2.from_angle(TAU * k / 8.0) * MOUNTS[i % 4]
		on += int(_part_at(int(p.x), int(p.y)) >= 0)
	return on >= 3


func _lean_of(s) -> float:
	var i := stones.find(s)
	return rotation + TURNS[i % 4] * (1.0 if i < 4 else -1.0)


func _place(_delta: float) -> void:
	if phase == SALVO:
		for s in stones:
			if up(s):
				s.hold(_home(s), _lean_of(s))
				s.aloft = false
	else:
		for s in stones:
			if up(s):
				s.pin(s.position, s.rotation)  # as high, dark and stunned as the ship
				s.aloft = phase != ALONE
	if up(great):
		great.hold(mid() + GREAT_AT.rotated(rotation), rotation + _lean)
