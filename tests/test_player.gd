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
