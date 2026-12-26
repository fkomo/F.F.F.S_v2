extends "res://boss.gd"
## The Helios, the alternate boss of the edge of space: a lens in six sun mirrors. It gathers light and sweeps a beam across you, as long, as wide
## and as strong as the sails that feed it (`power`). Rounds and lasers glance off the sails ("glass"), so cut them at the thin strut, or
## use what bursts. In between the sails burn spots where you are. It goes down with the lens, which is all that is left without sails.

const DIR := "res://enemies/helios/"
const HOVER := 144.0
const REST := 3.0  # s it gathers light
const AIM := 1.5
const BURN := Vector2(1.6, 0.6)  # s a sweep lasts, and more for each sail
const LEAD := 0.6  # rad beside you it starts
const SWEEP := 0.34  # rad/s
const SPOTS := Vector2(36.0, 1.2)  # px, s
const SPOTS_EVERY := 4.5
const TURN := 0.13  # rad the sails sway
const LIGHT := Color(1.0, 0.78, 0.36)

var sails := []
var _gather := -1.5  # s: below 0 it rests
var _dir := PI / 2.0
var _way := 1.0
var _spot_t := 3.0
var _burns := 0


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 140.0


func limbs() -> Array:
	kin = get_instance_id()
	for k in 3:
		for s in ["l", "r"]:
			var l := Battery.new(DIR + "sail_%d_%s.json" % [k, s], self)
			l.every = Vector2(2.4, 4.4)
			l.holds = 0.45
			sails.append(l)
	bodies = sails.duplicate()
	prizes = sails.duplicate()
	_place(0.0)
	return bodies


func reach() -> float:
	return 230.0


func sails_left() -> int:
	return sails.filter(up).size()


## 0..1: how much light it gets.
func light() -> float:
	return 0.35 + 0.65 * sails_left() / 6.0


func fury() -> float:
	return 1.0 + 0.1 * lost


func health() -> float:
	return 0.0 if falling else integrity() * (0.4 + 0.6 * sails_left() / 6.0)


func _act(delta: float) -> void:
	for l in sails:  # cut at the strut: the stub drops too
		if up(l) and l.count[1] < 0.35 * l.total[1]:
			l._go_down()
	if sails_left() == 0:
		speed = 95.0
		room = view().x / 2.0 - 120.0
	if stun > 0.0 or position.y < HOVER * 0.5:
		_gather = minf(_gather, -0.5)
		beams = []
		return
	var was := _gather
	_gather += delta * (fury() if _gather < 0.0 else 1.0)
	var on := _gather > AIM
	if _gather >= 0.0 and was < 0.0:
		_way = 1.0 if randf() < 0.5 else -1.0
		Sfx.play("beam_up", position)
	if _gather >= 0.0 and mark.is_finite():
		var to := mid().angle_to_point(mark)
		if not on:
			_dir = to - LEAD * _way * (1.0 - 0.25 * _gather / AIM)
		else:  # across you, and on until it has passed you well
			_dir += SWEEP * _way * delta
	if _gather >= AIM + BURN.x + BURN.y * sails_left():
		_gather = -REST
		beams = []
	elif _gather >= 0.0:
		var out := Vector2.from_angle(_dir)
		shine([{"key": "sun", "from": mid() + out * 20.0, "dir": out, "on": on, "charge": clampf(_gather / AIM, 0.0, 1.0), "color": LIGHT, "power": light()}])
	_burn_spots(delta)
	if sails_left() == 0:
		_flare(delta)


## The sails' own light, gathered in spots.
func _burn_spots(delta: float) -> void:
	_spot_t -= delta
	if _spot_t > 0.0 or not mark.is_finite() or sails_left() == 0:
		return
	if _burns == 0:
		_burns = ceili(sails_left() / 2.0) + 1
	_burns -= 1
	_spot_t = 0.4 if _burns > 0 else SPOTS_EVERY
	marked.emit(mark, SPOTS.x, SPOTS.y)


var _flare_t := 0.0


## Bare, the lens throws rings of fire while it gathers.
func _flare(delta: float) -> void:
	_flare_t -= delta
	if _gather < 0.0 and _flare_t <= 0.0:
		_flare_t = 0.9
		var a := randf() * TAU
		for i in 14:
			var dir := Vector2.from_angle(a + TAU * i / 14.0)
			spat.emit(mid() + dir * 46.0, dir)


func _place(_delta: float) -> void:
	for i in sails.size():
		if up(sails[i]):
			sails[i].hold(mid(), rotation + sin(_t * 0.5 + (i / 2) * 0.5) * TURN)
