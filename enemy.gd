extends "res://destructible.gd"
## Enemy plane (nose points down). Flies on its surviving lift/thrust: lopsided damage banks it
## toward the weak side; too little lift and it stalls, spins down (shrinks, top-down view) and
## crashes; it also goes down once every fuel tank it carried has blown. Fires from its surviving guns. Carries a weaker, slower-charging forcefield than the
## player's; it collapses when the plane stalls. A boss (hover_y set) doesn't fly past: it comes
## down to hover_y and sweeps across the screen until it is brought down.
## A ship with `spin` (Triskel) turns all the time instead of banking; a lost arm makes it wobble.
## A shield bearer (Lantern: a part with "field") links to every ship within reach and feeds its shield:
## LINK_BOOST x stronger and faster, in the bearer's colour, until its emitter is lost (links, fed; main draws
## the links with Fx.link).

## How it goes down follows the stage (stages/stages.gd `now`): a longer fall through the clouds, burning up
## on the way high in the air, and in space no fall at all: the wreck drifts on, tumbling, and blows up.

## A wave's ship (squad set, main._launch) flies to its place (slot) in the formation, which main._hunt moves after
## the player, or on an attack run (run) at a point near the player; it never flies past or leaves the screen.

## A ship with `prey` set (main._launch) doesn't stall when it loses too much lift: it dives at the prey once,
## and goes down when it has missed.

signal shoot(pos: Vector2)
signal dived(pos: Vector2)  # it gave up flying and goes for its prey
signal crashed(pos: Vector2)  # hit the ground after a stall; main picks the effect by terrain

const STALL := 0.6  # falls when lift < 60 % of the original
const FALL_TIME := 2.0
const SHIELD := 40.0  # the player's is 100
const LINK_BOOST := 2.5  # a fed ship's shield: this x stronger, and recharges this x faster
const LINK_HOLD := 0.2  # s a ship stays fed after its link breaks
const LINK_COLOR := Color(0.45, 0.94, 0.97)
const EMITTER_DEATH := 0.5  # no links with less than this share of the emitter left
const DIVE_SPEED := 260.0
const DIVE_TURN := 1.5  # rad/s
const DIVE_TIME := 4.0  # s before it goes down anyway
const WOBBLE := 60.0  # px/s a spinning ship is swung around per unit of lost lift

static var slow := 1.0  # time runs this fast for every enemy (the SLOW TIME power-up)
var speed := 40.0
var hover_y := NAN  # set: stay at this height and sweep side to side (the boss)
var squad := {}  # set: flies in this formation (main.squad) at its place `slot` from the middle, never past
var slot := Vector2.ZERO
var run := 0.0  # s left of an attack run, flying to run_to (main._hunt) instead of its place
var run_to := Vector2.ZERO
var run_side := 0.0  # how far beside the player the run aims
var falling := false
var prey: Node2D  # set: a kamikaze, and whom it dives at
var diving := false
var _dive_t := 0.0
var fire_interval := Vector2(1.2, 2.6)  # random seconds between bursts
var stun := 0.0  # s its guns stay silent (Arc)
var pulled := 0.0  # s since a gravity well dragged it, counting down from 1 (main._pull)
var links := []  # a shield bearer: the ships it feeds this frame
var fed := 0.0  # s this ship's shield is still fed by a bearer
var _boosted := false  # shield_max and shield_regen are LINK_BOOST x
var _own_color := Color()  # shield_color while not fed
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
		shield_color = LINK_COLOR


func _process(delta: float) -> void:
	super(delta * slow)


## 0 .. 1: how far its fall has gone.
func fallen() -> float:
	return _fall_t / (FALL_TIME * Stages.now.fall)


## One frame of the dive at `prey`. false = it is over, or there was none: the ship falls.
func _dive(delta: float) -> bool:
	if not is_instance_valid(prey) or prey.is_queued_for_deletion() or out_of_fuel() or _dive_t >= DIVE_TIME \
			or position.y > prey.position.y + H / 2.0:
		return false
	if not diving:
		diving = true
		shield = 0.0
		shield_max = 0.0
		dived.emit(position)
	_dive_t += delta
	pulled -= delta
	rotation = rotate_toward(rotation, position.angle_to_point(prey.position) - PI / 2, DIVE_TURN * delta)
	velocity = Vector2(0, DIVE_SPEED).rotated(rotation)
	position += velocity * delta
	return true


## A shield bearer's links, once a frame: every ship flying within field_r of it gets its shield fed (fed),
## until the emitter is lost or the bearer goes down.
func _link_tick(delta: float) -> void:
	fed -= delta
	if fed > 0.0 and not _boosted:  # being fed: a stronger, faster shield in the bearer's colour
		_boosted = true
		_own_color = shield_color
		shield_max *= LINK_BOOST
		shield_regen *= LINK_BOOST
		shield_color = LINK_COLOR
	elif fed <= 0.0 and _boosted:
		_boosted = false
		shield_max /= LINK_BOOST
		shield_regen /= LINK_BOOST
		shield = minf(shield, shield_max)
		shield_color = _own_color
	links.clear()
	if emitter < 0 or falling or intangible or count[emitter] < EMITTER_DEATH * total[emitter] or not is_inside_tree():
		return
	for e in get_tree().get_nodes_in_group("enemies"):
		if e != self and not e.intangible and not e.falling and not e.diving and e.shield_max > 0.0 \
				and e.position.distance_to(position) < field_r:
			links.append(e)
			e.fed = LINK_HOLD


## Where the links start: the emitter's centre, global.
func emitter_pos() -> Vector2:
	return to_global(centroid[emitter] - Vector2(W, H) / 2.0)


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
	_link_tick(delta)
	_shield_tick(delta)
	var view := get_viewport_rect().size if is_inside_tree() else Vector2(INF, INF)
	if (falling or squad.is_empty()) and (position.y > view.y + H or position.x < -H or position.x > view.x + H):
		queue_free()


func _fly(delta: float) -> void:
	_t += delta
	if falling:
		_fall_t += delta
		var k := fallen()
		position += velocity * delta
		if Stages.now.falls == "drift":  # nothing to fall to: it tumbles on and blows up
			rotation += _spin * 0.3 * delta
			modulate = Color.WHITE.darkened(0.3 * k)
		else:
			rotation += _spin * delta
			altitude = 1.0 - k * k  # gravity: slow at first, then fast
			modulate = Color.WHITE.darkened(0.45 * k)
			if Stages.now.falls == "burn":
				modulate = Color.WHITE.lerp(Color(1.0, 0.55, 0.25), minf(k * 1.5, 1.0))
				modulate.a = clampf((1.0 - k) * 3.0, 0.0, 1.0)
		if k >= 1.0:
			crashed.emit(global_position)
			destroyed.emit(global_position)
			queue_free()
		return

	var f := flight()
	if diving or f.x < STALL or out_of_fuel():
		if _dive(delta):
			return
		diving = false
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
	if not squad.is_empty():  # to its place in the formation, or at the player on an attack run
		run -= delta
		var goal: Vector2 = run_to if run > 0.0 else squad.at + slot
		var k := 6.0 if squad.get("fast", false) else 1.0  # keeps up with a formation coming in fast
		velocity = ((goal - position) * k).limit_length(pace * 3.0 * k) + Vector2(cos(_t * 1.5) * 15.0, 0)
		if spin != 0.0:
			velocity += Vector2(f.z * WOBBLE, 0).rotated(rotation)
	elif spin != 0.0:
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
	_fire_t -= delta * (2.0 if run > 0.0 else 1.0)  # an attack run fires twice as often
	if _fire_t <= 0.0 and stun <= 0.0 and position.y > 0:
		_fire_t = randf_range(fire_interval.x, fire_interval.y)
		for g in gun_positions():
			shoot.emit(g)
