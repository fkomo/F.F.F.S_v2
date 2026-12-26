extends "res://boss.gd"
## The Nightfall, boss of the Clouds: a black flying wing. Shut, its faces are mirrors ("glass"): rounds and lasers glance off. It opens only
## what it fires: silos in waves (each opens, sends a missile (missile.gd), shuts), turrets that come up through trapdoors, and it drops
## bombs on circles marked behind the player. An open silo is soft and its missile a tank: hit, it tears a hole into the wing, and in
## front of it nothing mirrors any more. With enough silos broken it drops both wings; the middle, bare now, dives at the player over
## and over, with two turrets and its bombs, until too little of it is left.

const DIR := "res://enemies/nightfall/"
const Missile := preload("res://missile.gd")
const HOVER := 116.0
const DIVE_Y := 120.0  # where the middle takes aim
const SILOS := [Vector2(-84, 62), Vector2(-128, 42), Vector2(-172, 22), Vector2(-216, 2), Vector2(-100, 14), Vector2(-146, -8), Vector2(-194, -28), Vector2(-240, -48)]
const SWEEP := 0.431  # rad
const TRAPS := [Vector2(-36, -22), Vector2(-156, -66), Vector2(-284, -46)]
const WAVES := [[0, 1, 8, 9], [2, 3, 10, 11], [4, 5, 6, 7], [12, 13, 14, 15], [1, 3, 9, 11], [4, 6, 12, 14]]
const WAVE_EVERY := 4.2  # s
const OPEN_TIME := 2.7  # s a silo is open; its missile leaves at LAUNCH
const LAUNCH := 1.4
const TRAP_EVERY := 4.6
const TRAP_UP := 2.6
const BOMBS_EVERY := 7.0
const BOMB := Vector2(44.0, 1.25)  # px, s
const BREAK := 10  # silos it can lose before the wings go
const BREAK_TIME := 1.4
const AIM := 1.3  # s its lane shows ...
const LOCK := 0.5  # ... and no longer turns, at the end of that
const LEAN := 0.7
const DIVE := 390.0  # px/s

## A wing: shots fly over its front to what is open further back.
class Wing extends "res://battery.gd":
	func hit(local: Vector2, crater := 1) -> bool:
		return part_at(local) >= 0 and not intangible and hosted() and not host.over(to_global(local)) and super(local, crater)

	func glass_at(p: Vector2) -> Vector2:
		var n := super(p)
		return Vector2.ZERO if n != Vector2.ZERO and hosted() and (host.over(p) or host.cracked(p)) else n

enum { FLY, BREAKING, AIMING, PLUNGE, BACK }
var phase := FLY
var wings := []
var silos := []  # left 0-7, right 8-15
var traps := []  # left 0-2, right 3-5
var _phase_t := 0.0
var _wave := 0
var _wave_t := 1.5
var _trap_t := 1.0
var _trap := 0
var _bomb_t := BOMBS_EVERY
var _bombs := 0  # left of this row
var _blew := 0
var _open := PackedVector3Array()  # x, y (from its middle) and half the width of what is open now ...
var _broken := PackedVector3Array()  # ... and of the broken silos


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 110.0


func limbs() -> Array:
	kin = get_instance_id()
	for side in 2:
		var w := Wing.new(DIR + "wing.json", self, side == 1)
		w.silent = true
		w.holds = 0.5
		wings.append(w)
	for i in 16:
		var s := Battery.new(DIR + "silo.json", self, i >= 8)
		s.silent = true
		s.holds = 0.72
		silos.append(s)
	for i in 6:
		var t := Battery.new(DIR + "turret.json", self)
		t.every = Vector2(1.0, 1.7)
		t.holds = 0.6
		traps.append(t)
	bodies = wings + silos + traps
	prizes = silos + traps
	for i in 22:
		var at: Vector2 = SILOS[i % 8] if i < 16 else TRAPS[(i - 16) % 3]
		(silos + traps)[i].set_meta("at", Vector2(-at.x, at.y) if (i >= 8 and i < 16) or i >= 19 else at)
	for l in silos + traps:
		l.above = true
		l.set_meta("t", 0.0)  # s it stays open
		_show(l, false)
	_place(0.0)
	return bodies


func reach() -> float:
	return 160.0


func fury() -> float:
	return 1.0 + 0.04 * lost


## Half of the bar is its silos, the other half the middle.
func health() -> float:
	if falling:
		return 0.0
	if phase == FLY:
		return 0.5 + 0.5 * (1.0 - clampf(float(silos.size() - silos.filter(up).size()) / BREAK, 0.0, 1.0)) * integrity()
	return 0.5 * integrity()


## Is global p in front of something that is open? Then a shot there flies on to it.
func over(p: Vector2) -> bool:
	return _before(p, _open)


## In front of a broken silo nothing mirrors any more.
func cracked(p: Vector2) -> bool:
	return _before(p, _broken)


func _before(p: Vector2, those: PackedVector3Array) -> bool:
	if those.is_empty():
		return false
	var q := (p - mid()).rotated(-rotation)
	for o in those:
		if absf(q.x - o.x) < o.z and q.y > o.y:
			return true
	return false


func hit(local: Vector2, crater := 1) -> bool:
	return part_at(local) >= 0 and not over(to_global(local)) and super(local, crater)


func glass_at(p: Vector2) -> Vector2:
	var n := super(p)
	return Vector2.ZERO if n != Vector2.ZERO and over(p) else n


func _show(l: Node2D, on: bool) -> void:
	l.set_meta("on", on)
	l.visible = on


func _act(delta: float) -> void:
	_phase_t += delta
	for l in silos + traps:
		if up(l):
			var t: float = l.get_meta("t") - delta
			l.set_meta("t", t)
			var i := silos.find(l)
			if i >= 0 and t <= OPEN_TIME - LAUNCH and t + delta > OPEN_TIME - LAUNCH and stun <= 0.0:
				_launch(l)
			if l.get_meta("on") != (t > 0.0):
				_show(l, t > 0.0)
			if i < 0:
				l.silent = t > TRAP_UP - 0.3
	_open.clear()
	_broken.clear()
	for l in silos + traps:
		if is_instance_valid(l) and up(l) and l.get_meta("on"):
			var at: Vector2 = l.get_meta("at")
			_open.append(Vector3(at.x, at.y, 18.0 if silos.has(l) else 11.0))
	for i in 16:
		if not up(silos[i]):
			_broken.append(Vector3(SILOS[i % 8].x * (1.0 if i < 8 else -1.0), SILOS[i % 8].y - 20.0, 21.0))
	if stun <= 0.0 and position.y > HOVER * 0.4:
		_drop_bombs(delta)
	match phase:
		FLY: _bomber(delta)
		BREAKING: _break(delta)
		_: _raid(delta)


func _bomber(delta: float) -> void:
	if silos.filter(up).size() <= silos.size() - BREAK or not up(wings[0]) or not up(wings[1]):
		phase = BREAKING
		_phase_t = 0.0
		still = true
		return
	if position.y <= HOVER * 0.4:
		return
	_wave_t -= delta * fury()
	if _wave_t <= 0.0:
		_wave_t = WAVE_EVERY
		var group: Array = WAVES[_wave % WAVES.size()].map(func(i): return silos[i]).filter(up)
		_wave += 1
		var more := silos.filter(func(s): return up(s) and s not in group)
		more.shuffle()
		group += more.slice(0, clampi(4 + lost / 5 - group.size(), 0, 8))
		for s in group:
			s.set_meta("t", OPEN_TIME)
		Sfx.play("beam_up", position)
	_trap_t -= delta * fury()
	if _trap_t <= 0.0:
		_trap_t = TRAP_EVERY
		_trap += 1
		for i in 6:
			if i % 2 == _trap % 2 and up(traps[i]):
				traps[i].set_meta("t", TRAP_UP)


func _launch(s: Node2D) -> void:
	var m := Missile.new(DIR + "missile.json", s.rotation * 1.6)
	m.kin = kin
	m.position = s.position
	budded.emit(m)
	Sfx.play("drones", s.position, 6.0)


## A row of them, each where the player is just then: whoever flies on leaves them behind.
func _drop_bombs(delta: float) -> void:
	_bomb_t -= delta * fury()
	if _bomb_t > 0.0 or not mark.is_finite():
		return
	if _bombs == 0:
		_bombs = 5
	_bombs -= 1
	_bomb_t = 0.45 if _bombs > 0 else BOMBS_EVERY
	marked.emit(mark, BOMB.x, BOMB.y)


## Blasts run along the seams, then the wings fall.
func _break(_delta: float) -> void:
	if int(_phase_t / 0.16) > _blew:
		_blew += 1
		exploded.emit(mid() + Vector2(-60.0 if _blew % 2 else 60.0, -80.0 + 22.0 * _blew), 14.0)
	if _phase_t < BREAK_TIME:
		return
	for i in 2:
		if up(wings[i]):
			wings[i]._go_down(-1.0 if i == 0 else 1.0)
	for l in silos + traps.slice(1, 3) + traps.slice(4, 6):
		if up(l):
			_show(l, true)
			l._go_down()
			prizes.erase(l)  # they fell with their wing
	for p in glass.size():
		glass[p] = Vector2.ZERO
	shield = 0.0  # torn out with them
	shield_regen = 0.0
	exploded.emit(mid(), 30.0)
	phase = BACK
	_phase_t = 0.0
	still = false


func _raid(_delta: float) -> void:
	lane = PackedVector2Array()
	for i in [0, 3]:
		if up(traps[i]):
			traps[i].set_meta("t", 1.0)
	var ahead := Vector2.DOWN.rotated(rotation)
	if phase != BACK and position.y < view().y:
		lane = PackedVector2Array([position, position + ahead * (view().y + 60.0 - position.y) / maxf(ahead.y, 0.1)])
	match phase:
		BACK:
			if absf(mid().y - DIVE_Y) < 8.0 and stun <= 0.0 and mark.is_finite():
				_next(AIMING)
				Sfx.play("beam_up", position)
		AIMING:
			if stun > 0.0 or not mark.is_finite():
				_next(BACK)
				return
			charge = _phase_t / AIM
			if _phase_t >= AIM:
				_next(PLUNGE)
				dived.emit(position)
		PLUNGE:
			if position.y > view().y + H * 0.7:
				_next(BACK)
				rotation = 0.0
				position = Vector2(clampf(mark.x if mark.is_finite() else view().x / 2.0, 200.0, view().x - 200.0), -H * 0.7)


func _next(to: int) -> void:
	phase = to
	_phase_t = 0.0
	led = to == PLUNGE  # that takes it off the screen, over a side as well


func _turn(delta: float) -> void:
	if phase == AIMING:
		if _phase_t < AIM - LOCK and mark.is_finite():
			rotation = rotate_toward(rotation, clampf(wrapf(position.angle_to_point(mark) - PI / 2.0, -PI, PI), -LEAN, LEAN), 1.6 * delta)
	elif phase != PLUNGE:
		super(delta)


func _course(delta: float, f: Vector3) -> Vector2:
	match phase:
		AIMING: return velocity.lerp(Vector2.ZERO, eased(0.15, delta))
		PLUNGE: return velocity.lerp(Vector2.DOWN.rotated(rotation) * DIVE, eased(0.1, delta))
		BACK: return Vector2(0, clampf((DIVE_Y - mid().y) * 3.0, -150.0, 150.0))
	return super(delta, f)


func _go_down(z := 0.0) -> void:
	super(z)
	lane = PackedVector2Array()


func _place(_delta: float) -> void:
	for i in 2:
		if up(wings[i]):
			wings[i].hold(mid(), rotation)
	for i in 16:
		if up(silos[i]):
			silos[i].hold(_at(silos[i]), rotation + (SWEEP if i < 8 else -SWEEP))
	for i in 6:
		if up(traps[i]):
			var at := _at(traps[i])
			var to := at.angle_to_point(mark) - PI / 2.0 if mark.is_finite() and stun <= 0.0 else rotation
			traps[i].hold(at, to)
	for l in silos + traps:
		if up(l):
			l.intangible = intangible or not l.get_meta("on")


func _at(l: Node2D) -> Vector2:
	return mid() + (l.get_meta("at") as Vector2).rotated(rotation)
