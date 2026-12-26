extends "res://boss.gd"
## The Vertigo, boss of the alien wastes: a tower seen from above. Five floors of three corners each (battery.gd) turn round one core,
## every floor STEP further than the one below; two side towers turn the other way. The lowest corners and the side towers' tips throw
## spirals, their turrets aim. Every TWIST_TIME s the floors line up: beams shoot out of the lowest floor's corners and swing to and
## fro with the tower, and the slots between the corners make one lane from below to the core, the only way to hurt it for as long as
## there are corners round it. Or take them off, from the outside in: what is left turns and fires faster, a lost side tower takes its
## spirals along, and the core, once BARE corners are left, throws spirals of its own. It goes down with the core, or with the middle of its arms.

const DIR := "res://enemies/vertigo/"
const HOVER := 165.0
const SIDE_AT := Vector2(246.0, -50.0)
const STEP := 0.21  # rad each floor is turned further than the one below
const SPIN := 0.42  # rad/s
const SIDE_SPIN := 0.7
const FASTER := 0.05  # for each corner lost: x its turning and its firing
const TWIST_TIME := 12.0  # s between two line-ups
const SETTLE := 1.6  # s they take; the beams' lines show meanwhile
const SWING_TIME := 9.0  # s the beams burn
const SWING := 0.5  # rad they swing to either side
const SWINGS := 1.0  # times, there and back
const FLINCH := 0.24  # once the core has lost this much at one line-up the floors twist shut again
const TIP_EVERY := 0.42  # s between the shots of a spiral ...
const SIDE_EVERY := 0.75  # ... of a side tower's
const SPIRAL := Vector2(4.0, 2.4)  # s a spiral runs, and the pause after it
const BARE := 5  # corners
const BARE_EVERY := 0.2

enum { TWISTED, SETTLING, SWINGING }
var phase := TWISTED
var way := 1.0
var turned := 0.0  # rad: the lowest floor
var twist := 1.0  # 1: each floor STEP further .. 0: in line
var side_turn := 0.0
var core: Node2D
var corners := []  # from the lowest floor up, three each
var sides := []
var _phase_t := 0.0
var _from := 0.0
var _core0 := 1.0
var _tip_t := 0.0
var _side_t := 0.0
var _bare_t := 0.0
var _flinched := false


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	way = 1.0 if randf() < 0.5 else -1.0


func limbs() -> Array:
	kin = get_instance_id()
	for i in 2:
		var s := Battery.new(DIR + "side.json", self, i == 1)
		s.tips = 3
		s.holds = 0.75
		s.every = Vector2(2.4, 4.0)
		s.above = true
		sides.append(s)
	for k in 5:
		for i in 3:
			var c := Battery.new(DIR + "floor_%d.json" % k, self)
			c.tips = 1
			c.holds = 0.8
			c.every = Vector2(2.8, 5.0)
			c.set_meta("level", k)
			c.set_meta("third", i)
			corners.append(c)
	core = Core.new(DIR + "core.json", self)
	bodies = sides + corners + [core]
	for l in corners + [core]:
		l.above = true
		l.stacked = true
	prizes = sides + corners
	_place(0.0)
	return bodies


func reach() -> float:
	return 190.0


func fury() -> float:
	return 1.0 + FASTER * (15 - corners.filter(up).size())


func integrity() -> float:
	if bodies.is_empty():  # not built yet; not `core == null`, which is true for a freed one too
		return super()
	return minf(super(), core.integrity() if up(core) else 0.0)


## The lowest floor that has a corner left, 5 if none.
func ground_floor() -> int:
	for c in corners:
		if up(c):
			return c.get_meta("level")
	return 5


func _act(delta: float) -> void:
	if not up(core):
		dirty = true  # resolve() finds it dying
	_phase_t += delta
	side_turn -= SIDE_SPIN * way * delta
	still = phase != TWISTED
	for i in 2:  # a side tower falls with its arm
		if up(sides[i]) and count[1 + i] < 0.4 * total[1 + i]:
			sides[i]._go_down()
	var few: bool = corners.filter(up).size() <= BARE
	match phase:
		TWISTED:
			twist = move_toward(twist, 1.0, delta / SETTLE)
			turned += SPIN * way * fury() * delta
			_spirals(delta)
			if ground_floor() == 5:  # no floor is left to line up or to cover the core
				_flinched = false
			elif _phase_t > TWIST_TIME and mid().y > HOVER * 0.7:
				phase = SETTLING
				_phase_t = 0.0
				_from = turned
				Sfx.play("beam_up", position, 4.0)
		SETTLING:
			var k := smoothstep(0.0, SETTLE, _phase_t)
			turned = _from + wrapf(PI / 3.0 - _from, -PI / 3.0, PI / 3.0) * k  # a slot straight down
			twist = 1.0 - k
			_beams(false, k)
			if _phase_t >= SETTLE:
				phase = SWINGING
				_phase_t = 0.0
				_from = turned
				_core0 = core.integrity() if up(core) else 0.0
		SWINGING:
			turned = _from + sin(_phase_t / SWING_TIME * TAU * SWINGS) * SWING * way
			_beams(true, 1.0)
			_flinched = up(core) and core.integrity() < _core0 - FLINCH
			if _phase_t >= SWING_TIME or _flinched:
				phase = TWISTED
				_phase_t = 0.0
				way = -way
				beams = []
	if few:
		_bare_t -= delta * (1.0 if fmod(_t, 5.0) < 2.5 else 0.0)
		if _bare_t <= 0.0 and stun <= 0.0 and position.y > 0.0:
			_bare_t = BARE_EVERY
			for i in 3:
				var dir := Vector2.from_angle(_t * 1.1 * way + TAU * i / 3.0)
				spat.emit(mid() + dir * 40.0, dir)


func _spirals(delta: float) -> void:
	_tip_t -= delta * fury()
	_side_t -= delta * fury()
	if position.y <= 0.0 or fmod(_t, SPIRAL.x + SPIRAL.y) > SPIRAL.x:
		return
	if _tip_t <= 0.0:
		_tip_t = TIP_EVERY
		var low := ground_floor()
		for c in corners:
			if up(c) and c.get_meta("level") == low:
				c.spit(mid())
	if _side_t <= 0.0:
		_side_t = SIDE_EVERY
		for s in sides:
			if up(s):
				s.spit(s.position)


## A beam out of every corner the lowest floor has left. on: they burn.
func _beams(on: bool, k: float) -> void:
	if stun > 0.0:
		beams = []
		return
	var low := ground_floor()
	var now := []
	for c in corners:
		if up(c) and c.get_meta("level") == low and not c.gun_positions().is_empty():
			var dir := Vector2.DOWN.rotated(c.rotation)
			now.append({"key": c, "from": c.gun_positions()[0] + dir * 4.0, "dir": dir, "on": on, "charge": k, "color": Color(0.48, 0.89, 1.0)})
	shine(now)


func _fire(_delta: float) -> void:
	charge = 0.0


func _place(_delta: float) -> void:
	for i in 2:
		if up(sides[i]):
			var s := -1.0 if i == 0 else 1.0
			sides[i].hold(mid() + Vector2(SIDE_AT.x * s, SIDE_AT.y).rotated(rotation), rotation + side_turn * (1.0 if i == 0 else -1.0))
	for c in corners:
		if up(c):
			c.hold(mid(), rotation + turned + STEP * twist * c.get_meta("level") + TAU / 3.0 * c.get_meta("third"))
			c.silent = phase != TWISTED
	if up(core):
		core.hold(mid(), rotation + turned + STEP * twist * 5.0)
		core.modulate = modulate.darkened(0.5) if _flinched else modulate
		core.intangible = intangible or _flinched
