extends "res://destructible.gd"
## Enemy plane (nose points down). Flies on its surviving lift/thrust: lopsided damage banks it
## toward the weak side; too little lift and it stalls, spins down (shrinks, top-down view) and
## crashes; it also goes down once every fuel tank it carried has blown. Fires from its surviving guns. Carries a weaker, slower-charging forcefield than the
## player's; it collapses when the plane stalls.

signal shoot(pos: Vector2)
signal crashed(pos: Vector2)  # hit the ground after a stall; main picks the effect by terrain

const STALL := 0.6  # falls when lift < 60 % of the original
const FALL_TIME := 2.0
const SHIELD := 40.0  # the player's is 100

var speed := 40.0
var falling := false
var fire_interval := Vector2(1.2, 2.6)  # random seconds between bursts
var _spin := 0.0
var _fall_t := 0.0
var _fire_t := 1.0
var _t := 0.0


func _init(def_path: String) -> void:
	super(def_path)
	shield_max = SHIELD
	shield = SHIELD
	shield_delay = 3.0
	shield_regen = 10.0
	shield_color = Color(1.0, 0.45, 0.6)


func _tick(delta: float) -> void:
	_fly(delta)
	_shield_tick(delta)
	var view := get_viewport_rect().size if is_inside_tree() else Vector2(INF, INF)
	if position.y > view.y + H or position.x < -H or position.x > view.x + H:
		queue_free()


func _fly(delta: float) -> void:
	_t += delta
	if falling:
		_fall_t += delta
		var k := _fall_t / FALL_TIME
		rotation += _spin * delta
		altitude = 1.0 - k * k  # gravity: slow at first, then fast
		modulate = Color.WHITE.darkened(0.45 * k)
		position += velocity * delta
		if k >= 1.0:
			crashed.emit(global_position)
			destroyed.emit(global_position)
			queue_free()
		return

	var f := flight()
	if f.x < STALL or out_of_fuel():
		falling = true
		intangible = true  # it is below the bullets now
		shield = 0.0
		z_index = -2  # sinks below the planes still flying
		_spin = 3.0 * (signf(f.z) if f.z != 0.0 else 1.0)
		return
	# lost lift on the left (turn > 0) -> nose swings toward -x (positive rotation, nose = +y)
	rotation = lerp_angle(rotation, f.z * 0.8, delta * 2.0)
	velocity = Vector2(0, speed * (0.35 + 0.65 * f.y)).rotated(rotation) + Vector2(cos(_t * 1.5) * 15.0, 0)
	position += velocity * delta

	_fire_t -= delta
	if _fire_t <= 0.0 and position.y > 0:
		_fire_t = randf_range(fire_interval.x, fire_interval.y)
		for g in gun_positions():
			shoot.emit(g)
