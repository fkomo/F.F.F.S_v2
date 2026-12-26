extends "res://enemy.gd"
## The Cyclone, boss of the alien descent: a hub with an eye behind two shutters, and two rotors of three blades turning against each
## other (blade.gd). All of them are limbs (limb.gd), so each has its own pixels and a cut checks only that body; this body is the hub.
## Hits on the front rotor push it, away from the player (`pushed`): on the side where the blades come down they brake it, on the other
## they speed it up. Stopped, both rotors settle with a gap in front of the hub, the shutters open and the eye is bare for OPEN_TIME s;
## then it starts again the other way round. It goes down with its eye (its integrity counts as this body's), or without any blade.
## With two front blades lost (BARE) it can't shut the eye any more: the rear one races, and the eye itself fires spirals.

const Limb := preload("res://limb.gd")
const Blade := preload("res://blade.gd")
const DIR := "res://enemies/cyclone/"
const HOVER := 190.0  # px from the top
const SPAN := 210.0  # px from the middle to its blade tips
const SPIN := 0.9  # rad/s of the front rotor
const REAR := 0.75  # the rear one turns this x as fast, the other way
const WIND_UP := 0.6  # rad/s per s it starts with; until it is at speed nothing brakes it
const RECOVER := 0.08  # rad/s per s it comes back to speed with, once left alone for a moment
const PUSH := 0.006  # rad/s a hit SPAN / 2 px off the middle changes its spin by ...
const PUSH_MAX := 0.36  # ... and rad/s per s that all of them can
const TOO_FAST := 1.7  # x SPIN, the most it can be pushed to
const STOPPED := 0.05  # rad/s
const LANE := Vector2(22.0, 98.0)  # deg the front and the rear rotor stop at, any third of a turn from it: the gap is below the hub
const SETTLE := 0.7  # s they take to get there
const OPEN_TIME := 4.0
const FLINCH := 0.17  # once the eye has lost this much in one opening it sinks out of reach and the shutters close
const SHUT_TIME := 0.5  # s the shutters take
const GAPE := 28.0  # px each slides aside
const THROW := Vector2(9.0, 13.0)  # s between thrown blades
const FURY := 0.3  # faster fire for each front blade cut short
const BARE_SPIN := 1.3  # x SPIN, once the front rotor is wrecked
const EYE_EVERY := 3.0  # s: the eye glows for EYE_GLOW of them and fires for the last EYE_BURST
const EYE_GLOW := 0.8
const EYE_BURST := 1.6
const EYE_RATE := 0.11
const LURCH := 55.0  # px/s a lost blade swings it about
const RISE := 45.0  # px it goes up while a blade is away: room for the player inside the loop

## A light in a socket: shot in two it stays where it is, until too little of it is left.
class Eye extends "res://limb.gd":
	func resolve() -> void:
		if integrity() <= 0.0:
			super()
		_holes.clear()


enum { TURNING, OPEN, BARE }
var phase := TURNING
var rate := 0.0  # rad/s of the front rotor
var way := 1.0  # which way it turns
var turns := Vector2.ZERO  # rad: front, rear
var gape := 0.0  # 0 shut .. 1 open
var front_blades := []
var rear_blades := []
var eye: Node2D
var shutters := []
var _phase_t := 0.0
var _winding := true  # getting up to speed
var _push := 0.0
var _calm := 0.0  # s since it was last pushed
var _spark_t := 0.0
var eye_charge := 0.0
var _eye0 := 1.0  # its integrity when the shutters opened
var _flinched := false
var _shot_t := 0.0
var _throw_t := randf_range(THROW.x, THROW.y)
var _from := Vector2.ZERO  # turns when it stopped
var _to := Vector2.ZERO


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	way = 1.0 if randf() < 0.5 else -1.0


func limbs() -> Array:
	kin = get_instance_id()
	for i in 3:
		rear_blades.append(Blade.new(DIR + "rear.json", self, false, i))
		front_blades.append(Blade.new(DIR + "blade.json", self, true, i))
	eye = Eye.new(DIR + "eye.json", self)
	shutters = [Limb.new(DIR + "shutter.json", self), Limb.new(DIR + "shutter.json", self, true)]
	_place(0.0)
	return rear_blades + front_blades + [eye] + shutters


func reach() -> float:
	return SPAN


func _up(l) -> bool:  # untyped: it may be freed
	return is_instance_valid(l) and not l.is_queued_for_deletion() and not l.falling


func spinning() -> bool:
	return phase == TURNING


## A blade with most of it left, not a stump.
func _long(b) -> bool:
	return _up(b) and b.left() > 0.6


## x as fast it fires, faster with every front blade cut short.
func fury() -> float:
	return 1.0 + FURY * front_blades.filter(func(b): return not _long(b)).size()


func integrity() -> float:
	return minf(super(), eye.integrity() if _up(eye) else 0.0) if eye != null or not front_blades.is_empty() else super()


## The boss bar: the closer of its two ways down, the eye (or hub) and the last blade.
func health() -> float:
	var blades := 0.0
	for b in front_blades + rear_blades:
		blades += b.left() / 6.0 if _up(b) else 0.0
	return 0.0 if falling else minf(integrity(), blades)


## A hit on the front rotor at global p, worth n hits: it pushes the way the shot came, from the player.
func pushed(p: Vector2, n: float) -> void:
	if phase != TURNING or _winding or not mark.is_finite():
		return
	var arm := (p - position).cross(mark.direction_to(p)) / (SPAN / 2.0)
	_push = clampf(_push + arm * PUSH * n, -PUSH_MAX * 0.3, PUSH_MAX * 0.3)
	if arm * rate < -0.2 * absf(rate) and _spark_t <= 0.0:
		_spark_t = 0.07
		strained.emit(p)


func _fly(delta: float) -> void:
	if not falling:
		_spin_tick(delta)
		_throw_tick(delta)
		if not _up(eye):
			dirty = true  # resolve() finds it dying
		if not (front_blades + rear_blades).any(_up):
			_go_down()
	super(delta)
	_place(delta)


func _turn(delta: float) -> void:
	rotation = rotate_toward(rotation, 0.0, delta)  # a shockwave may have turned it


func _spin_tick(delta: float) -> void:
	_spark_t -= delta
	_phase_t += delta
	if phase == OPEN:
		var k := smoothstep(0.0, SETTLE, _phase_t)
		turns = Vector2(lerp_angle(_from.x, _to.x, k), lerp_angle(_from.y, _to.y, k))
		if _up(eye) and eye.integrity() < _eye0 - FLINCH:
			_phase_t = maxf(_phase_t, SETTLE + OPEN_TIME)
			_flinched = true
		var bare := _phase_t > SETTLE * 0.7 and _phase_t < SETTLE + OPEN_TIME
		gape = move_toward(gape, 1.0 if bare else 0.0, delta / SHUT_TIME)
		if not bare and gape <= 0.0 and _phase_t > SETTLE:
			phase = TURNING
			_flinched = false
			way = -way
			rate = 0.0
			_winding = true
		return
	if phase == BARE:
		gape = move_toward(gape, 1.0, delta / SHUT_TIME)
		rate = move_toward(rate, SPIN * BARE_SPIN * way, WIND_UP * delta)
		turns += Vector2(rate, -rate * REAR) * delta
		_eye_fire(delta)
		return
	if front_blades.filter(_up).size() < 2:  # one blade alone jams the rotor
		phase = BARE
		_phase_t = 0.0
		Sfx.play("overheat", position, 4.0)
		return
	gape = move_toward(gape, 0.0, delta / SHUT_TIME)
	if _winding:
		rate = move_toward(rate, SPIN * way, WIND_UP * delta)
		_winding = rate != SPIN * way
	else:
		var d := clampf(_push, -PUSH_MAX * delta, PUSH_MAX * delta)
		_push -= d
		_calm = 0.0 if d != 0.0 else _calm + delta
		rate += d
		if _calm > 1.0:
			rate = move_toward(rate, SPIN * way, RECOVER * delta)
		rate = clampf(rate * way, 0.0, SPIN * TOO_FAST) * way
		if absf(rate) < STOPPED:
			_stop()
	turns += Vector2(rate, -rate * REAR) * delta


## The bare eye glows, then throws three spirals of shots, again and again.
func _eye_fire(delta: float) -> void:
	_phase_t = fmod(_phase_t, EYE_EVERY)
	_shot_t -= delta
	var glow := EYE_EVERY - EYE_BURST
	eye_charge = clampf(1.0 - (glow - _phase_t) / EYE_GLOW, 0.0, 1.0) if _phase_t < glow else 0.0
	if _phase_t < glow or _shot_t > 0.0 or stun > 0.0 or position.y <= 0.0:
		return
	_shot_t = EYE_RATE + maxf(_shot_t, -delta)
	for i in 3:
		var dir := Vector2.from_angle(turns.x * 1.5 + TAU * i / 3.0)
		spat.emit(position + dir * 34.0, dir)


## Shot to a standstill: the rotors turn on to the nearest place that leaves the hub's front free.
func _stop() -> void:
	phase = OPEN
	_phase_t = 0.0
	_push = 0.0
	rate = 0.0
	_from = turns
	_eye0 = eye.integrity() if _up(eye) else 0.0
	for i in 2:
		var third := TAU / 3.0
		var lane := deg_to_rad(LANE[i])
		_to[i] = turns[i] + wrapf(lane - turns[i], -third / 2.0, third / 2.0)
	Sfx.play("shield_down", position)


func _throw_tick(delta: float) -> void:
	_throw_t -= delta * fury()
	if _throw_t > 0.0 or phase != TURNING or stun > 0.0 or not mark.is_finite() or position.y < HOVER * 0.7:
		return
	_throw_t = randf_range(THROW.x, THROW.y)
	var held := front_blades.filter(func(b): return _long(b) and b.state == Blade.HELD)
	if held.size() > 0 and front_blades.all(func(b): return not _up(b) or b.state == Blade.HELD):
		held.pick_random().throw_out(way)


## Sweeps across, and stands still while it is open. Without all of its front blades it lurches about as it turns.
func _course(delta: float, _f: Vector3) -> Vector2:
	var view := get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)
	var tx := view.x / 2.0 + sin(_t * 0.25) * maxf(0.0, view.x / 2.0 - SPAN - 20.0)
	var away := front_blades.any(func(b): return _up(b) and b.state != Blade.HELD)
	var goal := Vector2(tx, hover_y + sin(_t * 0.4) * 15.0 - (RISE if away else 0.0))
	if phase == OPEN:
		return velocity.lerp(Vector2.ZERO, eased(0.1, delta))
	velocity = (goal - position).limit_length(speed)
	for i in 3 if phase == TURNING else 0:
		if not _long(front_blades[i]):
			velocity += Vector2.from_angle(turns.x + TAU * i / 3.0) * LURCH
	return velocity


func _fire(_delta: float) -> void:
	charge = eye_charge  # the guns are on the blades, but for the bare eye


func charge_points() -> PackedVector2Array:
	return PackedVector2Array([position])


func _place(delta: float) -> void:
	var crashed_now := falling and is_queued_for_deletion()  # they went down with it
	for l in front_blades + rear_blades + [eye] + shutters:
		if is_instance_valid(l) and crashed_now and not l.falling:
			l.queue_free()
	if crashed_now:
		return
	for i in 3:
		if _up(front_blades[i]):
			front_blades[i].place(position, rotation + turns.x + TAU * i / 3.0, delta)
		if _up(rear_blades[i]):
			rear_blades[i].place(position, rotation + turns.y + TAU * i / 3.0, delta)
	if _up(eye):
		eye.hold(position, rotation)
		eye.modulate = modulate.darkened(0.6) if _flinched else modulate
		eye.intangible = intangible or _flinched
	for i in 2:
		if _up(shutters[i]):
			shutters[i].hold(position + Vector2(GAPE * gape * (-1.0 if i == 0 else 1.0), 0).rotated(rotation), rotation)
			if gape > 0.5:
				shutters[i].intangible = true  # slid away under the ring
