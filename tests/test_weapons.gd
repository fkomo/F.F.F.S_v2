extends SceneTree
## Headless self-check of the weapons:
##   godot --headless --path . -s res://tests/test_weapons.gd

const PLANE := "res://enemies/plane/plane.json"
var main


func plane_at(x: float) -> Node:
	var e = main.spawn_enemy(PLANE, Vector2(x, 150))
	e.speed = 0
	e.shield = 0.0  # these checks are about hull damage
	return e


func pixels(e) -> int:
	var n := 0
	for c in e.count:
		n += c
	return n


func _initialize() -> void:
	main = load("res://main.tscn").instantiate()
	root.add_child(main)


var done := false


func _process(_d: float) -> bool:
	if done:
		return false
	done = true  # run once, after main is inside the tree
	main.spawn_t = 99
	main.player.position = Vector2(180, 440)

	# spread: one trigger pull fans out several pellets
	main._fire(main.WEAPONS[1])
	assert(main.bullets.size() == 7, "spread fires 7 pellets")
	assert(main.bullets[0].vel.x < 0 and main.bullets[6].vel.x > 0, "pellets fan out")
	main.bullets.clear()

	# rocket: explodes on first contact, far more damage than one bullet
	var e = plane_at(180)
	var before := pixels(e)
	main._impact([e], Vector2(180.5, 150.5), main.WEAPONS[2])
	assert(before - pixels(e) > 150, "rocket blast removes a big chunk")
	e.free()

	# laser: hitscan beam burns a channel while held, stops at the plane
	e = plane_at(180)
	before = pixels(e)
	main.player.position.x = 162  # nose gun under the left wing, away from the fuel tank
	for f in 2:
		main._fire_laser(1.0 / 60)
	assert(main.laser_hit and main.laser_end.y > 102 and main.laser_end.y < 198, "beam stops inside the plane, not at the screen top")
	assert(before - pixels(e) >= 10, "beam burns pixels")

	# a banked ship aims the beam along its heading, not straight up
	main.player.rotation = 0.3
	main._fire_laser(1.0 / 60)
	var d: Vector2 = main.laser_end - main.laser_from
	assert(absf(d.angle() - (Vector2.UP.rotated(0.3)).angle()) < 0.02, "beam follows ship angle")
	main.bullets.clear()
	main._fire(main.WEAPONS[0])
	assert(absf(main.bullets[0].vel.angle() - Vector2.UP.rotated(0.3).angle()) < 0.01, "gun follows ship angle")
	main.bullets.clear()
	main.player.rotation = 0.0

	# laser overheats after HEAT_TIME of use, then only fires again once fully cooled
	e.free()
	main.heat = 0.0
	var t := 0.0
	while main._fire_laser(1.0 / 60):
		t += 1.0 / 60
	assert(absf(t - main.HEAT_TIME) < 0.05, "overheats after HEAT_TIME s")
	assert(not main._fire_laser(1.0 / 60), "no beam while overheated")
	main._process(0.5)  # not firing: cools
	assert(main.overheated and main.heat < 1.0, "still locked while cooling")
	for i in 4:
		main._process(0.5)
	assert(not main.overheated and main.heat == 0.0, "usable again once cooled")

	# rockets: limited ammo, crates from destroyed enemies refill it (capped)
	main.bullets.clear()
	main.rockets = 1
	assert(main._fire_rocket() and main.rockets == 0 and main.bullets.size() == 1, "fires and spends one")
	assert(not main._fire_rocket(), "empty: no rocket")
	seed(1)
	for i in 40:
		main._on_enemy_destroyed(Vector2(100, 100))
	assert(main.pickups.size() > 5 and main.pickups.size() < 35, "some enemies drop crates")
	main.pickups = [{"pos": main.player.position, "vel": Vector2.ZERO, "amount": 3}]
	main._update_pickups(0.0)
	assert(main.rockets == 3 and main.pickups.is_empty(), "flying over a crate collects it")
	main.rockets = main.ROCKETS_MAX - 1
	main.pickups = [{"pos": main.player.position, "vel": Vector2.ZERO, "amount": 3}]
	main._update_pickups(0.0)
	assert(main.rockets == main.ROCKETS_MAX and main.pickups[0].amount == 2, "capped, rest stays")

	# enemies never overlap: separation pushes them apart, spawning avoids occupied spots
	for e2 in main.get_tree().get_nodes_in_group("enemies"):
		e2.free()
	var a = main.spawn_enemy(main.ENEMY_TYPES[0], Vector2(300, 200))
	var b = main.spawn_enemy(main.ENEMY_TYPES[1], Vector2(310, 205))
	main._separate()
	assert(a.position.distance_to(b.position) >= (a.W + b.W) * 0.5 * main.ENEMY_GAP - 0.01, "pushed apart")
	a.position = Vector2(300, -70)
	for i in 30:
		var x: float = main._free_spawn_x()
		assert(is_nan(x) or absf(x - 300) >= a.W * 1.1, "spawn avoids an enemy at the top")

	# crashes: water splashes (no fire), sand raises dust, other ground burns
	var found := {}
	for i in 4000:
		var p := Vector2(randf_range(0, 960), randf_range(0, 540))
		found[main.terrain.kind(p - main.ground.position, main.time * main.SCROLL_SPEED)] = p
		if found.size() == 3:
			break
	for k in found:
		main.blasts.clear()
		main.rings.clear()
		var n_scars: int = main.scars.size()
		main._on_crash(found[k])
		assert(main.scars.size() == n_scars + 1, "crash leaves a site on the ground")
		match k:
			"water": assert(main.blasts.is_empty() and main.rings.size() == 2, "splash, no fire")
			"sand": assert(main.blasts.size() == 1 and main.rings.size() == 1, "fire + dust ring")
			"land": assert(main.blasts.size() == 1 and main.rings.is_empty(), "plain explosion")

	# torn-off chunks fall and hit the ground too; specks just vanish
	for side in [20, 2]:
		var img := Image.create(side, side, false, Image.FORMAT_RGBA8)
		img.fill(Color.WHITE)
		main.particles.clear()
		main._on_debris(img, Vector2(400, 200), Vector2(30, 0), 0.0)
		var chunk = main.get_child(main.get_child_count() - 1)
		chunk._process(2.0)  # longer than any fall
		assert(chunk.is_queued_for_deletion(), "debris lands")
		assert(main.particles.size() > 0 if side == 20 else main.particles.is_empty(), "impact sized by chunk")

	main.time += 60.0  # the ground scrolls 1320 px: every site has left the screen
	main._update_fx(0.0)
	assert(main.scars.is_empty(), "crash sites scroll away")

	for ch in main.UI.GLYPHS:  # HUD font: every glyph is a full 5x7 bitmap
		assert(main.UI.GLYPHS[ch].length() == 35 and main.UI.GLYPHS[ch].count("0") + main.UI.GLYPHS[ch].count("1") == 35, ch)
	assert(main.UI.text_width("AB") == 11, "5 px glyphs, 1 px gap")
	for ch in main.UI.BIG:  # bold font: 9 rows of one width each
		var g: Array = main.UI.BIG[ch]
		assert(g.size() == main.UI.BH and g.all(func(r): return r.length() == g[0].length()), ch)

	# crater outlines are lumpy, not circles
	var pit: PackedVector2Array = main.scars[0].pit if main.scars.size() > 0 else main._blob(14, 0.7, 1.3, true)
	var radii := Array(pit).map(func(v): return v.length())
	assert(radii.max() - radii.min() > 0.05, "crater is not a perfect circle")

	# enemy forcefield: follows the hull, stops shots and spares the hull until it is down
	var se = main.spawn_enemy(PLANE, Vector2(600, 200))
	se.speed = 0
	assert(se.shield == se.SHIELD and se.shield < main.player.SHIELD_MAX, "enemies get a weaker shield")
	assert(se.shield_covers(Vector2(600, 200)), "shield covers the hull")
	assert(not se.shield_covers(Vector2(600, 200 - se.H / 2.0 - 12.0)), "but not far outside it")
	var hull := pixels(se)
	main.bullets = [{"pos": Vector2(600.5, 60.5), "vel": Vector2(0, 600), "energy": 12, "w": main.WEAPONS[0]}]
	main._move_bullets(0.5)
	assert(pixels(se) == hull and se.shield == se.SHIELD - main.WEAPONS[0].shield, "shield took the shot")
	se.shield = 0.0
	main.bullets = [{"pos": Vector2(600.5, 60.5), "vel": Vector2(0, 600), "energy": 12, "w": main.WEAPONS[0]}]
	main._move_bullets(0.5)
	assert(pixels(se) < hull, "shield down: the hull takes it")
	assert(se.smoke.size() > 0, "damage starts a smoke spot")
	main.particles.clear()
	for f in 60:
		main._smoke_trails(1.0 / 60)
	assert(main.particles.size() > 0, "damaged ship trails smoke")

	# height: a flying ship's shadow lies offset and ground-sized; a falling one meets it
	se._process(0.0)
	assert(se.scale.x == 1.0 and se.shadow.position.length() > 20.0 and se.shadow.scale.x < 1.0, "high up")
	se.falling = true
	se.intangible = true
	se._fall_t = se.FALL_TIME * 0.95
	se._process(0.0)
	assert(se.altitude < 0.15 and se.shadow.position.length() * se.scale.x < se.SHADOW.length() * 0.2, "nearly down on its shadow")
	se.free()

	# sounds: every effect loaded, and the laser hum is a loop
	var sfx = root.get_node("Sfx")
	for n in sfx.NAMES:
		assert(sfx.streams[n] is AudioStreamWAV, n)
	assert(sfx.streams["laser"].loop_mode == AudioStreamWAV.LOOP_FORWARD, "laser hum loops")
	# volume: menu row steps it in tenths and drives the master bus; 0 mutes
	var vol0: float = sfx.volume
	var menu = main.get_children().filter(func(ch): return ch.has_method("_step_volume"))[0]
	menu._set_volume(0.5)
	menu._step_volume(1)
	assert(is_equal_approx(sfx.volume, 0.6) and absf(AudioServer.get_bus_volume_db(0) - linear_to_db(0.6)) < 0.01, "volume step")
	menu._step_volume(-9)
	assert(sfx.volume == 0.0 and AudioServer.is_bus_mute(0), "volume off mutes")
	menu._set_volume(vol0)  # leave the player's saved setting as it was
	assert(not AudioServer.is_bus_mute(0) or vol0 == 0.0)

	print("weapon tests OK")
	quit()
	return false
