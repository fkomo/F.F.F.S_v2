extends "res://enemy.gd"
## The Serpent's head. It flies the way it points, winding to and fro around its place in the formation, and its links
## (serpent_link.gd) trail after it. All of them share its shield.

const Link := preload("res://serpent_link.gd")
const CHAIN := ["gun", "plate", "tank", "gun", "plate", "tail"]
const PACE := 130.0  # px/s
const STEER := 2.4  # rad/s
const WIND := Vector2(230.0, 80.0)  # px it strays from its place
const CHAIN_SHIELD := 80.0


func limbs() -> Array:
	kin = get_instance_id()
	shield_max = CHAIN_SHIELD
	shield = CHAIN_SHIELD
	var out := []
	for i in CHAIN.size():
		var l := Link.new("res://enemies/serpent/%s.json" % CHAIN[i], self, self if i == 0 else out[-1])
		l.process_priority = i + 1  # after the one it follows
		out.append(l)
	return out


func _turn(delta: float) -> void:
	var view := get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)
	var at: Vector2 = Vector2(view.x / 2.0, 170.0) if squad.is_empty() else squad.at + slot
	var goal := run_to if run > 0.0 else at + Vector2(sin(_t * 0.7) * WIND.x, sin(_t * 1.3) * WIND.y)
	goal = goal.clamp(Vector2(90, 90), Vector2(view.x - 90.0, view.y * 0.6))
	rotation = rotate_toward(rotation, position.angle_to_point(goal) - front.angle(), STEER * delta)


func _course(delta: float, f: Vector3) -> Vector2:
	run -= delta
	return front.rotated(rotation) * PACE * (0.4 + 0.6 * f.y) * (2.0 if squad.get("fast", false) else 1.0)
