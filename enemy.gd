extends "res://destructible.gd"
## Enemy plane (nose points down). Flies on its surviving lift/thrust: lopsided damage banks it
## toward the weak side; too little lift and it stalls, spins down (shrinks, top-down view) and
## crashes; it also goes down once every fuel tank it carried has blown. Fires from its surviving guns. Carries a weaker, slower-charging forcefield than the
## player's; it collapses when the plane stalls. A boss (hover_y set) doesn't fly past: it comes
## down to hover_y and sweeps across the screen until it is brought down.
## A ship with `spin` (Lantern, Triskel, Warden, War Halo) turns all the time instead of banking, at a speed from
## that range, and every few seconds the other way round at a new speed; a lost arm makes it wobble. It fires at
## the player whatever way it faces. A ship with `face` (Rift, Prism, Eclipse, Skew) turns slowly to point its
## `front` at the player instead of banking, and fires only straight ahead, along its front.
## Ships go any way: velocity comes from where they are headed (their place, a run, the boss's sweep), never
## from where the nose points.
## A shield bearer (Lantern: a part with "field") links to every ship within reach and feeds its shield:
## LINK_BOOST x stronger and faster, in the bearer's colour, until its emitter is lost (links, fed; main draws
## the links with Fx.link).

## How it goes down follows the stage (stages/stages.gd `now`): a longer fall through the clouds, burning up
## on the way high in the air, and in space no fall at all: the wreck drifts on, tumbling, and blows up.

## A wave's ship (squad set, main._launch) flies to its place (slot) in the formation, which main._hunt moves after
## the player, or on an attack run (run) at a point near the player; it never flies past or leaves the screen.

## A ship with `prey` set (main._launch) doesn't stall when it loses too much lift: it dives at the prey once,
## and goes down when it has missed.

## In later loops of a run (stages/loops.gd `now`) hulls and shields hold more, guns reload faster, the paint is
## another, and one gun of a ship may be swapped for another weapon (REFITS): it glows in that weapon's colour, and
## shot off like any gun it is gone.

## Hooks for ships with ways of their own: `_course` (where it flies), `_turn`, `_fire`, `limbs` (bodies that move with
## it) and `charge_points` (what glows before it fires). urchin.gd, hive.gd, wasp.gd, maw.gd, serpent.gd,
## lancer.gd, wraith.gd, gemini.gd, colony.gd and the bosses (cyclone.gd, boss.gd) use them.

signal flung(img: Image, pos: Vector2, vel: Vector2, rot: float)  # threw a piece of itself (urchin.gd)
signal budded(cell: Node2D)  # a piece of it flies on as a ship of its own (colony.gd)
signal launched(pos: Vector2, rot: float)  # sent out a wasp (hive.gd)
signal shoot(pos: Vector2, dir: Vector2)  # dir zero: aimed at the player (main._on_enemy_shoot)
signal spat(pos: Vector2, dir: Vector2)  # a shot of a pattern: exactly along dir (blade.gd)
signal marked(pos: Vector2, radius: float, delay: float)  # a bomb or shell will burst there (main.bombs)
signal lobbed(from: Vector2, pos: Vector2, radius: float, delay: float)  # the same, and it is seen flying there from a gun
signal ploughed(from: Vector2, to: Vector2, half: float)  # a slug tore along there, so many px to either side (sunder.gd)
signal adrift(img: Image, pos: Vector2, vel: Vector2, rot: float)  # a piece of it goes on as an asteroid (orrery.gd)
signal strained(pos: Vector2)  # shots are braking its spin, here (cyclone.gd)
signal dived(pos: Vector2)  # it gave up flying and goes for its prey
signal crashed(pos: Vector2)  # hit the ground after a stall; main picks the effect by terrain

const Loops := preload("res://stages/loops.gd")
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
const WOBBLE := 60.0  # px/s a spinning or facing ship is swung around per unit of lost lift
const SPIN_HOLD := Vector2(2.0, 6.0)  # s a spinning ship keeps turning one way before it turns the other
const SPIN_ACCEL := 1.5  # rad/s per s it changes its turn at, so it slows down before it turns back
const FACE_TURN := 0.8  # rad/s a ship with `face` turns toward the player at
const CHARGE_TIME := 0.4  # s its guns glow before it fires
const BLACKOUT := 3.0  # per s its lights fade at as it goes down
const SWAY := Vector2(15.0, 10.0)  # px/s a ship drifts to and fro across, and in a formation up and down too
const BOSS_BOB := 40.0  # px the boss moves up and down around hover_y as it sweeps
# What one gun of a ship is swapped for in later loops, and the colour that gives it away
const REFITS := {
	"FAN": Color("ffcd75"),  # five rounds at once, spread out
	"REPEATER": Color("a7f070"),  # six rounds in a row
	"MORTAR": Color("ff8a3c"),  # a shell on the place where the player is
	"SEEKER": Color("73eff7"),  # a missile (missile.gd)
}
const FAN := 0.2  # rad between the rounds of a fan
const ROUNDS := 6  # of a repeater ...
const ROUND_GAP := 0.12  # ... and the s between them
const LOB := Vector2(32.0, 1.3)  # a mortar's shell: radius px, s until it bursts
const MISSILE := "res://enemies/nightfall/missile.json"

static var slow := 1.0  # time runs this fast for every enemy (the SLOW TIME power-up)
static var mark := Vector2.INF  # where the player is, for the ships that face it (main sets it); INF: no one
static var quarry: Node2D  # the player's ship, for what dives at it without having been given a prey
var minor := false  # part of another enemy, or launched by one: no kill, no crate, no scrap
var led := false  # moved by another body (limb.gd): nothing pushes, drags or links to it
var aloft := false  # flies over the player and the others: shots reach it, but it touches (main._rams) and pushes (_separate) no one
var above := false  # a limb drawn over its ship, not under it
var stacked := false  # lies over or under others of its kin: a blast beside them reaches only the nearest one
var kin := 0  # bodies with the same number belong together and don't touch each other; 0 = on its own
var charge := 0.0  # 0..1 as it is about to fire, for the glow at charge_points()
var veiled := false  # its tank doesn't glow: something covers it
var beam := {}  # a beam it aims or fires: {from, dir, on}; main._move_beams adds `end` and does the damage
var beams := []  # more of them at once, each as `beam`, and if it likes: len (px it reaches), color, charge, power (x as strong and wide), bolt (lightning)
var glare := {}  # a star and its light (solstice.gd): {from, r, shafts: [Vector2(from, to angle)], k: 0..1, on, reach, held: [angles]}; main._move_glare
var gloom := {}  # it puts the light out (black_sun.gd): {k: 0..1, from, turned, holes: 12 x 0..1}; main._update_gloom
var wakes := []  # torpedoes under the water (trident.gd): {pos, trail: [[pos, s old]], up: surfaced}; main draws them
var rocks_wanted := 1  # asteroids at once while this boss is there (space)
var lane := PackedVector2Array()  # from, to: the way it is about to charge (lancer.gd); main draws it
var lane_w := 0.0  # px it is wide to either side, 0 = as its ship
var path := PackedVector2Array()  # the way it is about to fly (blade.gd); main draws it
var wire := PackedVector2Array()  # from, to: a cutting wire (gemini.gd); main._move_wires does the damage once it is `live`
var live := false
var unseen := false  # faded out (wraith.gd): nothing that aims by itself finds it
var lode := 0.0  # 0..1: how strongly it bends shots and drags the player (lodestone.gd)
var face_turn := FACE_TURN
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
var refit := ""  # key into REFITS: what one of its guns is swapped for
var refit_gun := -1  # which one
var _rounds := 0  # a repeater's still to come ...
var _round_t := 0.0  # ... and s to the next
var pulled := 0.0  # s since a gravity well dragged it, counting down from 1 (main._pull)
var links := []  # a shield bearer: the ships it feeds this frame
var fed := 0.0  # s this ship's shield is still fed by a bearer
var _boosted := false  # shield_max and shield_regen are LINK_BOOST x
var _own_color := Color()  # shield_color while not fed
var turn_rate := 0.0  # rad/s a ship with `spin` turns at now (+ clockwise)
var _turn_to := 0.0  # ... and is getting to
var _turn_t := 0.0  # s until it picks the next
var _spin := 0.0
var _fall_t := 0.0
var _fire_t := 1.0
var _t := 0.0


func _init(def_path: String, flip := false, image: Image = null) -> void:
	super(def_path, image, flip)
	shield_max = SHIELD
	shield = SHIELD
	shield_delay = 3.0
	shield_regen = 10.0
	shield_color = Color(1.0, 0.45, 0.6)
	if emitter >= 0:
		shield_color = LINK_COLOR
	if Loops.now.paint.a > 0.0 and image == null and W > 0:  # an image is a piece of a painted one (cell.gd)
		_paint(Loops.now.paint)
	if spin != Vector2.ZERO:
		_turn_to = randf_range(spin.x, spin.y) * (1.0 if randf() < 0.5 else -1.0)
		turn_rate = _turn_to
		_turn_t = randf_range(SPIN_HOLD.x, SPIN_HOLD.y)


func _process(delta: float) -> void:
	super(delta * slow)


## Washes the hull with a colour, as strongly as its alpha says.
func _paint(col: Color) -> void:
	var wash := Image.create(W, H, false, Image.FORMAT_RGBA8)
	wash.fill(col)
	img.blend_rect_mask(wash, img.duplicate(), Rect2i(0, 0, W, H), Vector2i.ZERO)
	img0 = img.duplicate()
	tex.update(img)


## True for a ship that may get a refit: one that fires plain rounds. (Not the ones with arms of their own.)
func takes_refit() -> bool:
	return not guns.is_empty()


## Swaps one gun, at random, for `kind` (REFITS). Its muzzle is painted in that colour.
func fit(kind: String, first := 0) -> void:
	refit = kind
	refit_gun = randi_range(first, guns.size() - 1)
	if kind == "SEEKER" and kin == 0:
		kin = get_instance_id()  # its missiles leave from inside its hull
	var g := guns[refit_gun]
	for y in range(int(g.y) - 3, int(g.y) + 4):
		for x in range(int(g.x) - 3, int(g.x) + 4):
			var d := absi(x - int(g.x)) + absi(y - int(g.y))
			if d <= 4 and _part_at(x, y) >= 0:
				var col: Color = Color("1a1c2c") if d == 4 else REFITS[kind].lightened(0.5) if d <= 1 else REFITS[kind]
				img.set_pixel(x, y, col)
				img0.set_pixel(x, y, col)
	tex.update(img)


## A hit on plain hull that is tougher in this loop: some hits only blacken it.
func _damage(x: int, y: int, n: int) -> void:
	var p := _part_at(x, y) if Loops.now.hull > 1.0 else -1
	if p >= 0 and armor[p] == 0:
		var told := 0
		for i in n:
			told += int(randf() * Loops.now.hull < 1.0)
		if told == 0:
			_dent(x, y)
			return
		n = told
	super(x, y, n)


## Whatever gets through to its hull holds the shield off just like a hit on the shield does.
func hit(local: Vector2, crater := 1) -> bool:
	var h := super(local, crater)
	if h:
		_struck()
	return h


func blast(local: Vector2, radius: int) -> void:
	super(local, radius)
	_struck()


func ignite(local: Vector2, r: int, secs: float, spread: float) -> void:
	super(local, r, secs, spread)
	_struck()


func _struck() -> void:
	_since_hit = 0.0


## Drains less off a shield that holds more in this loop.
func shield_hit(p: Vector2, cost := -1.0) -> bool:
	return super(p, (shield_cost if cost < 0.0 else cost) / Loops.now.shield)


func shield_left() -> float:
	return shield * Loops.now.shield


## A wreck gets no shield back.
func _shield_tick(delta: float) -> void:
	super(delta)
	if falling:
		shield = 0.0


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
	rotation = rotate_toward(rotation, position.angle_to_point(prey.position) - front.angle(), DIVE_TURN * delta)
	velocity = (front * DIVE_SPEED).rotated(rotation)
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
		if e != self and not e.led and not e.intangible and not e.falling and not e.diving and e.shield_max > 0.0 \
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
	lamp_power = move_toward(lamp_power, 0.0 if falling or stun > 0.0 else 1.0, BLACKOUT * delta)
	var off := position.y > view.y + H or position.x < -H or position.x > view.x + H
	if off and (falling or squad.is_empty() and not led) and not is_queued_for_deletion():
		if falling:  # shot down all the same
			destroyed.emit(global_position)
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
		_go_down(f.z)
		return
	_turn(delta)
	velocity = _course(delta, f)
	position += velocity * delta
	stun -= delta
	pulled -= delta
	charge = 0.0
	_fire(delta)
	_repeat(delta)


## It stalls: from here on it only falls. z: which side it lost more of (flight()).
func _go_down(z := 0.0) -> void:
	diving = false
	falling = true
	intangible = true  # it is below the bullets now
	shield = 0.0
	charge = 0.0
	beam = {}
	beams = []
	glare = {}
	gloom = {}
	z_index = -2  # sinks below the planes still flying
	_spin = 3.0 * (signf(z) if z != 0.0 else 1.0)


## The velocity it flies at this frame. f: flight().
func _course(delta: float, f: Vector3) -> Vector2:
	var pace := speed * (0.35 + 0.65 * f.y)  # lost thrust slows it
	var sway := Vector2(cos(_t * 1.5) * SWAY.x, sin(_t * 1.1) * SWAY.y)
	if not squad.is_empty():  # to its place in the formation, or at the player on an attack run
		run -= delta
		var goal: Vector2 = run_to if run > 0.0 else squad.at + slot
		var k := 6.0 if squad.get("fast", false) else 1.0  # keeps up with a formation coming in fast
		velocity = ((goal - position) * k).limit_length(pace * 3.0 * k) + sway
	elif is_nan(hover_y):  # on its own: down the screen, whatever way it faces
		velocity = Vector2(0, pace).rotated(rotation if _banks() else 0.0) + Vector2(sway.x, 0)
	else:
		var view := get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)
		var tx := view.x / 2.0 + sin(_t * 0.25) * maxf(0.0, (view.x - W) / 2.0 - 10.0)
		velocity = (Vector2(tx, hover_y + sin(_t * 0.4) * BOSS_BOB) - position).limit_length(pace)
	if not _banks():  # lopsided losses swing it sideways instead
		velocity += Vector2(f.z * WOBBLE, 0).rotated(rotation)
	return velocity


## Counts down to the next shots, glowing just before them, and fires every working gun.
func _fire(delta: float) -> void:
	if _reload(delta, CHARGE_TIME):
		_fire_t = randf_range(fire_interval.x, fire_interval.y)
		_volley(front.rotated(rotation) if faces else Vector2.ZERO)


## How much of the way to its goal something goes in delta s if it goes the share k of it in a 60th of a second.
static func eased(k: float, delta: float) -> float:
	return 1.0 - pow(1.0 - k, delta * 60.0)


## Every working gun from number `first` on fires along `ahead` (zero: at the player), the refitted one in its own way.
func _volley(ahead: Vector2, first := 0) -> void:
	for g in range(first, guns.size()):
		var at := gun_at(g)
		if not at.is_finite():
			continue
		if g != refit_gun:
			shoot.emit(at, ahead)
			continue
		var dir := ahead
		if dir == Vector2.ZERO:
			dir = at.direction_to(mark) if mark.is_finite() else Vector2.DOWN
		match refit:
			"FAN":
				for i in 5:
					spat.emit(at, dir.rotated((i - 2) * FAN))
			"REPEATER":
				_rounds = ROUNDS
				_round_t = 0.0
			"MORTAR":
				if mark.is_finite():
					lobbed.emit(at, mark, LOB.x, LOB.y)
			"SEEKER":
				var m: Node2D = load("res://missile.gd").new(MISSILE, dir.angle() - PI / 2)
				m.kin = kin
				m.position = at
				budded.emit(m)
				if not m.is_inside_tree():  # nobody took it
					m.free()


## A repeater's rounds, one after the other.
func _repeat(delta: float) -> void:
	if _rounds <= 0:
		return
	_round_t -= delta
	if _round_t > 0.0:
		return
	_round_t = ROUND_GAP + maxf(_round_t, -delta)
	_rounds -= 1
	var at := gun_at(refit_gun)
	if at.is_finite() and stun <= 0.0:
		shoot.emit(at, front.rotated(rotation) if faces else Vector2.ZERO)


## Runs the time to the next shots down (`charge` rises over its last `warn` s). True once it may fire.
func _reload(delta: float, warn: float) -> bool:
	_fire_t -= delta * Loops.now.rate * (2.0 if run > 0.0 else 1.0)  # an attack run fires twice as often
	if stun > 0.0 or position.y <= 0:
		return false
	charge = clampf(1.0 - _fire_t / warn, 0.0, 1.0)
	return _fire_t <= 0.0


## px from its middle to its outermost pixel, with its limbs: how far above the screen a boss starts.
func reach() -> float:
	return H / 2.0


## Where it glows before it fires, global.
func charge_points() -> PackedVector2Array:
	return gun_positions()


## Bodies that belong to this ship and move with it (limb.gd), made once; main puts them in the scene.
func limbs() -> Array:
	return []


## True for a ship that banks on lopsided losses: one that neither spins nor faces the player.
func _banks() -> bool:
	return spin == Vector2.ZERO and not faces


## Where the ship points, once a frame while it flies: it spins, faces the player, or banks.
func _turn(delta: float) -> void:
	if spin != Vector2.ZERO:  # keeps turning; every few s it eases round to the other way at a new speed
		_turn_t -= delta
		if _turn_t <= 0.0:
			_turn_t = randf_range(SPIN_HOLD.x, SPIN_HOLD.y)
			_turn_to = randf_range(spin.x, spin.y) * (-signf(_turn_to) if _turn_to != 0.0 else 1.0)
		turn_rate = move_toward(turn_rate, _turn_to, SPIN_ACCEL * delta)
		rotation += turn_rate * delta
	elif faces:
		if mark.is_finite():
			rotation = rotate_toward(rotation, position.angle_to_point(mark) - front.angle(), face_turn * delta)
	else:  # lost lift on the left (turn > 0) -> nose swings toward -x (positive rotation, nose = +y)
		rotation = lerp_angle(rotation, flight().z * 0.8 * clampf(120.0 / W, 0.35, 1.0), delta * 2.0)  # big ships bank less
