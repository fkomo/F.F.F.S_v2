extends "res://destructible.gd"
## Enemy plane (nose points down). Flies on its surviving lift/thrust: lopsided damage banks it
## toward the weak side; too little lift and it stalls, spins down (shrinks, top-down view) and
## crashes; it also goes down once every fuel tank it carried has blown. Fires from its surviving guns. Carries a weaker, slower-charging forcefield than the
## player's; it collapses when the plane stalls. A boss (hover_y set) doesn't fly past: it comes
## down to hover_y and sweeps across the screen until it is brought down.
## A ship with `spin` (Triskel) turns all the time instead of banking; a lost arm makes it wobble.
## A shield bearer (Lantern: a part with "field") also projects a round field over the ships around it, with
## its own strength. It stops what comes in from outside (main._field_at, _cover) until its emitter is lost.

signal shoot(pos: Vector2)
signal crashed(pos: Vector2)  # hit the ground after a stall; main picks the effect by terrain

const STALL := 0.6  # falls when lift < 60 % of the original
const FALL_TIME := 2.0
const SHIELD := 40.0  # the player's is 100
const FIELD := 120.0  # strength of a shield bearer's field
const FIELD_DELAY := 3.0  # s without a hit before it recharges
const FIELD_REGEN := 15.0  # per s
const FIELD_COLOR := Color(0.45, 0.94, 0.97)
const EMITTER_DEATH := 0.5  # no field with less than this share of the emitter left
const WOBBLE := 60.0  # px/s a spinning ship is swung around per unit of lost lift

var speed := 40.0
var hover_y := NAN  # set: stay at this height and sweep side to side (the boss)
var falling := false
var fire_interval := Vector2(1.2, 2.6)  # random seconds between bursts
var stun := 0.0  # s its guns stay silent (Arc)
var pulled := 0.0  # s since a gravity well dragged it, counting down from 1 (main._pull)
var field := 0.0
var _field_hit_t := 99.0  # s since the field was last hit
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
	if emitter >= 0:
		field = FIELD
		shield_color = FIELD_COLOR


## True if the field is up and global point p lies inside it.
func field_covers(p: Vector2) -> bool:
	return field > 0.0 and not intangible and p.distance_squared_to(position) < field_r * field_r


## A hit on the field at global p: drains it.
func field_hit(p: Vector2, cost: float) -> void:
	field = maxf(0.0, field - cost)
	_field_hit_t = 0.0
	if flashes.is_empty() or flashes[-1][1] > 0.08:
		flashes.append([to_local(p), 0.0])


func _field_tick(delta: float) -> void:
	if emitter < 0:
		return
	_field_hit_t += delta
	if falling or count[emitter] < EMITTER_DEATH * total[emitter]:
		field = 0.0
	elif _field_hit_t >= FIELD_DELAY:
		field = minf(FIELD, field + FIELD_REGEN * delta)


func _draw() -> void:
	super()
	if field > 0.0 and not intangible:
		var k := (0.3 + 0.7 * field / FIELD) * (0.85 + 0.15 * sin(Time.get_ticks_msec() * 0.004))
		draw_circle(Vector2.ZERO, field_r, Color(FIELD_COLOR, 0.1 * k))
		draw_arc(Vector2.ZERO, field_r - 2.5, 0, TAU, 96, Color(FIELD_COLOR, 0.25 * k), 4.0)
		draw_arc(Vector2.ZERO, field_r, 0, TAU, 96, Color(FIELD_COLOR, 0.9 * k), 1.0)


## 1 = intact, 0 = going down: the closest of the three ways down (critical parts, lift above
## STALL, fuel tanks left). The boss bar shows it.
func health() -> float:
	var tanks := 0
	var tanks0 := 0
	for p in skeleton.size():
		tanks += int(explosive[p] > 0)
		tanks0 += int(_tank0[p])
	var k := minf(integrity(), clampf((flight().x - STALL) / (1.0 - STALL), 0.0, 1.0))
	return 0.0 if falling else (minf(k, float(tanks) / tanks0) if tanks0 > 0 else k)


func _tick(delta: float) -> void:
	_fly(delta)
	_field_tick(delta)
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
	if spin != 0.0:
		rotation += spin * delta
	else:  # lost lift on the left (turn > 0) -> nose swings toward -x (positive rotation, nose = +y)
		rotation = lerp_angle(rotation, f.z * 0.8 * clampf(120.0 / W, 0.35, 1.0), delta * 2.0)  # big ships bank less
	var pace := speed * (0.35 + 0.65 * f.y)  # lost thrust slows it
	if spin != 0.0:
		velocity = Vector2(cos(_t * 1.5) * 15.0, pace) + Vector2(f.z * WOBBLE, 0).rotated(rotation)
	elif is_nan(hover_y):
		velocity = Vector2(0, pace).rotated(rotation) + Vector2(cos(_t * 1.5) * 15.0, 0)
	else:
		var view := get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)
		var tx := view.x / 2.0 + sin(_t * 0.25) * maxf(0.0, (view.x - W) / 2.0 - 10.0)
		velocity = (Vector2(tx, hover_y) - position).limit_length(pace)
	position += velocity * delta

	stun -= delta
	pulled -= delta
	_fire_t -= delta
	if _fire_t <= 0.0 and stun <= 0.0 and position.y > 0:
		_fire_t = randf_range(fire_interval.x, fire_interval.y)
		for g in gun_positions():
			shoot.emit(g)
