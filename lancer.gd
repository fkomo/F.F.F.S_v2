extends "res://enemy.gd"
## The Lancer: no guns. It turns its drill on the player, marks the lane it will take (`lane`, drawn by main), charges down it past
## the player, and climbs back to its place slowly, its bare tail toward the top.

const WAIT := Vector2(2.5, 4.5)  # s in its place between charges
const AIM_TIME := 1.0  # s the lane shows ...
const LOCK := 0.4  # ... and no longer turns, at the end of that
const AIM_TURN := 2.5  # rad/s
const LEAN := 0.9  # rad off straight down a lane may go
const CHARGE_SPEED := 500.0
const CLIMB_SPEED := 90.0
const REST := 0.6  # s it hangs at the end of its charge
const FLOOR := 95.0  # px above the bottom edge it stops at: the player fits below

enum { HOLD, AIM, CHARGE, CLIMB }
var phase := HOLD
var _phase_t := randf_range(WAIT.x, WAIT.y)
var _from := Vector2.ZERO  # where the last charge began


func _turn(delta: float) -> void:
	match phase:
		HOLD:
			super(delta)
		AIM:
			if _phase_t > LOCK and mark.is_finite():
				var to := clampf(wrapf(position.angle_to_point(mark) - front.angle(), -PI, PI), -LEAN, LEAN)
				rotation = rotate_toward(rotation, to, AIM_TURN * delta)
		CLIMB:
			rotation = rotate_toward(rotation, 0.0, delta)


func _course(delta: float, f: Vector3) -> Vector2:
	var view := get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)
	var ahead := front.rotated(rotation)
	lane = PackedVector2Array()
	if phase == HOLD or phase == AIM:
		if stun > 0.0 or not mark.is_finite() or position.y <= 0.0 or squad.get("fast", false):  # it has to start over
			phase = HOLD
			_phase_t = maxf(_phase_t, 1.0)
		_phase_t -= delta
	match phase:
		HOLD:
			if _phase_t <= 0.0:
				phase = AIM
				_phase_t = AIM_TIME
				Sfx.play("beam_up", position)
			return super(delta, f)
		AIM:
			charge = 1.0 - _phase_t / AIM_TIME
			lane = PackedVector2Array([position, position + ahead * maxf(0.0, view.y - FLOOR - position.y) / maxf(ahead.y, 0.1)])
			if _phase_t <= 0.0:
				phase = CHARGE
				_from = position
				dived.emit(position)
			return Vector2.ZERO
		CHARGE:
			if position.y >= view.y - FLOOR or ahead.y < 0.1 or position.x != clampf(position.x, 40.0, view.x - 40.0):
				phase = CLIMB
				_phase_t = REST
				return Vector2.ZERO
			return ahead * CHARGE_SPEED * (0.4 + 0.6 * f.y)
	_phase_t -= delta
	var home: Vector2 = _from if squad.is_empty() else squad.at + slot
	if _phase_t > 0.0:
		return Vector2.ZERO
	if position.distance_to(home) < 20.0:
		phase = HOLD
		_phase_t = randf_range(WAIT.x, WAIT.y)
	return (home - position).limit_length(CLIMB_SPEED * (0.35 + 0.65 * f.y))


func _go_down(z := 0.0) -> void:
	super(z)
	lane = PackedVector2Array()
