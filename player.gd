extends "res://destructible.gd"
## Player ship (nose up). Flies toward the mouse. Lost engines cut top speed, lost wings cut
## agility and make it drift toward the damaged side. A hull-shaped forcefield (destructible.gd)
## absorbs enemy shots; it recharges after SHIELD_DELAY s without a hit. Once it is down, shots
## hit the hull pixels.
## Moves: dash() bursts left or right; charge() spends the shield on a run that grinds through ships. repair() regrows lost pixels over time.
## With `away` set (a stage is won) it flies straight off the top of the screen on its own.

const Fx := preload("res://weapon_fx.gd")
const MAX_SPEED := 640.0
const DRIFT := 140.0  # px/s sideways pull per unit of lost lift/thrust imbalance
const SHIELD_MAX := 100.0
const SHIELD_HIT := 12.0  # per enemy bullet
const SHIELD_RAM := 0.4  # per enemy pixel ground away while ramming with the shield up
const SHIELD_DELAY := 1.0  # s without a hit before it recharges
const SHIELD_REGEN := 35.0  # per s
const DASH_SPEED := 1300.0
const DASH_TIME := 0.16  # s; lost engines make it shorter
const DASH_WAIT := 1.5  # s until the next dash
const RAM_SPEED := 900.0
const RAM_TIME := 0.6  # s with a full shield
const RAM_MIN := 40.0  # shield needed to charge
const RAM_POWER := 3  # hits each enemy pixel takes in a charge, or from an invulnerable ship
const HEAL_RATE := 40.0  # px/s regrown, plus what is still waiting: big repairs go faster
const AWAY_SPEED := 420.0  # px/s it leaves a won stage at

var target := Vector2.ZERO
var bounds := Rect2(0, 0, 720, 480)
var lure := Vector2.ZERO  # px a Lodestone has dragged it off the target (main._lure)
var invulnerable := false  # the hull loses no pixels (power-up)
var dashing := false  # it moved on its own last tick: main.gd takes the cursor along
var dash_vel := Vector2.ZERO
var dash_t := 0.0  # s of dash or charge left
var dash_cool := 0.0
var ramming := false
var heal := 0  # px still to be regrown
var away := false  # flying off the top of the screen, out of the player's hands
var _heal_acc := 0.0


func _init(def_path: String) -> void:
	super(def_path)
	shield_max = SHIELD_MAX
	shield = SHIELD_MAX
	shield_cost = SHIELD_HIT
	shield_delay = SHIELD_DELAY
	shield_regen = SHIELD_REGEN


func _tick(delta: float) -> void:
	dash_cool -= delta
	_heal(delta)
	if away:
		velocity = velocity.move_toward(Vector2(0, -AWAY_SPEED), AWAY_SPEED * 2.0 * delta)
		position += velocity * delta
		rotation = lerp_angle(rotation, 0.0, delta * 4.0)
		_shield_tick(delta)
		return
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
	velocity = ((target + lure - position) / maxf(delta, 0.001)).limit_length(max_spd)
	velocity.x -= f.z * DRIFT  # lost lift on the left (z > 0) pulls left
	position = _inside(position + velocity * delta)
	rotation = lerp_angle(rotation, -f.z * 0.6, delta * 3.0)

	_shield_tick(delta)


func _inside(p: Vector2) -> Vector2:
	return p.clamp(bounds.position + Vector2(W, H) / 3.0, bounds.end - Vector2(W, H) / 3.0)


## A quick sideways burst, dir: Vector2.LEFT or RIGHT. Lost engines shorten it, and a lost wing weakens it
## toward that side. false while the last one still cools down.
func dash(dir: Vector2) -> bool:
	if dash_cool > 0.0 or dash_t > 0.0:
		return false
	var f := flight()
	var k := (0.3 + 0.7 * f.y) * (1.0 - 0.6 * clampf(-dir.x * f.z / 0.5, 0.0, 1.0))
	dash_vel = dir * DASH_SPEED
	dash_t = DASH_TIME * k
	dash_cool = DASH_WAIT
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


## Ready for the next stage: the shield is full, and what was still growing back is done. What it has lost stays lost.
func settle() -> void:
	regrow(heal)
	heal = 0
	fire.clear()
	shield = SHIELD_MAX
	knock = Vector2.ZERO
	velocity = Vector2.ZERO
	_refresh()


## Its propellers, over the hull: each turns until its hub is shot away, or no engine is left.
func _draw() -> void:
	super()
	if flight().y <= 0.0:
		return
	for q in props:
		if _part_at(int(q.x), int(q.y)) >= 0:
			Fx.prop(self, Vector2(q.x + 0.5 - W / 2.0, q.y + 0.5 - H / 2.0), q.z, Time.get_ticks_msec() * 0.001)


## Where its engines burn, for the fire main.gd draws: [the rear end of each (global), how strong 0..]. A propeller burns nothing.
func exhausts() -> Array:
	var out := []
	if not props.is_empty():
		return out
	for p in skeleton.size():
		if thrust[p] <= 0.0 or count[p] == 0:
			continue
		var c: Vector2 = centroid[p]
		var x := int(c.x)
		for y in range(H - 1, -1, -1):
			if part[y * W + x] == p + 1:
				while y + 1 < H and part[(y + 1) * W + x] != 0:  # out from under a wing
					y += 1
				out.append([to_global(Vector2(x + 0.5, y + 1.0) - Vector2(W, H) / 2.0),
					float(count[p]) / total[p] * clampf(1.0 - velocity.y / 400.0, 0.5, 2.0)])
				break
	return out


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
## lost at all and the enemy is ground harder. hits: how many pixels that touch take. Returns the overlapping pixel count.
func ram(e: Node2D, hits := 1) -> int:
	var free := ramming or invulnerable
	var shielded := shield > 0.0
	var r := collide(e, shielded or free, (RAM_POWER if free else 1) * hits, hits)
	if r[0] > 0:
		_since_hit = 0.0
		if shielded and not free:
			shield_hit(r[1], SHIELD_RAM * r[0] * hits)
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
