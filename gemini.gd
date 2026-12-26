extends "res://enemy.gd"
## Gemini: two ships flying as one. The first (`leads`) makes its twin, the mirrored copy. Side by side in their place they are
## harmless; then they open out, a wire sparks up between their emitters (`wire`; main._move_wires does the cutting), and they sweep
## down the screen and back up. With one of them gone the other comes for the player, whipping the loose end about.

const NEAR := 64.0  # px between them at rest ...
const APART := 260.0  # ... and with the wire out
const WAIT := Vector2(2.5, 4.0)  # s at rest
const OPEN_TIME := 1.2  # s they take to open, the wire only sparking
const SWEEP_SPEED := 115.0
const RISE_SPEED := 150.0
const DRIFT := 45.0  # px/s it follows the player across while it sweeps
const FLOOR := 85.0  # px above the bottom edge the sweep ends at
const TILT := 0.22  # rad
const FAST := 190.0  # px/s of one left alone
const WHIP := 90.0  # px of loose wire
const DAZED := 1.2  # s until that lights

enum { REST, OPEN, SWEEP, RISE }
var phase := REST
var twin: Node2D
var leads := true
var mid := Vector2.INF  # between the two
var apart := NEAR
var _place := Vector2.INF  # where the last sweep began, for a pair in no formation
var tilt := 0.0
var _phase_t := randf_range(WAIT.x, WAIT.y)
var _spark := 0  # the part that holds the wire
var _alone := 0.0  # s since it lost its twin


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	_spark = _part_at(W - 1 - 44 if flip else 44, 50)


## The twin is no limb: a ship, and a kill, of its own.
func limbs() -> Array:
	kin = get_instance_id()
	twin = get_script().new("res://enemies/gemini/gemini.json", true)
	twin.twin = self
	twin.leads = false
	twin.kin = kin
	twin.process_priority = 1
	mid = position
	twin.position = position + Vector2(NEAR / 2.0, 0)
	position.x -= NEAR / 2.0
	return [twin]


func _paired() -> bool:
	return is_instance_valid(twin) and not twin.is_queued_for_deletion() and not twin.falling


func _holds() -> bool:
	return count[_spark] * 2 > total[_spark] and stun <= 0.0


func _end() -> Vector2:
	return to_global(centroid[_spark] + Vector2(0.5, 0.5) - Vector2(W, H) / 2.0)


func _turn(delta: float) -> void:
	rotation = lerp_angle(rotation, (tilt if leads else twin.tilt) if _paired() else flight().z * 0.6, minf(1.0, delta * 6.0))


func _course(delta: float, f: Vector3) -> Vector2:
	var view := get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)
	wire = PackedVector2Array()
	run -= delta
	if not _paired():
		return _widow(delta, f, view)
	if not leads:
		if squad.is_empty():
			squad = twin.squad
			slot = twin.slot
		return ((twin.mid + Vector2(twin.apart / 2.0, 0).rotated(twin.tilt)) - position) * 8.0
	if phase == REST:
		_place = mid
	var home: Vector2 = _place if squad.is_empty() else squad.at + slot
	_phase_t -= delta
	match phase:
		REST:
			apart = move_toward(apart, NEAR, 150.0 * delta)
			tilt = move_toward(tilt, 0.0, delta)
			mid = mid.lerp(home, minf(1.0, delta * (8.0 if squad.get("fast", false) else 3.0)))
			if _phase_t <= 0.0 and mark.is_finite() and not squad.get("fast", false) and _holds() and twin._holds():
				phase = OPEN
				_phase_t = OPEN_TIME
				Sfx.play("beam_up", mid)
		OPEN:
			apart = move_toward(apart, APART, (APART - NEAR) / OPEN_TIME * delta)
			if _phase_t <= 0.0:
				phase = SWEEP
				apart = APART
		SWEEP:
			tilt = move_toward(tilt, sin(_t * 0.9) * TILT, 0.3 * delta)
			mid.y += SWEEP_SPEED * delta
			if mark.is_finite():
				mid.x = move_toward(mid.x, mark.x, DRIFT * delta)
			if mid.y >= view.y - FLOOR:
				phase = RISE
		RISE:
			tilt = move_toward(tilt, 0.0, 0.3 * delta)
			mid = mid.move_toward(Vector2(home.x, minf(home.y, view.y * 0.45)), RISE_SPEED * delta)
			if mid.distance_to(home) < 20.0 or mid.y <= minf(home.y, view.y * 0.45) + 1.0:
				phase = REST
				_phase_t = randf_range(WAIT.x, WAIT.y)
	mid.x = clampf(mid.x, apart / 2.0 + 40.0, view.x - apart / 2.0 - 40.0)
	if phase != REST:
		if _holds() and twin._holds():
			charge = 1.0 - _phase_t / OPEN_TIME if phase == OPEN else 1.0
			wire = PackedVector2Array([_end(), twin._end()])
			live = phase != OPEN
		else:  # the wire is gone: back up to their place
			phase = RISE
	return ((mid - Vector2(apart / 2.0, 0).rotated(tilt)) - position) * 8.0


func _widow(delta: float, f: Vector3, view: Vector2) -> Vector2:
	_alone += delta
	if not mark.is_finite():
		return velocity.lerp(Vector2.ZERO, eased(0.05, delta))
	if _holds() and _alone > DAZED:
		var from := _end()
		wire = PackedVector2Array([from, from + Vector2.DOWN.rotated(sin(_t * 4.0) * 1.3) * WHIP])
		live = true
		charge = 1.0
	var goal := (mark + Vector2(sin(_t * 1.7) * 150.0, -130.0 + sin(_t * 1.1) * 50.0)).clamp(Vector2(40, 60), view - Vector2(40, 60))
	return velocity.lerp(((goal - position) * 2.5).limit_length(FAST * (0.4 + 0.6 * f.y)), eased(0.06, delta))


func charge_points() -> PackedVector2Array:
	return wire


func _go_down(z := 0.0) -> void:
	super(z)
	wire = PackedVector2Array()
