extends "res://boss.gd"
## The Trident, the alternate boss of the ocean: three warships on one pair of foils. The outer hulls (battery.gd) launch torpedoes that run under
## the water, seen only by their wakes (`wakes`; main draws them), and surface in a marked circle beside you. Shoot a foil through and the hull
## on it sails on alone, without the shield: it lines up over you, shows its lane and rams, again and again. With both hulls off, the middle
## ship throws the lid off its bridge, and gets fast. It goes down with the bridge.

const DIR := "res://enemies/trident/"
const HOVER := 164.0
const FOIL := 0.7  # with a smaller share of it left the hull comes off
const SALVO := 5.0  # s
const TORPEDO := 135.0  # px/s
const TORPEDO_TURN := 0.8  # rad/s
const TORPEDO_LIFE := 5.0
const NEAR := 42.0  # px from the player it surfaces at ...
const BLAST := Vector2(44.0, 0.9)  # ... px, and s until it bursts there
const TRAIL := 2.2  # s a wake lasts
const ALONE_Y := 125.0
const APART := 145.0  # px it keeps from the middle ship
const CRUISE := 1.6  # s
const AIM := 1.3
const LOCK := 0.5  # its lane stands still for the last of them
const RAM := 430.0  # px/s

enum { JOINED, CRUISING, AIMING, RAMMING }
var hulls := []
var lid: Node2D
var state := [JOINED, JOINED]
var _left := [0.0, 0.0]  # s of that state
var _at := [Vector2.ZERO, Vector2.ZERO]  # a loose hull's place
var _salvo := 3.0
var _queue := []  # torpedoes still to be launched: [s, body, gun]


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 90.0


func limbs() -> Array:
	kin = get_instance_id()
	for s in ["l", "r"]:
		var h := Battery.new(DIR + "hull_%s.json" % s, self)
		h.every = Vector2(1.8, 3.2)
		h.holds = 0.62
		hulls.append(h)
	lid = Limb.new(DIR + "lid.json", self)
	bodies = hulls + [lid]
	for l in bodies:
		l.above = true
	prizes = hulls.duplicate()
	_place(0.0)
	return bodies


func reach() -> float:
	return 170.0


func alone() -> bool:
	return state[0] != JOINED and state[1] != JOINED


func fury() -> float:
	return 2.2 if alone() else 1.0


## Half of the bar is the middle ship, a quarter each of the others.
func health() -> float:
	if falling:
		return 0.0
	var k := 0.5 * integrity()
	for h in hulls:
		if up(h):
			k += 0.25 * clampf((h.left() - h.holds) / (1.0 - h.holds), 0.0, 1.0)
	return k if integrity() > 0.0 else 0.0


func _act(delta: float) -> void:
	for i in 2:
		if state[i] == JOINED and (not up(hulls[i]) or count[2 + i] < FOIL * total[2 + i]):
			_cut_loose(i)
		if state[i] != JOINED and up(hulls[i]):
			_sail(i, delta)
	if alone():
		speed = 210.0
		if up(lid):
			exploded.emit(lid.position, 14.0)
			lid._go_down()
	if stun <= 0.0 and position.y > HOVER * 0.5:
		_torpedoes(delta)
	_run(delta)


func _cut_loose(i: int) -> void:
	state[i] = CRUISING
	_left[i] = CRUISE
	_at[i] = mid()
	if up(hulls[i]):
		hulls[i].bare = true
		hulls[i].lane_w = 34.0
		exploded.emit(hulls[i].position, 20.0)


## A hull on its own. Its (0, 0) is the middle of the ship it came from, 176 px beside it.
func _sail(i: int, delta: float) -> void:
	var h: Node2D = hulls[i]
	var off := -176.0 if i == 0 else 176.0
	_left[i] -= delta
	h.lane = PackedVector2Array()
	h.charge = 0.0
	var x: float = _at[i].x + off
	match state[i]:
		CRUISING:
			_at[i] = _at[i].move_toward(Vector2(_beside(clampf(x, 90.0, view().x - 90.0), i) - off, ALONE_Y), 240.0 * delta)
			if _left[i] <= 0.0 and h.stun <= 0.0 and absf(_at[i].y - ALONE_Y) < 5.0 and mark.is_finite() \
					and state[1 - i] != AIMING and state[1 - i] != RAMMING:  # one at a time
				state[i] = AIMING
				_left[i] = AIM
				Sfx.play("beam_up", h.position)
		AIMING:
			if h.stun > 0.0:
				state[i] = CRUISING
				_left[i] = CRUISE
				return
			if _left[i] > LOCK and mark.is_finite():
				_at[i].x = move_toward(_at[i].x, mark.x - off, 260.0 * delta)
			h.charge = 1.0 - _left[i] / AIM
			h.lane = PackedVector2Array([_at[i] + Vector2(off, 110), Vector2(_at[i].x + off, view().y + 40.0)])
			if _left[i] <= 0.0:
				state[i] = RAMMING
				dived.emit(h.position)
		RAMMING:
			_at[i].y += RAM * delta
			if _at[i].y > view().y + 160.0:
				_at[i] = Vector2(randf_range(130.0, view().x - 130.0) - off, -160.0)
				state[i] = CRUISING
				_left[i] = CRUISE


## Beside the middle ship, not over it: hull i's own side of it, if there is room.
func _beside(x: float, i: int) -> float:
	if absf(x - mid().x) > APART:
		return x
	var to := mid().x + (-APART if i == 0 else APART)
	return to if to > 60.0 and to < view().x - 60.0 else 2.0 * mid().x - to


func _torpedoes(delta: float) -> void:
	_salvo -= delta * minf(fury(), 1.4)
	if _salvo <= 0.0:
		_salvo = SALVO
		if alone():
			for k in 3:
				_queue.append([0.3 * k, self, k % 2])
		else:
			for i in 2:
				if state[i] == JOINED:
					_queue.append([0.4 * i, hulls[i], 2])
					_queue.append([0.4 * i + 0.8, hulls[i], 3])
	for q in _queue:
		q[0] -= delta
		if q[0] <= 0.0 and up(q[1]) and (q[1] == self or state[hulls.find(q[1])] == JOINED):
			var b: Node2D = q[1]
			var at := b.to_global(b.guns[q[2]] + Vector2(0.5, 0.5) - Vector2(b.W, b.H) / 2.0)
			var out := Vector2.DOWN.rotated(randf_range(-0.6, 0.6))
			wakes.append({"pos": at + out * 14.0, "dir": out, "t": 0.0, "trail": [], "up": false})
			Sfx.play("rocket", at, -4.0)
	_queue = _queue.filter(func(q): return q[0] > 0.0)


## They steer under the water; once near you, or run out, they surface.
func _run(delta: float) -> void:
	for w in wakes:
		w.t += delta
		for p in w.trail:
			p[1] += delta
			p[0].y += Stages.now.scroll * delta
		w.trail = w.trail.filter(func(p): return p[1] < TRAIL)
		if w.up:
			continue
		if mark.is_finite():
			w.dir = Vector2.from_angle(rotate_toward(w.dir.angle(), w.pos.angle_to_point(mark), TORPEDO_TURN * delta))
		w.pos += w.dir * TORPEDO * delta
		w.trail.append([w.pos, 0.0])
		if w.pos.distance_to(mark) < NEAR or w.t > TORPEDO_LIFE:
			w.up = true
			marked.emit(w.pos, BLAST.x, BLAST.y)
	wakes = wakes.filter(func(w): return not w.up or not w.trail.is_empty())


func _course(delta: float, f: Vector3) -> Vector2:
	if not alone():
		return super(delta, f)
	var goal := Vector2(view().x / 2.0 + sin(_t * 0.8) * (view().x / 2.0 - 130.0), hover_y + sin(_t * 1.3) * 30.0)
	return velocity.lerp((goal - mid()).limit_length(speed), minf(1.0, 4.0 * delta))


func _go_down(z := 0.0) -> void:
	super(z)
	wakes = []
	for i in 2:
		if state[i] != JOINED and up(hulls[i]):
			hulls[i]._go_down()


func _place(_delta: float) -> void:
	for i in 2:
		if up(hulls[i]):
			if state[i] == JOINED:
				hulls[i].hold(mid(), rotation)
			else:
				hulls[i].hold(_at[i], 0.0)
				hulls[i].silent = state[i] != CRUISING
	if up(lid):
		lid.hold(mid(), rotation)
