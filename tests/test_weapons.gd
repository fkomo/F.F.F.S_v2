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
		main._fire_laser(main.WEAPONS.Laser, 1.0 / 60)
	assert(main.laser_hit and main.laser_end.y > 102 and main.laser_end.y < 198, "beam stops inside the plane, not at the screen top")
	assert(before - pixels(e) >= 10, "beam burns pixels")

	# a banked ship aims the beam along its heading, not straight up
	main.player.rotation = 0.3
	main._fire_laser(main.WEAPONS.Laser, 1.0 / 60)
	var d: Vector2 = main.laser_end - main.laser_from
	assert(absf(d.angle() - (Vector2.UP.rotated(0.3)).angle()) < 0.02, "beam follows ship angle")
	main.bullets.clear()
	main._fire(main.WEAPONS.Gun)
	assert(absf(main.bullets[0].vel.angle() - Vector2.UP.rotated(0.3).angle()) < 0.01, "gun follows ship angle")
	main.bullets.clear()
	main.player.rotation = 0.0

	# tiers: each one's overrides replace keys of the base entry, which stays as it was
	var tw := {"rate": 1.0, "energy": 5, "tiers": [{}, {"rate": 2.0}, {"pellets": 3}]}
	assert(main._tiered(tw, 1).rate == 1.0 and main._tiered(tw, 2).rate == 2.0 and main._tiered(tw, 2).energy == 5, "tier 2 overrides")
	assert(main._tiered(tw, 3).pellets == 3 and main._tiered(tw, 3).rate == 1.0 and tw.rate == 1.0, "tiers don't stack")
	for wn in main.WEAPONS:
		var wp: Dictionary = main.WEAPONS[wn]
		assert(wp.name == wn and main.has_method(wp.fire) and main.KIND.has(wn), wn)
		assert(not wp.has("tiers") or wp.tiers.size() == 3, wn)

	# gun tiers: one stream from the nose, two from the wings, a fan of five
	var gt := []
	for tier in [1, 2, 3]:
		main.bullets.clear()
		main._fire(main._tiered(main.WEAPONS.Gun, tier))
		gt.append(main.bullets.duplicate())
	assert(gt.map(func(x): return x.size()) == [1, 2, 5], "1, 2, 5 streams")
	assert(gt[0][0].pos == main.player.gun_positions()[0], "tier 1: the nose gun")
	assert(gt[1][0].vel == gt[1][1].vel and gt[1][0].pos.x < main.player.position.x and gt[1][1].pos.x > main.player.position.x, "tier 2: parallel, both wings")
	assert(gt[2][0].energy == 10 and gt[2][0].vel.x < 0 and gt[2][4].vel.x > 0, "tier 3: shallower fan")
	var keep: PackedByteArray = main.player.part.duplicate()  # shoot guns off, then put them back
	for shot_off in [[1], [1, 2], [0, 1]]:
		for g in shot_off:
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					main.player.part[int(main.player.guns[g].y + dy) * main.player.W + int(main.player.guns[g].x + dx)] = 0
		main.bullets.clear()
		main._fire(main._tiered(main.WEAPONS.Gun, 2))
		assert(main.bullets.size() == 1, "lose a wing, lose a stream; never silent while a gun is left")
		main._fire(main.WEAPONS.Gun)
		assert(main.bullets.size() == 2, "nose gone: another gun takes over")
		main.player.part = keep.duplicate()

	# rocket tiers: a pair from the wings for one round; a swarm of small homing ones
	var r3: Dictionary = main._tiered(main.WEAPONS.Rocket, 3)
	var rs := {"weapon": "Rocket", "tier": 2, "cooldown": 0.0}
	main.bullets.clear()
	main.ammo.Rocket = 5
	assert(main._trigger(rs, 0.0) and main.bullets.size() == 2 and main.ammo.Rocket == 4, "salvo: two rockets, one round")
	main.bullets.clear()
	main._fire(r3)
	assert(main.bullets.size() == 4 and r3.blast < main.WEAPONS.Rocket.blast, "swarm of 4 smaller ones")
	main.bullets.clear()
	var ship_l = plane_at(330)
	var ship_r = plane_at(630)
	var lpx := pixels(ship_l)
	var rpx := pixels(ship_r)
	main.player.position = Vector2(480, 440)
	main._fire(r3)
	for k in 150:
		main._move_bullets(1.0 / 60)
	assert(pixels(ship_l) < lpx and pixels(ship_r) < rpx, "the swarm spreads over both ships")
	main.bullets = [{"pos": Vector2(480, 300), "vel": Vector2(0, 200), "energy": 1, "w": r3}]
	main._home(main.bullets[0], [ship_l, ship_r], 0.1)
	assert(main.bullets[0].vel == Vector2(0, 200), "doesn't turn back for ships behind it")
	main.bullets.clear()
	ship_l.free()
	ship_r.free()

	# laser tiers: the lance cuts a wider slot and heats faster; the prism splits inside the hull
	var burnt := []
	for tier in [1, 2, 3]:
		var lw: Dictionary = main._tiered(main.WEAPONS.Laser, tier)
		var pl = plane_at(180)
		var full := pixels(pl)
		main.player.position = Vector2(162, 440)  # under the left wing
		main._laser_acc = 0.0
		for k in 2:  # few enough not to burn right through the wing
			main._fire_laser(lw, 1.0 / 60)
		burnt.append(full - pixels(pl))
		assert(main.laser_cuts.size() == (3 if tier == 3 else 0), "only the prism splits")
		for q in main.laser_cuts:
			assert(q.distance_to(main.laser_end) <= lw.reach + 1.0, "cutters are short")
		pl.shield = 10.0
		full = pixels(pl)
		main._fire_laser(lw, 1.0 / 60)
		assert(pl.shield < 10.0 and pixels(pl) == full and main.laser_cuts.is_empty(), "a shield stops it, unsplit")
		pl.free()
	assert(burnt[1] > burnt[0] * 1.5 and burnt[2] > burnt[0] * 1.5, "higher tiers burn more")
	assert(main._tiered(main.WEAPONS.Laser, 2).heat_time < main.WEAPONS.Laser.heat_time, "the lance heats faster")
	# every tier against a plate: gun rounds bounce, rockets and beams wear it down
	var sv = main.spawn_enemy("res://enemies/strider/strider.json", Vector2(480, 200))
	sv.speed = 0
	sv.shield = 0.0
	var pi := -1
	for i in sv.W * sv.H:
		if sv.part[i] > 0 and sv.armor[sv.part[i] - 1] > 0:
			pi = i
			break
	var plate_at: Vector2 = sv.to_global(Vector2(pi % sv.W, pi / sv.W) + Vector2(0.5, 0.5) - Vector2(sv.W, sv.H) / 2.0)
	for wn in main.WEAPONS:
		for tier in [1, 2, 3]:
			var hp0: int = sv.hp[pi]
			if sv.part[pi] == 0:
				break
			assert(main._impact([sv], plate_at, main._tiered(main.WEAPONS[wn], tier), Vector2.UP) == main.HIT_PLATE, wn)
			assert(sv.part[pi] == 0 or sv.hp[pi] < hp0, "plate worn")
	sv.free()
	main.player.position = Vector2(162, 440)

	# laser overheats after its heat_time of use, then only fires again once fully cooled
	e.free()
	main.heat = 0.0
	var laser := {"weapon": "Laser", "tier": 1, "cooldown": 0.0}
	var t := 0.0
	while main._trigger(laser, 1.0 / 60):
		t += 1.0 / 60
	assert(absf(t - main.WEAPONS.Laser.heat_time) < 0.05, "overheats after heat_time s")
	assert(not main._trigger(laser, 1.0 / 60), "no beam while overheated")
	main._process(0.5)  # not firing: cools
	assert(main.overheated and main.heat < 1.0, "still locked while cooling")
	for i in 4:
		main._process(0.5)
	assert(not main.overheated and main.heat == 0.0, "usable again once cooled")

	# rockets: limited ammo, crates from destroyed enemies refill it (capped)
	main.bullets.clear()
	var rack: Dictionary = main.slots[main.SECONDARY]
	main.ammo.Rocket = 2
	rack.cooldown = 0.0
	assert(main._trigger(rack, 0.0) and main.ammo.Rocket == 1 and main.bullets.size() == 1, "fires and spends one")
	assert(not main._trigger(rack, 0.0) and main.ammo.Rocket == 1, "cooling down: no rocket, none spent")
	assert(main._trigger(main.slots[main.PRIMARY], 0.0), "the gun has its own cooldown")
	rack.cooldown = 0.0
	main.ammo.Rocket = 0
	assert(not main._trigger(rack, 0.0), "empty: no rocket")
	seed(1)
	var kinds := {"ammo": 0, "weapon": 0, "tier": 0}
	for i in 2000:
		main._on_enemy_destroyed(Vector2(100, 100))
	for c in main.pickups:
		kinds[c.kind] += 1
	assert(absf(kinds.ammo / 2000.0 - main.AMMO_DROP) < 0.05, "half the kills drop ammo")
	assert(absf(kinds.weapon / 2000.0 - main.WEAPON_DROP) < 0.02 and absf(kinds.tier / 2000.0 - main.TIER_DROP) < 0.02, "cases are rare")
	main.pickups.clear()
	main.boss_fight = true
	for i in 10:
		main._on_enemy_destroyed(Vector2(100, 100))
	main.boss_fight = false
	assert(main.pickups.size() == 10 and main.pickups.all(func(c): return c.kind == "tier"), "the boss always drops a tier case")

	# secondary at tier 3: its tier cases become cases with another secondary; the primary's stay
	main.pickups.clear()
	rack.tier = 3
	main.boss_fight = true
	for i in 200:
		main._on_enemy_destroyed(Vector2(100, 100))
	main.boss_fight = false
	rack.tier = 1
	var swaps: Array = main.pickups.filter(func(c): return c.kind == "weapon")
	assert(swaps.size() > 50 and swaps.size() < 150, "about half are weapon cases")
	assert(swaps.all(func(c): return c.weapon != "Rocket" and main.WEAPONS[c.weapon].slot == main.SECONDARY and c.tier == 1 \
		and c.rounds == main.WEAPONS[c.weapon].get("ammo", 0)), "never the carried one")
	assert(main.pickups.all(func(c): return c.kind == "weapon" or c.slot == main.PRIMARY), "no useless secondary tier case")

	# ammo box: a quarter of the maximum, capped; left alone when nothing needs it
	var here: Vector2 = main.player.position
	main.pickups = [main._crate("ammo", here)]
	main._update_pickups(0.0)
	assert(main.ammo.Rocket == 5 and main.pickups.is_empty(), "flying over a box collects it")
	main.ammo.Rocket = main.WEAPONS.Rocket.ammo_max - 1
	main.pickups = [main._crate("ammo", here), main._crate("ammo", here)]
	main._update_pickups(0.0)
	assert(main.ammo.Rocket == main.WEAPONS.Rocket.ammo_max and main.pickups.size() == 1, "capped, the second box stays")

	# weapon case: a new weapon takes its slot; the old one drops out of reach with its tier and rounds
	main.ammo.Rocket = 3
	rack.tier = 2
	var wc: Dictionary = main._crate("weapon", here)
	wc.weapon = "Laser"
	main.pickups = [wc]
	main._update_pickups(0.0)
	assert(rack.weapon == "Laser" and rack.tier == 1 and not main.ammo.has("Rocket"), "laser at tier 1")
	assert(main.pickups.size() == 1 and main.pickups[0].weapon == "Rocket", "rocket dropped")
	main.pickups.append(main._crate("ammo", here))
	main._update_pickups(0.0)
	assert(main.pickups.size() == 2, "no carried weapon uses ammo: the box stays")
	main.pickups.pop_back()
	for i in 10:
		main._update_pickups(0.1)
	assert(rack.weapon == "Laser", "staying put doesn't swap back")
	main.pickups[0].pos = here
	main._update_pickups(0.0)
	assert(rack.weapon == "Rocket" and rack.tier == 2 and main.ammo.Rocket == 3, "undone: same tier and rounds")
	main.pickups[0].pos = here
	main._update_pickups(0.1)
	assert(rack.weapon == "Rocket", "a fresh drop can't be picked up at once")
	main._update_pickups(main.SWAP_TIME)
	assert(main.pickups.is_empty(), "and is gone after SWAP_TIME")
	main.player.position = Vector2(950, 530)  # in the corner the drop still lands on screen, out of reach
	main._swap(rack, {"weapon": "Laser", "tier": 1, "rounds": 0})
	var dp: Vector2 = main.pickups[0].pos
	assert(Rect2(Vector2.ZERO, main.VIEW).has_point(dp) and dp.distance_to(main.player.position) > main.PICKUP_R, "drop on screen")
	main.player.position = here
	main._swap(rack, {"weapon": "Rocket", "tier": 2, "rounds": 3})

	# the same weapon again, or a tier case: one tier up, nothing more at the top
	wc = main._crate("weapon", here)
	wc.weapon = "Rocket"
	main.pickups = [wc]
	main._update_pickups(0.0)
	assert(rack.tier == 3 and main.ammo.Rocket == 3 and main.pickups.is_empty(), "same weapon: tier up")
	for want in [2, 3, 3]:
		main.pickups = [main._crate("tier", here)]
		main._update_pickups(0.0)
		assert(main.slots[main.PRIMARY].tier == want and rack.tier == 3 and main.pickups.is_empty(), "tier case upgrades its slot only")
	assert(main.toast.weapon == "Gun", "says what it did")
	main._process(main.TOAST_TIME)
	assert(main.toast.is_empty(), "message goes away")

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
	assert(main.WEAPONS.keys().all(func(n): return main.UI.ICONS13.has(n)), "every weapon has an icon")
	for wn in main.UI.ICONS13:  # full 13x13 in known colours
		var ic: Array = main.UI.ICONS13[wn]
		assert(ic.size() == 13 and ic.all(func(r): return r.length() == 13), wn)
		for ch in "".join(ic):
			assert(ch in ".Xx" or main.UI.PAL13.has(ch), wn + ch)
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

	_arsenal()

	# boss: after BOSS_AFTER kills no new waves; once the sky is clear the boss comes, hovers at
	# BOSS_Y without flying past, and the waves start over once it is gone
	for x in main.get_tree().get_nodes_in_group("enemies"):
		x.free()
	main.wave_kills = main.BOSS_AFTER
	main.set_process(false)
	boss_frames = 0
	return false


func clear_sky() -> void:
	for x in main.get_tree().get_nodes_in_group("enemies"):
		x.free()
	for x in main.get_tree().get_nodes_in_group("debris"):
		x.free()
	for list in [main.bullets, main.enemy_bullets, main.shrapnel, main.saws, main.cables, main.wells, main.flying]:
		list.clear()
	main.player.position = Vector2(480, 440)
	main.player.rotation = 0.0


## Moves everything the weapons use by s seconds, ships and player standing still.
func run(s: float) -> void:
	for k in ceili(s * 60):
		main._move_bullets(1.0 / 60)
		main._move_shrapnel(1.0 / 60)
		main._move_saws(1.0 / 60)
		main._move_cables(1.0 / 60)
		main._move_wells(1.0 / 60)
		main._crashes_between(1.0 / 60)
		main._separate()


func tier(w: String, t: int) -> Dictionary:
	return main._tiered(main.WEAPONS[w], t)


## A plated ship facing down at x, and the lowest plate pixel on its outline (global position).
func plated(x: float) -> Array:
	var e = main.spawn_enemy("res://enemies/strider/strider.json", Vector2(x, 150))
	e.speed = 0
	e.shield = 0.0
	for i in range(e.W * e.H - 1, -1, -1):
		if e.part[i] > 0 and e.armor[e.part[i] - 1] > 0 and (i + e.W >= e.W * e.H or e.part[i + e.W] == 0):
			return [e, e.to_global(Vector2(i % e.W, i / e.W) + Vector2(0.5, 0.5) - Vector2(e.W, e.H) / 2.0), i]
	assert(false, "no plate")
	return []


## The weapons of phases D to F: every tier on hull, then a shield and a plate.
func _arsenal() -> void:
	seed(11)
	var none := Vector2.ZERO

	# flak: bursts near a ship or at its range; fragments hole ships but never the player
	clear_sky()
	var e = plane_at(480)
	var full := pixels(e)
	for t in [1, 2, 3]:
		clear_sky()
		e = plane_at(480)
		main.player.position = Vector2(480, 330)
		main._fire(tier("Flak", t))
		run(1.5)
		assert(main.bullets.is_empty() and main.shrapnel.is_empty() and pixels(e) < full, "flak %d holes a ship" % t)
	clear_sky()
	var me := pixels(main.player)
	var shield0: float = main.player.shield
	main._go_off({"pos": main.player.position + Vector2(0, -40), "vel": Vector2(0, -320), "energy": 1, "w": tier("Flak", 2), "gone": 0.0})
	assert(main.shrapnel.size() == 18, "bigger burst")
	run(1.0)
	assert(pixels(main.player) == me and main.player.shield == shield0, "own fragments spare the player")
	main._fire(tier("Flak", 1))
	run(0.5)
	assert(main.bullets.size() == 1, "still flying")
	run(0.25)
	assert(main.bullets.is_empty() and main.shrapnel.size() == 12, "bursts at its range in empty sky")
	clear_sky()
	main._go_off({"pos": Vector2(480, 300), "vel": Vector2(0, -320), "energy": 1, "w": tier("Flak", 3), "gone": 0.0})
	assert(main.bullets.size() == 3 and main.shrapnel.is_empty(), "cluster splits first")
	run(0.3)
	assert(main.shrapnel.size() == 36, "then bursts three times")

	# railgun: charge and let go; pierces a line of ships and plates, stops at a shield
	clear_sky()
	var rail := {"weapon": "Railgun", "tier": 1, "cooldown": 0.0}
	assert(not main._trigger(rail, 0.3), "only charges while held")
	main._release(rail)
	assert(main.bullets.is_empty() and rail.charge == 0.0, "let go too early: nothing")
	main._trigger(rail, 0.5)
	main._release(rail)
	assert(main.bullets.size() == 1 and main.bullets[0].energy < 200, "half charge: a weaker slug")
	for t in [1, 2, 3]:
		main.bullets.clear()
		rail.tier = t
		main._trigger(rail, 5.0)
		main._release(rail)
		assert(main.bullets.size() == (3 if t == 3 else 1) and main.bullets[0].energy == 200, "full charge")
	var lost := []
	for t in [1, 2]:
		clear_sky()
		var near = plane_at(480)
		var far = main.spawn_enemy(PLANE, Vector2(480, 40))
		for s in [near, far]:
			s.shield = 0.0
			s.explosive.fill(0)
		main.bullets = [{"pos": Vector2(470, 300), "vel": Vector2(0, -2400), "energy": 200, "w": tier("Railgun", t), "gone": 0.0}]
		run(0.3)
		assert(pixels(near) < full and pixels(far) < full, "goes through both ships")
		lost.append(full - pixels(near))
	assert(lost[1] > lost[0], "the shock trail tears out more")
	clear_sky()
	var pl := plated(480)
	main.bullets = [{"pos": pl[1] + Vector2(0, 5), "vel": Vector2(0, -2400), "energy": 200, "w": tier("Railgun", 1), "gone": 0.0}]
	main._move_bullets(0.005)
	assert(pl[0].part[pl[2]] == 0 and main.bullets.size() == 1 and main.bullets[0].energy <= 195, "through a plate, for 5 energy")

	# arc: drains shields, silences guns on bare hull, chains on at higher tiers, has a short reach
	clear_sky()
	e = plane_at(480)
	main.player.position = Vector2(480, 440)
	main._fire_arc(tier("Arc", 1), 0.1)
	assert(e.stun <= 0.0 and main.arcs.size() == 1, "out of reach: it fizzles")
	main.player.position = Vector2(480, 290)
	e.shield = e.shield_max
	main._fire_arc(tier("Arc", 1), 0.1)
	assert(is_equal_approx(e.shield, e.shield_max - 12.0) and pixels(e) == full and e.stun <= 0.0, "120 shield per s, hull spared")
	e.shield = 0.0
	for k in 120:
		main._fire_arc(tier("Arc", 1), 1.0 / 60)
	assert(e.stun == 1.0 and pixels(e) < full and pixels(e) > full * 0.7, "scorches the hull, silences the guns")
	var shots := [0]
	e.shoot.connect(func(_p): shots[0] += 1)
	e._fire_t = 0.0
	e._fly(0.1)
	assert(shots[0] == 0, "stunned guns hold fire")
	e.stun = 0.0
	e._fly(0.1)
	assert(shots[0] > 0, "and fire again afterwards")
	for t in [1, 2, 3]:
		clear_sky()
		main.player.position = Vector2(160, 290)
		var row := []
		for i in 6:
			row.append(plane_at(160 + i * 140))
		main.arcs.clear()
		main._fire_arc(tier("Arc", t), 1.0 / 60)
		assert(row.filter(func(s): return s.stun > 0.0).size() == [1, 3, 6][t - 1], "chains through %d" % [1, 3, 6][t - 1])
	clear_sky()
	pl = plated(480)
	var hull0 := pixels(pl[0])
	main._impact([pl[0]], pl[1], tier("Arc", 1), Vector2.UP)
	assert(pixels(pl[0]) >= hull0 - 1, "a plate only gets a dent")

	# saw: grinds a groove, limited discs, bounces off plates, shields and screen edges; tier 3 circles first
	for t in [1, 2]:
		clear_sky()
		var sw := {"weapon": "Saw", "tier": t, "cooldown": 0.0}
		for k in 4:
			sw.cooldown = 0.0
			main._trigger(sw, 0.0)
		assert(main.saws.size() == t, "%d disc(s) out at most" % t)
	clear_sky()
	e = plane_at(480)
	main.player.position = Vector2(455, 300)
	main._fire_saw(tier("Saw", 1), 0.0)
	run(1.5)
	assert(full - pixels(e) > 80, "grinds a groove")
	run(4.0)
	assert(main.saws.is_empty(), "gone after its time")
	clear_sky()
	main._fire_saw(tier("Saw", 1), 0.0)
	main.saws[0].pos = Vector2(480, 8)
	run(0.1)
	assert(main.saws[0].vel.y > 0.0 and main.saws[0].bounces == 2, "bounces off the screen edge")
	clear_sky()
	e = plane_at(480)
	e.shield = e.shield_max
	main._fire_saw(tier("Saw", 1), 0.0)
	main.saws[0].pos = Vector2(480, 260)
	run(0.5)
	assert(main.saws[0].vel.y > 0.0 and pixels(e) == full and is_equal_approx(e.shield, e.shield_max - 12.0), "bounces off a shield once")
	clear_sky()
	pl = plated(480)
	hull0 = pixels(pl[0])
	main._fire_saw(tier("Saw", 1), 0.0)
	main.saws[0].pos = pl[1] + Vector2(0, 4)
	run(0.05)
	assert(main.saws[0].bounces == 2 and pixels(pl[0]) >= hull0 - 1, "bounces off a plate")
	clear_sky()
	var orb := {"weapon": "Saw", "tier": 3, "cooldown": 0.0}
	main._trigger(orb, 0.0)
	assert(main.saws.size() == 2 and main.saws.all(func(s): return s.orbit > 0.0), "both discs circle the ship")
	main._move_saws(1.0 / 60)
	main.enemy_bullets = [{"pos": main.saws[0].pos, "vel": Vector2(0, 1), "energy": 3}]
	main._move_saws(0.001)
	assert(main.enemy_bullets[0].energy == 0, "and eat enemy shots")
	orb.cooldown = 0.0
	main._trigger(orb, 0.0)
	assert(main.saws.all(func(s): return s.orbit == 0.0 and s.vel.y < 0.0), "the next pull flings them")

	# ships being pulled ram each other; the boss stays put; others are still kept apart
	clear_sky()
	var a = plane_at(400)
	var b = plane_at(560)
	for k in 90:
		main._pull(a, Vector2(480, 150), 110.0, 1.0 / 60)
		main._pull(b, Vector2(480, 150), 110.0, 1.0 / 60)
		main._crashes_between(1.0 / 60)
		main._separate()
	assert(pixels(a) < full and pixels(b) < full, "both ground down")
	a.shield = 40.0
	b.shield = 40.0
	main._crashes_between(0.1)
	assert(a.shield < 40.0 and b.shield < 40.0, "shields take it first")
	var gap: float = a.position.distance_to(b.position)
	a.pulled = 0.5
	b.pulled = 0.5
	main._separate()
	assert(a.position.distance_to(b.position) - gap <= 4.01, "let go: they drift apart, no jump")
	a.hover_y = 150.0
	var still: Vector2 = a.position
	main._pull(a, Vector2(900, 150), 110.0, 1.0)
	assert(a.position == still, "the boss is too heavy")

	# harpoon: tears off the part it hooks; a tether drags two ships together; a chain hooks a whole line
	clear_sky()
	e = plane_at(480)
	var wing: int = e.part_at(Vector2(-35, 0))
	for x in range(-60, -10):  # a pixel column of a part that isn't the core
		if e.part_at(Vector2(x, 0)) > 0:
			wing = e.part_at(Vector2(x, 0))
			main.bullets = [{"pos": e.to_global(Vector2(x, 0)), "vel": Vector2(0, -520), "energy": 1, "w": tier("Harpoon", 1), "gone": 0.0}]
			break
	main._move_bullets(0.002)
	assert(main.bullets.is_empty() and main.cables.size() == 1 and wing > 0, "hooked")
	assert(not main._hook_ready(tier("Harpoon", 1)) and main._hook_ready(tier("Harpoon", 2)), "one cable; a tether takes a second hook")
	run(main.cables[0].t + 0.05)
	e.resolve()
	assert(e.count[wing] == 0 and main.cables.is_empty(), "part torn off")
	clear_sky()
	e = plane_at(480)
	e.shield = e.shield_max
	main.bullets = [{"pos": Vector2(480, 300), "vel": Vector2(0, -520), "energy": 1, "w": tier("Harpoon", 1), "gone": 0.0}]
	run(0.5)
	assert(main.cables.is_empty() and main.bullets.is_empty() and e.shield < e.shield_max, "a shield stops the hook")
	clear_sky()
	pl = plated(480)
	main.bullets = [{"pos": pl[1] + Vector2(0, 3), "vel": Vector2(0, -520), "energy": 1, "w": tier("Harpoon", 1), "gone": 0.0}]
	run(0.05)
	assert(main.cables.size() == 1, "it sticks in plates")
	clear_sky()
	a = plane_at(300)
	b = plane_at(600)
	for s in [a, b]:
		main.bullets = [{"pos": s.position + Vector2(0, 2), "vel": Vector2(0, -520), "energy": 1, "w": tier("Harpoon", 2), "gone": 0.0}]
		main._move_bullets(0.01)
	assert(main.cables[0].hooks.size() == 2, "tethered")
	gap = a.position.distance_to(b.position)
	run(0.5)
	assert(a.position.distance_to(b.position) < gap - 100.0, "dragged together")
	b.free()
	main._move_cables(0.01)
	assert(main.cables[0].hooks.size() == 1, "a lost ship frees its hook")
	clear_sky()
	for y in [300, 170, 40]:
		main.spawn_enemy(PLANE, Vector2(480, y)).shield = 0.0
	main.bullets = [{"pos": Vector2(480, 420), "vel": Vector2(0, -520), "energy": 1, "w": tier("Harpoon", 3), "gone": 0.0}]
	run(1.0)
	assert(main.cables[0].hooks.size() == 3, "chain through the line")

	# gravity: the orb opens a well that pulls ships in and ends in a blast; the mirror throws shots back
	for t in [1, 2, 3]:
		clear_sky()
		a = plane_at(400)
		b = plane_at(560)
		main.wells = [{"pos": Vector2(480, 150), "t": tier("Gravity", t).well, "w": tier("Gravity", t), "eaten": 0}]
		main.enemy_bullets = [{"pos": Vector2(480, 190), "vel": none, "energy": 3}]
		run(tier("Gravity", t).well + 0.05)
		assert(pixels(a) < full and pixels(b) < full and main.wells.is_empty(), "ships wrecked in well %d" % t)
		assert((main.enemy_bullets[0].energy == 0) == (t == 3), "only the mirror eats shots")
	clear_sky()
	main._fire(tier("Gravity", 1))
	run(1.0)
	assert(main.wells.size() == 1 and main.bullets.is_empty(), "the orb stops and opens")
	clear_sky()
	a = plane_at(480)
	a.shield = a.shield_max
	main.wells = [{"pos": Vector2(480, 215), "t": 0.001, "w": tier("Gravity", 3), "eaten": 4}]
	main._move_wells(0.01)
	assert(pixels(a) == full and a.shield < a.shield_max and main.bullets.size() == 4, "a shield takes the blast; four shots go back")

	# flamer: sets hull alight, plates don't burn, shields stop it, fire spreads from tier 2; fuel comes back
	var burnt := []
	for t in [1, 2, 3]:
		clear_sky()
		e = plane_at(480)
		e.explosive.fill(0)
		main.player.position = Vector2(480, 290)
		for k in 6:
			main._fire(tier("Flamer", t))
		run(1.0)
		assert(main.bullets.is_empty() and e.fire.size() > 5 and pixels(e) == full, "alight, not holed yet (%d)" % t)
		for k in 80:
			e._burn(e.FIRE_TICK)
		assert(e.fire.is_empty() and pixels(e) < full, "burned away and went out")
		burnt.append(full - pixels(e))
	e = plane_at(700)
	e.ignite(Vector2.ZERO, 2, 2.0, 0.0)
	var lit: int = e.fire.size()
	for k in 10:
		e._burn(e.FIRE_TICK)
	assert(e.fire.size() <= lit, "tier 1 fire doesn't spread")
	e.ignite(Vector2(0, 0), 4, 5.0, 0.3)
	lit = e.fire.size()
	for k in 10:
		e._burn(e.FIRE_TICK)
	assert(e.fire.size() > lit and e.fire.size() <= e.FIRE_MAX, "spreading fire grows, up to a limit")
	clear_sky()
	e = plane_at(480)
	var tank := -1
	for p in e.skeleton.size():
		if e.explosive[p] > 0:
			tank = p
	var blew := []
	e.tank_blew.connect(func(_s, _p, _r, _n): blew.append(1))
	e.ignite(e.centroid[tank] - Vector2(e.W, e.H) / 2.0, 3, 1.0, 0.0)
	for k in 12:
		e._burn(e.FIRE_TICK)
	e.resolve()
	assert(blew.size() == 1, "fire cooks off a tank")
	clear_sky()
	pl = plated(480)
	pl[0].ignite(pl[0].to_local(pl[1]), 0, 2.0, 0.0)
	assert(pl[0].fire.is_empty(), "plates don't burn")
	clear_sky()
	e = plane_at(480)
	e.shield = e.shield_max
	main.player.position = Vector2(480, 290)
	main._fire(tier("Flamer", 1))
	run(1.0)
	assert(e.fire.is_empty() and e.shield < e.shield_max, "a shield keeps the fire off")
	var fl := {"weapon": "Flamer", "tier": 3, "cooldown": 0.0}
	main.ammo["Flamer"] = 4.0
	assert(main._trigger(fl, 0.0) and main.ammo.Flamer == 1.0, "napalm costs 3")
	fl.cooldown = 0.0
	assert(not main._trigger(fl, 0.0), "not enough fuel")
	fl.cooldown = -0.5
	main._refuel(fl, 1.0)
	assert(main.ammo.Flamer == 6.0, "fuel comes back")
	main._refuel(fl, 1000.0)
	assert(main.ammo.Flamer == main.WEAPONS.Flamer.ammo_max, "up to the maximum")
	main.ammo.erase("Flamer")
	clear_sky()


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
