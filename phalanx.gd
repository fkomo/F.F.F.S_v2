extends "res://boss.gd"
## The Phalanx, boss of Space: a command ship (this body) and 31 shields (battery.gd) that are its weapon, in formations. The wall slides
## to where the player is and fires. Ten of them lock into a spear and charge down a marked lane. Eleven fly round the player and close a ring,
## one of its twelve places always empty. Every shield has its place in each, so one that is lost leaves a gap for good. Coil shields feed
## the forcefields of those round them and of the ship, bomb shields wreck what is locked to them, and each of the six masts on the ship steers a sixth of
## them. With LAST or fewer left they close round the ship as a turning shell. Only the ship's core brings it down.

const DIR := "res://enemies/phalanx/"
const HOVER := 106.0
const STEP := Vector2(59.0, 51.0)
const ROWS := [9, 10, 9, 10]  # places in each row of the wall, from the front back
const KINDS := {1: "gun", 3: "gun", 5: "gun", 7: "gun", 9: "gun", 18: "gun", 11: "bomb", 16: "bomb", 20: "coil", 26: "coil", 29: "coil", 30: "bomb",
	35: "bomb", 36: "coil"}  # by place; the rest are plain
const FAST := 230.0  # px/s they fly at
const SHIELD_SHIP := 200.0
const FEED := 25.0  # of it each coil shield restores per s
const FEEDS := 2  # shields a coil feeds
const BOMB_R := 84.0
const WALL_TIME := 8.0  # s between the other two
const GATHER := 1.3  # s they have to form up ...
const AIM := 1.1  # ... and the lane still shows, fixed
const CHARGE := 440.0  # px/s
const SPEAR := 10
const SPEAR_ROOM := 225.0  # px from the edge of the screen it stays: there is always a way past
const RING := 12  # places
const RING_R := Vector2(240.0, 172.0)
const RING_TIME := 6.0
const RING_TURN := 0.28  # rad/s
const LAST := 10
const SHELL_R := 128.0
const SHELL_TURN := 0.5
const FASTER := 0.03

enum { WALL, SPEAR_UP, SPEAR_GO, RING_UP, RING_ON, SHELL }
var phase := WALL
var tiles := []
var _kind := []  # of each
var _place_of := []  # in the wall, from the middle of the ship
var _role := []  # -1: in the wall, else its place in the spear or the ring
var _at := []  # where each is (global) ...
var _rot := []  # ... and how it is turned
var _phase_t := 0.0
var _next := 0  # which comes next: spear, ring
var _mid := Vector2.ZERO  # of the spear's tip or the ring
var _spin_to := 0.0
var _ring_t := 0.0  # s to the next round fired inwards
var _slide := 0.0
var _was := Vector2.INF


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	hover_y = HOVER
	room = 90.0
	lane_w = 125.0


func limbs() -> Array:
	kin = get_instance_id()
	var n := 0
	for row in 4:
		for k in ROWS[row]:
			if row == 2 and k >= 3 and k <= 5 or row == 3 and k not in [1, 2, 3, 6, 7, 8]:
				n += 1
				continue  # room for the ship
			var t := Battery.new(DIR + KINDS.get(n, "wall") + ".json", self)
			t.holds = 0.76
			t.bare = true
			t.above = true
			t.every = Vector2(2.0, 3.6)
			tiles.append(t)
			_kind.append(KINDS.get(n, "wall"))
			_place_of.append(Vector2((k - (ROWS[row] - 1) / 2.0) * STEP.x, 153.0 - row * STEP.y))
			_role.append(-1)
			_at.append(Vector2.ZERO)
			_rot.append(0.0)
			n += 1
	for i in tiles.size():
		if _kind[i] == "coil":
			var near := range(tiles.size()).filter(func(j): return _kind[j] in ["wall", "gun"] and tiles[j].feeder == null)
			near.sort_custom(func(a, b): return _place_of[a].distance_to(_place_of[i]) < _place_of[b].distance_to(_place_of[i]))
			for j in near.slice(0, FEEDS):
				tiles[j].bare = false
				tiles[j].feeder = tiles[i]
		elif _kind[i] == "bomb":
			tiles[i].tank_blew.connect(func(_s, _p, _r, _n): _burst(i))
	bodies = tiles.duplicate()
	prizes = tiles.duplicate()
	_place(0.0)
	return bodies


func reach() -> float:
	return 200.0


func fury() -> float:
	return 1.0 + FASTER * lost


## Half of the bar are the shields.
func health() -> float:
	return 0.0 if falling else integrity() * (0.5 + 0.5 * tiles.filter(up).size() / 31.0)


## A bomb shield goes off: what is locked to it goes with it.
func _burst(i: int) -> void:
	for j in tiles.size():
		if j != i and up(tiles[j]) and _at[j].distance_to(_at[i]) < BOMB_R:
			var p: Vector2 = _at[j].move_toward(_at[i], 26.0)
			for k in 2:
				tiles[j].blast(tiles[j].to_local(p), 17)


func _act(delta: float) -> void:
	shield_max = SHIELD_SHIP
	var fed_by := 0  # coils left
	for i in tiles.size():
		fed_by += int(_kind[i] == "coil" and up(tiles[i]))
	shield_regen = FEED * fed_by
	shield_delay = 0.8
	shield = minf(shield, shield_max) if fed_by > 0 else 0.0
	_phase_t += delta
	_ring_t -= delta
	for t in tiles:
		if is_instance_valid(t) and not t.fed_now():
			t.bare = true
	for k in 6:
		if count[1 + k] < total[1 + k] * 0.5:
			for i in range(k, tiles.size(), 6):
				if up(tiles[i]):
					tiles[i]._go_down(1.0 if i % 2 else -1.0)
	if phase != SHELL and tiles.filter(up).size() <= LAST:
		_all_back()
		phase = SHELL
	if stun > 0.0:
		return
	match phase:
		WALL:
			if _phase_t >= WALL_TIME / minf(fury(), 1.6) and mark.is_finite() and mid().y > HOVER * 0.6:
				_send()
		SPEAR_UP:
			lane = PackedVector2Array([_mid, Vector2(_mid.x, view().y + 40.0)]) if _phase_t > 0.5 else PackedVector2Array()
			charge = clampf(_phase_t / (GATHER + AIM), 0.0, 1.0)
			if _phase_t < GATHER and mark.is_finite():
				_mid.x = move_toward(_mid.x, clampf(mark.x, SPEAR_ROOM, view().x - SPEAR_ROOM), 130.0 * delta)
			if _phase_t >= GATHER + AIM:
				_to(SPEAR_GO)
				dived.emit(_mid)
		SPEAR_GO:
			_mid.y += CHARGE * delta
			lane = PackedVector2Array([_mid, Vector2(_mid.x, view().y + 40.0)]) if _mid.y < view().y else PackedVector2Array()
			if _mid.y > view().y + 200.0:
				for i in tiles.size():
					if _role[i] >= 0:
						_at[i] = Vector2(_at[i].x, -60.0)
				_all_back()
		RING_UP:
			if _phase_t >= GATHER:
				_to(RING_ON)
		RING_ON:
			_spin_to += RING_TURN * delta
			if _ring_t <= 0.0 and _phase_t < RING_TIME - 0.5:
				_ring_t = 1.3
				for i in tiles.size():
					if _role[i] >= 0 and _role[i] % 3 == 0 and up(tiles[i]):
						spat.emit(_at[i].move_toward(_mid, 38.0), _at[i].direction_to(_mid))
				Sfx.play("enemy_shot", _mid)
			if _phase_t >= RING_TIME:
				_all_back()
		SHELL:
			_spin_to += SHELL_TURN * delta
			if _ring_t <= 0.0:
				_ring_t = 1.5
				for t in tiles:
					if up(t):
						spat.emit(mid() + mid().direction_to(t.position) * (SHELL_R + 36.0), mid().direction_to(t.position))
				Sfx.play("enemy_shot", position)


func _to(p: int) -> void:
	phase = p
	_phase_t = 0.0


func _all_back() -> void:
	_role.fill(-1)
	lane = PackedVector2Array()
	_to(WALL)


## Those of the wall that go: always the same ones, whoever is left of them.
func _send() -> void:
	var who := range(tiles.size()).filter(func(i): return _kind[i] in ["wall", "gun"])
	if _next == 0:
		_mid = Vector2(clampf(mark.x, SPEAR_ROOM, view().x - SPEAR_ROOM), 290.0)
		for k in SPEAR:
			_role[who[k * 2]] = k
		_to(SPEAR_UP)
	else:
		_mid = Vector2(clampf(mark.x, 250.0, view().x - 250.0), view().y - 190.0)
		_spin_to = randf() * TAU
		for k in RING - 1:
			_role[who[k * 2 + 1 if k * 2 + 1 < who.size() else k]] = k
		_to(RING_UP)
	_next = 1 - _next
	Sfx.play("beam_up", _mid)


## Where shield i ought to be, and how turned.
func _goal(i: int) -> Array:
	var r: int = _role[i]
	if phase == SHELL:
		var n := 0
		var those := tiles.filter(up)
		n = those.find(tiles[i])
		var a := _spin_to + TAU * n / LAST
		return [mid() + Vector2.from_angle(a) * SHELL_R, a - PI / 2.0]
	if r < 0:
		return [mid() + (_place_of[i] + Vector2(_slide, 0)).rotated(rotation), rotation]
	if phase == SPEAR_UP or phase == SPEAR_GO:
		var row := 0
		while r > row:
			r -= row + 1
			row += 1
		return [_mid + Vector2((r - row / 2.0) * STEP.x, -row * STEP.y), 0.0]
	var a := _spin_to + TAU * (r + 1) / RING
	var k := lerpf(RING_R.x, RING_R.y, clampf(_phase_t / RING_TIME, 0.0, 1.0)) if phase == RING_ON else RING_R.x
	return [_mid + Vector2.from_angle(a) * k, a + PI / 2.0]


func _go_down(z := 0.0) -> void:
	super(z)
	lane = PackedVector2Array()
	for t in tiles:  # nothing holds them any more
		if up(t):
			t._go_down()


func _place(delta: float) -> void:
	var by := mid() - _was if _was.is_finite() else Vector2.INF
	_was = mid()
	if mark.is_finite() and stun <= 0.0:
		_slide = move_toward(_slide, clampf((mark.x - mid().x) * 0.4, -80.0, 80.0), 40.0 * delta)
	for i in tiles.size():
		if not up(tiles[i]):
			continue
		var to := _goal(i)
		var going := Vector2.ZERO
		if not by.is_finite():
			_at[i] = to[0]
		else:
			if _role[i] < 0:
				_at[i] += by  # carried along
			var v := CHARGE * 1.2 if phase == SPEAR_GO and _role[i] >= 0 else (FAST * 1.7 if phase == RING_UP and _role[i] >= 0 else FAST)
			var from: Vector2 = _at[i]
			_at[i] = from.move_toward(to[0], v * delta)
			going = (_at[i] - from) / maxf(delta, 0.001)
		_rot[i] = rotate_toward(_rot[i], to[1], 4.0 * delta)
		tiles[i].hold(_at[i], _rot[i])
		tiles[i].velocity = going
		tiles[i].aloft = _at[i].distance_to(to[0]) > 30.0 or phase == RING_UP or phase == SPEAR_UP  # on its way: over the player's head
		tiles[i].silent = _role[i] >= 0 or phase == SHELL
