extends "res://limb.gd"
## A limb with guns of its own: all of them fire at the player at once, every so many s, faster with its host's fury. The first `tips`
## guns are no part of that: they fire straight away from `centre` of the host, one round each whenever the host says so (`spit`).

var every := Vector2(1.6, 2.8)
var silent := false
var holds := 0.0  # with a smaller share of its pixels left it comes loose and falls
var tips := 0
var bare := false  # its host's shield is not for it
var dark := false  # its lamps are out
var feeder: Node2D  # as long as this body is up, this one has a shield of its own, GUARD strong and fast to come back

const GUARD := 110.0
const GUARD_REGEN := 40.0  # per s
const GUARD_DELAY := 1.2  # s


func _init(def_path: String, owner_ship: Node2D, flip := false) -> void:
	super(def_path, owner_ship, flip)
	_fire_t = randf_range(1.0, every.y)


func _fly(delta: float) -> void:
	super(delta)
	charge = 0.0
	if falling or not hosted() or host.falling or intangible or silent:
		return
	_fire(delta * host.fury())
	_repeat(delta)


func _tick(delta: float) -> void:
	super(delta)
	if dark:
		lamp_power = move_toward(lamp_power, 0.0, 2.0 * BLACKOUT * delta)


func fed_now() -> bool:
	return feeder != null and is_instance_valid(feeder) and not feeder.falling and not feeder.is_queued_for_deletion()


func _share() -> void:
	if bare:
		shield = 0.0
		shield_max = 0.0
	elif not fed_now():
		shield_regen = 0.0
		super()
	elif shield_regen == 0.0:  # it starts full
		shield_max = GUARD
		shield = GUARD
		shield_regen = GUARD_REGEN
		shield_delay = GUARD_DELAY
		shield_color = Color(1.0, 0.45, 0.95)


func shield_hit(p: Vector2, cost := -1.0) -> bool:
	if bare:
		return false
	if not fed_now():
		return super(p, cost)
	if shield <= 0.0:
		return false
	shield = maxf(0.0, shield - (shield_cost if cost < 0.0 else cost) / Loops.now.shield)
	_since_hit = 0.0
	if flashes.is_empty() or flashes[-1][1] > 0.08:
		flashes.append([to_local(p), 0.0])
	return true


## A shield it has no part in doesn't mind.
func _struck() -> void:
	if bare or fed_now():
		_since_hit = 0.0
	else:
		super()


## Too little of it left: the whole thing drops.
func resolve() -> void:
	super()
	if not falling and not is_queued_for_deletion() and left() < holds:
		exploded.emit(position, 16.0)
		_go_down(1.0 if randf() < 0.5 else -1.0)


func _fire(delta: float) -> void:
	if guns.size() > tips and _reload(delta, CHARGE_TIME):
		_fire_t = randf_range(every.x, every.y)
		_volley(Vector2.ZERO, tips)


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


func takes_refit() -> bool:
	return guns.size() > tips and not silent


func fit(kind: String, _first := 0) -> void:
	super(kind, tips)
