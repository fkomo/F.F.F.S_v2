extends "res://boss.gd"
## The Solstice, boss of the ocean: a small star held by twelve magnets (parts of this body, a collar) in a turning ring of eight blocks
## (battery.gd). Its light burns (`glare`; main._move_glare): it gets out between the blocks and wherever one is gone, so the shafts sweep
## round with the ring, for BURN s out of every BURN + DIM. Behind a block you are in the shade, and below the front spear, which doesn't
## turn, but stands in the way of your own shots.
## With HOLD magnets next to each other lost, the star breaks out there and rolls off, and the ship without it goes down.

const DIR := "res://enemies/solstice/"
const HOVER := 170.0
const SPIN := 0.24  # rad/s
const FASTER := 0.09  # x more for each block or spear lost, its fire too
const TURN_EVERY := 17.0  # s until the ring turns the other way
const BURN := 7.0  # s of light ...
const DIM := 3.0  # ... and without; the shafts' edges flicker before it is back
const HALF := 0.32  # rad: half of what a block covers
const SPEARS := {"spear_front": PI / 2.0, "spear_left": PI, "spear_right": 0.0, "spear_back": -PI / 2.0}
const SPEAR_HALF := 0.27  # rad: half the shade of a spear
const HOLD := 5  # magnets next to each other
const MAGNET := 0.3  # a magnet with less than this share of its pixels lets go
const STAR := 52.0  # px
const ROLL := Vector2(90.0, 170.0)  # px/s the star leaves at
const ROLL_TIME := 3.2  # s

enum { BURNING, LOOSE }
var phase := BURNING
var turned := 0.0
var way := 1.0
var blocks := []
var spears := {}  # name -> its body
var _turn_left := TURN_EVERY
var _light_t := 0.0
var _star := Vector2.ZERO  # where it is once it rolls
var _roll := Vector2.ZERO
var _roll_t := 0.0
var _boom_t := 0.0


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	way = 1.0 if randf() < 0.5 else -1.0


func limbs() -> Array:
	kin = get_instance_id()
	for i in 8:
		var b := Battery.new(DIR + "block.json", self)
		b.holds = 0.8
		b.every = Vector2(2.0, 3.6)
		blocks.append(b)
	for n in SPEARS:
		var s := Battery.new(DIR + n + ".json", self)
		s.holds = 0.72
		spears[n] = s
	bodies = blocks + spears.values()
	prizes = bodies.duplicate()
	for l in bodies:
		l.above = true
	_place(0.0)
	return bodies


func reach() -> float:
	return 190.0


func fury() -> float:
	return 1.0 + FASTER * lost


func _holding(k: int) -> float:
	return clampf((float(count[1 + k]) / total[1 + k] - MAGNET) / (1.0 - MAGNET), 0.0, 1.0)


## How close the weakest HOLD magnets in a row are to letting go.
func health() -> float:
	if falling or phase == LOOSE:
		return 0.0
	var k := integrity()
	for i in 12:
		var sum := 0.0
		for j in HOLD:
			sum += _holding((i + j) % 12) / HOLD
		k = minf(k, sum)
	return k


func _act(delta: float) -> void:
	if phase == LOOSE:
		_rolling(delta)
		return
	_turn_left -= delta
	if _turn_left <= 0.0:
		_turn_left = TURN_EVERY
		way = -way
	turned += SPIN * way * fury() * delta
	_light_t = fmod(_light_t + delta, BURN + DIM)
	var held := []
	for k in 12:
		if _holding(k) > 0.0:
			held.append(deg_to_rad(k * 30.0 + 15.0))
	glare.merge({"from": mid(), "r": 88.0, "size": STAR, "shafts": shafts(), "on": _light_t > DIM and position.y > 0.0, "k": clampf(_light_t / DIM, 0.0, 1.0),
		"reach": 1200.0, "held": held}, true)
	if health() <= 0.0:
		_break_out()


## The angles its light gets out at: all that no block and no spear covers, each from .x to .y.
func shafts() -> Array:
	var dark := []
	for i in 8:
		if up(blocks[i]):
			dark.append([fposmod(turned + TAU * i / 8.0, TAU), HALF])
	for n in SPEARS:
		if up(spears[n]):
			dark.append([fposmod(SPEARS[n], TAU), SPEAR_HALF])
	if dark.is_empty():
		return [Vector2(0.0, TAU)]
	dark.sort_custom(func(a, b): return a[0] - a[1] < b[0] - b[1])
	var out := []
	var end: float = dark[0][0] + dark[0][1]
	for d in dark.slice(1) + [[dark[0][0] + TAU, dark[0][1]]]:
		if d[0] - d[1] > end + 0.01:
			out.append(Vector2(end, d[0] - d[1]))
		end = maxf(end, d[0] + d[1])
	return out


## Nothing holds the star on that side any more.
func _break_out() -> void:
	phase = LOOSE
	still = true
	_star = mid()
	var out := Vector2.ZERO
	for k in 12:
		out += Vector2.from_angle(deg_to_rad(k * 30.0 + 15.0)) * (1.0 - _holding(k))
	_roll = Vector2(ROLL.x * (1.0 if out.x > 0.0 else -1.0), ROLL.y)
	Sfx.play("overheat", _star, 6.0)
	exploded.emit(_star, 40.0)


func _rolling(delta: float) -> void:
	_roll_t += delta
	_boom_t -= delta
	_star += _roll * delta
	glare = {"from": _star, "r": 20.0, "size": STAR, "shafts": [Vector2(0.0, TAU)], "on": true, "k": 1.0, "reach": 105.0, "held": []}
	if _boom_t <= 0.0:
		_boom_t = 0.22
		exploded.emit(_star + Vector2(randf_range(-50, 50), randf_range(-50, 50)), randf_range(12.0, 24.0))
		for l in bodies:  # what it touches melts
			if up(l) and l.to_global(l.centroid[0] - Vector2(l.W, l.H) / 2.0).distance_to(_star) < STAR + 60.0:
				l._go_down()
	if _roll_t >= ROLL_TIME:
		_go_down()


func _place(_delta: float) -> void:
	for i in 8:
		if up(blocks[i]):
			blocks[i].hold(mid(), rotation + turned + TAU * i / 8.0 - PI / 2.0)
			blocks[i].silent = phase == LOOSE
	for s in spears.values():
		if up(s):
			s.hold(mid(), rotation)
