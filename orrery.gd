extends "res://boss.gd"
## The Orrery, the alternate boss of space: a station in two rings that turn against each other, so shots reach its heart only where their
## gaps line up. It catches asteroids (rock.gd) in an orbit, and its moons fling them at you, down a marked lane. A piece of a ring shot off drifts on as
## a rock, for cover. Without moons, or as it goes down, it lets go of what it caught; without rings the heart throws spirals. It goes down with its eye.

const DIR := "res://enemies/orrery/"
const HOVER := 178.0
const INNER := 0.5  # rad/s
const OUTER := -0.32
const FASTER := 0.12  # x more for each piece lost
const ORBIT := 200.0  # px
const REACH := 330.0  # px from which it draws rocks in
const ORBIT_TURN := 0.55  # rad/s
const HOLDS := 6  # rocks
const FLING_EVERY := 2.8  # s
const AIM := 1.1  # s the lane shows
const LOCK := 0.35
const FLING := 340.0  # px/s
const RING_EVERY := 1.7  # s between the rounds of the inner ring
const PINK := Color(1.0, 0.48, 0.91)

## A piece of a ring: it doesn't fall, it drifts off as a rock.
class Piece extends "res://battery.gd":
	func _go_down(z := 0.0) -> void:
		if falling or not hosted() or host.falling or is_queued_for_deletion():
			super(z)
			return
		var box := img.get_used_rect()
		if box.has_area():  # else nothing is left of it
			var at := to_global(Vector2(box.get_center()) - Vector2(W, H) / 2.0)
			host.adrift.emit(img.get_region(box), at, host.mid().direction_to(at) * 22.0 + Vector2(0, 14), rotation)
		queue_free()


var inner := []
var outer := []
var turn_in := 0.0
var turn_out := 0.0
var caught := {}  # rock -> its angle
var _fling_t := FLING_EVERY
var _next = null  # the rock it is about to fling
var _dir := Vector2.DOWN
var _ring_t := 1.0
var _bare_t := 0.0


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 110.0
	bob = 8.0
	rocks_wanted = HOLDS


func limbs() -> Array:
	kin = get_instance_id()
	for k in 5:
		var p := Piece.new(DIR + ("inner_%d.json" % k if k < 2 else "outer_%d.json" % (k - 2)), self)
		p.above = true
		if k < 2:
			p.tips = 5
			p.holds = 0.6
			inner.append(p)
		else:
			p.every = Vector2(1.8, 3.4)
			p.holds = 0.55
			outer.append(p)
	bodies = inner + outer
	prizes = bodies.duplicate()
	_place(0.0)
	return bodies


func reach() -> float:
	return 240.0


func pieces() -> int:
	return bodies.filter(up).size()


func fury() -> float:
	return 1.0 + FASTER * lost


func health() -> float:
	return 0.0 if falling else integrity() * (0.4 + 0.6 * pieces() / 5.0)


## Where the moons are that still pull, global.
func moons() -> Array:
	return outer.filter(func(o): return up(o) and o.count[1] > 0.5 * o.total[1]).map(func(o): return o.to_global(o.centroid[1] - Vector2(o.W, o.H) / 2.0))


func _act(delta: float) -> void:
	turn_in += INNER * fury() * delta
	turn_out += OUTER * fury() * delta
	if stun > 0.0:
		return
	_ring_t -= delta * fury()
	if _ring_t <= 0.0 and position.y > HOVER * 0.6:
		_ring_t = RING_EVERY
		for l in inner:
			if up(l):
				l.spit(mid())
		if inner.any(up):
			Sfx.play("enemy_shot", position)
	if pieces() == 0:
		_bare_t -= delta
		if _bare_t <= 0.0:
			_bare_t = 0.16
			for i in 3:
				var dir := Vector2.from_angle(_t * 1.3 + TAU * i / 3.0)
				spat.emit(mid() + dir * 60.0, dir)


## The rocks: main moves them, but one that is caught goes where this puts it. After the ship has moved.
func _hold_rocks(delta: float) -> void:
	if not is_inside_tree():
		return
	var strong := moons()
	for r in caught.keys():
		if not is_instance_valid(r) or r.is_queued_for_deletion():
			caught.erase(r)
	if strong.is_empty():
		_let_go()
		return
	for r in get_tree().get_nodes_in_group("rocks"):
		if caught.has(r) or r.has_meta("flung") or r.W > 90 or r.is_queued_for_deletion() or caught.size() >= HOLDS:
			continue
		var d := mid().distance_to(r.position)
		if d < ORBIT + 12.0:
			caught[r] = mid().angle_to_point(r.position)
		elif d < REACH + 200.0:
			r.velocity = r.velocity.lerp(r.position.direction_to(mid()) * 130.0, minf(1.0, 2.0 * delta))
	for r in caught:
		caught[r] += ORBIT_TURN * delta
		r.position = r.position.move_toward(mid() + Vector2.from_angle(caught[r]) * ORBIT, 170.0 * delta)
		r.velocity = Vector2.ZERO
	_fling_t -= delta * fury()
	if _next == null or not caught.has(_next):
		_let_be()
		if _fling_t <= 0.0 and mark.is_finite() and stun <= 0.0:
			var low := caught.keys().filter(func(r): return r.position.y > mid().y + 40.0 and r.position.y < mark.y - 60.0)
			if not low.is_empty():
				low.sort_custom(func(a, b): return a.position.distance_to(mark) < b.position.distance_to(mark))
				_next = low[0]
				_fling_t = AIM
				Sfx.play("beam_up", _next.position)
		return
	if stun > 0.0:
		_let_be()
		return
	_fling_t += delta * (fury() - 1.0)  # the aim always takes as long
	if _fling_t > LOCK and mark.is_finite():
		_dir = _next.position.direction_to(mark)
	charge = clampf(1.0 - _fling_t / AIM, 0.0, 1.0)
	lane_w = _next.W * 0.4
	lane = PackedVector2Array([_next.position, _next.position + _dir * view().length()])
	strong.sort_custom(func(a, b): return a.distance_to(_next.position) < b.distance_to(_next.position))
	var to: Vector2 = strong[0].direction_to(_next.position)
	shine([{"key": "pull", "from": strong[0], "dir": to, "len": strong[0].distance_to(_next.position), "on": false, "charge": 1.0, "color": PINK}])
	if _fling_t <= 0.0:
		_next.velocity = _dir * FLING
		_next.set_meta("flung", true)
		caught.erase(_next)
		dived.emit(_next.position)
		_let_be()


## The rocks it holds drift off, each the way it was going round.
func _let_go() -> void:
	for r in caught:
		if is_instance_valid(r):
			r.velocity = Vector2.from_angle(caught[r] + PI / 2.0) * 60.0
	caught.clear()
	_let_be()


func _let_be() -> void:
	if _next != null:
		_fling_t = FLING_EVERY
	_next = null
	lane = PackedVector2Array()
	beams = []


func _go_down(z := 0.0) -> void:
	super(z)
	_let_go()


func charge_points() -> PackedVector2Array:
	return PackedVector2Array([_next.position]) if _next != null and is_instance_valid(_next) else PackedVector2Array()


func _place(delta: float) -> void:
	for l in inner:
		if up(l):
			l.hold(mid(), rotation + turn_in)
	for l in outer:
		if up(l):
			l.hold(mid(), rotation + turn_out)
	if not falling:
		_hold_rocks(delta)
