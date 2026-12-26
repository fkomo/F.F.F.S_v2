extends SceneTree
## Headless self-check of the player ship: shield, hull damage, impaired flight, guns on parts.
##   godot --headless --path . -s res://tests/test_player.gd

const Player := preload("res://player.gd")
const Enemy := preload("res://enemy.gd")
enum { HULL, WING_L, WING_R, ENGINE_L, ENGINE_R, COCKPIT, REACTOR }


var def := ""


func make() -> Node:
	var p := Player.new(def)
	p.position = Vector2(180, 400)
	p.target = p.position
	root.add_child(p)
	return p


func cut_px(p: Node, px: Array) -> void:
	for i in px:
		p._clear(i % p.W, i / p.W)


## The pixels all around part k, none of its own.
func around(p: Node, k: int) -> Array:
	var rim := {}
	for i in p.part.size():
		if p.part[i] == k + 1:
			for j in [i - 1, i + 1, i - p.W, i + p.W]:
				if j >= 0 and j < p.part.size() and p.part[j] not in [0, k + 1]:
					rim[j] = true
	return rim.keys()


func _initialize() -> void:
	for d in load("res://main.gd").PLAYER_SHIPS.values():
		def = d
		_check()
	print("player tests OK")
	quit()


func _check() -> void:
	var p := make()
	assert(p.load_error == "", p.load_error)
	assert(p.gun_positions().size() == 3, "nose + 2 wing guns")
	assert(p.tail_position().size() == 1, "tail muzzle")

	# shield absorbs, waits SHIELD_DELAY, then recharges
	assert(p.shield_hit(p.position + Vector2(0, -40)), "full shield absorbs")
	var after: float = p.shield
	assert(after == p.SHIELD_MAX - p.SHIELD_HIT)
	assert(p.flashes.size() == 1, "impact flash")
	p._tick(0.5)
	assert(p.shield == after, "no recharge right after a hit")
	p._tick(0.6)
	p._tick(0.1)
	assert(p.shield > after, "recharges after a second without hits")
	p.shield = 0.0
	assert(not p.shield_hit(p.position), "depleted shield lets shots through")
	assert(p.hit(Vector2.ZERO), "hull centre is solid")

	# losing the left wing: its gun is gone, less lift, ship drifts left
	p = make()
	for i in p.joints[WING_L]:
		p._clear(i % p.W, i / p.W)
	p.resolve()
	assert(p.count[WING_L] == 0, "wing torn off")
	assert(p.gun_positions().size() == 2, "wing gun lost with the wing")
	var f: Vector3 = p.flight()
	assert(is_equal_approx(f.x, 0.5) and f.z > 0.0, "half lift, imbalance on the left")
	p._tick(1.0 / 60)
	assert(p.velocity.x < 0.0, "drifts toward the missing wing even with the mouse still")

	# losing an engine lowers top speed
	p = make()
	p.target = p.position + Vector2(0, -300)
	p._tick(1.0 / 60)
	var full: float = p.velocity.length()
	for i in p.W * p.H:
		if p.part[i] == ENGINE_R + 1:
			p._clear(i % p.W, i / p.W)
	p.resolve()
	p._tick(1.0 / 60)
	assert(p.velocity.y > -full * 0.8, "slower with one engine")

	# hit zones: shooting up the cockpit kills the ship long before the hull is gone
	p = make()
	var cockpit: Array = range(p.W * p.H).filter(func(i): return p.part[i] == COCKPIT + 1)
	cut_px(p, cockpit.slice(0, cockpit.size() / 3))
	p.resolve()
	assert(not p.is_queued_for_deletion() and p.integrity() < 0.7, "wounded cockpit: alive, integrity drops")
	cut_px(p, cockpit.slice(0, cockpit.size() * 0.6))
	var hull_left: float = float(p.count[HULL]) / p.total[HULL]
	p.resolve()
	assert(p.is_queued_for_deletion() and hull_left > 0.8, "pilot hit: ship lost, hull mostly intact")
	# the reactor blows a hole when hit
	p = make()
	var hull_before: int = p.count[HULL]
	var rx: Array = range(p.W * p.H).filter(func(i): return p.part[i] == REACTOR + 1)
	cut_px(p, [rx[0]])
	p.resolve()
	assert(p.count[HULL] < hull_before - 20, "reactor explodes into the hull")
	# but not once it has fallen out whole: not at the next hit, nor as it grows back
	p = make()
	cut_px(p, around(p, REACTOR))
	p.resolve()
	assert(p.count[REACTOR] == 0 and not p.is_queued_for_deletion(), "out in one piece")
	hull_before = p.count[HULL]
	while p.count[REACTOR] < p.total[REACTOR] / 2:
		p.regrow(20)
		p._refresh()
		assert(p.count[HULL] >= hull_before and not p.is_queued_for_deletion(), "nothing there that could blow")
	# the cockpit cut out whole: that is the pilot gone
	p = make()
	cut_px(p, around(p, COCKPIT))
	p.resolve()
	p._refresh()
	assert(p.count[COCKPIT] == 0 and p.is_queued_for_deletion(), "no ship flies on without it")

	# a shot-away muzzle stops that gun even though its wing is still attached
	p = make()
	var g: Vector2 = p.guns[1]
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			p._clear(int(g.x) + dx, int(g.y) + dy)
	p.resolve()
	assert(p.count[WING_L] > 0, "wing still there")
	assert(p.gun_positions().size() == 2, "destroyed gun cannot fire")

	# ramming: shield up -> only the enemy loses pixels, shield drains
	p = make()
	var e := Enemy.new("res://enemies/plane/plane.json")
	e.position = p.position + Vector2(0, -60)  # enemy tail overlaps our nose
	root.add_child(e)
	var e0: int = e.count[0] + e.count[3] + e.count[4]
	var hull0: int = p.count[HULL]
	var n: int = p.ram(e)
	assert(n > 0, "hulls overlap")
	assert(p.count[HULL] == hull0, "shield protects the hull")
	assert(e.count[0] + e.count[3] + e.count[4] < e0, "enemy ground away")
	assert(p.shield < p.SHIELD_MAX and p.flashes.size() == 1, "shield drains and flashes")
	# shield down -> both lose the overlap
	p.shield = 0.0
	e.position += Vector2(0, 4)
	var px0: int = Array(p.count).reduce(func(a, c): return a + c, 0)
	n = p.ram(e)
	assert(n > 0 and Array(p.count).reduce(func(a, c): return a + c, 0) == px0 - n, "our pixels lost on contact")
	assert(p.ram(e) == 0, "overlap already ground away")
	# several hits at once, as at a low frame rate, cost the shield as much as one by one
	p.shield = p.SHIELD_MAX
	e.position += Vector2(0, 8)
	n = p.ram(e, 3)
	assert(n > 0 and is_equal_approx(p.shield, p.SHIELD_MAX - p.SHIELD_RAM * n * 3), "three times the drain")
	e.free()
	_moves()


func pixels(p: Node) -> int:
	return Array(p.count).reduce(func(a, c): return a + c, 0)


## Dash, ram boost, and growing back what was lost.
func _moves() -> void:
	const DT := 1.0 / 60
	var go := func(p: Node) -> float:  # dashes left; returns how far that took it
		p.target = p.position
		assert(p.dash(Vector2.LEFT), "dashes")
		assert(not p.dash(Vector2.LEFT) and not p.dash(Vector2.RIGHT), "one at a time")
		var x: float = p.position.x
		while p.dash_t > 0.0:
			p._tick(DT)
		return x - p.position.x
	var p := make()
	p.bounds = Rect2(0, 0, 960, 540)
	p.position = Vector2(600, 300)
	var whole: float = go.call(p)
	assert(whole > 100.0 and p.dashing, "a burst to the left")
	assert(not p.dash(Vector2.RIGHT), "cools down")
	for k in 100:
		p._tick(DT)
	assert(not p.dashing and p.dash(Vector2.RIGHT), "ready again")
	p._tick(DT)
	assert(p.dash_vel.x > 0.0, "and to the right")
	for part in [WING_L, ENGINE_L]:
		p = make()
		p.bounds = Rect2(0, 0, 960, 540)
		p.position = Vector2(600, 300)
		for i in p.joints[part]:
			p._clear(i % p.W, i / p.W)
		p.resolve()
		assert(go.call(p) < whole * 0.8, "weaker with a lost wing on that side or a lost engine")

	# ram boost: costs the shield, our hull stays whole, and it cuts through
	p = make()
	p.bounds = Rect2(0, 0, 960, 540)
	p.position = Vector2(480, 480)
	p.target = p.position
	var e := Enemy.new("res://enemies/plane/plane.json")
	e.position = Vector2(480, 300)
	root.add_child(e)
	var mine := pixels(p)
	var its := pixels(e)
	assert(p.charge() and p.shield == 0.0 and not p.charge(), "spends all of it")
	while p.dash_t > 0.0:
		p._tick(DT)
		p.ram(e)
	assert(p.position.y < 150.0 and pixels(p) == mine and pixels(e) < its - 500, "out on the other side")
	p._tick(DT)
	assert(not p.ramming, "over")
	p.shield = p.RAM_MIN - 1.0
	assert(not p.charge(), "too little shield")
	e.free()

	# a lost wing grows out of its joint, holds while it is still thin, and can be lost again
	p = make()
	for i in p.joints[WING_L]:
		p._clear(i % p.W, i / p.W)
	p.resolve()
	var lost: int = p.missing()
	assert(p.count[WING_L] == 0 and lost > 100)
	for n in [5, 20]:
		assert(p.regrow(n) == n)
		p._flooded = false  # as after a blast: check all of it
		p.resolve()
	assert(p.missing() == lost - 25 and p.count[WING_L] > 0, "a thin stub holds")
	p.regrow(9999)
	p.resolve()
	assert(p.missing() == 0 and p.regrow(5) == 0 and p.part == p.part0 and p.gun_positions().size() == 3, "whole again")
	for y in p.H:
		for x in p.W:
			assert(p.img.get_pixel(x, y) == p.img0.get_pixel(x, y), "no scars")
	for i in p.joints[WING_L]:
		p._clear(i % p.W, i / p.W)
	p.resolve()
	assert(p.count[WING_L] == 0, "tears off as before")
