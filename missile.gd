extends "res://enemy.gd"
## A missile of the Nightfall (nightfall.gd) and the Zenith (zenith.gd): it curves toward the player, bursts on what it hits, and burns out after a while. Its
## warhead is a tank, so a shot into its nose blows it up too, and it can take another one with it.

const SPEED := 165.0
const AGILE := 1.2  # rad/s
const LIFE := 5.5  # s
const NEAR := 24.0  # px from the player it bursts at, like a small bomb (main.BOMB) ...
const BURST := 26.0  # ... and as far
const DROP := 0.35  # s it flies straight on before it turns


func _init(def_path: String, heading: float) -> void:
	super(def_path)
	shield_max = 0.0
	shield = 0.0
	minor = true
	aloft = true
	rotation = heading


func _turn(delta: float) -> void:
	if _t > DROP and mark.is_finite():
		rotation = rotate_toward(rotation, position.angle_to_point(mark) - front.angle(), AGILE * delta)
	if is_instance_valid(quarry) and not quarry.is_queued_for_deletion() and position.distance_to(quarry.position) < NEAR:
		marked.emit(position, BURST, 0.01)
		exploded.emit(position, 16.0)
		queue_free()
	if _t > LIFE:
		_go_down()


func _course(_delta: float, _f: Vector3) -> Vector2:
	return front.rotated(rotation) * SPEED * smoothstep(0.0, 0.6, _t + 0.15)


func _fire(_delta: float) -> void:
	pass


## Its warhead is no fuel.
func out_of_fuel() -> bool:
	return false
