extends "res://enemy.gd"
## What the Hive launches, and the Zenith's runways send: small, quick, no shield, one gun. It darts to and fro above the player, faces it and
## fires straight ahead. No kill and no crate, but the wave isn't over while one flies.

const FAST := 150.0  # px/s
const AGILE := 5.0  # rad/s it turns at
var _way := randf() * TAU  # where in its dance it is


func _init(def_path: String, flip := false, image: Image = null) -> void:
	super(def_path, flip, image)
	shield_max = 0.0
	shield = 0.0
	minor = true
	face_turn = AGILE
	fire_interval = Vector2(1.5, 2.8)
	pulled = 0.85  # eased out from over its Hive instead of pushed (main._separate)
	_fire_t = 1.2


func _course(delta: float, f: Vector3) -> Vector2:
	if not mark.is_finite():
		return Vector2(0, FAST)
	var view := get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)
	var goal := mark + Vector2(sin(_t * 1.3 + _way) * 170.0, -170.0 + sin(_t * 2.1 + _way) * 50.0)
	goal = goal.clamp(Vector2(20, 30), view - Vector2(20, 120))
	return velocity.lerp(((goal - position) * 2.5).limit_length(FAST * (0.4 + 0.6 * f.y)), eased(0.08, delta))
