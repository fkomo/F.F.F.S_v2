extends "res://destructible.gd"
## Player ship (nose up). Flies toward the mouse. Lost engines cut top speed, lost wings cut
## agility and make it drift toward the damaged side. A forcefield absorbs enemy shots; it
## recharges after SHIELD_DELAY s without a hit. Once it is down, shots hit the hull pixels.

const MAX_SPEED := 640.0
const DRIFT := 140.0  # px/s sideways pull per unit of lost lift/thrust imbalance
const SHIELD_MAX := 100.0
const SHIELD_HIT := 12.0  # per enemy bullet
const SHIELD_RAM := 0.4  # per enemy pixel ground away while ramming with the shield up
const SHIELD_DELAY := 1.0  # s without a hit before it recharges
const SHIELD_REGEN := 35.0  # per s
const SHIELD_R := 40.0
const FLASH_TIME := 0.3

var target := Vector2.ZERO
var bounds := Rect2(0, 0, 720, 480)
var shield := SHIELD_MAX
var flashes := []  # [local direction: Vector2, age: float]
var _since_hit := 99.0


func _tick(delta: float) -> void:
	var f := flight()
	var max_spd := MAX_SPEED * (0.25 + 0.75 * f.y) * (0.4 + 0.6 * f.x)
	velocity = ((target - position) / maxf(delta, 0.001)).limit_length(max_spd)
	velocity.x -= f.z * DRIFT  # lost lift on the left (z > 0) pulls left
	position = (position + velocity * delta).clamp(bounds.position + Vector2(W, H) / 3.0, bounds.end - Vector2(W, H) / 3.0)
	rotation = lerp_angle(rotation, -f.z * 0.6, delta * 3.0)

	_since_hit += delta
	if _since_hit >= SHIELD_DELAY:
		shield = minf(SHIELD_MAX, shield + SHIELD_REGEN * delta)
	for fl in flashes:
		fl[1] += delta
	flashes = flashes.filter(func(fl): return fl[1] < FLASH_TIME)
	queue_redraw()


## Enemy shot reaching the shield bubble at global p. Returns true if the shield absorbed it.
func shield_hit(p: Vector2) -> bool:
	if shield <= 0.0:
		return false
	shield = maxf(0.0, shield - SHIELD_HIT)
	_since_hit = 0.0
	flashes.append([to_local(p).normalized(), 0.0])
	return true


## Contact with an enemy plane: pixels grind away where the hulls overlap. With the shield up only
## the enemy loses pixels and the shield drains instead. Returns the overlapping pixel count.
func ram(e: Node2D) -> int:
	var shielded := shield > 0.0
	var r := collide(e, shielded)
	if r[0] > 0:
		_since_hit = 0.0
		if shielded:
			shield = maxf(0.0, shield - SHIELD_RAM * r[0])
			if flashes.is_empty() or flashes[-1][1] > 0.08:  # one flash per ~5 frames of grinding
				flashes.append([to_local(r[1]).normalized(), 0.0])
	return r[0]


func hit(local: Vector2, crater := 1) -> bool:
	var h := super(local, crater)
	if h:
		_since_hit = 0.0  # hull hits also hold off the recharge
	return h


func _draw() -> void:
	var k := shield / SHIELD_MAX
	if k > 0.0:
		draw_circle(Vector2.ZERO, SHIELD_R, Color(0.45, 0.85, 1.0, 0.06 + 0.1 * k))
		draw_arc(Vector2.ZERO, SHIELD_R, 0, TAU, 48, Color(0.6, 0.95, 1.0, 0.15 + 0.4 * k), 1.0)
	for fl in flashes:
		var t: float = fl[1] / FLASH_TIME
		var at: Vector2 = fl[0] * SHIELD_R
		var a := (fl[0] as Vector2).angle()
		draw_arc(Vector2.ZERO, SHIELD_R, a - 0.7, a + 0.7, 12, Color(0.8, 1.0, 1.0, 0.9 * (1.0 - t)), 2.0)
		draw_circle(at, 2.0 + 6.0 * t, Color(1.0, 1.0, 1.0, 1.0 - t))
