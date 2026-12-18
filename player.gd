extends "res://destructible.gd"
## Player ship (nose up). Flies toward the mouse. Lost engines cut top speed, lost wings cut
## agility and make it drift toward the damaged side. A hull-shaped forcefield (destructible.gd)
## absorbs enemy shots; it recharges after SHIELD_DELAY s without a hit. Once it is down, shots
## hit the hull pixels.

const MAX_SPEED := 640.0
const DRIFT := 140.0  # px/s sideways pull per unit of lost lift/thrust imbalance
const SHIELD_MAX := 100.0
const SHIELD_HIT := 12.0  # per enemy bullet
const SHIELD_RAM := 0.4  # per enemy pixel ground away while ramming with the shield up
const SHIELD_DELAY := 1.0  # s without a hit before it recharges
const SHIELD_REGEN := 35.0  # per s

var target := Vector2.ZERO
var bounds := Rect2(0, 0, 720, 480)


func _init(def_path: String) -> void:
	super(def_path)
	shield_max = SHIELD_MAX
	shield = SHIELD_MAX
	shield_cost = SHIELD_HIT
	shield_delay = SHIELD_DELAY
	shield_regen = SHIELD_REGEN


func _tick(delta: float) -> void:
	var f := flight()
	var max_spd := MAX_SPEED * (0.25 + 0.75 * f.y) * (0.4 + 0.6 * f.x)
	velocity = ((target - position) / maxf(delta, 0.001)).limit_length(max_spd)
	velocity.x -= f.z * DRIFT  # lost lift on the left (z > 0) pulls left
	position = (position + velocity * delta).clamp(bounds.position + Vector2(W, H) / 3.0, bounds.end - Vector2(W, H) / 3.0)
	rotation = lerp_angle(rotation, -f.z * 0.6, delta * 3.0)

	_shield_tick(delta)


## Contact with an enemy plane: pixels grind away where the hulls overlap. With the shield up only
## the enemy loses pixels and the shield drains instead. Returns the overlapping pixel count.
func ram(e: Node2D) -> int:
	var shielded := shield > 0.0
	var r := collide(e, shielded)
	if r[0] > 0:
		_since_hit = 0.0
		if shielded:
			shield_hit(r[1], SHIELD_RAM * r[0])
	return r[0]


func hit(local: Vector2, crater := 1) -> bool:
	var h := super(local, crater)
	if h:
		_since_hit = 0.0  # hull hits also hold off the recharge
	return h

