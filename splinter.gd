extends "res://boss.gd"
## The Splinter, the alternate boss of the alien descent: fourteen blades round an eye. Three at a time turn to you, show their lanes, fly down them
## and hang below for a moment before they are called back; until then that side is open. A blade shot down on its way never comes back.
## Those at home throw rounds off their tips. With LAST or fewer it folds them into a spear and dives at you itself, over and over. It
## goes down with the eye.

const DIR := "res://enemies/splinter/"
const HOVER := 162.0
const THROW_EVERY := 4.2  # s
const AIM := 1.2  # s the lanes show
const LOCK := 0.45
const FLY := 560.0  # px/s
const HANG := 0.9  # s
const RETURN := 330.0
const SPREAD := 130.0  # px beside you the two outer ones aim
const TIPS_EVERY := 1.9
const TURN := 0.22  # rad they sway
const LAST := 5
const GATHER := 0.9  # s they need to fold
const DIVE_AIM := 1.3
const DIVE := 430.0
const REST := 4.2  # s open between two dives

enum { HOME, AIMING, OUT, HANGING, BACK }
enum { STAR, FOLDED, PLUNGE, RETURNING, OPEN }
var phase := STAR
var blades := []
var _state := []
var _s := []  # s of it
var _at := []  # the middle of a blade that is not at home ...
var _rot := []  # ... and how it is turned
var _aim := []  # which way it points
var _own := []  # the way it points at home, and how far out its middle is: [angle, px]
var _throw := THROW_EVERY
var _tips := 1.0
var _phase_t := 0.0
var _fold := 0.0  # 0: a star .. 1: a spear


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 120.0


func limbs() -> Array:
	kin = get_instance_id()
	for k in 14:
		var b := Battery.new(DIR + "blade_%d.json" % k, self)
		b.tips = 1
		b.holds = 0.5
		b.lane_w = 13.0
		var out: Vector2 = Vector2(b.W, b.H) / 2.0 - b.pivot
		_own.append([(b.guns[0] - b.pivot).angle(), out])
		_state.append(HOME)
		_s.append(0.0)
		_at.append(Vector2.ZERO)
		_rot.append(0.0)
		_aim.append(Vector2.DOWN)
		blades.append(b)
	bodies = blades.duplicate()
	prizes = blades.duplicate()
	_place(0.0)
	return bodies


func reach() -> float:
	return 170.0


func blades_left() -> int:
	return blades.filter(up).size()


func fury() -> float:
	return 1.0 + 0.05 * lost


func health() -> float:
	return 0.0 if falling else integrity() * (0.4 + 0.6 * blades_left() / 14.0)


func _act(delta: float) -> void:
	_phase_t += delta
	if phase == STAR:
		if blades_left() <= LAST and _state.all(func(s): return s == HOME or s == BACK):
			_to(OPEN)
		elif stun <= 0.0 and position.y > HOVER * 0.6:
			_star(delta)
	else:
		_spear(delta)
	for i in 14:
		if up(blades[i]):
			_guide(i, delta)
		else:
			_state[i] = HOME  # nobody waits for it


func _star(delta: float) -> void:
	_tips -= delta * fury()
	if _tips <= 0.0:
		_tips = TIPS_EVERY
		for i in 14:
			if up(blades[i]) and _state[i] == HOME:
				blades[i].spit(mid())
		Sfx.play("enemy_shot", position)
	_throw -= delta * fury()
	if _throw > 0.0 or not mark.is_finite():
		return
	_throw = THROW_EVERY
	var who := range(14).filter(func(i): return up(blades[i]) and _state[i] == HOME)
	who.shuffle()
	for k in mini(3, who.size()):
		var i: int = who[k]
		_state[i] = AIMING
		_s[i] = 0.0
		blades[i].set_meta("off", [0.0, -SPREAD, SPREAD][k])
	Sfx.play("beam_up", position)


## Where the middle of blade i is at home, and how it is turned.
func _home(i: int) -> Array:
	var r := rotation + sin(_t * 0.45) * TURN * (1.0 - _fold)
	var at: Vector2 = _own[i][1]
	if _fold > 0.0:  # tips down, side by side, the middle one ahead
		var those := range(14).filter(func(j): return up(blades[j]))
		var n := those.find(i) - (those.size() - 1) / 2.0
		var turned := wrapf(PI / 2.0 - _own[i][0], -PI, PI)
		var lean := -n * 0.14
		var far := at.length()
		var spear := Vector2(n * 17.0, 26.0 + far * 0.75 - absf(n) * 13.0)
		return [mid() + at.rotated(r).lerp(spear.rotated(rotation), _fold), lerp_angle(r, rotation + turned + lean, _fold)]
	return [mid() + at.rotated(r), r]


func _guide(i: int, delta: float) -> void:
	var b: Node2D = blades[i]
	_s[i] += delta
	b.lane = PackedVector2Array()
	b.charge = 0.0
	if _state[i] != HOME and b.stun > 0.0 and _state[i] == AIMING:
		_state[i] = BACK
	match _state[i]:
		AIMING:
			var k := clampf(_s[i] / AIM, 0.0, 1.0)
			var home := _home(i)
			_at[i] = home[0]
			if _s[i] < AIM - LOCK and mark.is_finite():
				var to := mark + Vector2(b.get_meta("off"), 0)
				_aim[i] = (_at[i] as Vector2).direction_to(to)
			_rot[i] = lerp_angle(home[1], (_aim[i] as Vector2).angle() - _own[i][0], smoothstep(0.0, 0.5, k))
			b.charge = k
			b.lane = PackedVector2Array([_at[i], _at[i] + _aim[i] * view().length()])
			if _s[i] >= AIM:
				_state[i] = OUT
				_s[i] = 0.0
				dived.emit(_at[i])
		OUT:
			_at[i] += _aim[i] * FLY * delta
			var q: Vector2 = _at[i]
			if q.y > view().y - 24.0 or q.x < 20.0 or q.x > view().x - 20.0 or _s[i] > 2.0:
				_state[i] = HANGING
				_s[i] = 0.0
		HANGING:
			if _s[i] >= HANG:
				_state[i] = BACK
				_s[i] = 0.0
		BACK:
			var home := _home(i)
			_at[i] = (_at[i] as Vector2).move_toward(home[0], RETURN * delta)
			_rot[i] = rotate_toward(_rot[i], home[1], 3.0 * delta)
			if (_at[i] as Vector2).distance_to(home[0]) < 6.0:
				_rot[i] = home[1]
				_state[i] = HOME


func _to(p: int) -> void:
	phase = p
	_phase_t = 0.0
	led = p == PLUNGE or p == RETURNING  # that takes it off the screen and back


func _spear(delta: float) -> void:
	lane = PackedVector2Array()
	lane_w = 46.0
	var folds := phase == FOLDED or phase == PLUNGE
	_fold = clampf(_phase_t / GATHER, 0.0, 1.0) if phase == FOLDED else 1.0 if folds else maxf(0.0, _fold - 1.8 * delta)
	if folds and position.y < view().y:
		var ahead := Vector2.DOWN.rotated(rotation)
		if _phase_t > 0.3 or phase == PLUNGE:
			lane = PackedVector2Array([mid(), mid() + ahead * view().length()])
	match phase:
		OPEN:
			if _phase_t > REST and stun <= 0.0 and mark.is_finite() and position.y > HOVER * 0.6 and _state.all(func(s): return s == HOME or s == BACK):
				_to(FOLDED)
				Sfx.play("beam_up", position)
		FOLDED:
			if stun > 0.0 or not mark.is_finite():
				_to(OPEN)
			elif _phase_t >= GATHER + DIVE_AIM:
				_to(PLUNGE)
				dived.emit(position)
		PLUNGE:
			if mid().y > view().y + 190.0:
				rotation = 0.0
				position = Vector2(clampf(mark.x if mark.is_finite() else view().x / 2.0, 200.0, view().x - 200.0), -190.0)
				_to(RETURNING)
		RETURNING:
			if absf(mid().y - HOVER) < 25.0:
				_to(OPEN)


func _fire(delta: float) -> void:
	charge = clampf(_phase_t / (GATHER + DIVE_AIM), 0.0, 1.0) if phase == FOLDED else 0.0
	if phase == OPEN and stun <= 0.0 and position.y > 0.0:
		_tips -= delta
		if _tips <= 0.0:  # the eye itself
			_tips = 0.32
			for s in [-1.0, 1.0]:
				var dir := Vector2.from_angle(_t * 1.7 * s)
				spat.emit(mid() + dir * 52.0, dir)


func _turn(delta: float) -> void:
	if phase == FOLDED:
		if _phase_t < GATHER + DIVE_AIM - LOCK and mark.is_finite():
			rotation = rotate_toward(rotation, clampf(wrapf(mid().angle_to_point(mark) - PI / 2.0, -PI, PI), -0.7, 0.7), 1.6 * delta)
	elif phase != PLUNGE:
		super(delta)


func _course(delta: float, f: Vector3) -> Vector2:
	match phase:
		FOLDED: return velocity.lerp(Vector2.ZERO, eased(0.12, delta))
		PLUNGE: return velocity.lerp(Vector2.DOWN.rotated(rotation) * DIVE, eased(0.1, delta))
		RETURNING: return Vector2(0, 190)
	return super(delta, f)


func _go_down(z := 0.0) -> void:
	super(z)
	lane = PackedVector2Array()


func _place(delta: float) -> void:
	for i in blades.size():
		if not up(blades[i]):
			continue
		var b: Node2D = blades[i]
		if _state[i] == HOME:
			var h := _home(i)
			b.pin(h[0], h[1])
		else:
			var was := b.position
			b.pin(_at[i], _rot[i])
			b.velocity = (b.position - was) / maxf(delta, 0.001)
			b.stun = maxf(0.0, b.stun)
