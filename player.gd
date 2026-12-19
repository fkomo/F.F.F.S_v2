extends "res://destructible.gd"
## Player ship (nose up). Flies toward the mouse. Lost engines cut top speed, lost wings cut
## agility and make it drift toward the damaged side. A hull-shaped forcefield (destructible.gd)
## absorbs enemy shots; it recharges after SHIELD_DELAY s without a hit. Once it is down, shots
## hit the hull pixels.
## Moves: dash() bursts the way the ship is moving, as a barrel roll it also turns edge-on and gets thin;
## charge() spends the shield on a run that grinds through ships. repair() regrows lost pixels over time.

const MAX_SPEED := 640.0
const DRIFT := 140.0  # px/s sideways pull per unit of lost lift/thrust imbalance
const SHIELD_MAX := 100.0
const SHIELD_HIT := 12.0  # per enemy bullet
const SHIELD_RAM := 0.4  # per enemy pixel ground away while ramming with the shield up
const SHIELD_DELAY := 1.0  # s without a hit before it recharges
const SHIELD_REGEN := 35.0  # per s
const DASH_SPEED := 1300.0
const DASH_TIME := 0.16  # s; lost engines make it shorter
const DASH_WAIT := 1.5  # s until the next dash or roll
const ROLL_PUSH := 0.6  # a roll's speed, x a dash's
const ROLL_WAIT := 2.5
const ROLL_TIME := 0.52  # s, including ROLL_TURN at both ends
const ROLL_TURN := 0.06
const ROLL_THIN := 0.2  # width of the ship seen edge-on
const RAM_SPEED := 900.0
const RAM_TIME := 0.6  # s with a full shield
const RAM_MIN := 40.0  # shield needed to charge
const RAM_POWER := 3  # hits each enemy pixel takes in a charge, or from an invulnerable ship
const HEAL_RATE := 40.0  # px/s regrown, plus what is still waiting: big repairs go faster

var target := Vector2.ZERO
var bounds := Rect2(0, 0, 720, 480)
var invulnerable := false  # the hull loses no pixels (power-up)
var dashing := false  # it moved on its own last tick: main.gd takes the cursor along
var dash_vel := Vector2.ZERO
var dash_t := 0.0  # s of dash or charge left
var dash_cool := 0.0
var dash_wait := DASH_WAIT  # what dash_cool started at
var ramming := false
var roll_t := 0.0  # s of roll left
var heal := 0  # px still to be regrown
var _heal_acc := 0.0
var _moving := Vector2.UP  # the last direction it really flew in


func _init(def_path: String) -> void:
	super(def_path)
	shield_max = SHIELD_MAX
	shield = SHIELD_MAX
	shield_cost = SHIELD_HIT
	shield_delay = SHIELD_DELAY
	shield_regen = SHIELD_REGEN


func _tick(delta: float) -> void:
	dash_cool -= delta
	roll_t -= delta
	_heal(delta)
	dashing = dash_t > 0.0
	if dashing:
		dash_t -= delta
		velocity = dash_vel
		position = _inside(position + velocity * delta)
		_shield_tick(delta)
		return
	ramming = false
	var f := flight()
	var max_spd := MAX_SPEED * (0.25 + 0.75 * f.y) * (0.4 + 0.6 * f.x)
	velocity = ((target - position) / maxf(delta, 0.001)).limit_length(max_spd)
	if velocity.length() > 60.0:
		_moving = velocity.normalized()
	velocity.x -= f.z * DRIFT  # lost lift on the left (z > 0) pulls left
	position = _inside(position + velocity * delta)
	rotation = lerp_angle(rotation, -f.z * 0.6, delta * 3.0)

	_shield_tick(delta)


func _inside(p: Vector2) -> Vector2:
	return p.clamp(bounds.position + Vector2(W, H) / 3.0, bounds.end - Vector2(W, H) / 3.0)


func _process(delta: float) -> void:
	super(delta)
	var k := roll_width()  # every hit test goes through the node's transform, so a thin ship is hard to hit
	scale.x *= k
	shadow.position.x /= k


## A quick burst the way the ship is moving; roll: slower, but edge-on. Lost engines shorten it, and a lost
## wing weakens it toward that side. false while the last one still cools down.
func dash(roll := false) -> bool:
	if dash_cool > 0.0 or dash_t > 0.0:
		return false
	var f := flight()
	var k := (0.3 + 0.7 * f.y) * (1.0 - 0.6 * clampf(-_moving.x * f.z / 0.5, 0.0, 1.0))
	dash_vel = _moving * DASH_SPEED * (ROLL_PUSH if roll else 1.0)
	dash_t = DASH_TIME * k
	dash_wait = ROLL_WAIT if roll else DASH_WAIT
	dash_cool = dash_wait
	if roll:
		roll_t = ROLL_TIME
	return true


## Spends the whole shield on a charge straight ahead, longer the more there was. The hull is safe from what it
## hits, but not from shots. false without RAM_MIN of shield.
func charge() -> bool:
	if shield < RAM_MIN or dash_t > 0.0:
		return false
	dash_vel = Vector2.UP.rotated(rotation) * RAM_SPEED
	dash_t = RAM_TIME * shield / SHIELD_MAX
	ramming = true
	shield = 0.0
	_since_hit = 0.0
	return true


## How wide the ship looks while it rolls, 1 = flat.
func roll_width() -> float:
	return lerpf(1.0, ROLL_THIN, clampf(minf(roll_t, ROLL_TIME - roll_t) / ROLL_TURN, 0.0, 1.0))


func repair(px: int) -> void:
	heal = mini(heal + px, missing())


func _heal(delta: float) -> void:
	if heal <= 0:
		_heal_acc = 0.0
		return
	_heal_acc += (HEAL_RATE + heal) * delta
	var n := mini(int(_heal_acc), heal)
	if n > 0:
		_heal_acc -= n
		heal = heal - n if regrow(n) > 0 else 0


## Contact with an enemy plane: pixels grind away where the hulls overlap. With the shield up only
## the enemy loses pixels and the shield drains instead; in a charge or while invulnerable nothing of ours is
## lost at all and the enemy is ground harder. Returns the overlapping pixel count.
func ram(e: Node2D) -> int:
	var free := ramming or invulnerable
	var shielded := shield > 0.0
	var r := collide(e, shielded or free, RAM_POWER if free else 1)
	if r[0] > 0:
		_since_hit = 0.0
		if shielded and not free:
			shield_hit(r[1], SHIELD_RAM * r[0])
	return r[0]


func hit(local: Vector2, crater := 1) -> bool:
	if invulnerable:
		return part_at(local) >= 0  # stops the shot, loses nothing
	var h := super(local, crater)
	if h:
		_since_hit = 0.0  # hull hits also hold off the recharge
	return h


func blast(local: Vector2, radius: int) -> void:
	if not invulnerable:
		super(local, radius)
