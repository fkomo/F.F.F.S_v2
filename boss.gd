extends "res://enemy.gd"
## What the big bosses share (vertigo.gd and the others of docs/enemy-design.md section 11; the Cyclone came before it): a body that
## is only one of many. The others are limbs (limb.gd, battery.gd), kept in `bodies` and put in their places by `_place` every frame.
## Its tanks are only bombs: it never goes down because the last has blown. Every second body of `prizes` it loses leaves a box of
## ammo, as nothing else does in a fight this long.

const Limb := preload("res://limb.gd")
const Battery := preload("res://battery.gd")

## A heart: shot in two it stays where it is, until too little of it is left.
class Core extends "res://limb.gd":
	func resolve() -> void:
		if integrity() <= 0.0:
			super()
		_holes.clear()


var bodies := []
var prizes := []  # the bodies whose loss counts
var room := 100.0  # px it sweeps to either side
var bob := 15.0  # px up and down
var still := false  # holds its place
var lost := 0  # of `prizes`
var _spots := {}  # where each of them was last


func up(l) -> bool:  # untyped: it may be freed
	return is_instance_valid(l) and not l.is_queued_for_deletion() and not l.falling


func out_of_fuel() -> bool:
	return false


## Where (0, 0) of its drawing is, global: the point the rest is placed from.
func mid() -> Vector2:
	return to_global(pivot - Vector2(W, H) / 2.0)


## x as fast its bodies fire.
func fury() -> float:
	return 1.0


## Its beams this frame, each with a `key` of its own: one that was there a frame ago goes on (main keeps its end and its burn in it).
func shine(now: Array) -> void:
	var old := {}
	for b in beams:
		old[b.key] = b
	beams = []
	for b in now:
		var was: Dictionary = old.get(b.key, {})
		was.merge(b, true)
		beams.append(was)


func view() -> Vector2:
	return get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)


func reach() -> float:
	return 220.0


func health() -> float:
	return 0.0 if falling else integrity()


func _fly(delta: float) -> void:
	if not falling:
		_count_losses()
		_act(delta)
	super(delta)
	if falling and is_queued_for_deletion():  # crashed: all of it went down together
		for l in bodies:
			if up(l):
				l.queue_free()
	else:
		_place(delta)


func _count_losses() -> void:
	for l in prizes.duplicate():
		if up(l):
			_spots[l] = l.position
			continue
		prizes.erase(l)
		lost += 1
		if lost % 2 == 1 and health() > 0.0:
			unloaded.emit("ammo", (_spots.get(l, position) as Vector2).clamp(Vector2(40, 40), view() - Vector2(40, 200)))


## What it does this frame.
func _act(_delta: float) -> void:
	pass


## Puts its bodies in their places.
func _place(_delta: float) -> void:
	pass


func _turn(delta: float) -> void:
	rotation = rotate_toward(rotation, 0.0, delta)  # a shockwave may have turned it


func _course(delta: float, _f: Vector3) -> Vector2:
	if still:
		return velocity.lerp(Vector2.ZERO, eased(0.08, delta))
	var goal := Vector2(view().x / 2.0 + sin(_t * 0.25) * room, hover_y + sin(_t * 0.4) * bob)
	return (goal - mid()).limit_length(speed)


## All of its own guns at the player at once; most have none, their bodies fire.
func _fire(delta: float) -> void:
	if not guns.is_empty() and _reload(delta * fury(), CHARGE_TIME):
		_fire_t = randf_range(fire_interval.x, fire_interval.y)
		for g in gun_positions():
			shoot.emit(g, Vector2.ZERO)
