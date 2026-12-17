extends SceneTree
## Headless self-check of the damage + flight model:
##   godot --headless --path . -s res://tests/test_damage.gd

const Enemy := preload("res://enemy.gd")
const PLANE := "res://enemies/plane/plane.json"
enum { CORE, WING_L, WING_R, TAIL_L, TAIL_R, ENGINE_L, ENGINE_R, TANK }


func make(path := PLANE) -> Node:
	var e := Enemy.new(path)
	root.add_child(e)
	return e


func cut(e: Node, pixels) -> void:
	for i in pixels:
		e._clear(i % e.W, i / e.W)


func _initialize() -> void:
	var e := make()
	assert(e.load_error == "", e.load_error)

	# 1) slicing a wing half-way drops the outer piece; plane banks toward the damaged side
	var drops := []
	e.debris.connect(func(_i, _p, _v, _r): drops.append(1))
	var wing0: int = e.count[WING_L]
	for y in e.H:
		e._clear(20, y)  # cut across left wing, outboard of the engine
	e.resolve()
	assert(drops.size() == 1, "sliced tip should fall off as one chunk")
	assert(e.count[WING_L] > 0 and e.count[WING_L] < wing0, "wing root should remain")
	assert(e.count[ENGINE_L] > 0, "engine is inboard of the cut, should stay")
	for f in 30:
		e._fly(1.0 / 60)
	assert(not e.falling and e.rotation > 0.02, "damaged left wing -> banks left, still flies")

	# 2) shooting away the wing joint drops wing + engine; one wing is not enough to fly
	e = make()
	cut(e, e.joints[WING_L].slice(0, int(e.joints[WING_L].size() * 0.8)))
	e.resolve()
	assert(e.count[WING_L] == 0 and e.count[ENGINE_L] == 0, "wing and engine should detach together")
	assert(e.count[WING_R] > 0 and not e.is_queued_for_deletion(), "rest of plane intact")
	e._fly(1.0 / 60)
	assert(e.falling, "lost a wing -> stalls and falls")
	assert(not e.hit(Vector2.ZERO), "falling planes are below the bullets")

	# 3) hitting the fuel tank blows a crater around it
	e = make()
	var booms := []
	e.exploded.connect(func(_p, r): booms.append(r))
	var core0: int = e.count[CORE]
	var c: Vector2 = e.centroid[TANK]
	e._clear(int(c.x), int(c.y))
	e.resolve()
	assert(booms.size() >= 1 and e.count[TANK] == 0, "tank should explode")
	assert(e.count[CORE] < core0 - 100, "blast should eat the fuselage around it")

	# 4) destroying most of the core kills the enemy
	e = make()
	for i in e.W * e.H:
		if e.part[i] == CORE + 1 and randf() < 0.6:
			e._clear(i % e.W, i / e.W)
	e.resolve()
	assert(e.is_queued_for_deletion(), "core gone -> enemy dies")
	for p in e.skeleton.size():
		assert(e.count[p] == 0, "all pixels become debris")

	# 5) broken hand-made skeleton is reported, not crashed on
	var f := FileAccess.open("user://bad.json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"sprite": "res://enemies/plane/sprite.png",
		"mask": "res://enemies/plane/parts.png",
		"parts": [{"name": "body", "color": "#ffffff"}, {"name": "w", "color": "#ff0000", "parent": "nope"}]}))
	f.close()
	e = make("user://bad.json")
	assert("parent" in e.load_error, "unknown parent should be reported")

	# every enemy type: loads, shooting a turret silences it, losing half the lift parts -> it falls
	for path in load("res://main.gd").ENEMY_TYPES:
		var u := make(path)
		assert(u.load_error == "", path + ": " + u.load_error)
		var guns: int = u.gun_positions().size()
		assert(guns >= 4, path + ": has guns")
		var g: Vector2 = u.guns[0]
		var gp: int = u.part[int(g.y) * u.W + int(g.x)]
		assert(gp > 1, path + ": gun sits on its own part")
		cut(u, range(u.W * u.H).filter(func(i): return u.part[i] == gp))
		u.resolve()
		assert(u.gun_positions().size() < guns, path + ": destroyed turret stops firing")
		var lifts: Array = range(u.skeleton.size()).filter(func(p): return u.lift[p] > 0.0)
		for p in lifts.slice(0, ceili(lifts.size() / 2.0)):
			cut(u, range(u.W * u.H).filter(func(i): return u.part[i] == p + 1))
		u.resolve()
		u._tick(1.0 / 60)
		assert(u.falling, path + ": half the lift gone, it falls")
		u.free()

	print("damage tests OK")
	quit()
