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
var boss_frames := -1  # >= 0: waiting (over real frames) for the boss built on a worker thread


func _process(_d: float) -> bool:
	if boss_frames >= 0:
		return _boss_check()
	if done:
		return false
	done = true  # run once, after main is inside the tree
	main.spawn_t = 99
	main.player.position = Vector2(180, 440)

	# pellets: one trigger pull fans out several shots
	main._fire(main.WEAPONS.Gun.merged({"pellets": 5, "spread": 0.56}))
	assert(main.bullets.size() == 5, "fires 5 pellets")
	assert(main.bullets[0].vel.x < 0 and main.bullets[4].vel.x > 0, "pellets fan out")
	main.bullets.clear()

	# rocket: explodes on first contact, far more damage than one bullet
	var e = plane_at(180)
	var before := pixels(e)
	main._impact([e], Vector2(180.5, 150.5), main.WEAPONS.Rocket)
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
	main._fire(main.WEAPONS.Gun)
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
	main.buildings.clear()  # a building under the spot would add its own blast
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
	main.bullets = [{"pos": Vector2(600.5, 60.5), "vel": Vector2(0, 600), "energy": 12, "w": main.WEAPONS.Gun}]
	main._move_bullets(0.5)
	assert(pixels(se) == hull and se.shield == se.SHIELD - main.WEAPONS.Gun.shield, "shield took the shot")
	se.shield = 0.0
	main.bullets = [{"pos": Vector2(600.5, 60.5), "vel": Vector2(0, 600), "energy": 12, "w": main.WEAPONS.Gun}]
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

	# buildings: generated beside roads on land; a crash on one blows it up
	main.buildings.clear()
	main._gen_row = 0
	main.terrain.seed = 0.0
	var placed := 0
	for i in 400:  # scan for sites with a fixed seed: some must exist, never on water or a road
		var w := Vector2(randf_range(0, 4000), randf_range(-4000, 0)).floor()
		var st: int = main.terrain.site(w)
		if st > 0:
			placed += 1
			assert(main.terrain.kind_w(w) == "land" and main.terrain.road_px(w) >= 5.0, "site beside a road, on land")
	assert(placed > 0, "villages exist")
	main.buildings = [{"w": Vector2(300, 300), "size": Vector2(8, 7), "style": 0, "roof": main.ROOFS[0], "ruin": false, "t": 0.0}]
	main.blasts.clear()
	main._hit_buildings(main._screen(Vector2(300, 300)) + Vector2(6, 0), 4.0)
	assert(main.buildings[0].ruin and main.blasts.size() == 1, "crash flattens the building")
	main.time += 60.0
	main._update_fx(0.0)
	assert(main.buildings.all(func(b): return main._screen(b.w).y < main.VIEW.y + 40), "scrolled-off buildings dropped")

	# fuel tank: big blast and a shockwave that shoves and dents a neighbour
	var t1 = main.spawn_enemy(PLANE, Vector2(200, 300))
	var t2 = main.spawn_enemy(PLANE, Vector2(200 + t1.W + 10, 300))
	for tk in [t1, t2]:
		tk.speed = 0
		tk.shield = 0.0
	var px2 := pixels(t2)
	main.shrapnel.clear()
	main._shockwave(t1, t1.position, 18.0, 300)
	assert(main.shrapnel.size() >= int(sqrt(300.0) * main.SHRAPNEL), "fragments fly, more for a bigger tank")
	assert(t2.knock.x > 0.0, "neighbour shoved away")
	assert(pixels(t2) < px2, "neighbour dented")
	# a fragment flying into a ship holes it; fragments never hit their own ship
	main.shrapnel = [{"pos": t2.position - Vector2(t2.W, 0), "vel": Vector2(400, 0), "t": 0.0, "life": 1.0,
		"color": Color.WHITE, "size": 2, "src": t1.get_instance_id(), "crater": 1}]
	var px3 := pixels(t2)
	for k in 30:
		main._move_shrapnel(1.0 / 60)
	assert(pixels(t2) < px3 and main.shrapnel.is_empty(), "fragment holed the neighbour")
	t1.free()
	t2.free()

	# a thrown hull chunk still in the air smashes into a ship in its way, then drops
	var tgt = plane_at(700)
	var chunk_img := Image.create(8, 8, false, Image.FORMAT_RGBA8)
	chunk_img.fill(Color.GRAY)
	main.flying.clear()
	main._on_fragment(chunk_img, tgt.position - Vector2(tgt.W, 0), Vector2(500, 0), 0.0, 1.0, -1)
	var fl = main.flying[0].d
	var px4 := pixels(tgt)
	for k in 40:
		fl._process(1.0 / 60)
		main._move_flying()
	assert(pixels(tgt) < px4 and not fl.airborne(), "chunk holed the plane and fell")
	tgt.free()

	# a gun round on armor: stops dead, the plate barely marked
	var ar = main.spawn_enemy("res://enemies/strider/strider.json", Vector2(480, 200))
	ar.speed = 0
	ar.shield = 0.0
	var pl := -1
	for i in ar.W * ar.H:
		if ar.part[i] > 0 and ar.armor[ar.part[i] - 1] > 0 and i / ar.W > ar.H / 2:
			pl = i
			break
	var at: Vector2 = ar.to_global(Vector2(pl % ar.W, pl / ar.W) + Vector2(0.5, 0.5) - Vector2(ar.W, ar.H) / 2.0)
	var before_ar := pixels(ar)
	main.bullets = [{"pos": at + Vector2(0, 2), "vel": Vector2(0, -600), "energy": 12, "w": main.WEAPONS.Gun}]
	main._move_bullets(0.01)
	assert(main.bullets.is_empty() and pixels(ar) == before_ar, "round glanced off the plate")
	ar.free()

	# holes char the hull around them
	var sc = plane_at(500)
	var cx: int = sc.W / 2
	var cy: int = sc.H / 2
	sc.hit(Vector2(0.5, 0.5), 1)
	for i in 40:  # many hits on one side first, then a hit on the other side still smokes
		sc.hit(Vector2(-sc.W * 0.3 + (i % 8) * 2.0, (i / 8) * 3.0 - 6.0), 1)
	var right := -1
	for i in sc.W * sc.H:  # a solid pixel on the far right side
		if sc.part[i] != 0 and i % sc.W > sc.W * 0.7:
			right = i
			break
	assert(sc.hit(Vector2(right % sc.W, right / sc.W) + Vector2(0.5, 0.5) - Vector2(sc.W, sc.H) / 2.0, 1))
	assert(Array(sc.smoke).any(func(v): return v.x > sc.W * 0.7), "other side smokes too")
	var charred := 0
	for dy in range(-4, 5):
		for dx in range(-4, 5):
			if sc.burn[(cy + dy) * sc.W + cx + dx] > 0.0:
				charred += 1
	assert(charred > 6, "scorch ring around the hole")
	sc.free()

	assert(main.ground.mouse_filter == Control.MOUSE_FILTER_IGNORE, "ground lets clicks through (LMB restart)")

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

	# boss: after BOSS_AFTER kills no new waves; once the sky is clear the boss comes, hovers at
	# BOSS_Y without flying past, and the waves start over once it is gone
	for x in main.get_tree().get_nodes_in_group("enemies"):
		x.free()
	main.wave_kills = main.BOSS_AFTER
	main.set_process(false)
	boss_frames = 0
	return false


## The boss is built on a worker thread that needs the main loop running, so this part polls.
func _boss_check() -> bool:
	main.set_process(false)
	main._spawning(1.0 / 60)
	boss_frames += 1
	if not main.boss_fight:
		assert(boss_frames < 600, "boss arrives once the sky is clear")
		return false
	assert(main.boss.load_error == "", main.boss.load_error)
	assert(main.get_tree().get_nodes_in_group("enemies").size() == 1, "no wave enemies with it")
	var bs = main.boss
	assert(bs.shield_max == main.BOSS_SHIELD and bs.gun_positions().size() >= 8, "boss: big shield, many guns")
	assert(is_equal_approx(bs.health(), 1.0), "boss: full health bar on arrival")
	for k in 60 * 20:
		bs._tick(1.0 / 60)
	assert(is_instance_valid(bs) and absf(bs.position.y - main.BOSS_Y) < 2.0, "boss hovers, doesn't fly past")
	main._spawning(1.0)
	assert(main.get_tree().get_nodes_in_group("enemies").size() == 1, "nothing else while the boss fights")
	bs.free()
	main._spawning(1.0)
	assert(not main.boss_fight and main.wave_kills == 0, "boss gone: waves start over")

	print("weapon tests OK")
	quit()
	return false
