extends "res://boss.gd"
## The Zenith, boss of the Alien city and the last of all: the mothership, a disc 1280 px across of which only the front fits on the screen.
## It has eight sides, each three decks (`Deck`) with guns in the rim, a piece of the city behind them, and one of four kinds of weapons:
## triple turrets that shell marked places, runways that send fighters (wasp.gd), silos (missile.gd) or stones with beams. It turns side
## after side to the player; what is broken stays broken. Shots fly over the rim to a weapon of the side in front that is open. With all
## of them gone the power behind that side lies open, and with that the side is wrecked. After WRECKS sides the disc breaks up and this body
## drops out of its middle: the heart, which turns and fires in spirals, with a gap for every turret it has lost. Sides that can't be
## seen sleep.

const DIR := "res://enemies/zenith/"
const Missile := preload("res://missile.gd")
const Fighter := preload("res://wasp.gd")
const RISE := -378.0  # y of the middle of the disc
const COME := 130.0  # px/s it comes down
const DECK_R := 545.0  # px from there to the middle of a deck, ...
const CITY_R := 412.0
const CELL_R := 462.0
const SIDES := 8
const STEP := TAU / SIDES
const KINDS := ["triple", "runway", "silo", "stone"]  # twice round
const PLACES := {"triple": [[516.0, -10.5], [516.0, 10.5]], "runway": [[524.0, -14.0], [524.0, 0.0], [524.0, 14.0]],
	"silo": [[500.0, -15.0], [546.0, -15.0], [500.0, 0.0], [546.0, 0.0], [500.0, 15.0], [546.0, 15.0]],
	"stone": [[516.0, -16.0], [516.0, -5.5], [516.0, 5.5], [516.0, 16.0]]}  # px from the middle, degrees from the middle of the side
const HOLDS := {"triple": 0.82, "runway": 0.91, "silo": 0.76, "stone": 0.84}
const WIDE := {"triple": 46.0, "runway": 38.0, "silo": 23.0, "stone": 18.0}  # px to either side of it that shots fly over the rim
const AWAKE := 1.25  # rad from the front
const TURN_EVERY := 20.0  # s
const LINGER := 14.0  # s longer when no more than half of its weapons are left
const TURN_TIME := 2.6
const CELL_TIME := 16.0  # s at least that it stays when the power lies open
const CELL_HOLDS := 0.76
const WRECKS := 4
const TILT := 0.035  # rad
const LOADING := 1.8  # s a triple turret loads
const TRIPLE_EVERY := 5.2
const TOUCHY := 80.0  # px shot off it while it loads blow it up
const SHELL := Vector2(44.0, 1.3)  # px, s
const SHELL_GAP := 104.0
const FIGHTER_EVERY := 3.6
const FIGHTERS := 4  # in the air at once
const SILO_EVERY := 3.6
const OPEN_TIME := 2.8
const LAUNCH := 1.4
const AIM := 1.2  # s the lines of the stones show ...
const BURN := 2.0
const REST := 0.8
const PAIRS := [[0, 2], [1, 3], [0, 3], [1, 2]]
const COLOR := Color("ff7ae8")
const BREAK_TIME := 2.6
const HEART_Y := 160.0
const HEART_SHIELD := 200.0
const HEART_ROOM := 250.0
const HEART_SPEED := 85.0
const SPIN := 0.6  # rad/s
const SPIRAL := 0.4  # s between its rounds
const BACK := Vector2(8.0, 1.1)  # s until it turns the other way round, s that takes

## A part of the disc with guns: shots fly over it to what is open further back.
class Deck extends "res://battery.gd":
	func hit(local: Vector2, crater := 1) -> bool:
		return part_at(local) >= 0 and not intangible and hosted() and not host.over(to_global(local)) and super(local, crater)


## Three barrels. It glows while it loads, and what is shot off it then sets off its shells.
class Triple extends "res://battery.gd":
	var wait := randf_range(2.4, 3.2)
	var _whole := 0.0  # px it had when it began to load

	func _px() -> float:
		var n := 0.0
		for c in count:
			n += c
		return n

	func _fire(delta: float) -> void:
		if stun > 0.0:
			return
		if wait > LOADING and wait - delta <= LOADING:
			_whole = _px()
		wait -= delta
		charge = clampf(1.0 - wait / LOADING, 0.0, 1.0)
		if wait <= 0.0:
			wait = TRIPLE_EVERY
			_whole = 0.0
			host.shell(self)

	func resolve() -> void:
		super()
		if _whole > 0.0 and not falling and not silent and _whole - _px() >= TOUCHY:
			exploded.emit(position, 34.0)
			host.crater(position, 26)
			_go_down()


enum { COMING, FACING, TURNING, BREAKING, DROPPING, HEART }
var phase := COMING
var sides := []  # each {kind, decks, city, arms, cell, open, wrecked}
var front_side := 0
var _phase_t := 0.0
var _side_t := 0.0  # s this side has faced the player
var _turned := 0.0  # rad the disc has
var _from := 0.0
var _wave_t := 1.2
var _wave := 0
var _beam_t := 0.0
var _out := []  # its fighters in the air
var _open := PackedVector3Array()  # x, y and half the width of what shots fly over the rim to
var _blew := 0
var _way := 1.0
var _spiral_t := 0.0
var _shells_t := 6.0


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = RISE
	intangible = true
	bob = 6.0


func limbs() -> Array:
	kin = get_instance_id()
	var low := []
	var floors := []
	var high := []
	for s in SIDES:
		var kind: String = KINDS[s % 4]
		var side := {"kind": kind, "decks": [], "arms": [], "open": false, "wrecked": false}
		side.city = Deck.new(DIR + "city.json", self)
		side.city.silent = true
		low.append(side.city)
		for j in 3:
			var d := Deck.new(DIR + ("deck_1.json" if j == 1 else "deck_0.json"), self, j == 2)
			d.every = Vector2(3.4, 6.0)
			side.decks.append(d)
			floors.append(d)
		for at in PLACES[kind]:
			var a: Node2D = Triple.new(DIR + "triple.json", self) if kind == "triple" else Battery.new(DIR + kind + ".json", self)
			a.holds = HOLDS[kind]
			a.tips = 1 if kind == "stone" else 0
			a.silent = true
			a.set_meta("t", 0.0)
			side.arms.append(a)
			high.append(a)
			prizes.append(a)
		side.cell = Battery.new(DIR + "cell.json", self)
		side.cell.holds = CELL_HOLDS
		side.cell.silent = true
		high.append(side.cell)
		prizes.append(side.cell)
		sides.append(side)
	bodies = low + floors + high
	for b in bodies:
		b.bare = true
	_place(0.0)
	return bodies


func reach() -> float:
	return -RISE + 280.0


func fury() -> float:
	return 1.0 + 0.12 * wrecked()


func wrecked() -> int:
	return sides.filter(func(s): return s.wrecked).size()


## 60 % of the bar are the four sides that go furthest down, the rest is the heart.
func health() -> float:
	if falling:
		return 0.0
	if phase >= BREAKING:
		return 0.4 * integrity()
	var done := []
	for s in sides:
		done.append(1.0 if s.wrecked else 0.7 * (1.0 - float(s.arms.filter(up).size()) / s.arms.size()))
	done.sort()
	return 0.4 + 0.15 * (WRECKS - done.slice(-WRECKS).reduce(func(a, b): return a + b))


## Is global p in front of something open? Then a shot there flies on to it.
func over(p: Vector2) -> bool:
	for o in _open:
		if absf(p.x - o.x) < o.z and p.y > o.y:
			return true
	return false


## A hole in whatever deck is at global p.
func crater(p: Vector2, r: int) -> void:
	for d in sides[front_side].decks:
		if up(d) and d.part_at(d.to_local(p)) >= 0:
			d.blast(d.to_local(p), r)


## A salvo: three shells beside each other, across the way it fires.
func shell(t: Node2D) -> void:
	if not mark.is_finite() or phase != FACING:
		return
	var there: Array = range(3).filter(func(g): return t.count[1 + g] > t.total[1 + g] / 2)
	var side := t.position.direction_to(mark).orthogonal()
	for g in there:
		marked.emit(mark + side * SHELL_GAP * (g - 1), SHELL.x, SHELL.y)
	for g in t.gun_positions():
		exploded.emit(g, 7.0)


func _act(delta: float) -> void:
	_phase_t += delta
	if phase < DROPPING:
		shield = 0.0
	match phase:
		COMING:
			if absf(position.y - RISE) < 8.0:
				_to(FACING)
		FACING: _face(delta)
		TURNING:
			var k := smoothstep(0.0, 1.0, _phase_t / TURN_TIME)
			_turned = lerpf(_from, -STEP * front_side, k)
			if _phase_t >= TURN_TIME:
				_turned = wrapf(_turned, -PI, PI)
				_to(FACING)
				_side_t = 0.0
				_wave_t = 0.8
				_beam_t = 0.0
		BREAKING: _break_up()
		DROPPING:
			if position.y > HEART_Y - 12.0:
				_to(HEART)
		HEART: _heart(delta)
	if phase != FACING:
		beams = []
		_open.clear()


func _to(p: int) -> void:
	phase = p
	_phase_t = 0.0


func _face(delta: float) -> void:
	var side: Dictionary = sides[front_side]
	_side_t += delta
	var arms: Array = side.arms.filter(up)
	if arms.is_empty() and not side.open and not side.wrecked:
		side.open = true
		_side_t = minf(_side_t, TURN_EVERY - CELL_TIME)
		Sfx.play("shield_down", side.cell.position)
	if side.open and not up(side.cell):
		_wreck(side)
		return
	if _side_t >= TURN_EVERY + (LINGER if arms.size() * 2 <= side.arms.size() and not side.open else 0.0):
		_turn_on()
		return
	_open.clear()
	for a in arms + ([side.cell] if side.open else []):
		if side.kind != "silo" or a == side.cell or a.get_meta("t") > 0.0:
			_open.append(Vector3(a.position.x, a.position.y, 72.0 if a == side.cell else WIDE[side.kind]))
	if stun > 0.0:
		beams = []
		return
	match side.kind:
		"runway": _runways(delta, arms)
		"silo": _silos(delta, arms)
		"stone": _stones(delta, side.arms)


func _wreck(side: Dictionary) -> void:
	side.wrecked = true
	side.open = false
	for d in side.decks:
		if up(d):
			exploded.emit(d.position, 26.0)
			d.blast(d.to_local(d.position + Vector2(randf_range(-30, 30), randf_range(-20, 40))), 24)
	for b in (side.decks + [side.city]).filter(up):
		b.dark = true
		b.silent = true
	if wrecked() >= WRECKS:
		_to(BREAKING)
		_blew = 0
	else:
		_turn_on()


## On to the next side that isn't wrecked.
func _turn_on() -> void:
	beams = []
	_from = _turned
	var n := 1
	while sides[(front_side + n) % SIDES].wrecked and n < SIDES:
		n += 1
	front_side = (front_side + n) % SIDES
	var to := -STEP * front_side
	while _from < to:
		_from += TAU
	for s in sides:
		for a in s.arms:
			if up(a):
				a.set_meta("t", 0.0)
	_to(TURNING)
	Sfx.play("overheat", Vector2(view().x / 2.0, 120.0))


func _runways(delta: float, arms: Array) -> void:
	_out = _out.filter(func(f): return is_instance_valid(f) and not f.falling)
	_wave_t -= delta * fury()
	if _wave_t > 0.0 or arms.is_empty() or _out.size() >= FIGHTERS:
		return
	_wave_t = FIGHTER_EVERY / arms.size() * 2.0
	_wave += 1
	var a: Node2D = arms[_wave % arms.size()]
	var f := Fighter.new(DIR + "fighter.json")
	f.kin = kin
	f.aloft = true
	f.rotation = a.rotation
	f.position = a.position + Vector2.DOWN.rotated(a.rotation) * 30.0
	f.velocity = Vector2.DOWN.rotated(a.rotation) * 160.0
	_out.append(f)
	budded.emit(f)
	Sfx.play("drones", f.position)


func _silos(delta: float, arms: Array) -> void:
	for a in arms:
		var t: float = a.get_meta("t")
		a.set_meta("t", t - delta)
		if t > OPEN_TIME - LAUNCH and t - delta <= OPEN_TIME - LAUNCH:
			var m := Missile.new("res://enemies/nightfall/missile.json", a.rotation * 1.6)
			m.kin = kin
			m.position = a.position
			budded.emit(m)
			Sfx.play("drones", a.position, 6.0)
	_wave_t -= delta * fury()
	if _wave_t <= 0.0:
		_wave_t = SILO_EVERY
		arms.shuffle()
		for a in arms.slice(0, 3):
			if a.get_meta("t") <= 0.0:
				a.set_meta("t", OPEN_TIME)
		Sfx.play("beam_up", Vector2(view().x / 2.0, 120.0))


func _stones(delta: float, all: Array) -> void:
	_beam_t += delta * minf(fury(), 1.4)
	if _beam_t >= AIM + BURN + REST:
		_beam_t = 0.0
		_wave += 1
	var pair: Array = PAIRS[_wave % PAIRS.size()].filter(func(i): return up(all[i]))
	if pair.is_empty():
		pair = range(4).filter(func(i): return up(all[i]))
	var now := []
	if _beam_t < AIM + BURN:
		for i in pair:
			var tip: PackedVector2Array = all[i].gun_positions()
			if not tip.is_empty():
				var dir := Vector2.DOWN.rotated(all[i].rotation)
				now.append({"key": i, "from": tip[0] + dir * 4.0, "dir": dir, "on": _beam_t >= AIM, "charge": clampf(_beam_t / AIM, 0.0, 1.0), "color": COLOR})
	if beams.is_empty() and not now.is_empty():
		Sfx.play("beam_up", Vector2(view().x / 2.0, 120.0))
	shine(now)


func _break_up() -> void:
	if int(_phase_t / 0.14) > _blew:
		_blew += 1
		exploded.emit(Vector2(randf_range(60.0, view().x - 60.0), randf_range(50.0, 210.0)), randf_range(14.0, 30.0))
	if _phase_t < BREAK_TIME:
		return
	prizes.clear()  # they fall with it
	for b in bodies:
		if up(b):
			if b.visible:
				b._go_down(-1.0 if b.position.x < view().x / 2.0 else 1.0)
			else:
				b.queue_free()
	exploded.emit(Vector2(view().x / 2.0, 90.0), 44.0)
	for x in [0.3, 0.7]:
		unloaded.emit("ammo", Vector2(view().x * x, 120.0))
	intangible = false
	hover_y = HEART_Y
	shield_max = HEART_SHIELD
	shield = HEART_SHIELD
	_to(DROPPING)


## Its turrets fire outwards as it turns. Now and then it turns the other way round, and shells fall where the player is.
func _heart(delta: float) -> void:
	shield_max = HEART_SHIELD
	shield = minf(shield, HEART_SHIELD)
	if _phase_t >= BACK.x:
		_phase_t = 0.0
		_way = -_way
	if stun > 0.0:
		return
	var worn := 1.0 - integrity()
	_spiral_t -= delta * (1.0 + 0.5 * worn)
	if _spiral_t <= 0.0 and _phase_t > BACK.y:
		_spiral_t = SPIRAL + maxf(_spiral_t, -delta)
		for g in gun_positions():
			spat.emit(g, mid().direction_to(g))
		Sfx.play("enemy_shot", position)
	_shells_t -= delta * (1.0 + worn)
	if _shells_t <= 0.0 and mark.is_finite():
		_shells_t = 6.0
		for i in 3:
			marked.emit(mark + Vector2(SHELL_GAP * (i - 1), 0), SHELL.x, SHELL.y)


func _fire(_delta: float) -> void:
	pass


func _turn(delta: float) -> void:
	if phase == HEART and stun <= 0.0:
		rotation += SPIN * _way * delta * smoothstep(0.0, BACK.y, _phase_t)


func _course(delta: float, _f: Vector3) -> Vector2:
	match phase:
		HEART:
			var goal := Vector2(view().x / 2.0 + sin(_t * 0.5) * HEART_ROOM, HEART_Y + sin(_t * 0.8) * 26.0)
			return velocity.lerp((goal - mid()).limit_length(HEART_SPEED), eased(0.06, delta))
		DROPPING: return Vector2(0, 230.0)
	var to := Vector2(view().x / 2.0, RISE + (sin(_t * 0.5) * bob if phase != COMING else 0.0))
	return (to - mid()).limit_length(COME)


func _place(delta: float) -> void:
	if phase >= DROPPING:
		return
	var sway := sin(_t * 0.45) * TILT
	for i in SIDES:
		var s: Dictionary = sides[i]
		var a := wrapf(_turned + STEP * i, -PI, PI) + sway
		var awake := absf(a) < AWAKE
		_put(s.city, CITY_R, a, awake)
		for j in 3:
			_put(s.decks[j], DECK_R, a + deg_to_rad(15.0 * (1 - j)), awake)
		var acting := i == front_side and phase == FACING
		for k in s.arms.size():
			var l = s.arms[k]
			if not up(l):
				continue
			var at: Array = PLACES[s.kind][k]
			_put(l, at[0], a + deg_to_rad(at[1]), awake and (s.kind != "silo" or l.get_meta("t") > 0.0))
			l.silent = not acting or s.kind != "triple"
			if s.kind == "triple" and mark.is_finite():
				var to := clampf(wrapf(_spot(at[0], a + deg_to_rad(at[1])).angle_to_point(mark) - PI / 2.0 - l.rotation, -PI, PI), -0.7, 0.7) if acting else 0.0
				var lean: float = move_toward(l.get_meta("lean", 0.0), to, 1.2 * delta)
				l.set_meta("lean", lean)
				l.hold(_spot(at[0], a + deg_to_rad(at[1])), l.rotation + lean)
				l.intangible = not awake
		_put(s.cell, CELL_R, a, awake and s.open)


func _spot(r: float, a: float) -> Vector2:
	return mid() + Vector2.DOWN.rotated(a) * r


func _put(l, r: float, a: float, on: bool) -> void:
	if not up(l):
		return
	if on or l.visible:  # those asleep stay where they fell asleep
		l.hold(_spot(r, a), a)
	l.visible = on
	l.intangible = not on
	l.set_process(on)
