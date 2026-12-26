extends "res://boss.gd"
## The Sunder, the alternate boss of the Earth: a gun with a ship around it. It turns to you, its coils light up one after another, a lane is
## marked, and a slug ploughs a burning trench down it (`ploughed`; main draws the trench). A rail shot short bends the lane to that
## side, away from where it aims. Without rails it has no slugs, and the chamber between them lies open, throwing its heat out in spirals.

const DIR := "res://enemies/sunder/"
const HOVER := 172.0
const LEAN := 0.38  # rad it turns to either side to aim
const LOAD := 2.4  # s the coils take
const AIM := 1.5  # s the lane shows, the last of them ...
const LOCK := 0.55  # ... and the last of these it stands still
const REST := 2.6  # s after a slug
const HALF := 24.0  # px the slug tears up to either side
const BEND := 0.24  # rad a slug goes off by with one rail short
const COILS := 9
const COIL := Vector2(-22.0, 17.0)  # the first one's height, and how far apart they are
const CHAMBER := Vector2(0.0, -64.0)
const VENT_EVERY := 0.24
const VENT := Vector2(3.6, 1.6)  # s it vents, and the pause after it

var wings := []
var rails := []
var _loading := -2.0  # s: below 0 it rests
var _kick := 0.0  # px it is thrown back
var _vent_t := 0.0
var _vented := 0


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 150.0
	lane_w = HALF


func limbs() -> Array:
	kin = get_instance_id()
	for s in ["l", "r"]:
		var w := Battery.new(DIR + "wing_%s.json" % s, self)
		w.every = Vector2(1.5, 2.8)
		w.holds = 0.6
		wings.append(w)
		var r := Battery.new(DIR + "rail_%s.json" % s, self)
		r.silent = true
		r.holds = 0.5
		r.above = true
		rails.append(r)
	bodies = wings + rails
	prizes = bodies.duplicate()
	_place(0.0)
	return bodies


func reach() -> float:
	return 190.0


func fury() -> float:
	return 1.0 + 0.12 * lost


func railed() -> bool:
	return rails.any(up)


## A third of the bar are the rails.
func health() -> float:
	if falling:
		return 0.0
	var k := 0.65
	for r in rails:
		if up(r):
			k += 0.175 * clampf((r.left() - r.holds) / (1.0 - r.holds), 0.0, 1.0)
	return k * integrity()


## -1: the left rail is short, 1: the right one, 0: both are, or none.
func crooked() -> int:
	var short := [0, 0]
	for i in 2:
		short[i] = int(not up(rails[i]) or rails[i].count[1] < 0.4 * rails[i].total[1])
	return short[1] - short[0]


func aim() -> Vector2:
	return Vector2.DOWN.rotated(rotation - BEND * crooked())


func muzzle() -> Vector2:
	return mid() + Vector2(0, 146).rotated(rotation)


func _act(delta: float) -> void:
	lane = PackedVector2Array()
	_kick = move_toward(_kick, 0.0, 40.0 * delta)
	if mid().y < HOVER * 0.5:
		return
	if not railed():
		_open(delta)
		return
	if stun > 0.0:
		_loading = minf(_loading, 0.0)
		return
	_loading += delta * (fury() if _loading < 0.0 else 1.0)
	if _loading >= LOAD - AIM:
		lane = PackedVector2Array([muzzle(), muzzle() + aim() * (view().y * 1.2)])
	if _loading >= LOAD:
		_loading = -REST
		_kick = 26.0
		ploughed.emit(muzzle(), muzzle() + aim() * (view().y * 1.2), HALF)
		Sfx.play("railgun", muzzle(), 4.0)


## No rails: what heats up in the chamber comes out of it.
func _open(delta: float) -> void:
	_vent_t -= delta
	if _vent_t > 0.0 or stun > 0.0 or fmod(_t, VENT.x + VENT.y) > VENT.x:
		return
	_vent_t = VENT_EVERY
	_vented += 1
	for i in 4:
		var dir := Vector2.from_angle(_vented * 0.21 + TAU * i / 4.0)
		spat.emit(mid() + CHAMBER.rotated(rotation) + dir * 34.0, dir)


func _turn(delta: float) -> void:
	var to := 0.0
	if railed() and mark.is_finite():
		if _loading > LOAD - LOCK:
			return
		to = clampf(wrapf((mid() + CHAMBER).angle_to_point(mark) - PI / 2.0, -PI, PI), -LEAN, LEAN)
	rotation = rotate_toward(rotation, to, 0.5 * delta)


func _course(delta: float, f: Vector3) -> Vector2:
	if _loading > LOAD - AIM:
		return velocity.lerp(Vector2.ZERO, eased(0.1, delta))
	return super(delta, f)


func _fire(_delta: float) -> void:
	charge = clampf(_loading / LOAD, 0.0, 1.0) if railed() and stun <= 0.0 else 0.0


## Its coils, as many as are lit.
func charge_points() -> PackedVector2Array:
	var out := PackedVector2Array()
	for k in int(charge * COILS + 0.5):
		out.append(mid() + Vector2(0, COIL.x + COIL.y * k).rotated(rotation))
	return out


func _go_down(z := 0.0) -> void:
	super(z)
	lane = PackedVector2Array()


func _place(_delta: float) -> void:
	var back := Vector2(0, -_kick).rotated(rotation)
	for l in wings:
		if up(l):
			l.hold(mid(), rotation)
	for l in rails:
		if up(l):
			l.hold(mid() + back, rotation)
