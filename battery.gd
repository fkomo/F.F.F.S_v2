extends "res://limb.gd"
## A limb with guns of its own: all of them fire at the player at once, every so many s, faster with its host's fury. The first `tips`
## guns are no part of that: they fire straight away from `centre` of the host, one round each whenever the host says so (`spit`).

var every := Vector2(1.6, 2.8)
var silent := false
var holds := 0.0  # with a smaller share of its pixels left it comes loose and falls
var tips := 0


func _init(def_path: String, owner_ship: Node2D, flip := false) -> void:
	super(def_path, owner_ship, flip)
	_fire_t = randf_range(1.0, every.y)


func _fly(delta: float) -> void:
	super(delta)
	charge = 0.0
	if falling or not hosted() or host.falling or intangible or silent:
		return
	_fire(delta * host.fury())


## Too little of it left: the whole thing drops.
func resolve() -> void:
	super()
	if not falling and not is_queued_for_deletion() and left() < holds:
		exploded.emit(position, 16.0)
		_go_down(1.0 if randf() < 0.5 else -1.0)


func _fire(delta: float) -> void:
	if guns.size() > tips and _reload(delta, CHARGE_TIME):
		_fire_t = randf_range(every.x, every.y)
		for g in charge_points():
			shoot.emit(g, Vector2.ZERO)


## One round from every tip that is left, straight away from p.
func spit(p: Vector2) -> void:
	if falling or stun > 0.0 or silent or intangible:
		return
	for g in mini(tips, guns.size()):
		if _gun_solid(guns[g]) * 2 > gun_px[g]:
			var q := to_global(guns[g] + Vector2(0.5, 0.5) - Vector2(W, H) / 2.0)
			spat.emit(q, p.direction_to(q))


func charge_points() -> PackedVector2Array:
	return gun_positions(tips)
