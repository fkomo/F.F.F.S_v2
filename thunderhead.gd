extends "res://boss.gd"
## The Thunderhead, the alternate boss of the Clouds: an airship. Three of its four storm coils strike down at a time (`beams` with `bolt`), the
## lines show first and sway with it; where the fourth would strike is safe. In between, ball lightning bursts where you were. Each of its
## five gas cells is lift and tank in one: burst, the ship sinks deeper into the clouds, an inner cell takes the outer one and its coil
## along. It goes down with four cells, or with the gondola.

const DIR := "res://enemies/thunderhead/"
const HOVER := 156.0
const COILS := {"coil_out_l": -186.0, "coil_in_l": -72.0, "coil_in_r": 72.0, "coil_out_r": 186.0}
const WARN := 1.4  # s the lines show
const STRIKE := 2.2
const REST := 2.4
const SWING := 0.34  # rad the bolts swing to either side
const BALLS := Vector2(40.0, 1.15)  # px, s
const SINK := 0.075  # of its height, for each cell
const BLUE := Color(0.48, 0.89, 1.0)

var cells := {}  # name -> its body
var coils := {}
var _storm := -2.0  # s: below 0 it rests
var _gap := 0  # the coil that is silent
var _way := 1.0
var _balls := 0
var _ball_t := 0.0


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 130.0


func limbs() -> Array:
	kin = get_instance_id()
	for n in ["cell_out_l", "cell_out_r", "cell_in_l", "cell_in_r", "cell_mid"]:
		var c := Battery.new(DIR + n + ".json", self)
		c.holds = 0.35
		c.tank_blew.connect(func(_s, _p, _r, _n): _burst.call_deferred(c))
		cells[n] = c
	for n in COILS:
		var c := Battery.new(DIR + n + ".json", self)
		c.silent = true
		c.holds = 0.6
		coils[n] = c
	bodies = cells.values() + coils.values()
	for l in bodies:
		l.above = true
	prizes = bodies.duplicate()
	_place(0.0)
	return bodies


func _burst(c) -> void:  # untyped: it may be freed
	if up(c):
		c._go_down()


func reach() -> float:
	return 150.0


func cells_left() -> int:
	return cells.values().filter(up).size()


func fury() -> float:
	return 1.0 + 0.1 * lost


func health() -> float:
	return 0.0 if falling else minf(integrity(), (cells_left() - 1) / 4.0)


func _act(delta: float) -> void:
	for s in ["l", "r"]:  # they hang on the inner cells
		if not up(cells["cell_in_" + s]):
			for l in [cells["cell_out_" + s], coils["coil_out_" + s]]:
				if up(l):
					l._go_down()
	altitude = move_toward(altitude, 1.0 - SINK * (5 - cells_left()), 0.05 * delta)
	if cells_left() <= 1:
		_go_down()
		return
	beams_now(delta)


## Where the bolt of a coil starts, also when the ball on it is shot away.
func tip(c: Node2D) -> Vector2:
	return c.to_global(c.guns[0] + Vector2(0.5, 0.5) - Vector2(c.W, c.H) / 2.0)


func beams_now(delta: float) -> void:
	if stun > 0.0 or position.y < HOVER * 0.5:
		_storm = minf(_storm, -0.5)
		beams = []
		return
	var was := _storm
	_storm += delta * (fury() if _storm < 0.0 else 1.0)
	if was < 0.0 and _storm >= 0.0:
		_gap = (_gap + randi_range(1, 3)) % 4
		_way = -_way
		Sfx.play("beam_up", position)
	if _storm >= WARN + STRIKE:
		_storm = -REST
		_balls = 3 + (5 - cells_left()) + (4 - coils.values().filter(up).size())
		_ball_t = 0.2
	_ball_t -= delta
	if _balls > 0 and _ball_t <= 0.0 and mark.is_finite():
		_balls -= 1
		_ball_t = 0.45
		marked.emit(mark, BALLS.x, BALLS.y)
	var now := []
	if _storm >= 0.0:
		var a := SWING * _way * (-1.0 + 2.0 * smoothstep(WARN, WARN + STRIKE, _storm))
		var k := 0
		for n in COILS:
			if (k != _gap or cells_left() < 4) and up(coils[n]):
				now.append({"key": n, "from": tip(coils[n]), "dir": Vector2.DOWN.rotated(rotation + a), "on": _storm > WARN,
					"charge": clampf(_storm / WARN, 0.0, 1.0), "color": BLUE, "bolt": true})
			k += 1
	shine(now)


func _place(_delta: float) -> void:
	for l in bodies:
		if up(l):
			l.hold(mid(), rotation)
