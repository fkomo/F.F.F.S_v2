extends "res://boss.gd"
## The Black Sun, the alternate boss of the alien city: a fire in a shell. It puts the light out (`gloom`, gloom.gdshader): the screen is dark but
## for your lamp, shots and fires. Every hole shot into one of the twelve sectors of the shell lets a shaft of light out, the wider the more of
## it is gone, so hitting it is how you see; it turns, and the shafts sweep round. With OPEN or fewer sectors left its fire is loose, and now
## the light is what burns (`glare`, as the Solstice's): keep out of its reach, or behind what is left. It goes down with the heart.

const DIR := "res://enemies/black_sun/"
const HOVER := 164.0
const SPIN := 0.13  # rad/s
const FASTER := 0.06
const OPEN := 4  # sectors
const DARK := 0.94
const NIGHT := 2.0  # s it takes to fall
const TIPS_EVERY := 1.5  # s between the rounds of the flares ...
const AIMED := 2.3  # ... and between aimed ones, from the two nearest you
const FALLS_EVERY := 6.0  # s between the embers that fall where you are
const EMBER := Vector2(42.0, 1.2)  # px, s
const BURN := 4.0  # s its fire burns ...
const DIM := 3.2  # ... and draws breath
const BURNS := 292.0  # px it reaches

var shells := []
var caps := []
var flares := []
var way := 1.0
var _tips := 1.0
var _aimed := 2.0
var _fall_left := FALLS_EVERY
var _embers := 0
var _fire_time := 0.0
var _sun: Sprite2D


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 130.0
	way = 1.0 if randf() < 0.5 else -1.0
	_sun = Sprite2D.new()  # seen wherever the shell is gone
	_sun.texture = preload("res://enemies/black_sun/fire.png")
	_sun.show_behind_parent = true
	_sun.position = pivot - Vector2(W, H) / 2.0
	add_child(_sun)


func limbs() -> Array:
	kin = get_instance_id()
	for k in 26:
		var b := Battery.new(DIR + ("shell_%d.json" % k if k < 12 else "cap_%d.json" % (k - 12) if k < 18 else "flare_%d.json" % (k - 18)), self)
		b.above = true
		b.holds = 0.45
		b.tips = 9  # what they fire, this tells them to
		(shells if k < 12 else caps if k < 18 else flares).append(b)
	bodies = shells + caps + flares
	prizes = shells.duplicate()
	_place(0.0)
	return bodies


func reach() -> float:
	return 190.0


func shells_left() -> int:
	return shells.filter(up).size()


func fury() -> float:
	return 1.0 + FASTER * lost


func health() -> float:
	return 0.0 if falling else integrity() * (0.4 + 0.6 * shells_left() / 12.0)


## 0..1: how much of sector k is open.
func hole(k: int) -> float:
	return clampf((1.0 - shells[k].left()) * 1.8, 0.0, 1.0) if up(shells[k]) else 1.0


func loose() -> bool:
	return shells_left() <= OPEN


func _act(delta: float) -> void:
	for k in 6:  # nothing holds it any more
		if up(caps[k]) and not up(shells[2 * k]) and not up(shells[2 * k + 1]):
			caps[k]._go_down()
	for k in 8:
		if up(flares[k]) and not up(shells[int((22.5 + 45.0 * k) / 30.0)]):
			flares[k]._go_down()
	var holes := PackedFloat32Array()
	for k in 12:
		holes.append(hole(k))
	var dark: float = gloom.get("k", 0.0)
	dark = move_toward(dark, 0.45 if loose() else DARK, delta * DARK / NIGHT) if position.y > 0.0 else 0.0
	gloom = {"k": dark, "from": mid(), "turned": rotation, "holes": holes}
	_burning(delta)
	if stun > 0.0 or position.y < HOVER * 0.6:
		return
	_tips -= delta * fury()
	if _tips <= 0.0:
		_tips = TIPS_EVERY
		for f in flares:
			if up(f):
				f.spit(mid())
		Sfx.play("enemy_shot", position)
	_aimed -= delta * fury()
	if _aimed <= 0.0 and mark.is_finite():
		_aimed = AIMED
		var near := flares.filter(func(f): return up(f) and not f.gun_positions().is_empty())
		near.sort_custom(func(a, b): return a.position.distance_to(mark) < b.position.distance_to(mark))
		for f in near.slice(0, 2):
			shoot.emit(f.gun_positions()[0], Vector2.ZERO)
	_fall_left -= delta
	if _fall_left <= 0.0 and mark.is_finite():
		if _embers == 0:
			_embers = 4
		_embers -= 1
		_fall_left = 0.45 if _embers > 0 else FALLS_EVERY
		marked.emit(mark, EMBER.x, EMBER.y)


func _burning(delta: float) -> void:
	if not loose():
		return
	_fire_time = fmod(_fire_time + delta, BURN + DIM)
	var shafts := []
	for k in 12:
		if not up(shells[k]):
			var a := fposmod(rotation + deg_to_rad(30.0 * k), TAU)
			if not shafts.is_empty() and is_equal_approx(fposmod(shafts[-1].y, TAU), a):  # one shaft out of sectors side by side
				shafts[-1].y += deg_to_rad(30.0)
			else:
				shafts.append(Vector2(a, a + deg_to_rad(30.0)))
	glare.merge({"from": mid(), "r": 30.0, "size": 24.0, "shafts": shafts, "on": _fire_time > DIM and stun <= 0.0, "k": clampf(_fire_time / DIM, 0.0, 1.0),
		"reach": BURNS, "held": []}, true)


func _turn(delta: float) -> void:
	rotation = wrapf(rotation + SPIN * way * fury() * delta, -PI, PI)


func _go_down(z := 0.0) -> void:
	super(z)
	gloom = {}
	_sun.visible = false


func _place(_delta: float) -> void:
	for l in bodies:
		if up(l):
			l.hold(mid(), rotation)
