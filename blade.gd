extends "res://limb.gd"
## A blade of the Cyclone (cyclone.gd), pinned to its hub by the pivot. A front one carries three twin turrets: the two inner ones
## aim at the player, the outermost fires straight out in bursts, so that the spin makes spirals of them; what hits a front blade
## pushes the rotor. Now and then the Cyclone throws one: it shows its `path`, flies once round the screen, lengthwise along it, and takes its place again.
## Cut through, only the outer piece falls: the stump turns on, and still takes pushes, until its root (the core) is shot away.

const AIMED := 4  # muzzles of the two inner turrets; the last two are the outer one's
const BURST := Vector2(0.75, 1.65)  # s it fires, of every so many s
const RATE := 0.13  # s between the shots of a burst
const WARN := 1.4  # s its path shows before it flies
const AIR := 4.6  # s once round
const LOOP := Vector2(0.37, 0.38)  # how far out it flies, shares of the screen: inside the loop and in the corners you are safe
const BLAST_PUSH := 25.0  # a blast pushes like so many hits

enum { HELD, WARNING, OUT }
var state := HELD
var front_rotor := true
var index := 0  # its place on the rotor
var _state_t := 0.0
var _burst_t := 0.0
var _shot_t := 0.0
var _way := 1.0  # which way round the screen
var _was := Vector2.INF  # where it was a frame ago, thrown


func _init(def_path: String, hub: Node2D, on_front: bool, place: int) -> void:
	super(def_path, hub, not on_front)  # the rear rotor's are mirrored: it turns the other way
	front_rotor = on_front
	index = place
	_burst_t = BURST.y * place / 3.0
	_fire_t = randf_range(1.0, 2.5)


func hit(local: Vector2, crater := 1) -> bool:
	var h := super(local, crater)
	if h and front_rotor and state != OUT and hosted():
		host.pushed(to_global(local), 1.0)
	return h


func blast(local: Vector2, radius: int) -> void:
	super(local, radius)
	if front_rotor and state != OUT and hosted():
		host.pushed(to_global(local), BLAST_PUSH)


## The share of its pixels that is left.
func left() -> float:
	var n := 0.0
	var all := 0.0
	for p in count.size():
		n += count[p]
		all += total[p]
	return n / all


func throw_out(way: float) -> void:
	state = WARNING
	_state_t = 0.0
	_way = way
	Sfx.play("beam_up", position)


func _fly(delta: float) -> void:
	super(delta)
	charge = 0.0
	path = PackedVector2Array()
	if falling:
		return
	_state_t += delta
	if state == WARNING:
		charge = clampf(_state_t / WARN, 0.0, 1.0)
		for i in 97:
			path.append(_round(i / 96.0))
		if _state_t >= WARN:
			state = OUT
			_state_t = 0.0
			path = PackedVector2Array()
			dived.emit(position)
	elif state == HELD and front_rotor:
		_fire(delta * host.fury())
		_spiral(delta * host.fury())


## Its place on the way round the screen, k: 0..1. It starts and ends at the top, where the Cyclone is.
func _round(k: float) -> Vector2:
	var view := get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)
	return Vector2(view.x * 0.5, view.y * 0.6) + view * LOOP * Vector2.UP.rotated(TAU * k * _way)


## Where the hub puts it: in its place `at`, turned to `rot`, or on its way out and back.
func place(at: Vector2, rot: float, delta: float) -> void:
	hold(at, rot)
	if state != OUT:
		return
	var k := _state_t / AIR
	if k >= 1.0:
		state = HELD
		_was = Vector2.INF
		return
	var free := smoothstep(0.0, 0.16, k) * (1.0 - smoothstep(0.84, 1.0, k))  # 0 = on the rotor
	var was := _was
	position = position.lerp(_round(k), free)
	var ahead := _round(k + 0.01) - _round(k - 0.01)  # it flies lengthwise, its hollow side to the middle
	rotation = lerp_angle(rot, ahead.angle() - _way * PI / 2.0, free)
	velocity = (position - was) / maxf(delta, 0.001) if was.is_finite() else Vector2.ZERO
	_was = position


## The two inner turrets, both at once, at the player.
func _fire(delta: float) -> void:
	if _reload(delta, CHARGE_TIME):
		_fire_t = randf_range(host.fire_interval.x, host.fire_interval.y)
		for g in charge_points():
			shoot.emit(g, Vector2.ZERO)


## The outer turret: bursts straight out from the hub, while the rotor turns.
func _spiral(delta: float) -> void:
	_burst_t = fmod(_burst_t + delta, BURST.y)
	_shot_t -= delta
	if _burst_t > BURST.x or _shot_t > 0.0 or stun > 0.0 or not host.spinning():
		return
	_shot_t = RATE
	for q in _muzzles(AIMED, AIMED + 1):
		spat.emit(q, host.position.direction_to(q))


func _muzzles(from: int, to: int) -> PackedVector2Array:
	var out := PackedVector2Array()
	for g in range(from, mini(to, guns.size())):
		if _gun_solid(guns[g]) * 2 > gun_px[g]:
			out.append(to_global(guns[g] + Vector2(0.5, 0.5) - Vector2(W, H) / 2.0))
	return out


func charge_points() -> PackedVector2Array:
	return _muzzles(0, AIMED)
