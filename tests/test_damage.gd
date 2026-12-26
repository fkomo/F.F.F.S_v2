extends SceneTree
## Headless self-check of the damage + flight model:
##   godot --headless --path . -s res://tests/test_damage.gd

const Enemy := preload("res://enemy.gd")
const PLANE := "res://enemies/plane/plane.json"
const UNUSED := ["res://enemies/hammer/hammer.json", "res://enemies/strider/strider.json"]  # kept, not spawned
const CYCLONE := ["res://enemies/cyclone/cyclone.json", "res://enemies/cyclone/blade.json", "res://enemies/cyclone/rear.json",
	"res://enemies/cyclone/shutter.json"]  # the bodies of the boss that have plates
const BOSSES := ["vertigo", "solstice", "amethyst", "nightfall", "gordian", "phalanx", "zenith",
	"trident", "sunder", "thunderhead", "helios", "orrery", "splinter", "black_sun"]  # whose every body is checked, all the json files in their folders
const FEW_GUNS := {"lantern.json": 2, "liner.json": 0, "hive.json": 0, "maw.json": 1, "serpent.json": 2,
	"lancer.json": 0, "gemini.json": 0}  # all others have 4
enum { CORE, WING_L, WING_R, TAIL_L, TAIL_R, ENGINE_L, ENGINE_R, TANK }


func boss_bodies() -> Array:
	var all := []
	for b in BOSSES:
		for f in DirAccess.get_files_at("res://enemies/" + b):
			if f.ends_with(".json"):
				all.append("res://enemies/%s/%s" % [b, f])
	return all


## Every ship there is, those that only come along with another and the player's too.
func all_ships() -> Array:
	var all := []
	for top in ["res://enemies", "res://player"]:
		for d in DirAccess.get_directories_at(top):
			for f in DirAccess.get_files_at(top.path_join(d)):
				if f.ends_with(".json"):
					all.append("%s/%s/%s" % [top, d, f])
	return all


func make(path := PLANE) -> Node:
	var e := Enemy.new(path)
	root.add_child(e)
	return e


func cut(e: Node, pixels) -> void:
	for i in pixels:
		e._clear(i % e.W, i / e.W)


## The pixels all around part k, none of its own.
func around(e: Node, k: int) -> Array:
	var rim := {}
	for i in e.part.size():
		if e.part[i] == k + 1:
			for j in [i - 1, i + 1, i - e.W, i + e.W]:
				if j >= 0 and j < e.part.size() and e.part[j] not in [0, k + 1]:
					rim[j] = true
	return rim.keys()


## What hangs on pixel `start` inside box, found by going from each pixel to the four beside it.
func reached(e: Node, start: int, holds: Array, box: Rect2i) -> Array:
	var seen := {start: true}
	var todo := [start]
	while todo:
		var i: int = todo.pop_back()
		for o in e.N4:
			var j: int = i + o.x + o.y * e.W
			if seen.has(j) or not box.has_point(Vector2i(i % e.W, i / e.W) + o) or e.part[j] == 0:
				continue
			var p: int = e.part[i] - 1
			var q: int = e.part[j] - 1
			if p == q or e.skeleton[q] == p and holds[q] or e.skeleton[p] == q and holds[p]:
				seen[j] = true
				todo.append(j)
	var all := seen.keys()
	all.sort()
	return all


## Fits the shield to the hull; a big change takes a worker thread a few frames.
func fit(e: Node) -> void:
	e._reshape_field()
	if e._field_task >= 0:
		WorkerThreadPool.wait_for_task_completion(e._field_task)
		e._field_task = -1
		e._field = e._field_new.pop_back()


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
	for path in load("res://main.gd").ENEMY_TYPES + [load("res://stages/stages.gd").CRESCENT] + UNUSED:
		var u := make(path)
		assert(u.load_error == "", path + ": " + u.load_error)
		var guns: int = u.gun_positions().size()
		assert(guns >= FEW_GUNS.get(path.get_file(), 4), path + ": has guns")
		if guns > 0:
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
		assert(u.falling != lifts.is_empty(), path + ": half the lift gone, it falls")  # the Colony has none
		u.free()

	# every enemy type: plates stay under the cap, and an undamaged resolve drops nothing (a plate
	# must never cut a joint between other parts)
	for path in load("res://main.gd").ENEMY_TYPES + [load("res://stages/stages.gd").CRESCENT] + UNUSED + CYCLONE + boss_bodies():
		var u := make(path)
		var plated := 0
		var solid := 0
		for p in u.skeleton.size():
			solid += u.total[p]
			if u.armor[p] > 0:
				plated += u.total[p]
				assert(p != 0 and u.critical[p] == 0.0, path + ": core / critical part armored")
		assert((plated > 0 or path in boss_bodies()) and plated <= u.MAX_ARMOR * solid, path + ": has plates, within the cap")
		var drops2 := []
		u.debris.connect(func(_i, _p, _v, _r): drops2.append(1))
		u.dirty = true
		u.resolve()
		assert(drops2.is_empty(), path + ": nothing falls off an intact ship")
		if plated == 0:  # a body of a boss may have none
			u.free()
			continue
		# a plate pixel shrugs off one hit, goes after `armor` hits
		var pi := -1
		for i in u.W * u.H:
			if u.part[i] > 0 and u.armor[u.part[i] - 1] > 0:
				pi = i
				break
		var local := Vector2(pi % u.W, pi / u.W) + Vector2(0.5, 0.5) - Vector2(u.W, u.H) / 2.0
		var hits: int = u.armor[u.part[pi] - 1]
		assert(u.hit(local) and u.last_armored and u.part[pi] != 0, path + ": plate holds")
		for k in hits - 1:
			u.hit(local)
		assert(u.part[pi] == 0, path + ": plate pixel gone after %d hits" % hits)
		u.free()

	# all of a ship hangs together, or the first hit would shake bits off it that nobody shot at
	assert(all_ships().size() > 150, "found them")
	for path in all_ships():
		var u := make(path)
		var px: PackedInt32Array = u.count.duplicate()
		u.dirty = true
		u.resolve()
		assert(u.load_error == "" and u.count == px, "%s: loose pixels, parts %s of %s are left" % [path, u.count, px])
		u.free()

	# what comes off is found by runs of pixels: with holes, broken joints or only a part of the ship to look at, that has to
	# find the same as going from pixel to pixel
	seed(29)
	var cut_off := 0
	for path in [PLANE, "res://enemies/serpent/gun.json", "res://enemies/vertigo/side.json", "res://enemies/gordian/band_7.json"]:
		for k in 3:
			var u := make(path)
			for h in 8:
				var at := Vector2i(randi() % u.W, randi() % u.H)
				for n in 60:
					u._clear(at.x + randi_range(-7, 7), at.y + randi_range(-7, 7))
			var holds := range(u.skeleton.size()).map(func(_p): return randf() < 0.7)
			for box in [Rect2i(0, 0, u.W, u.H), Rect2i(u.W / 4, u.H / 4, u.W / 2, u.H / 2)]:
				var inside := range(u.W * u.H).filter(func(i): return u.part[i] != 0 and box.has_point(Vector2i(i % u.W, i / u.W)))
				for start in [inside[0], inside[inside.size() / 2], inside[-1]]:
					u._seen.fill(0)
					var got := Array(u._flood(start, holds, box))
					got.sort()
					assert(got == reached(u, start, holds, box), "%s, piece at %d" % [path, start])
					cut_off += int(got.size() < inside.size())
			u.free()
	assert(cut_off > 20, "most were in pieces: %d" % cut_off)

	# each ship paints in a copy of its own of the picture: two threads that read the same file are given the very same one
	var sheet := "res://enemies/plane/sprite.png"
	var held := load(sheet)
	e = make()
	assert(held != null and not is_same(e._image("", sheet), e._image("", sheet)), "a copy each")
	e.free()

	# too much armor is refused: a ship must stay killable
	var plane_parts: Array = JSON.parse_string(FileAccess.get_file_as_string(PLANE)).parts
	for k in range(1, plane_parts.size()):
		plane_parts[k]["armor"] = 4
	f = FileAccess.open("user://armored.json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"sprite": "res://enemies/plane/sprite.png", "mask": "res://enemies/plane/parts.png",
		"parts": plane_parts}))
	f.close()
	e = make("user://armored.json")
	assert("armored" in e.load_error, "over-armored ship refused: " + e.load_error)

	# the resolve() fast path: holes the hull can route around skip the full flood, but cutting a
	# bar through one pixel per frame still drops the far end on the frame it comes loose
	var bar_spr := Image.create(24, 9, false, Image.FORMAT_RGBA8)
	var bar_msk := Image.create(24, 9, false, Image.FORMAT_RGBA8)
	for y in 9:
		for x in 24:
			if x < 8 or (y >= 3 and y <= 5):
				bar_spr.set_pixel(x, y, Color.GRAY)
				bar_msk.set_pixel(x, y, Color.WHITE)
	bar_spr.save_png("user://bar_sprite.png")
	bar_msk.save_png("user://bar_mask.png")
	f = FileAccess.open("user://bar.json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"sprite": "user://bar_sprite.png", "mask": "user://bar_mask.png",
		"parts": [{"name": "hull", "color": "#ffffff"}]}))
	f.close()
	var bar := make("user://bar.json")
	assert(bar.load_error == "", bar.load_error)
	var bar_drops := []
	bar.debris.connect(func(img, _p, _v, _r): bar_drops.append(img.get_used_rect().get_area()))
	bar.dirty = true
	bar.resolve()  # the first resolve is always a full one
	cut(bar, [4 * 24 + 2])  # a hole inside the hull block: routes around, nothing falls
	bar.resolve()
	assert(bar_drops.is_empty() and bar._flooded, "a hole the hull routes around drops nothing")
	for y in [3, 4]:
		cut(bar, [y * 24 + 15])
		bar.resolve()
		assert(bar_drops.is_empty(), "bar still hangs on by a pixel")
	cut(bar, [5 * 24 + 15])
	bar.resolve()
	assert(bar_drops.size() == 1 and bar_drops[0] >= 3 * 8, "the cut-off end falls: %s" % [bar_drops])
	bar.free()

	# on a big ship: far-apart holes, a long groove and loose crumbs all skip the full flood; a cut right
	# through it doesn't, and the far half falls
	var slab_spr := Image.create(120, 80, false, Image.FORMAT_RGBA8)
	slab_spr.fill(Color.GRAY)
	slab_spr.save_png("user://slab.png")
	slab_spr.fill(Color.WHITE)
	slab_spr.save_png("user://slab_mask.png")
	f = FileAccess.open("user://slab.json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"sprite": "user://slab.png", "mask": "user://slab_mask.png",
		"parts": [{"name": "hull", "color": "#ffffff"}]}))
	f.close()
	var slab := make("user://slab.json")
	assert(slab.load_error == "", slab.load_error)
	var slab_drops := []
	slab.debris.connect(func(img, _p, _v, _r): slab_drops.append(img.get_used_rect().get_area()))
	slab.resolve()
	var groove := range(70).map(func(y): return y * 120 + 60)
	cut(slab, groove + [40 * 120 + 5, 40 * 120 + 115])
	assert(slab._still_whole(slab._holds_last), "a groove and two far holes: still one ship")
	slab.resolve()
	assert(slab_drops.is_empty(), "and nothing falls")
	var ring := []
	for d in range(-4, 5):
		ring += [(30 - 4) * 120 + 30 + d, (30 + 4) * 120 + 30 + d, (30 + d) * 120 + 30 - 4, (30 + d) * 120 + 30 + 4]
	cut(slab, ring)
	assert(slab._still_whole(slab._holds_last) and slab.part[30 * 120 + 30] == 0, "a crumb cut loose goes without a full flood")
	slab._holes.clear()
	cut(slab, range(70, 80).map(func(y): return y * 120 + 60))
	assert(not slab._still_whole(slab._holds_last), "cut in two: needs the full flood")
	slab_drops.clear()
	slab.resolve()
	assert(slab_drops.max() > 4000, "half the ship falls: %s" % [slab_drops])
	slab.free()

	# "hull": 2 (bosses): a plain hull pixel takes two hits, the first only dents it
	f = FileAccess.open("user://tough.json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"sprite": "user://bar_sprite.png", "mask": "user://bar_mask.png", "hull": 2,
		"parts": [{"name": "hull", "color": "#ffffff"}]}))
	f.close()
	var tough := make("user://tough.json")
	assert(tough.load_error == "" and tough.hull == 2, tough.load_error)
	tough.hit(Vector2(4, 4) + Vector2(0.5, 0.5) - Vector2(tough.W, tough.H) / 2.0, 0)
	assert(tough.part[4 * 24 + 4] != 0, "tough hull: first hit only dents")
	tough.hit(Vector2(4, 4) + Vector2(0.5, 0.5) - Vector2(tough.W, tough.H) / 2.0, 0)
	assert(tough.part[4 * 24 + 4] == 0, "tough hull: second hit holes it")
	tough.free()

	# a big ship with two fuel tanks: one blowing is not the end, and leaves the other intact
	var spr := Image.create(80, 30, false, Image.FORMAT_RGBA8)
	var msk := Image.create(80, 30, false, Image.FORMAT_RGBA8)
	spr.fill(Color(0.5, 0.5, 0.5))
	msk.fill(Color.WHITE)
	for tx in [2, 70]:
		for y in range(11, 19):
			for x in range(tx, tx + 8):
				msk.set_pixel(x, y, Color.RED if tx == 2 else Color.BLUE)
	spr.save_png("user://big_sprite.png")
	msk.save_png("user://big_mask.png")
	f = FileAccess.open("user://big.json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"sprite": "user://big_sprite.png", "mask": "user://big_mask.png", "parts": [
		{"name": "hull", "color": "#ffffff"},
		{"name": "tank_a", "color": "#ff0000", "parent": "hull", "explosive": 5},
		{"name": "tank_b", "color": "#0000ff", "parent": "hull", "explosive": 5}]}))
	f.close()
	var big := make("user://big.json")
	assert(big.load_error == "", big.load_error)
	var blown := []
	big.tank_blew.connect(func(_s, _p, _r, size): blown.append(size))
	big.hit(Vector2(-35.5, 0.5), 0)
	big.resolve()
	assert(blown == [64], "tank A went up, reporting its size")
	assert(not big.is_queued_for_deletion() and big.explosive[2] > 0, "ship survives, tank B still armed")
	big._tick(1.0 / 60)
	assert(not big.falling, "one tank left: still flying")
	big.hit(Vector2(35.5, 0.5), 0)
	big.resolve()
	assert(blown.size() == 2 and big.out_of_fuel(), "both tanks gone")
	big._tick(1.0 / 60)
	assert(big.falling, "out of fuel: it goes down")

	# a tank blowing shatters the hull around it: real pieces of the ship, some thrown clear
	# through the air, some just dropping
	seed(3)
	var hb := make("res://enemies/hammer/hammer.json")
	var frags := []
	hb.fragment.connect(func(img, _p, v, _r, air): frags.append([img.get_used_rect().get_area(), v.length(), air]))
	var bay := -1
	for p in hb.skeleton.size():
		if hb.explosive[p] > 0:
			bay = p
	hb.hit(hb.centroid[bay] + Vector2(0.5, 0.5) - Vector2(hb.W, hb.H) / 2.0, 0)
	hb.resolve()
	assert(frags.size() >= 6, "hull shattered into pieces: %d" % frags.size())
	assert(frags.any(func(f): return f[2] > 0.0 and f[1] > 150.0), "some pieces fly off")
	assert(frags.any(func(f): return f[2] == 0.0 and f[1] < 100.0), "some just drop")
	hb.free()

	# Triskel: turns all the time, now one way, now the other, at speeds in its range; flies on with one arm gone
	var tri := make("res://enemies/triskel/triskel.json")
	assert(tri.spin.x > 0.0 and tri.spin.y > tri.spin.x, "a range of speeds")
	assert(absf(tri.turn_rate) >= tri.spin.x and absf(tri.turn_rate) <= tri.spin.y, "starts at one of them")
	var ways := {}
	var r0: float = tri.rotation
	for f2 in 60 * 20:
		tri._fly(1.0 / 60)
		ways[signf(tri.turn_rate)] = true
		assert(absf(tri.turn_rate) <= tri.spin.y + 0.001, "never faster")
	assert(ways.has(1.0) and ways.has(-1.0) and tri.rotation != r0, "spins both ways")
	assert(tri.velocity.y > 0.0 and absf(tri.velocity.x) < 16.0, "flies straight down whatever way it faces")
	cut(tri, range(tri.W * tri.H).filter(func(i): return tri.part[i] == 2))
	tri.resolve()
	tri._fly(1.0 / 60)
	assert(not tri.falling and tri.flight().z != 0.0, "one arm gone: wobbles on")
	tri.free()

	# Skew: comes mirrored too; its front is the armoured blade, which the mirror puts on the other side
	var sk := make("res://enemies/skew/skew.json")
	var skm := Enemy.new("res://enemies/skew/skew.json", true)
	root.add_child(skm)
	assert(sk.mirrors and sk.faces and not sk.flipped and skm.flipped, "skew mirrors")
	assert(sk.front.x < -0.9 and skm.front.x > 0.9, "front: the blade, left; mirrored right")
	for g in sk.guns.size():
		assert(skm.guns[g] == Vector2(sk.W - 1 - sk.guns[g].x, sk.guns[g].y), "guns mirrored")
	for p in sk.skeleton.size():
		assert(skm.total[p] == sk.total[p] and skm.side[p] == -sk.side[p], "parts mirrored")
	for x in sk.W:
		assert(skm.part[60 * sk.W + x] == sk.part[60 * sk.W + sk.W - 1 - x], "sprite mirrored")
	var plain := make("res://enemies/skew/skew.json")
	assert(not plain.flipped and plain.guns == sk.guns, "the plain one is kept apart from the mirrored one")
	plain.free()
	# it turns slowly to face the player with its front, and fires only straight ahead
	Enemy.mark = sk.position + Vector2(0, 300)
	var shots := []
	sk.shoot.connect(func(_p, d): shots.append(d))
	sk._fly(1.0 / 60)
	assert(absf(sk.rotation) > 0.0 and absf(sk.rotation) <= sk.FACE_TURN / 60.0 + 0.001, "turns slowly")
	for f2 in 60 * 4:
		sk._fly(1.0 / 60)
	var ahead: Vector2 = sk.front.rotated(sk.rotation)
	assert(ahead.dot(Vector2.DOWN) > 0.99, "faces the player")
	assert(sk.velocity.y > 0.0, "flies down the screen, not where it faces")
	sk.position.y = 100.0
	shots.clear()
	sk._fire_t = 0.0
	sk._fly(1.0 / 60)
	assert(not shots.is_empty() and shots.all(func(d): return d == sk.front.rotated(sk.rotation)), "fires straight")
	Enemy.mark = Vector2.INF
	sk.free()
	skm.free()
	for path in load("res://main.gd").ENEMY_TYPES:
		var u := make(path)
		var name: String = path.get_file().get_basename()
		assert(u.faces == (name in ["rift", "prism", "eclipse", "skew", "maw", "wraith", "facet"]), name + ": faces the player")
		assert((u.spin != Vector2.ZERO) == (name in ["lantern", "triskel", "warden", "war_halo", "urchin", "hive", "lodestone", "colony"]), name + ": spins")
		assert(u.mirrors == (name == "skew"), name + ": mirrors")
		u.free()

	# Lantern: a fed shield is stronger in the bearer's colour, its own again soon after (the links themselves need a
	# running scene: test_weapons); no links once the emitter is lost, and the ship flies on
	var pal := make()
	pal.fed = pal.LINK_HOLD
	pal._tick(1.0 / 60)
	assert(pal.shield_max == pal.SHIELD * pal.LINK_BOOST and pal.shield_color == pal.LINK_COLOR, "fed")
	pal.shield = pal.shield_max
	pal._tick(0.3)
	assert(pal.shield_max == pal.SHIELD and pal.shield == pal.SHIELD and pal.shield_color != pal.LINK_COLOR, "its own again")
	pal.free()
	var lan := make("res://enemies/lantern/lantern.json")
	cut(lan, lan.joints[lan.emitter])
	lan.resolve()
	lan._tick(5.0)
	assert(lan.count[lan.emitter] == 0 and lan.links.is_empty() and not lan.falling and not lan.is_queued_for_deletion(),
		"emitter cut off: no links, but the ship flies on")
	lan.free()

	# Liner: a container that comes off intact is cargo, a shot-up one is debris; one lost flies, two don't
	for spoil in [0.0, 0.5]:
		var lin := make("res://enemies/liner/liner.json")
		var got := []
		var junk := []
		lin.unloaded.connect(func(kind, _p): got.append(kind))
		lin.debris.connect(func(_i, _p, _v, _r): junk.append(1))
		var hulk := range(lin.W * lin.H)
		var boxes := range(lin.skeleton.size()).filter(func(p): return lin.cargo[p] == "ammo")
		assert(boxes.size() == 4 and lin.cargo.count("prize") == 1, "four outside, one in the middle")
		var own := hulk.filter(func(i): return lin.part[i] == boxes[0] + 1 and not lin.joints[boxes[0]].has(i))
		cut(lin, own.slice(0, int(own.size() * spoil)))
		cut(lin, lin.joints[boxes[0]].slice(0, int(lin.joints[boxes[0]].size() * 0.75)))
		lin.resolve()
		assert(lin.count[boxes[0]] == 0, "container off")
		assert(got == (["ammo"] if spoil == 0.0 else []) and junk.is_empty() == (spoil == 0.0), "crate or debris: %s" % [got])
		lin._fly(1.0 / 60)
		assert(not lin.falling, "flies on without one")
		# the frame around the middle one shot out: it comes loose; killed through the window: all is lost
		got.clear()
		if spoil == 0.0:
			cut(lin, hulk.filter(func(i): return lin.part[i] == 1))
		else:
			var win: int = range(lin.skeleton.size()).filter(func(p): return p > 0 and lin.critical[p] > 0.0)[0]
			cut(lin, hulk.filter(func(i): return lin.part[i] == win + 1))
		lin.resolve()
		assert(lin.is_queued_for_deletion() and got.has("prize") == (spoil == 0.0) and (spoil == 0.0 or got.is_empty()), "prize: %s" % [got])

	# whole parts that come off with a piece, a big one or a crumb, of every ship: such a tank can't blow any more where it was,
	# and without a critical part the ship is lost
	var tanks_off := 0
	var lost := 0
	for path in load("res://main.gd").ENEMY_TYPES:
		var plan := make(path)
		for k in range(1, plan.skeleton.size()):
			if plan.explosive[k] == 0 and plan.critical[k] <= 0.0:
				continue
			var x := make(path)
			x.resolve()  # from here on it looks for crumbs first
			var blew := []
			x.tank_blew.connect(func(_s, _p, _f, _n): blew.append(1))
			cut(x, around(x, k))
			x.dirty = true
			x._refresh()
			if x.count[k] == 0 and blew.is_empty():  # not every part is held by its rim alone, and some rims are tanks themselves
				x.dirty = true
				x._refresh()
				assert(blew.is_empty(), "%s: tank %d blows after it fell off" % [path, k])
				if plan.critical[k] > 0.0:
					assert(x.is_queued_for_deletion(), "%s flies on without part %d" % [path, k])
					lost += 1
				else:
					tanks_off += 1
			x.free()
		plan.free()
	assert(tanks_off > 9 and lost > 9, "tried with %d tanks and %d critical parts" % [tanks_off, lost])

	# shield: fits what is left of the hull after every hole, however small, and what grows back; other ships of
	# the type keep theirs. Redoing only the damaged spot gives the same shape as building it whole
	var sh := make()
	var fresh := make()
	var edge := 0
	while sh.part[edge] == 0:
		edge += 1
	var over: Vector2 = Vector2(edge % sh.W, edge / sh.W) + Vector2(0.5, 0.5 - sh.SHIELD_GAP) - Vector2(sh.W, sh.H) / 2.0
	assert(sh.shield_covers(sh.to_global(over)), "reaches past the topmost pixel")
	sh.hit(Vector2(edge % sh.W, edge / sh.W) + Vector2(0.5, 0.5) - Vector2(sh.W, sh.H) / 2.0, 2)
	sh.shield = 0.0
	sh._since_hit = 0.0
	sh.resolve()
	sh._process(0.0)
	assert(sh._stale.has_area(), "waits while the shield is down")
	sh.shield = 1.0
	sh._process(0.0)
	assert(not sh._stale.has_area() and not sh.shield_covers(sh.to_global(over)), "shrinks with the hull")
	assert(fresh.shield_covers(fresh.to_global(over)), "only its own")
	for k in 12:
		sh.hit(Vector2(randf_range(-0.5, 0.5) * sh.W, randf_range(-0.5, 0.0) * sh.H), 3)
		fit(sh)
		var whole: Array = sh._build_field(sh.part, sh.W, sh.H)
		assert(sh._field[0] == whole[0] and sh._field[4].get_data() == whole[4].get_data(), "same as built whole")
	sh.regrow(sh.missing())
	fit(sh)
	assert(sh._field[0] == fresh._field[0], "and grows back with it")
	sh.free()
	fresh.free()

	print("damage tests OK")
	quit()
