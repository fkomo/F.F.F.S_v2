extends SceneTree
## Headless self-check of the weapons, and of what main.gd adds around them (moves, power-ups, the boss, stages, the story, loops, lives):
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


## The ship as good as new, for the next check.
func mend(ship) -> void:
	ship.repair(ship.missing())
	ship.settle()


func _initialize() -> void:
	load("res://main.gd").stage = "EARTH"  # most checks here are about the Earth's ground
	main = load("res://main.tscn").instantiate()
	root.add_child(main)


var done := false
var boss_frames := -1  # >= 0: waiting (over real frames) for the boss, which is built on a thread of its own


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
		var pl: Node
		var full := 0
		burnt.append(0)
		main.player.position = Vector2(162, 440)  # under the left wing
		for n in 4:  # one alone says little: chance is part of it
			if n > 0:
				pl.free()
			pl = plane_at(180)
			full = pixels(pl)
			main._laser_acc = 0.0
			for k in 2:  # few enough not to burn right through the wing
				main._fire_laser(lw, 1.0 / 60)
			burnt[-1] += full - pixels(pl)
		assert(main.laser_cuts.size() == (3 if tier == 3 else 0), "only the prism splits")
		for q in main.laser_cuts:
			assert(q.distance_to(main.laser_end) <= lw.reach + 1.0, "cutters are short")
		pl.shield = 10.0
		full = pixels(pl)
		main._fire_laser(lw, 1.0 / 60)
		assert(pl.shield < 10.0 and pixels(pl) == full and main.laser_cuts.is_empty(), "a shield stops it, unsplit")
		pl.free()
	assert(burnt[1] > burnt[0] * 1.5 and burnt[2] > burnt[0] * 1.5, "higher tiers burn more")
	# it only asks the bodies it can meet: every one with a pixel or a shield on its way, none far off it
	var beside = plane_at(480)
	var off = plane_at(180)
	var edge := Vector2(480 + beside.W / 2.0 + beside.SHIELD_GAP, 440)
	assert(main._along([beside, off], edge, Vector2.UP, INF) == [beside], "along its way")
	assert(main._along([beside, off], edge, Vector2.UP, 40.0).is_empty(), "as far as it reaches")
	beside.free()
	off.free()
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
	var kinds := {"ammo": 0, "weapon": 0, "tier": 0, "power": 0, "repair": 0, "life": 0}
	for i in 2000:
		main._on_enemy_destroyed(Vector2(100, 100))
	for c in main.pickups:
		kinds[c.kind] += 1
	assert(absf(kinds.ammo / 2000.0 - main.AMMO_DROP) < 0.05, "half the kills drop ammo")
	assert(absf(kinds.weapon / 2000.0 - main.WEAPON_DROP) < 0.02 and absf(kinds.tier / 2000.0 - main.TIER_DROP) < 0.02, "cases are rare")
	assert(absf(kinds.power / 2000.0 - main.POWER_DROP) < 0.03 and absf(kinds.repair / 2000.0 - main.REPAIR_DROP) < 0.03, "power-ups and repairs")
	assert(kinds.life > 0 and kinds.life < kinds.tier, "a life is the rarest")
	main.pickups.clear()
	main.boss_fight = true
	main._on_enemy_destroyed(Vector2(100, 100))
	main.boss_fight = false
	assert(main.pickups.is_empty() and main.reward.cards.map(func(c): return c.kind) == ["repair", "tier", "gamble"], "the boss leaves a choice of three")
	main.reward.clear()

	# secondary at tier 3: its tier cases become cases with another secondary; the primary's stay
	main.pickups.clear()
	rack.tier = 3
	for i in 200:
		main.pickups.append(main._tier_case(Vector2(100, 100)))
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
	main.heat = 1.0  # what the one before it left
	main.overheated = true
	main._update_pickups(0.0)
	assert(rack.weapon == "Laser" and rack.tier == 1 and not main.ammo.has("Rocket"), "laser at tier 1")
	assert(main.heat == 0.0 and not main.overheated, "a new secondary starts cool")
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
	main._swap(rack, main._crate("weapon", here).merged({"weapon": "Laser"}, true))
	var dp: Vector2 = main.pickups[0].pos
	assert(Rect2(Vector2.ZERO, main.VIEW).has_point(dp) and dp.distance_to(main.player.position) > main.PICKUP_R, "drop on screen")
	main.player.position = here
	main._swap(rack, main._crate("weapon", here).merged({"weapon": "Rocket", "tier": 2, "rounds": 3}, true))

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
	main._separate(1.0 / 60)
	assert(a.position.distance_to(b.position) >= (a.W + b.W) * 0.5 * main.ENEMY_GAP - 0.01, "pushed apart")
	b.position = a.position + Vector2(10, 5)
	b.aloft = true  # a missile
	main._separate(1.0 / 60)
	assert(b.position == a.position + Vector2(10, 5), "but not what flies over the others")
	b.free()
	a.free()
	# however long a body is, it touches: here its far end
	a = main._add_enemy(load("res://enemy.gd").new("res://enemies/amethyst/great.json"), Vector2(480, 180))
	a.shield = 0.0
	main.player.position = Vector2(480, 180 + a.H / 2.0 + 14.0)
	main.player.invulnerable = false
	var whole_a := pixels(a)
	main._rams(3)  # a boss is tough
	assert(a.H > a.W * 2 and pixels(a) < whole_a, "a ram at the tip")
	a.free()
	main.player.position = here

	# crashes: water splashes (no fire), sand raises dust, other ground burns
	var found := {}
	for i in 4000:
		var p := Vector2(randf_range(0, 960), randf_range(0, 540))
		found[main.terrain.kind(p - main.ground.position, main.scroll)] = p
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

	main.scroll += 1320.0  # every site has left the screen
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

	# they are drawn as rectangles: every pixel in one of them, and none reaches into rows of another colour
	for rows in main.UI.BIG.values() + main.UI.ICONS13.values():
		var letters := {}
		for ch in "".join(rows):
			letters[ch] = letters.get(ch, 0) + 1
		for ch in letters:
			var area := 0
			for r in main.UI._rects(rows, ch, [1, 5]):
				area += int(r[0].get_area())
				for y in range(r[0].position.y, r[0].end.y):
					assert(int(y >= 1) + int(y >= 5) == r[1], "in its own rows")
					for x in range(r[0].position.x, r[0].end.x):
						assert(rows[y][x] == ch, "a pixel of it")
			assert(area == letters[ch], "all of them, once: %s" % [rows])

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
	main.scroll += 1320.0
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
	assert(sfx.LOOPS.has("beam") and sfx.streams["beam"] == sfx.streams["laser"], "what the enemies burn with hums on its own")
	# cheat-wheel: picks any weapon for its slot with full ammo, further clicks cycle its tier
	var cheat = main.get_children().filter(func(ch): return ch.has_method("weapon_at"))[0]
	var slots0: Array = main.slots.duplicate(true)
	var ammo0: Dictionary = main.ammo.duplicate()
	assert(cheat.weapon_at(cheat.CENTER) == -1 and cheat.weapon_at(cheat.CENTER + Vector2(0, -130)) == 0, "hub is nothing, the top is the first")
	for wn in main.WEAPONS:
		if main.slots[main.WEAPONS[wn].slot].weapon == wn:
			continue
		for want in [1, 2, 3, 1]:
			cheat.pick(wn)
			var got: Dictionary = main.slots[main.WEAPONS[wn].slot]
			assert(got.weapon == wn and got.tier == want, "%s at tier %d" % [wn, want])
		assert(main.ammo.get(wn, 0) == main.WEAPONS[wn].get("ammo_max", 0), "full ammo")
	assert(main.ammo.keys().all(func(n): return main.slots.any(func(sl): return sl.weapon == n)), "ammo only for carried weapons")
	for wn in ["Arc", "Gun"]:
		main.heat = 1.0
		main.overheated = true
		cheat.pick(wn)
		assert(main.overheated == (wn == "Gun") and main.heat == float(wn == "Gun"), "another secondary starts cool, a primary leaves the heat alone")
	main.heat = 0.0
	main.overheated = false
	main.slots.assign(slots0)
	main.ammo = ammo0
	var inner: Vector2 = cheat.CENTER + Vector2(0, -70)
	assert(cheat.power_at(inner) == 0 and cheat.weapon_at(inner) == -1, "power-ups in the inner ring")
	assert(cheat.power_at(cheat.CENTER) == -1 and cheat.power_at(cheat.CENTER + Vector2(0, -130)) == -1, "and only there")
	for pn in main.POWERS:
		cheat.pick_power(pn)
		assert(main.powers[pn] == main.POWERS[pn].time, "full time")
		cheat.pick_power(pn)
		assert(not main.powers.has(pn), "second click ends it")
	# its outer ring: a click sends in that formation, which counts for no wave
	cheat._point(cheat.CENTER + Vector2(0, -230))
	assert(cheat.sel_wave == 0 and cheat.sel == -1 and cheat.sel_power == -1, "a formation, no weapon")
	cheat._point(cheat.CENTER + Vector2(0, -130))
	assert(cheat.sel == 0 and cheat.sel_wave == -1, "a weapon, no formation")
	var names: Array = main.WAVES.keys()
	for f in names:  # its tooltip: a line on every ship, on screen wherever the cursor is
		var sent: Array = main.WAVES[f].map(func(s): return s[0])
		assert(sent.all(func(s): return cheat.ABOUT.has(s)), "%s described" % f)
		for p in [Vector2.ZERO, Vector2(960, 0), Vector2(0, 540), Vector2(960, 540)]:
			var tip: Rect2 = cheat.tip_rect(p, sent)
			assert(Rect2(-cheat._ui.position, main.VIEW).encloses(tip) and not tip.has_point(p), "tooltip of %s on screen, beside the cursor" % f)
	for i in names.size():  # every number and name inside its own wedge
		var mid: Vector2 = cheat.CENTER + Vector2.from_angle(TAU * i / names.size() - PI / 2) * (cheat.R_WAVE + cheat.R_RIM) / 2
		var half := Vector2(cheat.UI.text_width(names[i]) / 2.0, 9)
		for corner in [half, -half, half * Vector2(1, -1), half * Vector2(-1, 1)]:
			assert(cheat.wave_at(mid + corner) == i and (mid + corner).distance_to(cheat.CENTER) < cheat.R_RIM, "%s fits" % names[i])
	clear_sky()
	var intro: Array = main.story.steps.duplicate()  # it is still on
	main.story.steps.clear()
	main.boss_fight = true
	assert(not main.can_send(), "not with the boss there")
	main.boss_fight = false
	assert(main.can_send())
	var waves0: int = main.waves_done
	main.send("HIVE")
	main._spawning(1.0)
	main.send("SIEGE")  # in place of the first
	assert(main.get_tree().get_nodes_in_group("enemies").all(func(e): return e.is_queued_for_deletion()), "the first is gone")
	assert(main.wave == main.WAVES["SIEGE"] and main.coming.size() == 4, "all of it and nothing else")
	assert(main.waves_done == waves0, "none of the stage's waves")
	# its hub: the upper half calls the stage's boss, the lower one its alternate; it waits for the formation that is there
	for s in load("res://stages/stages.gd").STAGES.values():
		assert(FileAccess.file_exists(s.boss) and FileAccess.file_exists(s.alt) and s.boss != s.alt, "two bosses in every stage")
	cheat._point(cheat.CENTER + Vector2(0, 20))
	assert(cheat.sel_boss == 1, "the alternate boss's button")
	cheat._point(cheat.CENTER - Vector2(0, 20))
	assert(cheat.sel_boss == 0 and cheat.sel == -1 and cheat.sel_wave == -1 and cheat.sel_power == -1, "the boss button")
	assert(main.can_call_boss() and main.can_call_boss(true) and not main.alternate)
	main.call_boss()
	assert(main.can_send() and not main.can_call_boss() and not main.alternate, "called once")
	assert(main.can_call_boss(true), "still time to change your mind")
	main.call_boss(true)
	assert(main.alternate and main.can_call_boss() and not main.can_call_boss(true), "the other one comes")
	main._spawning(1.0)
	assert(main.coming.size() == 3 and main._boss_thread == null and not main.boss_fight, "the rest of the formation first")
	main.waves_done = waves0
	cheat._point(cheat.CENTER + Vector2(0, -70))
	main.alternate = false
	assert(cheat.sel_boss == -1, "not in the power-ups' ring")
	main.coming.clear()
	clear_sky()
	main.wave = []
	main.squad = {}
	main.story.steps.assign(intro)

	# the window as it starts: in the middle of what the taskbar leaves free, or, if it doesn't fit there, of the whole screen,
	# or the field would lose its double size; a smaller screen gives it all that is free
	assert(sfx.WINDOW == Vector2i(ProjectSettings.get_setting("display/window/size/window_width_override"),
		ProjectSettings.get_setting("display/window/size/window_height_override")), "the size it starts with")
	for c in [[Rect2i(0, 0, 2560, 1440), Rect2i(0, 0, 2560, 1392), Rect2i(320, 156, 1920, 1080)],
			[Rect2i(0, 0, 1920, 1080), Rect2i(0, 0, 1920, 1032), Rect2i(0, 0, 1920, 1080)],
			[Rect2i(2560, 100, 1920, 1080), Rect2i(2560, 140, 1920, 1040), Rect2i(2560, 100, 1920, 1080)],
			[Rect2i(0, 0, 1366, 768), Rect2i(0, 0, 1366, 720), Rect2i(0, 0, 1366, 720)]]:
		assert(sfx.window_rect(c[0], c[1]) == c[2], "on %s: %s" % [c[0], sfx.window_rect(c[0], c[1])])
	# another window gets the focus: the pause menu opens, over the wheel too. The click that brings the game back only does that
	var pause = main.menu
	var press := func(p: Vector2) -> void:
		var at_p: Vector2 = root.get_final_transform() * p
		for ev in [InputEventMouseMotion.new(), InputEventMouseButton.new(), InputEventMouseButton.new()]:
			ev.position = at_p
			ev.global_position = at_p
			if ev is InputEventMouseButton:
				ev.button_index = MOUSE_BUTTON_LEFT
				ev.pressed = not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
			Input.parse_input_event(ev)
			Input.flush_buffered_events()
	cheat.open()
	pause.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	cheat.close()  # Q is no longer held
	assert(pause.visible and not cheat.visible and paused, "paused, whatever was open")
	pause.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	var resume: Vector2 = pause._ui.position + pause._item_rect(0).get_center()
	press.call(resume)
	assert(pause.visible and paused, "the click that brings it back")
	pause._process(pause.DEAF + 0.01)
	press.call(resume)
	assert(not pause.visible and not paused, "the next one counts")

	# volume: menu row steps it in tenths and drives the master bus; 0 mutes
	var vol0: float = sfx.volume
	var menu = main.get_children().filter(func(ch): return ch.has_method("_step_volume"))[0]
	menu._set_volume(0.5)
	menu._step_volume(1)
	assert(is_equal_approx(sfx.volume, 0.6) and absf(AudioServer.get_bus_volume_db(0) - linear_to_db(0.6)) < 0.01, "volume step")
	menu._step_volume(-9)
	assert(sfx.volume == 0.0 and AudioServer.is_bus_mute(0), "volume off mutes")
	# ship: the menu row cycles through the player ships; the game keeps flying the one it started with
	var flying: String = main.ship
	menu._step_ship(1)
	assert(main.ship != flying and main.flown == flying, "picked for the next run")
	for k in main.PLAYER_SHIPS.size() - 1:
		menu._step_ship(1)
	assert(main.ship == flying, "wraps around")
	menu._set_volume(vol0)  # leave the player's saved setting as it was
	assert(not AudioServer.is_bus_mute(0) or vol0 == 0.0)

	_arsenal()
	_field()
	_mechanics()
	_rear_weapons()
	_read_ahead()
	_frame_rates()
	_stages()
	_story()
	_loops()
	_lives()

	# boss: after WAVES_PER_STAGE waves no new ones; once the sky is clear the boss comes, hovers at
	# BOSS_Y without flying past, and once it is gone the stage is won
	for x in main.get_tree().get_nodes_in_group("enemies"):
		x.free()
	main.waves_done = main.WAVES_PER_STAGE
	main.set_process(false)
	boss_frames = 0
	return false


## What the main loop adds: power-ups, repair, scrap, the boss's choice, formations, kamikaze.
func _mechanics() -> void:
	clear_sky()
	var ship = main.player
	ship.set_process(false)
	main.powers.clear()
	main.pickups.clear()
	var px: int = pixels(ship)

	# a crate starts a power-up, another one of it starts the time over, and it runs out
	var take := func(kind: String, power := "") -> void:
		var c: Dictionary = main._crate(kind, ship.position)
		c.power = power
		main.pickups = [c]
		main._update_pickups(0.0)
	for p in main.POWERS:
		assert(main.UI.ICONS13.has(p), p)
		take.call("power", p)
		assert(main._on(p) and main.pickups.is_empty(), p)
		main._update_powers(main.POWERS[p].time - 1.0)
		take.call("power", p)
		main._update_powers(2.0)
		assert(main._on(p), "time starts over")
		main._update_powers(99.0)
		assert(not main._on(p), "runs out")
	for icon in ["repair", "gamble", "life"]:
		assert(main.UI.ICONS13.has(icon), icon)

	# pointer: stops at the shield, at the hull without one, or leaves the screen
	var e = plane_at(480)
	assert(not main._aim_end(Vector2(100, 400), Vector2.UP)[1], "nothing there")
	var hull_at: Array = main._aim_end(Vector2(480, 400), Vector2.UP)
	e.shield = 40.0
	var shield_at: Array = main._aim_end(Vector2(480, 400), Vector2.UP)
	assert(hull_at[1] and shield_at[1] and shield_at[0].y > hull_at[0].y, "shield before hull")

	# slow time reaches the ships and ends
	main.powers = {"SLOW TIME": 1.0}
	main._update_powers(0.1)
	assert(e.slow == main.SLOW, "on")
	e.shield = 0.0
	e.speed = 40.0
	var y0: float = e.position.y
	e._process(1.0)
	assert(e.position.y - y0 < 40.0 * main.SLOW + 1.0, "enemies crawl")
	main._update_powers(2.0)
	assert(e.slow == 1.0, "off")
	e.free()

	# invulnerable: shots stop without taking a pixel
	main.powers = {"INVULNERABLE": 1.0}
	main._update_powers(0.0)
	ship.shield = 0.0
	var shot := func() -> void:
		main.enemy_bullets = [{"pos": ship.position + Vector2(0, -80), "vel": Vector2(0, 240), "energy": 3}]
		for k in 60:
			main._move_enemy_bullets(1.0 / 60)
	shot.call()
	assert(main.enemy_bullets.is_empty() and pixels(ship) == px, "no pixel lost")
	ship.blast(Vector2.ZERO, 10)
	assert(pixels(ship) == px, "nor to a blast")
	main._update_powers(2.0)
	shot.call()
	assert(pixels(ship) < px, "vulnerable again")

	# reflector: the shield throws shots back and doesn't drain
	main.powers = {"REFLECTOR": 1.0}
	ship.shield = ship.SHIELD_MAX
	shot.call()
	assert(ship.shield == ship.SHIELD_MAX and main.bullets.size() == 1 and main.bullets[0].vel.y < 0.0, "thrown back")
	main.powers.clear()
	shot.call()
	assert(ship.shield < ship.SHIELD_MAX and main.bullets.size() == 1, "absorbed")
	main.bullets.clear()

	# magnet: pulls crates and scrap, not what has to be picked
	main.powers = {"MAGNET": 9.0}
	var swapped: Dictionary = main._crate("weapon", Vector2(100, 100))
	swapped.merge({"weapon": "Laser", "left": 4.0}, true)
	var far: Dictionary = main._crate("tier", Vector2(100, 100))
	main.pickups = [swapped, far]
	main.scrap = [{"pos": Vector2(800, 100), "vel": Vector2.ZERO, "left": 9.0}]
	main._update_pickups(0.5)
	main._move_scrap(0.5)
	assert(far.pos.distance_to(ship.position) < 400.0 and main.scrap[0].pos.distance_to(ship.position) < 400.0, "pulled")
	assert(swapped.pos.y < 150.0, "no swapping back by itself")
	main.powers.clear()

	# repair crate: stays when nothing is missing, else grows pixels back over time
	ship.repair(9999)
	while ship.heal > 0:
		ship._heal(0.1)
	assert(pixels(ship) == px, "whole")
	take.call("repair")
	assert(main.pickups.size() == 1, "nothing to repair: it stays")
	for i in ship.joints[1]:
		ship._clear(i % ship.W, i / ship.W)
	ship.resolve()
	var torn: int = pixels(ship)
	take.call("repair")
	assert(main.pickups.is_empty() and pixels(ship) == torn and ship.heal == ceili(px * main.REPAIR_BOX), "takes a while")
	while ship.heal > 0:
		ship._heal(0.1)
	ship.resolve()
	assert(pixels(ship) == torn + ceili(px * main.REPAIR_BOX) and pixels(ship) < px, "part of the wing is back, and holds")

	# scrap: from a part torn off a living ship, not from one that blows up; a piece regrows a few pixels
	main.scrap.clear()
	e = plane_at(480)
	for i in e.joints[1]:
		e._clear(i % e.W, i / e.W)
	e.resolve()
	assert(main.scrap.size() > 0 and main.scrap.size() <= main.SCRAP_MAX, "a wing leaves scrap")
	main.scrap.clear()
	for i in e.W * e.H:
		if e.part[i] == 1:
			e._clear(i % e.W, i / e.W)
	e.resolve()
	assert(e.is_queued_for_deletion() and main.scrap.is_empty(), "a quick kill leaves none")
	e.free()
	main.scrap = [{"pos": ship.position, "vel": Vector2.ZERO, "left": 9.0}]
	main._move_scrap(0.0)
	assert(main.scrap.is_empty() and ship.heal == main.SCRAP_HEAL, "collected")

	# the boss's choice: the card under the cursor lights up, a click takes it and the others go
	var cards = main.reward
	var point := func(i: int) -> void:  # at a card that has come down
		cards.steer(cards._place(i).get_center())
		cards.update(cards.BOOM + 2.0)
	main.slots[0].merge({"weapon": "Gun", "tier": 2}, true)
	main.slots[1].merge({"weapon": "Rocket", "tier": 1}, true)
	main.pickups.clear()
	for pick in 2:
		main._offer()
		assert(cards.cards[1].slot == main.SECONDARY, "a tier for the weapon further behind")
		assert(cards.steer(Vector2(480, 200)) == Vector2(480, 200), "still flying")
		cards.steer(cards._place(pick).get_center())
		cards.update(0.1)
		assert(cards.sel < 0 and not cards.visible and not cards.click(), "the boss blows up first")
		cards.update(cards.BOOM)
		assert(not cards.click(), "a click meant to fire takes nothing")
		assert(cards.steer(Vector2(5, 5)).y > cards._place(0).end.y, "the ship waits below the cards")
		cards.update(2.0)
		assert(cards.sel < 0 and not cards.click() and cards.cards.size() == 3, "nor one beside the cards: they wait")
		point.call(pick)
		assert(cards.sel == pick and cards.visible, "lit")
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = true
		main._unhandled_input(click)
		assert(cards.cards.is_empty() and main.pickups.is_empty(), "one taken, the others are gone")
		match pick:
			0: assert(ship.heal == ship.missing() and ship.heal > 0, "full repair")
			1: assert(main.slots[1].tier == 2, "tier up")
		cards.update(cards.FLASH + 0.1)
		cards.update(1.0)
		assert(not cards.visible, "and the band closes")
	# nothing to gain: a card that can't be taken
	var gone: PackedByteArray = ship.part.duplicate()
	ship.part = ship.part0.duplicate()
	var counts = ship.count.duplicate()
	ship.count = ship.total.duplicate()
	main.slots[0].tier = 3
	main.slots[1].tier = 3
	main._offer()
	for i in 2:
		point.call(i)
		assert(not cards.click() and cards.cards.size() == 3, "a whole ship, both weapons at the top: no use")
	ship.part = gone
	ship.count = counts
	cards.clear()
	# the random weapon is one you don't have, and only shows itself: take it, or keep the one it would replace
	for pick in 2:
		main.slots[0].merge({"weapon": "Gun", "tier": 2}, true)
		main.slots[1].merge({"weapon": "Rocket", "tier": 3}, true)
		main.ammo = {"Rocket": 5}
		main._offer()
		point.call(2)
		main._cleared_t = 20.0
		assert(cards.click(), "revealed")
		var two: Array = cards.cards.duplicate()
		assert(two.map(func(c): return c.kind) == ["weapon", "keep"] and main._cleared_t == 0.0, "two more to choose from, no hurry")
		assert(main.slots[0].weapon == "Gun" and main.slots[1].weapon == "Rocket" and main.slots[1].tier == 3, "nothing swapped yet")
		cards.update(0.1)
		assert(cards.visible and not cards.click(), "up at once, but a second click right away takes nothing")
		var fresh: String = two[0].weapon
		var slot: Dictionary = main.slots[main.WEAPONS[fresh].slot]
		assert(not fresh in ["Gun", "Rocket"] and two[1].weapon == slot.weapon and two[1].tier == slot.tier, "the new one and its rival")
		var had: Dictionary = slot.duplicate()
		point.call(pick)
		assert(cards.click() and cards.cards.is_empty() and main.pickups.is_empty(), "chosen: nothing left lying about")
		if pick == 0:
			assert(slot.weapon == fresh and slot.tier == 1, "taken")
		else:
			assert(slot.weapon == had.weapon and slot.tier == had.tier and main.ammo == {"Rocket": 5}, "kept, tier and rounds too")
	# not picked in time: the ship goes without
	main._offer()
	main._cleared_t = main.LEAVE_WAIT - 1.0
	main._leave(0.1)
	assert(not ship.away, "it waits")
	main._leave(1.0)
	assert(ship.away and cards.cards.is_empty(), "too late")
	cards.clear()
	# what the cards say: every weapon at every tier, in letters the font has, on two lines
	assert(cards.ABOUT.keys() == main.WEAPONS.keys(), "all weapons")
	for n in cards.ABOUT:
		assert(cards.ABOUT[n].size() == 3, n)
		for text in cards.ABOUT[n]:
			assert(main.UI.text_lines(text, int(cards.CARD.x) - 2 * main.UI.RIM - 12).size() <= 2, "fits: " + text)
			for ch in text:
				assert(ch == " " or main.UI.GLYPHS.has(ch), "no such letter: " + ch)

	# the keys of the moves do nothing for now
	ship.shield = ship.SHIELD_MAX
	for k in [KEY_A, KEY_D, KEY_E]:
		var ev := InputEventKey.new()
		ev.physical_keycode = k
		ev.pressed = true
		main._unhandled_input(ev)
	assert(main.MOVES or ship.dash_t <= 0.0 and ship.dash_cool <= 0.0 and ship.shield == ship.SHIELD_MAX, "no dash, no ram boost")
	ship.away = false
	while ship.heal > 0:
		ship._heal(0.1)
	assert(pixels(ship) == px and ship.gun_positions().size() == 3, "wing and gun are back")
	main.slots[0].merge({"weapon": "Gun", "tier": 1}, true)
	main.slots[1].merge({"weapon": "Rocket", "tier": 1}, true)
	main.ammo = {"Rocket": 6}
	main.pickups.clear()

	# formations: 2 to 5 ships in play that fit the screen and don't overlap; every ship in play is in one
	var used := {}
	for w in main.WAVES.values():
		assert(w.size() >= 2 and w.size() <= 5, "size")
		clear_sky()
		for s in w:
			var path := "res://enemies/%s/%s.json" % [s[0], s[0]]
			used[path] = true
			assert(absf(s[1]) <= 300, "fits")
			main.spawn_enemy(path, Vector2(480 + s[1], 250 + s[2]))
		var ships: Array = main.get_tree().get_nodes_in_group("enemies")
		var places: Array = ships.map(func(x): return x.position)
		main._separate(1.0 / 60)
		assert(ships.map(func(x): return x.position) == places, "nobody is pushed")
	for t in main.ENEMY_TYPES:
		assert(used.has(t), t)
	assert(used.size() == main.ENEMY_TYPES.size(), "nothing else")
	clear_sky()
	main.wave = []
	main.waves_done = 0
	main.spawn_t = 0.0
	for k in 120:
		main._spawning(0.05)
	var n: int = wave_ships().size()
	assert(n == main.wave.size() + twins(main.wave) and main.coming.is_empty(), "one formation, all of it")
	main.spawn_t = 0.0
	main._spawning(0.01)
	assert(main.coming.is_empty(), "the next waits until this one is gone")
	# it doesn't fly past: it settles where it fits, follows the player, and its ships make attack runs
	main.player.position = Vector2(800, 440)
	var ran := false
	var entered := -1
	var heights := {}
	for k in 60 * 15:
		main._hunt(1.0 / 60)
		if entered < 0 and not main.squad.fast:
			entered = k
		heights[main.squad.y] = true
		for x in main.get_tree().get_nodes_in_group("enemies"):
			if x.is_queued_for_deletion():
				continue
			x._tick(1.0 / 60)
			ran = ran or x.run > 0.0
		main._spawning(1.0 / 60)
	var flying: Array = wave_ships()
	assert(flying.size() == n and main.coming.is_empty(), "all of it still here, nothing new")
	assert(flying.all(func(x): return Rect2(Vector2.ZERO, main.VIEW).has_point(x.position)), "on screen")
	assert(main.squad.in and main.squad.at.x > 480, "settled, over toward the player")
	assert(heights.size() > 1 and heights.keys().all(func(y): return y <= main.ROAM_Y.y), "wanders up and down")
	assert(ran or main.wave == main.WAVES["LANCERS"], "attack runs")  # those charge instead
	assert(entered >= 0 and entered < 120, "comes in fast, then slows: %d frames" % entered)
	main.enemy_bullets.clear()
	main.player.position = Vector2(180, 440)
	var divers := 0
	for k in 100:
		main.coming = [["res://enemies/skew/skew.json", Vector2(480, -70)], ["res://enemies/liner/liner.json", Vector2(480, -70)]]
		main._launch()
		main._launch()
		var two: Array = main.get_tree().get_nodes_in_group("enemies").slice(-2)
		divers += int(two[0].prey != null)
		assert(two[1].prey == null, "a cargo ship never dives")
		two[0].free()
		two[1].free()
	assert(divers > 10 and divers < 70, "some ships are kamikazes")
	var last: Array = main.wave
	clear_sky()
	main.spawn_t = 9.0
	main._spawning(0.5)
	main._spawning(0.6)
	assert(main.wave != last and wave_ships().size() == 1 + twins(main.wave.slice(0, 1)), "sky empty: another one soon")
	main.coming.clear()
	main.spawn_t = 99
	clear_sky()

	# kamikaze: no lift left, so it dives at its prey; it goes down once it has missed
	e = plane_at(300)
	e.prey = ship
	for p in e.skeleton.size():
		if e.lift[p] > 0.0:
			for i in e.W * e.H:
				if e.part[i] == p + 1:
					e._clear(i % e.W, i / e.W)
	e.resolve()
	var gap: float = e.position.distance_to(ship.position)
	for k in 30:
		e._tick(1.0 / 60)
	assert(e.diving and not e.falling and not e.intangible and e.shield == 0.0, "dives")
	assert(e.position.distance_to(ship.position) < gap - 80.0, "at the player")
	ship.position = Vector2(900, 100)
	for k in 10:
		e._tick(1.0 / 60)
	assert(e.falling and not e.diving, "missed: it falls")
	e.free()
	clear_sky()

	# shot down it counts, also if it leaves the screen before it lands; one that only flies off doesn't
	for down in [true, false]:
		e = plane_at(480)
		if down:
			e._go_down()
		e.position = Vector2(main.VIEW.x + e.H + 4.0, 300)
		var had: int = main.kills
		e._tick(1.0 / 60)
		e._tick(1.0 / 60)
		assert(e.is_queued_for_deletion() and main.kills == had + int(down), "a kill, once: %s" % down)
	clear_sky()
	assert(main._crate("ammo", Vector2(-90, 900)).pos == Vector2(20, main.VIEW.y - 60.0), "its crate lands where the player can get it")
	main.pickups.clear()

	# a hit on the bare hull holds its shield off like one on the shield, whatever the weapon
	for way in ["hit", "blast", "ignite"]:
		e = plane_at(480)
		e._since_hit = 0.0
		for k in 60 * 6:
			if k % 60 == 0:
				match way:
					"hit": assert(range(200).any(func(_i): return e.hit(Vector2(randf_range(-15, 15), randf_range(-30, 30)), 0)), "still there")
					"blast": e.blast(Vector2(e.W, e.H), 1)
					"ignite": e.ignite(Vector2(e.W, e.H), 1, 0.1, 0.0)
			e._shield_tick(1.0 / 60)
		assert(e.shield == 0.0, way + ": no shield while it is hit")
		for k in 60 * 3:
			e._shield_tick(1.0 / 60)
		assert(e.shield > 0.0, way + ": back once it is left alone")
		e._go_down()
		for k in 60 * 3:
			e._shield_tick(1.0 / 60)
		assert(e.shield == 0.0, "but a wreck gets none")
		e.free()
	ships_with_ways()
	more_ways()


## Gemini in a formation: each comes as two ships.
func twins(ships: Array) -> int:
	return ships.filter(func(s): return s[0] == "gemini").size()


## Ships of the wave itself: no jaws, links or wasps.
func wave_ships() -> Array:
	return main.get_tree().get_nodes_in_group("enemies").filter(func(x): return not x.minor)


func tick_all(s: float) -> void:
	for k in ceili(s * 60):
		for x in main.get_tree().get_nodes_in_group("enemies"):
			if not x.is_queued_for_deletion():
				x._tick(1.0 / 60)


func wipe(x: Node, p: int) -> void:
	cut_px(x, range(x.W * x.H).filter(func(i): return x.part[i] == p + 1))


func cut_px(x: Node, px: Array) -> void:
	for i in px:
		x._clear(i % x.W, i / x.W)
	x.resolve()


## Urchin, Hive, Maw and Serpent.
func ships_with_ways() -> void:
	var E := load("res://enemy.gd")
	var ship = main.player
	mend(ship)
	E.mark = Vector2(480, 440)
	E.quarry = ship

	# Urchin: flings the spines on the player's side, slower than a shot; they grow back, a shot-off one doesn't
	var u = main.spawn_enemy("res://enemies/urchin/urchin.json", Vector2(480, 150))
	u.speed = 0.0
	var whole: int = pixels(u)
	var off: Dictionary = u._spines[0]
	cut_px(u, off.px)
	var left: int = pixels(u)
	assert(left < whole, "a spine shot off")
	u._fire_t = 0.3
	u._tick(1.0 / 60)
	assert(u.charge > 0.0 and not u.charge_points().is_empty(), "glows first")
	u._fire_t = 0.0
	u._tick(1.0 / 60)
	assert(main.flying.size() >= 3 and main.flying.size() <= u.FLING, "a volley: %d" % main.flying.size())
	assert(main.flying.all(func(f): return f.d.vel.y > 0.0 and f.d.vel.length() < main.ENEMY_SHOT.speed), "toward the player, slower than a shot")
	assert(main.enemy_bullets.is_empty() and pixels(u) < left, "no shots: pieces of itself")
	u._fire_t = 99.0
	for k in 60 * 7:
		u._tick(1.0 / 60)
	assert(pixels(u) == left, "grown back, all but the lost one: %d of %d" % [pixels(u), left])
	# a spine holes another ship in its way, not its own
	clear_sky()
	u = main.spawn_enemy("res://enemies/urchin/urchin.json", Vector2(480, 120))
	var other := plane_at(480)
	other.position.y = 300
	var o0: int = pixels(other)
	u._fire_t = 0.0
	u._tick(1.0 / 60)
	var u0: int = pixels(u)
	for k in 90:
		for f in main.flying:
			if is_instance_valid(f.d):
				f.d._process(1.0 / 60)
		main._move_flying()
	assert(pixels(other) < o0 and pixels(u) == u0, "holes the ship in its way only")
	clear_sky()

	# Hive: launches a wasp every few seconds, at most OUT_MAX in the air; a full cell blows, an empty one doesn't
	var h = main.spawn_enemy("res://enemies/hive/hive.json", Vector2(480, 150))
	h.speed = 0.0
	h.shield = 0.0
	var tanks := func(): return range(h.skeleton.size()).filter(func(p): return h.explosive[p] > 0)
	assert(tanks.call().size() == 6, "six full cells")
	h._fire_t = 0.0
	h._tick(1.0 / 60)
	assert(h.out.size() == 1 and tanks.call().size() == 5, "one launched")
	assert(not h.falling and h.count[0] > 0, "and nothing blew")
	for k in 60 * 12:
		h._tick(1.0 / 60)
	assert(h.out.size() == h.OUT_MAX, "never more than that")
	assert(h.out.all(func(w): return w.minor and w.shield_max == 0.0), "wasps: no kills, no shields")
	var had: int = main.kills
	h.out[0].destroyed.emit(Vector2.ZERO)
	assert(main.kills == had, "a wasp counts for nothing")
	var full: int = tanks.call()[0]
	var ring: int = h.skeleton[full]
	var blew := []
	h.exploded.connect(func(_p, _r): blew.append(1))
	h.hit(h.centroid[full] + Vector2(0.5, 0.5) - Vector2(h.W, h.H) / 2.0, 1)
	h.resolve()
	assert(blew.size() >= 1 and h.count[ring] < h.total[ring], "a full cell blows")
	clear_sky()

	# Maw: aims first, then burns; turns slowly; the jaws are its own, share its shield and can be shot away
	var m = main.spawn_enemy("res://enemies/maw/maw.json", Vector2(480, 150))
	m.speed = 0.0
	assert(m.jaws.size() == 2 and m.jaws[1].flipped and m.kin != 0 and m.jaws[0].kin == m.kin, "two jaws")
	m.jaws[0].shield_hit(m.jaws[0].position, 10.0)
	assert(is_equal_approx(m.shield, m.shield_max - 10.0), "one shield")
	var at: Vector2 = m.position
	main._separate(1.0 / 60)
	assert(m.position == at, "jaws don't push it")
	m._tick(1.0 / 60)
	assert(m.veiled and m.beam.is_empty(), "shut")
	ship.shield = ship.shield_max
	m._phase_t = 0.0
	m._tick(1.0 / 60)
	main._move_beams(1.0 / 60)
	assert(m.phase == m.AIM and not m.beam.on and ship.shield == ship.shield_max, "only a line at first")
	for k in 60 * 1.3:
		m._tick(1.0 / 60)
		main._move_beams(1.0 / 60)
	assert(m.phase == m.BEAM and m.beam.on and m.gape > 0.9 and not m.veiled, "open, burning")
	assert(ship.shield < ship.shield_max and m.beam.end.y > 380.0, "drains the shield")
	ship.shield = 0.0
	var sp: int = pixels(ship)
	for k in 12:
		m._tick(1.0 / 60)
		main._move_beams(1.0 / 60)
	assert(pixels(ship) < sp, "then burns the hull")
	m._tick(1.0 / 60)
	assert(m.beam.has("end"), "still known where it ends when it is drawn")
	E.mark = Vector2(900, 150)
	var r0: float = m.rotation
	for k in 60:
		m._tick(1.0 / 60)
	assert(absf(m.rotation - r0) > 0.1 and absf(m.rotation - r0) <= m.TURN + 0.01, "turns slowly")
	E.mark = Vector2(480, 440)
	m._phase_t = 0.0
	m.stun = 0.5
	m._tick(1.0 / 60)
	assert(m.beam.is_empty() and m.phase == m.SHUT, "stunned: no beam")
	for k in 60:
		m._tick(1.0 / 60)
		for j in m.jaws:
			j._tick(1.0 / 60)
	assert(m.stun <= 0.0 and m.jaws[0].stun <= 0.0, "and it wears off")
	for j in m.jaws:
		j.shield = 0.0
	m.shield = 0.0
	m.jaws[0].free()
	m.jaws[1].free()
	m._tick(1.0 / 60)
	assert(not m.falling and not m.veiled, "flies on without jaws, the throat bare")
	m.hit(m.centroid[m.explosive.find(12)] + Vector2(0.5, 0.5) - Vector2(m.W, m.H) / 2.0, 1)
	m.resolve()
	m._tick(1.0 / 60)
	assert(m.falling or m.is_queued_for_deletion(), "the throat is its only tank")
	clear_sky()

	# Serpent: the links trail the head at their distance; a lost link splits it, a lost head ends it
	for lost in ["link", "head"]:
		var s = main.spawn_enemy("res://enemies/serpent/serpent.json", Vector2(480, 200))
		var links: Array = main.get_tree().get_nodes_in_group("enemies").filter(func(x): return x.led)
		links.sort_custom(func(a, b): return a.process_priority < b.process_priority)
		assert(links.size() == 6 and wave_ships().size() == 1, "one ship, six links")
		for k in 60 * 6:
			s._tick(1.0 / 60)
			for l in links:
				l._tick(1.0 / 60)
		var chain := [s] + links
		for k in links.size():
			assert(absf(chain[k + 1].position.distance_to(chain[k].position) - links[k].GAP) < 0.1, "no gaps")
			assert(not links[k].falling and links[k].shield == s.shield, "one shield")
		var gone = links[2] if lost == "link" else s
		had = main.kills
		wipe(gone, 0)
		assert(gone.is_queued_for_deletion(), "shot out")
		assert(main.kills == had + int(lost == "head"), "only the head is a kill")
		chain.erase(gone)
		for x in chain:
			x._tick(1.0 / 60)
		if lost == "link":
			assert(not s.falling and not links[1].falling and links[1].led, "the front flies on")
			assert(links[3].diving and links[3].shield == 0.0, "the rear dives")
			var near: float = links[3].position.distance_to(ship.position)
			for k in 20:
				for x in chain:
					x._tick(1.0 / 60)
			assert(links[3].position.distance_to(ship.position) < near and links[5].cut and not links[5].falling, "at the player, tail in tow")
			ship.position = Vector2(900, 20)
			for k in 10:
				for x in chain:
					x._tick(1.0 / 60)
			assert(links[3].falling and links[5].falling and not s.falling, "missed: down it goes")
		else:
			tick_all(0.2)
			assert(links.all(func(l): return l.falling), "without the head all of it falls")
		clear_sky()

	# its easy link hit where the fuel is: that one blows up and goes down in the same frame, the rear dives all the same
	var head = main.spawn_enemy("res://enemies/serpent/serpent.json", Vector2(480, 200))
	var row: Array = main.get_tree().get_nodes_in_group("enemies").filter(func(x): return x.led)
	row.sort_custom(func(a, b): return a.process_priority < b.process_priority)
	ship.position = Vector2(480, 440)
	for x in [head] + row:
		x._process(1.0 / 60)
	var fuel: int = range(row[2].skeleton.size()).filter(func(p): return row[2].explosive[p] > 0)[0]
	row[2].hit(row[2].centroid[fuel] + Vector2(0.5, 0.5) - Vector2(row[2].W, row[2].H) / 2.0)
	for x in [head] + row:
		x._process(1.0 / 60)
	assert(row[2].is_queued_for_deletion() and not head.falling and not row[1].falling, "blown up, the front flies on")
	assert(row[3].diving and row[5].cut and not row[5].falling, "the rear dives")
	clear_sky()

	# lights: a ship's lamps go out as it goes down
	var pl := plane_at(300)
	pl.lamp_power = 1.0
	pl._go_down()
	for k in 30:
		pl._tick(1.0 / 60)
	assert(pl.lamp_power == 0.0, "dark")
	clear_sky()
	assert(main.spawn_enemy("res://enemies/prism/prism.json", Vector2(480, 150)).lights != null, "has lamps")
	clear_sky()
	mend(ship)


## Lancer, Wraith, Lodestone, Facet, Gemini and Colony.
func more_ways() -> void:
	var E := load("res://enemy.gd")
	var ship = main.player
	clear_sky()
	mend(ship)
	E.mark = ship.position
	var gun: Dictionary = main.WEAPONS.Gun

	# Lancer: shows its lane, charges down it past the player, stops above the bottom edge and climbs back
	var l = main.spawn_enemy("res://enemies/lancer/lancer.json", Vector2(400, 150))
	l._phase_t = 0.0
	tick_all(0.7)
	assert(l.phase == l.AIM and not l.lane.is_empty(), "marks a lane")
	assert(l.lane[0].direction_to(l.lane[1]).angle_to(l.position.direction_to(ship.position)) < 0.1, "at the player")
	var way: float = l.rotation
	E.mark = Vector2(100, 440)  # the player steps aside
	tick_all(0.5)
	assert(l.phase == l.CHARGE and is_equal_approx(l.rotation, way), "it doesn't follow")
	tick_all(0.9)
	assert(l.phase == l.CLIMB and l.position.y > 400.0 and l.position.y < 540.0 - 60.0, "overshoots, in sight: %s" % l.position)
	for k in 60 * 8:
		if l.phase != l.HOLD:
			tick_all(1.0 / 60)
	assert(l.phase == l.HOLD and l.position.y < 200.0 and not l.falling, "back in its place")
	E.mark = ship.position
	clear_sky()

	# Wraith: faded while it waits, solid round a burst; what is damaged shows; nothing finds it by itself while it is faded
	var w = main.spawn_enemy("res://enemies/wraith/wraith.json", Vector2(480, 150))
	w.speed = 0.0
	w._fire_t = 5.0
	tick_all(1.0)
	assert(w.unseen and w.fade == 0.0 and main._targets(ship.position, Vector2.UP).is_empty(), "faded: no target")
	assert(w.hit(w.to_local(Vector2(480, 180))), "but it can be hit")
	w._fire_t = 0.7
	tick_all(0.6)
	assert(not w.unseen and main._targets(ship.position, Vector2.UP) == [w] and main.enemy_bullets.is_empty(), "shows before it fires")
	tick_all(0.6)
	assert(main.enemy_bullets.size() == 4 * w.VOLLEYS, "a burst: %d" % main.enemy_bullets.size())
	w._fire_t = 9.0
	tick_all(2.0)
	assert(w.unseen, "gone again")
	clear_sky()

	# Lodestone: a round that would pass it hits; beside one pole less, without poles or for the Railgun straight on. It drags the player
	var m = main.spawn_enemy("res://enemies/lodestone/lodestone.json", Vector2(480, 200))
	m.speed = 0.0
	m.shield = 0.0
	var turned := []
	for poles in [2, 1, 0]:
		m.lode = poles / 2.0
		main.bullets.append({"pos": Vector2(580, 300), "vel": Vector2(0, -760), "energy": 9, "w": gun, "gone": 0.0})
		main._move_bullets(0.1)
		turned.append(580.0 - main.bullets[0].pos.x if not main.bullets.is_empty() else 999.0)
		main.bullets.clear()
	assert(turned[0] > turned[1] and turned[1] > 5.0 and is_zero_approx(turned[2]), "bends rounds: %s" % [turned])
	m.lode = 1.0
	main.bullets.append({"pos": Vector2(580, 300), "vel": Vector2(0, -760), "energy": 9, "w": main.WEAPONS.Railgun, "gone": 0.0})
	main._move_bullets(0.1)
	assert(is_equal_approx(main.bullets[0].pos.x, 580.0), "not the Railgun's")
	main.bullets.clear()
	ship.position = Vector2(480, 380)
	for k in 60:
		main._lure(1.0 / 60)
	assert(ship.lure.y < -10.0 and ship.lure.y >= -main.LURE_SPEED, "drags the player in: %s" % ship.lure)
	wipe(m, m._poles[0])
	m._tick(1.0 / 60)
	assert(m.lode == 0.5 and not m.falling, "half with one pole gone")
	m.free()
	for k in 180:
		main._lure(1.0 / 60)
	assert(ship.lure == Vector2.ZERO, "lets go")
	clear_sky()

	# Facet: rounds and lasers glance off the mirrors, once; from behind and with blasts it breaks
	var c = main.spawn_enemy("res://enemies/facet/facet.json", Vector2(480, 150))
	c.speed = 0.0
	var px0: int = pixels(c)
	main.bullets.append({"pos": Vector2(455, 260), "vel": Vector2(0, -760), "energy": 12, "w": gun, "gone": 0.0})
	main._move_bullets(0.2)
	assert(main.bullets.size() == 1 and main.bullets[0].vel.x < -300.0 and main.bullets[0].energy == 6, "glances off to the side")
	assert(is_equal_approx(main.bullets[0].vel.length(), 760.0) and pixels(c) == px0, "the mirror is whole")
	main.bullets.clear()
	var r: Dictionary = main._ray(main._shootable(), main.WEAPONS.Laser, Vector2(455, 300), Vector2.UP, INF, 6, 0.016)
	assert(r.via.is_finite() and r.dir.x < -0.5 and r.end.x < 100.0 and pixels(c) == px0, "so does a laser")
	main.bullets.append({"pos": Vector2(455, 60), "vel": Vector2(0, 760), "energy": 12, "w": gun, "gone": 0.0})
	main._move_bullets(0.2)
	assert(pixels(c) < px0, "not from behind")
	px0 = pixels(c)
	main.bullets.clear()
	main.bullets.append({"pos": Vector2(455, 260), "vel": Vector2(0, -500), "energy": 1, "w": main.WEAPONS.Rocket, "gone": 0.0})
	main._move_bullets(0.4)
	assert(pixels(c) < px0 - 60, "a rocket breaks it")
	clear_sky()
	ship.shield = 0.0  # a round that glanced off hurts the player too
	var hull0: int = pixels(ship)
	main.bullets.append({"pos": ship.position - Vector2(0, 60), "vel": Vector2(0, 760), "energy": 4, "w": gun, "gone": 0.0})
	main._move_bullets(0.05)
	assert(pixels(ship) == hull0, "its own shots don't")
	main.bullets[0].merge({"pos": ship.position - Vector2(0, 60), "bounced": true}, true)
	main._move_bullets(0.1)
	assert(pixels(ship) < hull0, "a bounced one does")
	clear_sky()
	mend(ship)

	# Gemini: opens out, the wire lights only then, sweeps down and back; it cuts whatever it touches but itself, a shield first
	var g = main.spawn_enemy("res://enemies/gemini/gemini.json", Vector2(480, 120))
	var t = g.twin
	assert(wave_ships().size() == 2 and t.flipped, "two ships")
	g._phase_t = 0.0
	tick_all(0.8)
	assert(g.phase == g.OPEN and not g.wire.is_empty() and not g.live, "sparks first")
	tick_all(1.0)
	assert(g.phase == g.SWEEP and g.live and g.position.distance_to(t.position) > 200.0, "the wire is out")
	assert(g.position.x > 40.0 and t.position.x < 920.0, "a way round it")
	var prey = main.spawn_enemy("res://enemies/kite/kite.json", (g.position + t.position) / 2.0)
	prey.shield = 1.0
	var prey0: int = pixels(prey)
	var g0: int = pixels(g) + pixels(t)
	main._move_wires(0.05)
	assert(pixels(prey) == prey0 and prey.shield == 0.0, "the shield takes it")
	for k in 40:
		main._move_wires(1.0 / 60)
	assert(pixels(prey) < prey0 - 12 and pixels(g) + pixels(t) == g0, "cuts, but not itself")
	prey.free()
	var low := 0.0
	for k in 60 * 12:
		tick_all(1.0 / 60)
		low = maxf(low, g.mid.y)
		if g.phase == g.REST:
			break
	assert(low > 440.0 and g.phase == g.REST and g.mid.y < 300.0, "down and back up: %s" % low)
	tick_all(0.1)
	assert(g.wire.is_empty(), "and the wire is out")
	g.free()
	tick_all(2.0)
	assert(not t.wire.is_empty() and t.live and t.wire[0].distance_to(t.wire[1]) < 100.0, "the other whips the loose end")
	wipe(t, t._spark)
	tick_all(0.1)
	assert(t.wire.is_empty(), "no emitter, no wire")
	clear_sky()

	# Colony: a cell cut off with its nucleus flies on, one without falls; the middle one's death sets the rest free, for one kill
	var kills0: int = main.kills
	var o = main.spawn_enemy("res://enemies/colony/colony.json", Vector2(480, 150))
	wipe(o, o._part_at(int(o.guns[1].x), int(o.guns[1].y)))
	for k in [0, 1]:
		cut_px(o, o.joints[o._cell(k)])
	var cells := func() -> Array: return main.get_tree().get_nodes_in_group("enemies").filter(func(x): return x.minor)
	assert(cells.call().size() == 1 and o.integrity() == 1.0, "only the live one flies: %d" % cells.call().size())
	var bud = cells.call()[0]
	assert(bud.gun_positions().size() == 1 and bud.count.size() == 3 and bud.armor[2] > 0, "with its gun and its armour")
	assert(bud.position.distance_to(o.position) < 60.0, "from where it was")
	tick_all(1.0)
	assert(not bud.falling and bud.position.distance_to(o.position) > 40.0, "off on its own")
	wipe(o, 1)
	assert(o.is_queued_for_deletion() and main.kills == kills0 + 1, "the middle one is dead")
	assert(cells.call().size() == 5, "the others are free: %d" % cells.call().size())
	wipe(bud, 1)
	assert(bud.is_queued_for_deletion() and main.kills == kills0 + 1, "no kill of its own")
	clear_sky()
	main.pickups.clear()
	main.scrap.clear()


func clear_sky() -> void:
	for x in main.get_tree().get_nodes_in_group("enemies"):
		x.free()
	for x in main.get_tree().get_nodes_in_group("debris"):
		x.free()
	for list in [main.bullets, main.enemy_bullets, main.shrapnel, main.wells, main.flying, main.mines, main.strings, main.novas, main.drones]:
		list.clear()
	main.drone_tier = 0
	main.player.position = Vector2(480, 440)
	main.player.rotation = 0.0


## Moves everything the weapons use by s seconds, ships and player standing still.
func run(s: float) -> void:
	for k in ceili(s * 60):
		main._move_bullets(1.0 / 60)
		main._move_shrapnel(1.0 / 60)
		main._move_wells(1.0 / 60)
		main._move_mines(1.0 / 60)
		main._move_novas(1.0 / 60)
		main._crashes_between(1)
		main._separate(1.0 / 60)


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
	assert(main.shrapnel.size() == 32, "bigger burst")
	run(1.0)
	assert(pixels(main.player) == me and main.player.shield == shield0, "own fragments spare the player")
	main._fire(tier("Flak", 1))
	run(0.5)
	assert(main.bullets.size() == 1, "still flying")
	run(0.25)
	assert(main.bullets.is_empty() and main.shrapnel.size() == 20, "bursts at its range in empty sky")
	clear_sky()
	main._go_off({"pos": Vector2(480, 300), "vel": Vector2(0, -320), "energy": 1, "w": tier("Flak", 3), "gone": 0.0})
	assert(main.bullets.size() == 3 and main.shrapnel.is_empty(), "cluster splits first")
	run(0.3)
	assert(main.shrapnel.size() == 48, "then bursts three times")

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
	main.bullets.clear()
	var second: Dictionary = main.slots[main.SECONDARY]
	var had := second.duplicate()
	second.merge({"weapon": "Railgun", "tier": 1, "charge": 1.0}, true)
	main.cleared = true  # the boss falls with the button held
	main._process(0.0)
	assert(main.bullets.is_empty() and second.charge == 0.0, "no fight: letting go fires nothing")
	main.cleared = false
	second.merge(had, true)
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
	main.player.position = Vector2(480, 520)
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
	e.shoot.connect(func(_p, _d): shots[0] += 1)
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

	# ships being pulled ram each other; the boss stays put; others are still kept apart
	clear_sky()
	var a = plane_at(400)
	var b = plane_at(560)
	for k in 90:
		main._pull(a, Vector2(480, 150), 110.0, 1.0 / 60)
		main._pull(b, Vector2(480, 150), 110.0, 1.0 / 60)
		main._crashes_between(1)
		main._separate(1.0 / 60)
	assert(pixels(a) < full and pixels(b) < full, "both ground down")
	a.shield = 40.0
	b.shield = 40.0
	main._crashes_between(6)
	assert(a.shield < 40.0 and b.shield < 40.0, "shields take it first")
	var gap: float = a.position.distance_to(b.position)
	a.pulled = 0.5
	b.pulled = 0.5
	main._separate(1.0 / 60)
	assert(a.position.distance_to(b.position) - gap <= 4.01, "let go: they drift apart, no jump")
	a.hover_y = 150.0
	var still: Vector2 = a.position
	main._pull(a, Vector2(900, 150), 110.0, 1.0)
	assert(a.position == still, "the boss is too heavy")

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


## Broadside, Tailgun, Mines, Nova and Drones: every tier on hull, then a shield and a plate.
func _rear_weapons() -> void:
	seed(12)
	var ship = main.player
	var keep: PackedByteArray = ship.part.duplicate()
	var slot := func(w: String, t: int) -> Dictionary: return {"weapon": w, "tier": t, "cooldown": 0.0}

	# broadside: out of both flanks at once; lose a wing, lose that side; nothing fires ahead
	for t in [1, 2, 3]:
		clear_sky()
		ship.position = Vector2(480, 150)
		var l = plane_at(330)
		var r = plane_at(630)
		var ahead = main.spawn_enemy(PLANE, Vector2(480, 20))
		ahead.shield = 0.0
		var full := pixels(l)
		main._fire(tier("Gun", 1))
		main.bullets.clear()
		assert(main._trigger(slot.call("Broadside", t), 0.0), "fires")
		assert(main.bullets.size() == [2, 6, 10][t - 1], "shells per side")
		run(0.5)
		assert(pixels(l) < full and pixels(r) < full and pixels(ahead) == full, "both flanks, not ahead (%d)" % t)
	clear_sky()
	for i in ship.W * ship.H:
		if i % ship.W < 8:
			ship.part[i] = 0
	main._fire_sides(tier("Broadside", 2))
	assert(main.bullets.size() == 3 and main.bullets.all(func(b): return b.vel.x > 0), "left wing gun gone: right side only")
	for i in ship.W * ship.H:
		if i % ship.W > 55:
			ship.part[i] = 0
	main.heat = 0.0
	main.overheated = false
	assert(not main._trigger(slot.call("Broadside", 1), 0.0), "no wing guns: nothing, though the nose gun works")
	ship.part = keep.duplicate()

	# tailgun: straight back; turrets aim inside their arc; two barrels take two ships; heat builds per shot
	clear_sky()
	ship.position = Vector2(480, 60)
	var e = plane_at(480)
	e.position.y = 300
	main._fire_tail(tier("Tailgun", 1))
	assert(main.bullets.size() == 1 and main.bullets[0].vel.y > 0 and absf(main.bullets[0].vel.x) < 0.01, "straight back")
	var whole := pixels(e)
	run(0.5)
	assert(pixels(e) < whole, "holes the ship behind")
	e.position = Vector2(680, 300)
	var f = plane_at(250)
	f.position.y = 300
	for t in [1, 2, 3]:
		main.bullets.clear()
		main._fire_tail(tier("Tailgun", t))
		assert(main.bullets.size() == [1, 1, 2][t - 1], "barrels")
		assert((absf(main.bullets[0].vel.x) > 50) == (t > 1), "turrets aim")
	assert(main.bullets[0].vel.x * main.bullets[1].vel.x < 0, "two targets")
	ship.position.y = 260  # both ships now lie outside 60 degrees, inside 100
	main.bullets.clear()
	main._fire_tail(tier("Tailgun", 2))
	main._fire_tail(tier("Tailgun", 3))
	assert(absf(main.bullets[0].vel.x) < 0.01 and absf(main.bullets[1].vel.x) > 50, "arc limits")
	main.heat = 0.0
	main.overheated = false
	var tg: Dictionary = slot.call("Tailgun", 1)
	var secs := 0.0
	while not main.overheated and secs < 10.0:
		main.heating = false
		main._trigger(tg, 1.0 / 60)
		assert(main.heating or main.overheated, "never cools between shots")
		tg.cooldown -= 1.0 / 60
		secs += 1.0 / 60
	assert(absf(secs - main.WEAPONS.Tailgun.heat_time) < 0.6, "overheats after heat_time")
	main.heat = 0.0
	main.overheated = false
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			ship.part[int(ship.tail.y + dy) * ship.W + int(ship.tail.x + dx)] = 0
	assert(ship.tail_position().is_empty() and ship.gun_positions().size() == 3, "the tail muzzle dies like a gun, but isn't one")
	for wn in ["Tailgun", "Mines"]:
		main.ammo.Mines = 3
		assert(not main._trigger(slot.call(wn, 1), 0.0), "no tail, no " + wn)
	ship.part = keep.duplicate()

	# mines: arm first, then blow near a ship; a string for one round; a limpet latches on; never the player
	clear_sky()
	var ms: Dictionary = slot.call("Mines", 2)
	assert(main._trigger(ms, 0.0) and main.ammo.Mines == 2, "one round")
	ms.cooldown = 0.0
	assert(not main._trigger(ms, 0.0), "held: one per pull")
	main._release(ms)
	run(1.5)
	assert(main.mines.size() == 4 and main.strings.is_empty(), "a string of four")
	assert(pixels(ship) == Array(keep).filter(func(p): return p != 0).size() and main.mines.size() == 4, "the player is safe beside them")
	assert(main._trigger(ms, 0.0), "and again after letting go")
	main.ammo.erase("Mines")
	for t in [1, 2, 3]:
		clear_sky()
		e = plane_at(480)
		whole = pixels(e)
		ship.position = Vector2(480, 150 + e.H / 2.0 + (-22 if t < 3 else 40))
		main._fire_mines(tier("Mines", t))
		run(0.3)
		assert(pixels(e) == whole and not main.mines.is_empty(), "not armed yet")
		run(3.0)
		assert(pixels(e) < whole - 100 and main.mines.size() < [1, 4, 1][t - 1], "blown (%d)" % t)
	clear_sky()
	e = plane_at(480)
	ship.position = Vector2(480, 150 + e.H / 2.0 + 40)
	main._fire_mines(tier("Mines", 3))
	run(1.5)
	var on: Array = main.mines.filter(func(m): return m.ship == e)
	assert(on.size() >= 2, "latched on")
	e.position.x += 50
	var was: Vector2 = on[0].pos
	run(1.0 / 60)
	assert(on[0].pos.x > was.x + 40, "rides along")
	e.free()
	run(0.1)
	assert(main.mines.size() == 4 and main.mines.all(func(m): return m.ship == null), "loose again once the ship is gone")
	clear_sky()
	e = plane_at(480)
	e.shield = e.shield_max
	whole = pixels(e)
	main.mines = [{"pos": Vector2(480, 150 + e.H / 2.0 + 5), "t": 0.0, "w": tier("Mines", 1), "ship": null, "at": Vector2.ZERO}]
	run(0.05)
	assert(main.mines.is_empty() and e.shield <= 0.0 and pixels(e) == whole, "a shield eats the blast")
	clear_sky()
	var pl := plated(480)
	var hp0: int = pl[0].hp[pl[2]]
	main.mines = [{"pos": pl[1] + Vector2(0, 6), "t": 0.0, "w": tier("Mines", 1), "ship": null, "at": Vector2.ZERO}]
	run(0.05)
	assert(pl[0].part[pl[2]] == 0 or pl[0].hp[pl[2]] < hp0, "wears plates")

	# nova: paid in rounds; strips what is in reach; throws ships; turns shots back
	clear_sky()
	ship.shield = 100.0
	main.ammo.Nova = 1
	assert(main._trigger(slot.call("Nova", 1), 0.0) and ship.shield == 100.0 and main.ammo.Nova == 0, "costs a round, no shield")
	assert(not main._trigger(slot.call("Nova", 1), 0.0), "none left")
	main.ammo.erase("Nova")
	for t in [1, 2, 3]:
		clear_sky()
		e = plane_at(480)
		f = main.spawn_enemy(PLANE, Vector2(480, 480))
		f.speed = 0
		f.shield = f.shield_max
		var out_of_reach = plane_at(800)
		whole = pixels(e)
		ship.position = Vector2(480, 150 + e.H / 2.0 + 50)
		f.position.y = ship.position.y + f.H / 2.0 + 55
		var y0: float = e.position.y
		main.enemy_bullets = [{"pos": ship.position + Vector2(40, 0), "vel": Vector2(-240, 0), "energy": 3}]
		main._fire_nova(tier("Nova", t))
		run(0.7)
		assert(pixels(e) < whole and pixels(e) > whole * 0.6 and pixels(out_of_reach) == whole, "shallow, in reach only (%d)" % t)
		assert(f.shield == 0.0 and pixels(f) == whole, "a shield takes it")
		assert((e.position.y < y0 - 30) == (t > 1), "thrown outward")
		assert((main.enemy_bullets[0].energy == 0) == (t == 3) and main.novas.is_empty(), "only tier 3 reflects")
	assert(tier("Nova", 3).reflect and main.bullets.all(func(b): return b.vel.x > 0), "back where it came from")
	clear_sky()
	e = plane_at(480)
	e.hover_y = 150.0
	ship.position = Vector2(480, 150 + e.H / 2.0 + 50)
	main._fire_nova(tier("Nova", 2))
	run(0.7)
	assert(e.position == Vector2(480, 150), "the boss isn't thrown")
	clear_sky()
	pl = plated(480)
	for i in pl[0].W * pl[0].H:
		if pl[0].part[i] != 0 and pl[0].armor[pl[0].part[i] - 1] == 0:  # nothing but the plates in its way
			pl[0]._clear(i % pl[0].W, i / pl[0].W)
	whole = pixels(pl[0])
	var sound: int = Array(pl[0].hp).reduce(func(a, b): return a + b)
	ship.position = pl[1] + Vector2(0, 40)
	main._fire_nova(tier("Nova", 1))
	run(0.7)
	assert(pixels(pl[0]) == whole and Array(pl[0].hp).reduce(func(a, b): return a + b) < sound, "plates hold, but wear")
	clear_sky()
	e = plane_at(480)
	whole = pixels(e)
	ship.position = Vector2(480, 150 + e.H / 2.0 + 20)
	main._fire_nova(tier("Nova", 1))
	var bites := []  # px it takes per frame
	for k in 40:
		var before := pixels(e)
		main._move_novas(1.0 / 60)
		bites.append(before - pixels(e))
	assert(bites.filter(func(n): return n > 0).size() > 8 and bites.max() < (whole - pixels(e)) * 0.4, "bit by bit, as the ring passes over it: %s" % [bites])

	# drones: shoot on their own, get shot down and rebuilt, block from tier 2, hunt at tier 3, go when swapped
	var sec: Dictionary = main.slots[main.SECONDARY]
	var old := sec.duplicate()
	sec.weapon = "Drones"
	for t in [1, 2, 3]:
		clear_sky()
		ship.position = Vector2(480, 300)
		sec.tier = t
		e = plane_at(480)
		whole = pixels(e)
		for k in 90:
			main._move_drones(1.0 / 60)
			main._move_bullets(1.0 / 60)
		assert(main.drones.size() == t and pixels(e) < whole, "%d drones at work" % t)
		var d: Dictionary = main.drones[0]
		main.enemy_bullets = [{"pos": d.pos - Vector2(0, 12), "vel": Vector2(0, 240), "energy": 3}]
		main._move_enemy_bullets(0.1)
		assert(d.hits == 1 and main.enemy_bullets.is_empty() == (t > 1), "hurt once; blocks from tier 2")
		main.enemy_bullets = [{"pos": d.pos - Vector2(0, 12), "vel": Vector2(0, 240), "energy": 3}]
		main._move_enemy_bullets(0.1)
		assert(main.drones.size() == t - 1, "shot down")
		main.enemy_bullets.clear()
		main._move_drones(5.9)
		assert(main.drones.size() == t - 1, "not yet")
		main._move_drones(0.2)
		assert(main.drones.size() == t, "rebuilt after 6 s")
	clear_sky()
	main._move_drones(0.0)
	for x in [200, 480, 760]:
		plane_at(x)
	main._fire_drones(tier("Drones", 3))
	for k in 60:
		main._move_drones(1.0 / 60)
	var prey := {}
	for d in main.drones:
		prey[d.prey] = true
		assert(d.pos.distance_to(d.prey.position) < 100, "circles its ship")
	assert(prey.size() == 3, "a ship each")
	clear_sky()
	main._move_drones(1.0 / 60)
	main._fire_drones(tier("Drones", 3))
	sec.merge(old, true)
	main._move_drones(0.1)
	assert(main.drones.is_empty(), "gone with the weapon")

	# HUD readouts exist for every weapon and tier
	for wn in main.WEAPONS:
		for t in [1, 2, 3]:
			if main.WEAPONS[wn].has("ammo_max"):
				main.ammo[wn] = main.ammo.get(wn, 1)
			var ro: Array = main._readout(tier(wn, t), {"weapon": wn, "tier": t, "cooldown": 0.0})
			assert(ro.is_empty() or (ro[0] >= 0.0 and ro[0] <= 1.0 and main.UI.text_width(ro[1]) <= 76), wn)
			main._spent(tier(wn, t))
	for n in main.ammo.keys():
		if not main.slots.any(func(sl): return sl.weapon == n):
			main.ammo.erase(n)
	ship.shield = ship.SHIELD_MAX
	clear_sky()


## A shield bearer's links: a fed ship's shield takes more, until the emitter is lost.
func _field() -> void:
	clear_sky()
	var lan = main.spawn_enemy("res://enemies/lantern/lantern.json", Vector2(480, 200))
	var pal = main.spawn_enemy(PLANE, Vector2(590, 200))
	for e in [lan, pal]:
		e.speed = 0
	var tick := func(dt: float):
		lan._tick(1.0 / 60)
		pal._tick(dt)
	var fire := func(n: int):  # n gun rounds up into the plane; did its hull lose pixels?
		var whole := pixels(pal)
		for i in n:
			main.bullets.append({"pos": Vector2(590, 480), "vel": Vector2(0, -600), "energy": 12, "w": main.WEAPONS.Gun, "gone": 0.0})
			for k in 40:
				main._move_bullets(1.0 / 60)
		return pixels(pal) < whole
	tick.call(1.0 / 60)
	assert(lan.links == [pal] and pal.shield_max > pal.SHIELD, "linked")
	pal.shield = pal.shield_max
	var n := int(pal.SHIELD / main.WEAPONS.Gun.shield) + 5  # more than its own shield takes, less than a fed one
	assert(not fire.call(n) and pal.shield > 0.0, "a fed shield holds")
	for i in lan.joints[lan.emitter]:
		lan._clear(i % lan.W, i / lan.W)
	lan.resolve()
	tick.call(0.3)
	pal.shield = pal.shield_max
	assert(lan.links.is_empty() and pal.shield_max == pal.SHIELD and fire.call(n), "emitter gone: its own shield breaks")

	# containers: ammo outside, a weapon or a tier in the middle
	main.pickups.clear()
	main._on_unloaded("ammo", Vector2(200, 200))
	main._on_unloaded("prize", Vector2(300, 200))
	assert(main.pickups[0].kind == "ammo" and main.pickups[1].kind in ["weapon", "tier"], "crates")
	main.pickups.clear()
	clear_sky()


## Every ship of the formations is read while the sky is still empty: after that none has to be read in the middle of a fight.
func _read_ahead() -> void:
	clear_sky()
	var Body: Object = load("res://destructible.gd")
	Body._loaded.clear()
	main._read_ships()
	var known: int = Body._loaded.size()
	assert(known > main.ENEMY_TYPES.size(), "with what comes along with them")
	for k in 5:  # some come in two mirrored forms
		for path in main.ENEMY_TYPES:
			main.spawn_enemy(path, Vector2(480, 200))
			clear_sky()
	assert(Body._loaded.size() == known, "nothing left to read")


## The same at any frame rate: how fast weapons fire, what a touch grinds away, how ships glide.
func _frame_rates() -> void:
	clear_sky()
	var ammo0: Dictionary = main.ammo.duplicate()
	for wn in main.WEAPONS:
		var w := tier(wn, 1)
		if not w.has("rate") or w.has("tap"):
			continue
		for fps in [30, 60, 100, 144]:
			var slot := {"weapon": wn, "tier": 1, "cooldown": 0.0}
			var shots := 0
			for k in fps * 5:
				main.ammo[wn] = w.get("ammo_max", 0)
				main.heat = 0.0
				main.overheated = false
				slot.cooldown -= 1.0 / fps
				shots += int(main._trigger(slot, 1.0 / fps))
			main.bullets.clear()
			assert(absf(shots / 5.0 - w.rate) < 0.3, "%s at %d fps: %.1f shots a second" % [wn, fps, shots / 5.0])
	main.ammo = ammo0
	main.heat = 0.0
	main.overheated = false

	# a refit's salvo, and the drones
	var e = plane_at(480)
	var sec: Dictionary = main.slots[main.SECONDARY]
	var old := sec.duplicate()
	sec.merge({"weapon": "Drones", "tier": 1}, true)
	main.player.position = Vector2(480, 300)
	var salvo := []
	var volley := []
	for fps in [30, 144]:
		e._rounds = 6
		e._round_t = 0.0
		var k := 0
		while e._rounds > 0:
			k += 1
			e._repeat(1.0 / fps)
		salvo.append(float(k) / fps)
		main.drones.clear()
		main.drone_tier = 0  # a new one, not in 6 s
		main._move_drones(0.001)
		main.bullets.clear()
		for i in fps * 3:
			main._move_drones(1.0 / fps)
		volley.append(main.bullets.size())
	assert(absf(salvo[0] - salvo[1]) < 0.04, "six rounds in %s s" % [salvo])
	assert(volley[0] > 5 and absi(volley[0] - volley[1]) <= 1, "a drone's shots in 3 s: %s" % [volley])
	sec.merge(old, true)
	clear_sky()

	# two hulls pressed together: as many hits a second, on pixels that hold out here to be counted
	var worn := []
	var hp0: PackedByteArray = main.player.hp.duplicate()
	for fps in [30, 60, 144]:
		e = plane_at(480)
		e.hp.fill(250)
		main.player.position = e.position + Vector2(0, 30)
		main.player.shield = 0.0
		main.player.hp.fill(250)
		main._touch_t = 0.0
		for k in fps:
			main._touch(1.0 / fps)
		worn.append(Array(e.hp).reduce(func(a, b): return a - b, 250 * e.hp.size()))
		e.free()
	assert(worn[1] > 60 * 100 and worn.all(func(n): return absf(n - worn[1]) < worn[1] * 0.04), "hits in a second: %s" % [worn])
	main._touch_t = 0.0
	main._touch(5.0)
	assert(main._touch_t < main.TOUCH, "a long hitch counts for little")
	main.player.hp = hp0
	main.player.shield = main.player.SHIELD_MAX

	# part of the way a frame: two short frames take a ship as far as a long one
	var E := load("res://enemy.gd")
	assert(is_equal_approx(E.eased(0.05, 1.0 / 60), 0.05), "at 60 as it is written")
	assert(is_equal_approx(1.0 - pow(1.0 - E.eased(0.05, 1.0 / 120), 2.0), 0.05), "half of it at 120")
	clear_sky()


## Stages: each one's background, ground and rules; asteroids; the way from one stage to the next.
func _stages() -> void:
	clear_sky()
	var St = main.Stages
	assert(St.ORDER.size() == 8 and St.ORDER[0] == "OCEAN" and St.after(St.ORDER[-1]) == "", "eight stages, then the end")
	for s in St.ORDER:
		var r: Dictionary = St.rules(s)
		assert(St.STAGES[s].keys().all(func(key): return St.BASE.has(key) or key == "shader"), s + ": no rule the base lacks")
		main._enter(s)
		assert(main.level == s and main.stage == s and St.now == main.rules and main.scroll == 0.0, s)
		assert(main.ground.material.shader.resource_path == r.shader, s + ": its background")
		assert(main.player.away == false, s + ": the ship back")
		for y in range(0, 4000, 97):
			for x in range(0, 960, 61):
				var k: String = main.terrain.kind_w(Vector2(x, y))
				assert(k in ["water", "sand", "land", "woods", "road"], s + ": " + k)
				if s == "OCEAN":
					assert(k == "water", "the ocean is all water")
				if s == "ALIEN WASTES":
					assert(k in ["sand", "land"], "the wastes: sand or crust")
				if r.ground != "" and not r.buildings:
					assert(main.terrain.site(Vector2(x, y)) == 0, s + ": no buildings")
	main._enter("ALIEN CITY")
	var sites := {}
	for y in range(0, 3000, 7):
		for x in range(0, 960, 7):
			sites[main.terrain.site(Vector2(x, y))] = true
	assert(sites.has(4) and sites.has(5), "the alien city: towers and domes beside the streets")

	# debris: drifts off in space, burns up high in the air
	main._enter("SPACE")
	var img := Image.create(6, 6, false, Image.FORMAT_RGBA8)
	img.fill(Color.GRAY)
	var d = main._add_debris(img, Vector2(480, 300), Vector2(100, 0), 0.0)
	for k in 60:
		d._process(1.0 / 60)
	assert(d.fallen() < 1.0 and d.position.x > 570.0 and not d.is_queued_for_deletion(), "space: no fall, no drag")
	for k in 600:
		d._process(1.0 / 60)
	assert(d.is_queued_for_deletion(), "gone once off the screen")
	var normal := root.content_scale_size
	root.content_scale_size = Vector2i(1400, 540)  # a wider window shows more of the field
	d = main._add_debris(img, Vector2(1300, 300), Vector2(10, 0), 0.0)
	d._process(1.0 / 60)
	assert(not d.is_queued_for_deletion(), "still on it")
	root.content_scale_size = normal
	d._process(1.0 / 60)
	assert(d.is_queued_for_deletion(), "off it")
	# very many of them: from then on specks just vanish
	clear_sky()
	var speck := Image.create(2, 2, false, Image.FORMAT_RGBA8)
	speck.fill(Color.GRAY)
	for i in main.MAX_DEBRIS + 9:
		main._on_debris(speck, Vector2(480, 300), Vector2.ZERO, 0.0)
	var pieces := func() -> int: return main.get_tree().get_node_count_in_group("debris")
	assert(pieces.call() == main.MAX_DEBRIS, "so many and no more")
	main._on_debris(img, Vector2(480, 300), Vector2.ZERO, 0.0)
	assert(pieces.call() == main.MAX_DEBRIS + 1, "a real piece always drifts off")
	clear_sky()
	main._enter("EDGE OF SPACE")
	d = main._add_debris(img, Vector2(480, 300), Vector2.ZERO, 0.0)
	for k in 60:
		d._process(1.0 / 60)
	assert(d.modulate.b < 0.9, "burning up: orange")
	for k in 120:
		if not d.is_queued_for_deletion():
			d._process(1.0 / 60)
	assert(d.is_queued_for_deletion() and d.modulate.a < 0.1, "burnt out before it lands")

	# no air in space: the flamer won't light, and no crate brings one
	main._enter("SPACE")
	main.ammo["Flamer"] = 50.0
	assert(not main._trigger({"weapon": "Flamer", "tier": 1, "cooldown": 0.0}, 0.1), "no flame in space")
	for i in 40:
		assert(main._weapon_case(["Flamer", "Gun"], Vector2.ZERO).weapon == "Gun", "no flamer crate in space")
	main._enter("EDGE OF SPACE")
	assert(main._trigger({"weapon": "Flamer", "tier": 1, "cooldown": 0.0}, 0.1), "it burns where there is air")
	main.ammo.erase("Flamer")
	clear_sky()

	# asteroids: cover that splits as it is shot away, and grinds what it touches
	main._enter("SPACE")
	seed(13)
	var rock = main.add_rock(main.Rock.image(24.0), Vector2(480, 200))
	assert(rock in main._shootable() and rock.hull == rock.TOUGH, "shootable, tougher than hull")
	var whole: int = rock.count[0]
	main._impact([rock], Vector2(480.5, 200.5), main.WEAPONS.Rocket)
	assert(rock.count[0] < whole, "a rocket takes pixels off it")
	for i in 6:
		if not is_instance_valid(rock) or rock.is_queued_for_deletion():
			break
		main._impact([rock], rock.position + Vector2(randf_range(-8, 8), randf_range(-8, 8)), main.WEAPONS.Rocket)
		rock._tick(1.0 / 60)
	var rocks: Array = main.get_tree().get_nodes_in_group("rocks").filter(func(x): return not x.is_queued_for_deletion())
	assert(rock.is_queued_for_deletion() and rocks.size() >= 1, "worn down, it splits into smaller rocks")
	for x in rocks:
		var n := 0
		for c in x.count:
			n += c
		assert(n >= main.Rock.MIN_PX * 0.5, "no specks as rocks")
	var dust = main.add_rock(main.Rock.image(9.0), Vector2(480, 200))
	for i in dust.W * dust.H:
		dust._clear(i % dust.W, i / dust.W)
	dust._tick(1.0 / 60)
	assert(dust.is_queued_for_deletion(), "wiped out whole: nothing left to split, and none to fly on unseen")
	var big = main.add_rock(main.Rock.image(20.0), main.player.position + Vector2(12, -6))
	var ship_px := pixels(main.player)
	main.player.shield = 0.0
	for k in 30:
		main._move_rocks(1)
	assert(pixels(main.player) < ship_px and big.velocity != Vector2.ZERO, "a rock on the ship grinds it, and is nudged off")
	mend(main.player)
	# bolt, well, mine and ring bite into them like shots and blasts do
	for wn in ["Arc", "Gravity", "Mines", "Nova", "Flak"]:
		for r in main.get_tree().get_nodes_in_group("rocks"):
			r.free()
		clear_sky()
		main.player.position = Vector2(480, 300)
		rock = main.add_rock(main.Rock.image(24.0), Vector2(480, 362 if wn == "Mines" else 210))  # the mine drops at 330
		whole = pixels(rock)
		main.call(main.WEAPONS[wn].fire, tier(wn, 1), 0.1)
		run(4.0)
		assert(rock.is_queued_for_deletion() or pixels(rock) < whole, wn + " takes pixels off an asteroid")
		assert(wn != "Gravity" or rock.position.y != 210.0, "and a well moves it")
	# the bolt looks for a ship first, and an asteroid in its way takes it
	for between in [false, true]:
		for r in main.get_tree().get_nodes_in_group("rocks"):
			r.free()
		clear_sky()
		main.player.position = Vector2(480, 300)
		var prey = plane_at(480)
		rock = main.add_rock(main.Rock.image(12.0), Vector2(480, 235) if between else Vector2(560, 290))
		whole = pixels(rock)
		var hull := pixels(prey)
		main._fire_arc(tier("Arc", 1), 0.2)
		assert((pixels(rock) < whole) == between and (pixels(prey) < hull) == not between and (prey.stun > 0.0) == not between, "rock in between: %s" % between)
	for r in main.get_tree().get_nodes_in_group("rocks"):
		r.free()
	clear_sky()

	# a stage won: the reward, then off the top, a scene of the story and the next stage. The ship stays as it is: what it
	# lost stays lost, only the repair it took goes on
	main._enter("EARTH")
	main.story.steps.clear()  # the first scene is still on
	main.cleared = true
	main._cleared_t = 0.0
	for i in main.player.joints[1]:
		main.player._clear(i % main.player.W, i / main.player.W)
	main.player.resolve()
	var lost: int = main.player.missing()
	assert(lost > 150, "a wing gone")
	main.player.repair(100)
	main.player.shield = 5.0
	main.slots[1].tier = 2
	main._update_powers(0.0)
	main.player.shield = 0.0
	ship_px = pixels(main.player)
	main.player.hit(Vector2.ZERO, 3)
	main.player.blast(Vector2(0, 10), 12)
	assert(pixels(main.player) == ship_px, "nothing still in the air takes that back")
	main._leave(1.0 / 60)
	assert(main.player.away and not main._fighting(), "flies off, out of the player's hands")
	for k in 300:
		main.player._tick(1.0 / 60)
		main._leave(1.0 / 60)
		if main.story.busy():
			break
	assert(main.story.busy() and main.level == "EARTH" and not main.cleared, "off the top: the story goes on")
	assert(main.stage == "CLOUDS" and not main.picked(), "a restart begins with the next stage from here on")
	while main.story.busy():
		main.story._next()
	assert(main.level == "CLOUDS" and main.player.position.y > 400.0 and not main.player.away, "the next stage, the ship at the bottom")
	main._update_powers(0.0)
	assert(not main.player.invulnerable, "and as easy to hit as ever")
	assert(main.player.missing() == lost - 100 and main.player.heal == 0, "no repair but the one it was given")
	assert(main.player.shield == main.player.SHIELD_MAX and main.slots[1].tier == 2, "the shield full, the weapons as they were")
	mend(main.player)
	main.slots[1].tier = 1

	# pause menu: the STAGE row picks where a restart begins
	var menu = main.get_children().filter(func(ch): return ch.has_method("_step_stage"))[0]
	menu._step_stage(1)
	assert(main.stage == "EDGE OF SPACE", "next stage")
	menu._step_stage(-2)
	assert(main.stage == "EARTH", "and back")
	for k in St.ORDER.size():
		menu._step_stage(1)
	assert(main.stage == "EARTH", "wraps around")

	main._enter("EARTH")  # the rest is about the Earth
	main.player.set_process(true)
	clear_sky()


## The story: every scene can be shown, and plays line by line, each until a click.
func _story() -> void:
	var st = main.story
	var St = main.Stages
	for turn in [1, 2, 3, 9]:
		for s in St.ORDER:
			var scene: Dictionary = st.Lines.scene(s, turn)
			assert(not scene.is_empty(), "a scene leads to %s in loop %d" % [s, turn])
			for picture in scene:
				assert(ResourceLoader.exists("res://story/%s.gdshader" % picture), "a picture: " + picture)
				for line in scene[picture]:
					assert(st.Lines.CAST.has(line[0]) and st._faces[line[0]] != null, "somebody says it")
					assert(line.size() < 3 or line[2] in ["static", "light"], "an end story.gd knows")
					for text in [line[1]] if line[1] is String else line[1].values():
						assert(st.UI.speech_lines(text, st.WIDE).size() <= 3, "fits the box: " + text)
						for ch in text:
							assert(st.UI.SMALL.has(ch) or st.UI.GLYPHS.has(ch), "a letter for '%s'" % ch)
	var line := ["WREN", {"whole": "a", "hurt": "b", "torn": "c"}]
	assert(st.Lines.words(line, 0.0) == "a" and st.Lines.words(line, 0.2) == "b" and st.Lines.words(line, 0.6) == "c", "said by the state of the ship")
	assert(st.UI.speech_lines("one two three four", 60) == PackedStringArray(["one two", "three four"]), "rows of about the same length")

	# the program starts: the title, the first scene, the card of the stage. Again on the same stage: only the card
	st.told = ""
	st.begin("OCEAN", 1)
	assert(st.busy() and st.steps[0].has("title") and st._pictures.shown == "night", "the title over the first picture")
	assert(st.steps.filter(func(x): return x.has("line")).size() == st.Lines.scene("OCEAN", 1).night.size(), "every line of it")
	while not st.steps[0].has("card"):
		st._next()
	assert(st.told == "OCEAN 1", "then the card")
	st._process(st.CARD)
	st._process(st.FADE)
	assert(not st.busy() and not st._screen.visible, "and from there into the game, by itself")
	st.begin("OCEAN", 1)
	assert(st.steps[0].has("card"), "the same stage again after a defeat: only its card")
	st.begin("CLOUDS", 1)
	assert(st.steps[0].show == "town" and not st.steps[0].has("title"), "another one picked in the menu: the scene that leads there, no title")

	# only a click goes on to the next line, and not one meant for the line before; the wheel and the keys don't
	var click := func(button: int) -> void:
		var ev := InputEventMouseButton.new()
		ev.button_index = button
		ev.pressed = true
		st._unhandled_input(ev)
	var key := func(code: int) -> void:
		var ev := InputEventKey.new()
		ev.physical_keycode = code
		ev.pressed = true
		st._unhandled_input(ev)
	st._process(st.FADE)
	assert(st.steps[0].has("line"), "the picture is there: the first line")
	var said: Dictionary = st.steps[0]
	click.call(MOUSE_BUTTON_LEFT)
	assert(is_same(st.steps[0], said), "too soon")
	st._process(st.DEAF + 0.1)
	click.call(MOUSE_BUTTON_WHEEL_UP)
	for k in [KEY_A, KEY_D, KEY_E, KEY_SPACE, KEY_ENTER, KEY_ESCAPE]:
		key.call(k)
	assert(is_same(st.steps[0], said) and st._typed > 5 and st._typed < said.line[1].length(), "still being typed")
	main.get_tree().paused = true
	assert(not st.can_process(), "nothing goes on behind the pause menu, and its clicks and keys don't count here")
	main.get_tree().paused = false
	assert(st.can_process(), "Esc again: it does")
	click.call(MOUSE_BUTTON_LEFT)
	assert(not is_same(st.steps[0], said) and st.steps[0].has("line"), "a click: the next line")
	said = st.steps[0]
	st._process(said.typing + 0.01)
	assert(st._typed == said.line[1].length() and is_same(st.steps[0], said), "typed")
	for k in 10:
		st._process(60.0)
	assert(is_same(st.steps[0], said) and st._pictures.visible, "and there it stays, however long it takes")
	click.call(MOUSE_BUTTON_RIGHT)
	assert(not is_same(st.steps[0], said), "until a click")

	# the radio breaks up for a moment, but leaves the line to be read
	st.begin("ALIEN DESCENT", 1)
	while not (st.steps[0].has("line") and st.steps[0].line[2] == "static"):
		st._next()
	st._process(st.steps[0].typing)
	assert(st._glitch < 0.1, "clear while it is typed")
	st._process(st.BREAK)
	assert(st._glitch == 1.0, "nothing but noise")
	for k in 120:
		st._process(1.0 / 60)
	assert(is_equal_approx(st._glitch, st.CRACKLE), "a crackle is left")
	st.steps.clear()

	# the last stage won: the day begins again, a loop further, and the ship goes along as it is
	main._enter("ALIEN CITY")
	for i in main.player.joints[1]:
		main.player._clear(i % main.player.W, i / main.player.W)
	main.player.resolve()
	var lost: int = main.player.missing()
	main.slots[0].tier = 3
	main.cleared = true
	main.player.away = true
	main.player.position.y = -200.0
	main._leave(1.0 / 60)
	assert(st.busy() and main.Loops.now.loop == 1 and main.level == "ALIEN CITY", "the outro first")
	assert(st.steps.any(func(x): return x.show == "heart") and st.steps.any(func(x): return x.get("white", false)), "the heart breaks, and all goes white")
	while st.busy():
		st._next()
	assert(main.loop == 2 and main.level == "OCEAN" and main.Loops.now.loop == 2, "the first stage again, in loop 2")
	assert(main.player.missing() == lost and main.slots[0].tier == 3, "the ship as it was")
	main.loop = 1
	main.slots[0].tier = 1
	mend(main.player)
	main._enter("EARTH")
	clear_sky()


## Lives: a defeat takes one, and the stage begins again with what the ship carried into it; with none left a new run begins.
func _lives() -> void:
	seed(33)
	clear_sky()
	assert(main.lives == main.LIVES and not main.picked(), "a run begins with all of them")
	var menu = main.get_children().filter(func(ch): return ch.has_method("_step_loop"))[0]
	main.slots[0].merge({"weapon": "Flamer", "tier": 2}, true)
	main.slots[1].merge({"weapon": "Flak", "tier": 3}, true)
	main.ammo = {"Flamer": 60, "Flak": 5}
	main.loop = 2
	main._enter("CLOUDS")
	main.story.told = "CLOUDS 2"
	main.slots[1].merge({"weapon": "Laser", "tier": 1}, true)  # found in the stage, and lost with the ship
	main.ammo.erase("Flak")
	assert(menu._value(menu.RESTART_ROW) == "-1 LIFE", "RESTART in the menu is a defeat too, and says so")
	main._offer()  # the boss is down, but what it had fired still flies
	assert(not main.reward.cards.is_empty())
	for i in 60:
		main.player.blast(Vector2(randf_range(-20, 20), randf_range(-30, 30)), 12)
	for i in 3:
		main.player.resolve()
	assert(not main._alive() and main.lives == main.LIVES - 1, "one gone, however often it blows up")
	assert(main.reward.cards.is_empty(), "nothing to choose for a wreck")
	main.boss_fight = true
	main._on_enemy_destroyed(Vector2(100, 100))
	main.boss_fight = false
	assert(main.reward.cards.is_empty(), "nor if the boss goes down after it")
	assert(menu._value(menu.RESTART_ROW) == "", "paid already")
	main.kills = 41
	main._hand_over()
	var next = load("res://main.tscn").instantiate()
	main.get_tree().root.add_child(next)
	assert(next.lives == main.LIVES - 1 and next.kills == 41 and next.level == "CLOUDS" and main.Loops.now.loop == 2, "the same stage and loop again")
	assert(next.slots[0].weapon == "Flamer" and next.slots[0].tier == 2 and next.slots[1].weapon == "Flak" and next.slots[1].tier == 3
		and next.ammo == {"Flamer": 60, "Flak": 5}, "with what the ship carried into it")
	assert(next.player.missing() == 0 and next.story.steps[0].has("card"), "a whole ship, no scene again")
	assert(main.again.is_empty(), "handed over once")

	# the crate: one more, up to the limit, where none is left to find
	next.set_process(false)
	next.pickups = [next._crate("life", next.player.position)]
	next._update_pickups(0.0)
	assert(next.lives == main.LIVES and next.pickups.is_empty() and next.toast.text == "+1 LIFE", "one more")
	next.lives = main.LIVES_MAX
	next.pickups = [next._crate("life", next.player.position)]
	next._update_pickups(0.0)
	assert(next.lives == main.LIVES_MAX and next.pickups.size() == 1, "no more than that: it stays")
	next.pickups.clear()
	for i in 1000:
		next._on_enemy_destroyed(Vector2(100, 100))
	assert(next.pickups.all(func(c): return c.kind != "life"), "none is dropped then")

	# another stage or loop picked in the menu is a new run there; without lives a new one begins at the very start
	next.stage = "SPACE"
	assert(next.picked(), "picked")
	next._hand_over()
	assert(main.again.is_empty() and main.stage == "SPACE" and main.loop == 2, "a new run there")
	next.stage = "CLOUDS"
	next.lives = 0
	next._hand_over()
	assert(main.again.is_empty() and main.stage == "OCEAN" and main.loop == 1 and next.story.told == "", "a new run, from the title on")
	next.free()

	# a game that ends while its boss is still being built, or waits for the sky to clear, takes it along
	var in_the_way = plane_at(480)
	for ready in [false, true]:
		next = load("res://main.tscn").instantiate()
		root.add_child(next)
		next.set_process(false)
		next.waves_done = next.WAVES_PER_STAGE
		var strays := Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)
		next._spawning(0.0)
		assert(next._boss_thread != null, "being built")
		while ready and next._boss_thread.is_alive():
			RenderingServer.force_sync()
		assert(not ready or Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT) > strays, "it is there")
		next.free()
		assert(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT) <= strays, "nothing left behind")
	in_the_way.free()

	# the rest needs a ship to fly
	main.free()
	main = load("res://main.tscn").instantiate()
	root.add_child(main)
	assert(main.lives == main.LIVES and main.level == "OCEAN" and main.slots[0].weapon == "Gun" and main.ammo == {"Rocket": 6}, "a new run")
	main.story.steps.clear()
	main.spawn_t = 99
	main.set_process(false)
	main._enter("EARTH")
	clear_sky()


## Later loops: what they make of the enemies. The first changes nothing.
func _loops() -> void:
	seed(21)
	clear_sky()
	var L = main.Loops
	var first: Dictionary = L.rules(1)
	for k in ["hull", "shield", "rate", "shot", "runs"]:
		assert(first[k] == 1.0, k + ": as ever in loop 1")
	assert(first.refits == 0.0 and first.escorts == 0 and first.dives == 0.0 and first.paint.a == 0.0, "nothing added in loop 1")
	for n in range(1, 12):
		var a: Dictionary = L.rules(n)
		var b: Dictionary = L.rules(n + 1)
		for k in ["hull", "shield", "rate", "shot", "runs", "refits", "escorts", "dives"]:
			assert(b[k] >= a[k] and (n > 1 or b[k] > a[k]), "%s: never easier in loop %d" % [k, n + 1])
			assert(L.rules(100)[k] == L.rules(12)[k], k + ": has a limit")
	var hits := func(turn: int) -> int:  # px a plane loses to the same 60 hits
		L.now = L.rules(turn)
		var e = plane_at(300)
		var before := pixels(e)
		for i in 60:
			e._damage(e.W / 2 - 5 + i % 10, 30 + i / 10, 1)
		var gone := before - pixels(e)
		e.free()
		return gone
	assert(hits.call(1) == 60 and hits.call(3) > 20 and hits.call(3) < 45, "tougher hulls: about 1 hit in 1.8 takes a pixel")
	L.now = L.rules(1)
	var plain = plane_at(100)
	L.now = L.rules(3)
	var e = plane_at(300)
	assert(e.img0.get_data() != plain.img0.get_data(), "another paint")
	plain.free()
	e.shield = 30.0
	e.shield_hit(e.position, 10.0)
	assert(is_equal_approx(e.shield, 25.0) and is_equal_approx(e.shield_left(), 50.0), "a shield that holds twice as much")
	e.free()
	assert(not main.player.has_method("takes_refit") and main.player.shield_left() == main.player.shield, "the player's ship is as ever")

	# refits: one gun swapped for another weapon, gone with its gun
	var shots := []
	var fitted := func(kind: String) -> Node2D:
		main.enemy_bullets.clear()
		main.bombs.clear()
		var s = plane_at(300)
		s.mark = Vector2(300, 400)
		s.fit(kind)
		return s
	L.now = L.rules(4)
	e = fitted.call("FAN")
	assert(e.guns.size() >= 1 and e.refit_gun < e.guns.size(), "one of its guns")
	e._volley(Vector2.ZERO)
	assert(main.enemy_bullets.size() == e.guns.size() - 1 + 5, "a fan of five, the other guns as ever")
	assert(main.enemy_bullets[-1].vel.length() > main.ENEMY_SHOT.speed * 1.2, "and faster shots")
	e.free()
	e = fitted.call("REPEATER")
	e._volley(Vector2.ZERO)
	for i in 60:
		e._repeat(1.0 / 60)
	assert(main.enemy_bullets.size() == e.guns.size() - 1 + e.ROUNDS, "six in a row")
	e.free()
	e = fitted.call("MORTAR")
	e._volley(Vector2.ZERO)
	assert(main.bombs.size() == 1 and main.bombs[0].pos == e.mark and main.bombs[0].has("from"), "a shell on where the player is")
	e.free()
	e = fitted.call("SEEKER")
	var there: int = main.get_tree().get_nodes_in_group("enemies").size()
	e._volley(Vector2.ZERO)
	assert(main.get_tree().get_nodes_in_group("enemies").size() == there + 1, "a missile")
	e.free()
	e = fitted.call("FAN")
	var g: Vector2 = e.guns[e.refit_gun]
	for y in range(-1, 2):
		for x in range(-1, 2):
			if e._part_at(int(g.x) + x, int(g.y) + y) >= 0:
				e._clear(int(g.x) + x, int(g.y) + y)
	e._volley(Vector2.ZERO)
	assert(main.enemy_bullets.size() == e.guns.size() - 1, "shot off, it is gone")
	e.free()
	for path in main.ENEMY_TYPES:  # nobody gets one that would do nothing
		var x = main._mind(path).new(path)
		if x.takes_refit():
			x.fit("FAN")
			assert(x.refit_gun >= 0 and x.gun_at(x.refit_gun).is_finite(), path + ": a working gun")
		x.free()

	# escorts: more ships in every formation, the formation itself stays what it is
	L.now = L.rules(3)
	main.wave = []
	main._line_up(main.WAVES.SIEGE)
	assert(main.coming.size() == main.WAVES.SIEGE.size() + 2 and main.wave == main.WAVES.SIEGE, "two escorts")
	main.coming.clear()
	main.wave = []
	main.squad = {}
	L.now = L.rules(1)

	# pause menu: the LOOP row
	var menu = main.get_children().filter(func(ch): return ch.has_method("_step_loop"))[0]
	assert(not menu._restarts(), "nothing picked")
	menu.sel = menu.LOOP_ROW
	menu._step(1)
	assert(main.loop == 2 and menu._restarts(), "loop 2, after a restart")
	menu._step(-2)
	assert(main.loop == menu.LOOPS, "wraps around")
	main.loop = 1
	clear_sky()


## The boss is built on a thread of its own that needs the main loop running, so this part polls.
func _boss_check() -> bool:
	main.set_process(false)
	main.rules.boss = load("res://stages/stages.gd").CYCLONE
	main._spawning(1.0 / 60)
	boss_frames += 1
	if not main.boss_fight:
		assert(boss_frames < 600, "boss arrives once the sky is clear")
		return false
	assert(main.boss.load_error == "", main.boss.load_error)
	var ships := func() -> int:  # a body of its own limbs doesn't count
		return main.get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.minor).size()
	assert(ships.call() == 1, "no wave enemies with it")
	var bs = main.boss
	assert(bs.shield_max == main.BOSS_SHIELD, "boss: big shield")
	assert(is_equal_approx(bs.health(), 1.0), "boss: full health bar on arrival")
	bs.shield = 0.0
	bs.shield_regen = 0.0
	bs._throw_t = INF
	for k in 60 * 20:
		_boss_step(bs)
	assert(is_instance_valid(bs) and absf(bs.position.y - bs.hover_y) < 20.0, "boss hovers, doesn't fly past")
	main._spawning(1.0)
	assert(ships.call() == 1, "nothing else while the boss fights")
	_cyclone(bs)
	assert(not is_instance_valid(bs) or bs.is_queued_for_deletion(), "the Cyclone is down")
	for l in main.get_tree().get_nodes_in_group("enemies"):
		l.free()
	main._spawning(1.0)
	assert(not main.boss_fight and main.cleared, "boss gone: the stage is won")

	_bombs_and_beams()
	for boss in ["vertigo", "solstice", "amethyst", "nightfall", "gordian", "phalanx", "zenith",
			"trident", "sunder", "thunderhead", "helios", "orrery", "splinter", "black_sun"]:
		var b := _bring(boss)
		call("_" + boss, b)
		for l in main.get_tree().get_nodes_in_group("enemies"):
			l.free()

	print("weapon tests OK")
	quit()
	return false


## A boss in its place with all of its bodies, unshielded, main not running.
func _bring(boss: String) -> Node2D:
	var path := "res://enemies/%s/%s.json" % [boss, boss]
	var b: Node2D = main._mind(path).new(path)
	assert(b.load_error == "", b.load_error)
	var limbs: Array = b.limbs()
	main._add_enemy(b, Vector2(main.VIEW.x / 2.0, b.hover_y))
	b.position.y += b.hover_y - b.mid().y  # where it hovers: its middle, not that of its picture
	main._add_limbs(b, limbs)
	for l in limbs:
		assert(l.load_error == "" and l.minor and l.kin == b.kin, "a body of it: " + l.load_error)
	b.mark = Vector2(main.VIEW.x / 2.0, main.VIEW.y - 60.0)
	b.shield = 0.0
	b.shield_regen = 0.0
	b.speed = 70.0
	b._place(0.0)
	_boss_step(b)
	assert(is_equal_approx(b.health(), 1.0) and (b.position.y > 0.0 or b.intangible), boss + ": whole, on the screen")
	return b


func _steps(b: Node2D, s: float) -> void:
	for k in int(s * 60):
		_boss_step(b)


## The first body a shot from p straight up meets.
func _above(b: Node2D, p: Vector2) -> Node2D:
	while p.y > 0.0:
		p.y -= 1.0
		for l in [b] + b.bodies:
			if b.up(l) and not l.intangible and l.part_at(l.to_local(p)) >= 0:
				return l
	return null


## Several beams of one ship, and the marked circles of bombs and shells (main._move_beams, _move_bombs).
func _bombs_and_beams() -> void:
	var p: Node2D = main.player
	p.position = Vector2(480, 400)
	p.invulnerable = false
	p.ramming = false
	p.shield = p.shield_max
	main.powers.clear()
	var e: Node2D = main.spawn_enemy("res://enemies/kite/kite.json", Vector2(480, 60))
	e.beams = [{"from": Vector2(480, 100), "dir": Vector2.DOWN, "on": true}, {"from": Vector2(100, 100), "dir": Vector2.DOWN, "on": true, "len": 90.0}]
	main.loops.clear()
	main._move_beams(0.1)
	assert(p.shield < p.shield_max and e.beams[0].end.y < 400.0, "the first burns the player's shield")
	assert(main.loops.keys() == ["beam"], "with a hum of its own, not the Laser's")
	assert(is_equal_approx(e.beams[1].end.y, 190.0), "the second only reaches as far as it is long")
	e.free()
	p.shield = p.shield_max
	main.bombs = [{"pos": Vector2(480, 400), "r": main.BOMB.full, "t": 0.0, "life": 0.5}, {"pos": Vector2(100, 400), "r": 30.0, "t": 0.0, "life": 0.5}]
	main._move_bombs(0.3)
	assert(p.shield == p.shield_max and main.bombs.size() == 2, "only marked so far")
	main._move_bombs(0.3)
	assert(is_equal_approx(p.shield, p.shield_max - main.BOMB.shield) and main.bombs.is_empty(), "they burst: one of them on the player")
	p.shield = 0.0
	var px: int = Array(p.count).reduce(func(a, b): return a + b)
	main.bombs = [{"pos": Vector2(480, 400), "r": main.BOMB.full, "t": 0.0, "life": 0.0}]
	main._move_bombs(0.1)
	assert(Array(p.count).reduce(func(a, b): return a + b) < px, "without a shield it tears a hole")
	p.shield = p.shield_max


## The boss of the alien wastes (vertigo.gd): floors that line up, corners that come loose, a core.
func _vertigo(b: Node2D) -> void:
	assert(b.corners.size() == 15 and b.sides.size() == 2, "five floors of three corners")
	var low: Array = b.corners.filter(func(c): return c.get_meta("level") == 0)
	# a blast hits the lowest thing only: the rest of the pile is out of its reach
	var at: Vector2 = low[0].to_global(Vector2(0, low[0].H / 2.0 - 12.0))
	var before: Array = b.corners.map(func(c): return c.left())
	main._blast_near(at + Vector2(0, 14).rotated(low[0].rotation), {"shield": 1.0, "end_blast": 9})
	var hurt := 0
	for i in 15:
		hurt += int(b.corners[i].left() < before[i])
	assert(hurt == 1, "one body of the pile, not %d" % hurt)
	var spat := []
	b.sides[0].spat.connect(func(q: Vector2, dir: Vector2): spat.append([q, dir]))
	b.sides[0].spit(b.sides[0].position)
	assert(spat.size() == 3 and spat.all(func(s): return (s[0] - b.sides[0].position).normalized().dot(s[1]) > 0.99), "a shot off every tip")

	b._phase_t = 99.0
	_boss_step(b)
	assert(b.phase == b.SETTLING, "the floors line up")
	_steps(b, 0.5)
	assert(b.beams.size() == 3 and b.beams.all(func(q): return not q.on), "three beams aim")
	_steps(b, 1.2)
	assert(b.phase == b.SWINGING and b.beams.all(func(q): return q.on), "and burn")
	assert(_above(b, Vector2(b.mid().x, 500)) == b.core, "a lane to the core")
	for k in 60:
		if not b._flinched:
			b.core.blast(Vector2(randf_range(-12, 12), randf_range(-14, 5)), 6)
			_boss_step(b)
	assert(b._flinched and b.health() > 0.1, "it can only lose so much at a time")
	_boss_step(b)
	assert(b.phase == b.TWISTED and b.beams.is_empty() and b.core.intangible, "twisted shut")

	var rate: float = b.fury()
	while b.up(low[1]):
		low[1].blast(Vector2(randf_range(-40, 40), randf_range(-50, 50)), 14)
		_boss_step(b)
	_boss_step(b)
	assert(low[1].falling and b.fury() > rate and b.lost == 1, "a corner comes loose, the rest goes faster")
	b.count[1] = 0  # the left arm
	_boss_step(b)
	assert(b.sides[0].falling and not b.sides[1].falling, "a side tower falls with its arm")
	b.count[1] = b.total[1]
	b._flinched = true
	for c in b.corners:
		if b.up(c):
			c._go_down()
	_steps(b, 0.1)
	assert(b.phase == b.TWISTED and not b.core.intangible, "no floor left to line up: the core stays open")
	while b.up(b.core):
		b.core.blast(Vector2(randf_range(-20, 20), randf_range(-20, 20)), 12)
		b.core.resolve()
	b.core.free()  # as by the next frame: it still knows that it had one
	_steps(b, 0.1)
	assert(b.is_queued_for_deletion() or b.falling, "without its core it is down")


## The boss of the ocean (solstice.gd): light between its blocks, shade behind them, a star held by magnets.
func _solstice(b: Node2D) -> void:
	assert(b.blocks.size() == 8 and b.spears.size() == 4)
	_steps(b, b.DIM + 0.1)
	assert(b.glare.on and b.glare.shafts.size() >= 4, "light between the blocks")
	var p: Node2D = main.player
	p.invulnerable = false
	var gap: float = b.turned + PI / 8.0  # between two blocks; behind a spear there may be none
	while absf(wrapf(gap - PI / 2.0, -PI, PI)) < 0.35 or absf(wrapf(gap, -PI / 2.0, PI / 2.0)) < 0.35 or sin(gap) < 0.0:
		gap += PI / 4.0
	p.position = b.mid() + Vector2.from_angle(gap) * 260.0
	p.shield = p.shield_max
	main._move_glare(0.1)
	assert(p.shield < p.shield_max, "it burns")
	p.shield = 0.0
	var px: int = Array(p.count).reduce(func(a, c): return a + c)
	main._move_glare(2.0)
	assert(Array(p.count).reduce(func(a, c): return a + c) < px, "the hull too")
	p.shield = p.shield_max
	p.position = b.mid() + Vector2(0, 280)
	main._move_glare(0.1)
	assert(p.shield == p.shield_max, "shade below the front spear")
	var lit := func() -> float: return b.shafts().reduce(func(a, s): return a + s.y - s.x, 0.0)
	var was: float = lit.call()
	b.blocks[0]._go_down()
	assert(lit.call() > was + 0.3, "a block less, more light")
	b.spears.spear_front._go_down()
	_steps(b, 0.1)
	assert(b.lost == 2 and b.fury() > 1.1)
	for k in 4:
		b.count[1 + k] = 0
	assert(b.health() > 0.0, "four magnets are not enough")
	b.count[5] = 0
	_boss_step(b)
	assert(b.phase == b.LOOSE and b.health() == 0.0, "the star breaks out")
	_steps(b, b.ROLL_TIME + 0.1)
	assert(b.falling, "without it the ship goes down")


## Nine stones: a few beams at a time, each feeds the next one's shield, the star of light, the great one alone.
func _amethyst(b: Node2D) -> void:
	assert(b.stones.size() == 8 and b.up(b.great))
	_steps(b, 0.1)
	assert(b.great.shield > 0.0 and b.stones[0].shield > 0.0 and b.stones[2].shield > 0.0 and b.stones[3].shield == 0.0, "only the outermost are bare")
	for l in [b, b.stones[0], b.stones[3]]:
		l._since_hit = 9.0
	b.stones[0].blast(Vector2(b.stones[0].W, 0), 1)
	assert(b.stones[0]._since_hit == 0.0 and b._since_hit == 9.0, "a hit on its hull holds the shield off that it has: its own")
	b.stones[3].blast(Vector2(b.stones[3].W, 0), 1)
	assert(b._since_hit == 0.0, "or the ship's")
	assert(b.beams.size() in [4, 5] and not b.beams[0].on, "every other one aims")
	var burn: Dictionary = b.beams[0]
	_steps(b, b.AIM_TIME)
	assert(b.beams[0].on and is_same(b.beams[0], burn), "then it burns, one beam all along")
	b.stones[3]._go_down()
	_steps(b, b.BURN_TIME + 2.0)
	assert(b.lost == 1 and b.stones[2].fed_now() == false, "the next one lies bare")
	assert(b.stones[2].shield_regen == 0.0, "its shield doesn't come back")
	b._star_t = 0.0
	var stunned := false
	var furthest := 0.0
	for k in 500:
		if b.phase == b.STAR:
			break
		if b.phase == b.FLYING and b._phase_t > b.FLY_TIME * 0.3 and not stunned:
			stunned = true
			b.stun = b.FLY_TIME
		var from: Vector2 = b.stones[0].position
		_boss_step(b)
		furthest = maxf(furthest, b.stones[0].position.distance_to(from))
	assert(b.phase == b.STAR and b.stones[0].aloft, "the star closes, over the player's head")
	assert(stunned and furthest < 20.0, "after a stun they go on from where they hang: %.0f px in a frame" % furthest)
	_boss_step(b)
	assert(b.beams.size() == 7 and b.beams.all(func(l): return l.on and l.has("len")))
	_steps(b, b.STAR_TIME * 0.8)
	assert(b.beams.size() < 5, "its lines go out one after another")
	_steps(b, b.STAR_TIME * 0.2 + b.FLY_TIME + 0.2)
	assert(b.phase == b.SALVO and not b.stones[0].aloft and b.stones[0].rotation > 0.0, "back in their places")
	var at: Vector2 = b.PLACES[2]
	for x in range(-24, 25):
		for y in range(-30, 19):
			if b._part_at(int(b.pivot.x + at.x) + x, int(b.pivot.y + at.y) + y) >= 0:
				b._clear(int(b.pivot.x + at.x) + x, int(b.pivot.y + at.y) + y)
	_steps(b, 0.1)
	assert(not is_instance_valid(b.stones[2]) or b.stones[2].falling, "without its mount a stone falls")
	var fed: Node2D = b.stones.filter(func(s): return b.up(s) and s.fed_now())[0]
	fed._go_down()
	fed._since_hit = 99.0
	_steps(b, 0.5)
	assert(b.up(fed.feeder) and fed.shield == 0.0, "one that falls gets no shield back")
	b.still = true  # it holds its place while they fly out for the star
	for s in b.stones:
		if b.up(s):
			s._go_down()
	_steps(b, b.AIM_TIME + 0.2)
	assert(b.phase == b.ALONE and b.beams.size() == 1 and b.beams[0].on and not b.great.fed_now(), "the great one alone")
	assert(not b.still, "and on the move again")
	b.great._go_down()
	b.great.free()
	for k in 3:
		_boss_step(b)
	assert(b.is_queued_for_deletion(), "it goes down with that")


## Mirrors when shut, silos that open in waves, missiles, bombs; then it drops its wings and dives.
func _nightfall(b: Node2D) -> void:
	main.bombs.clear()
	b._wave_t = 9.0
	b._trap_t = 9.0
	b._bomb_t = 9.0
	_steps(b, 0.1)
	var s: Node2D = b.silos[1]
	var before := func() -> Vector2: return b.mid() + Vector2(-128, 58)  # on the wing, in front of that silo
	var front: Vector2 = before.call()
	assert(not s.visible and s.intangible and b.wings[0].part_at(b.wings[0].to_local(front)) >= 0)
	assert(b.wings[0].glass_at(front) != Vector2.ZERO and b.glass_at(b.position) != Vector2.ZERO, "shut, it mirrors")
	b._wave_t = 0.0
	_steps(b, 0.1)
	front = before.call()
	assert(b.silos.filter(func(x): return x.get_meta("on")).size() == 4 and not s.intangible, "a wave opens")
	assert(b.wings[0].glass_at(front) == Vector2.ZERO and not b.wings[0].hit(b.wings[0].to_local(front)), "shots fly over the front to it")
	var flying := func() -> Array: return main.get_tree().get_nodes_in_group("enemies").filter(func(e): return "LIFE" in e and not e.is_queued_for_deletion())
	_steps(b, b.LAUNCH)
	assert(flying.call().size() == 4, "each sends a missile")
	var m: Node2D = flying.call()[0]
	main.player.position = m.position + Vector2(300, 200)
	b.mark = main.player.position
	var off := absf(angle_difference(m.rotation, m.position.angle_to_point(b.mark) - PI / 2.0))
	for k in 60:
		m._tick(1.0 / 60)
	assert(absf(angle_difference(m.rotation, m.position.angle_to_point(b.mark) - PI / 2.0)) < off, "it curves toward the player")
	b.quarry = main.player
	m.position = main.player.position + Vector2(0, -10)
	m._tick(1.0 / 60)
	assert(m.is_queued_for_deletion() and main.bombs.size() == 1, "and bursts there")
	for x in flying.call():
		x.queue_free()
	_steps(b, b.OPEN_TIME - b.LAUNCH)
	front = before.call()
	assert(not s.visible and b.wings[0].glass_at(front) != Vector2.ZERO, "shut again")
	s.set_meta("t", 1.0)
	_boss_step(b)
	var whole: float = b.wings[0].left()
	s.blast(Vector2.ZERO, 6)
	s.blast(Vector2.ZERO, 6)
	s.blast(Vector2.ZERO, 6)
	s.blast(Vector2.ZERO, 6)
	_steps(b, 0.1)
	front = before.call()
	assert(not b.up(s) and b.wings[0].left() < whole, "its missile blows, and tears into the wing")
	assert(b.wings[0].glass_at(front) == Vector2.ZERO, "nothing mirrors in front of a broken silo")
	b._bomb_t = 0.0
	main.bombs.clear()
	_steps(b, 1.0)
	assert(main.bombs.size() >= 2, "a row of bombs")
	for i in range(2, 2 + b.BREAK - 1):
		b.silos[i]._go_down()
	_steps(b, 0.1)
	assert(b.phase == b.BREAKING and is_equal_approx(b.health(), 0.5 * b.integrity()))
	_steps(b, b.BREAK_TIME + 0.1)
	assert(not b.up(b.wings[0]) and not b.up(b.wings[1]) and b.phase in [b.BACK, b.AIMING], "its wings are gone")
	assert(b.glass_at(b.position) == Vector2.ZERO and b.shield == 0.0, "and with them mirrors and shield")
	for k in 600:
		if b.phase == b.AIMING:
			break
		_boss_step(b)
	_boss_step(b)
	assert(b.phase == b.AIMING and b.lane.size() == 2, "it shows its lane")
	_steps(b, b.AIM + 0.6)
	assert(b.phase == b.PLUNGE and b.velocity.length() > b.DIVE * 0.9, "and dives")
	_steps(b, 2.5)
	assert(b.phase in [b.BACK, b.AIMING] and is_instance_valid(b) and b.position.y < 200.0, "it comes back from the top")
	b.position = Vector2(120, 150)
	b.rotation = b.LEAN
	b._next(b.PLUNGE)
	_steps(b, 3.0)
	assert(b.phase in [b.BACK, b.AIMING] and not b.is_queued_for_deletion(), "also from a dive over the side of the screen")
	main.bombs.clear()


## Cars on a band, light that feeds the core, cuts, what falls off, the net.
func _gordian(b: Node2D) -> void:
	b._net = 99.0
	assert(b.band.size() == 14 and b.cars.size() == b.CARS)
	assert(is_equal_approx(b._long, 2799.5) or absf(b._long - 2799.5) < 0.5, "as long as in the drawing")
	for i in 14:
		var j: int = b._mate[i]
		assert(b._mate[j] == i and (i + j) % 2 == 1 and b.at(b.CROSS[i]).distance_to(b.at(b.CROSS[j])) < 2.0, "a bridge over a tunnel")
	b.shield = b.SHIELD_FED
	_steps(b, 0.1)
	assert(b.shield > 0.0 and b.band[3].shield == 0.0 and not b.band[3].shield_hit(b.band[3].position), "only the core has a shield")
	b.shield_max = main.BOSS_SHIELD  # what every boss is given as it arrives
	b.shield_regen = main.BOSS_SHIELD_REGEN
	b.shield_delay = 2.0
	b.shield = 20.0
	for k in 60:
		b._since_hit = 0.0  # under fire
		_boss_step(b)
	assert(b.shield_max == b.SHIELD_FED and b.shield > 20.0 + b.FEED * 0.9, "the light feeds it all the time")
	var was: float = b._s[0]
	_steps(b, 1.0)
	assert(b._apart(b._s[0], was) > 50.0, "the cars race")
	for k in b.CARS:
		b._s[k] = fposmod(840.0 - 60.0 * k, b._long)
	var gun_car: Node2D = b.cars[0]
	b._s[0] = 960.0
	b.band[5]._go_down()
	b.band[5].falling = true
	_steps(b, 0.1)
	assert(b.cut.size() == 1 and b.shield == 0.0 and b.shield_regen == 0.0, "cut: the shield is down")
	_steps(b, 2.0)
	assert(b.shield == 0.0, "and stays so for a while")
	assert(not b.up(gun_car), "a car runs off the end")
	_steps(b, b.DOWN_TIME)
	assert(b.shield > 0.0, "the light has found another way")
	var left: int = b.cars.filter(b.up).size()
	assert(left > 0)
	_steps(b, 3.0)
	assert(b.cars.filter(b.up).size() == left, "the others turn back")
	b._net = b.AIM_TIME - 0.01
	b.position.y = b.hover_y + 80.0
	_steps(b, 0.05)
	var n: int = b.beams.size()
	assert(n >= 4 and not b.beams[0].on, "the net aims")
	b._net = -0.1
	_steps(b, 0.05)
	assert(b.beams[0].on)
	b.band[4]._go_down()
	_steps(b, 0.05)
	assert(b.beams.size() == n - 1, "a piece takes its beam along")
	for i in [7, b._mate[6]]:  # 5 is gone already
		b.band[i]._go_down()
	assert(b.up(b.band[6]))
	_steps(b, 0.1)
	assert(not b.up(b.band[6]) and b.up(b.band[0]), "what hangs on nothing falls")
	for i in [8, 9]:
		if b.up(b.band[i]):
			b.band[i]._go_down()
	_steps(b, b.DOWN_TIME + 1.0)
	assert(b.cut.size() >= b.CUTS and b.shield == 0.0 and b.health() <= 0.5, "no way round is left")
	b.band[0]._go_down()
	b.band[13]._go_down()
	_steps(b, 0.1)
	assert(b.falling, "nothing holds the core")


## Shields in formations: wall, spear, ring and shell; coils, bombs and masts.
func _phalanx(b: Node2D) -> void:
	assert(b.tiles.size() == 31 and b._kind.count("coil") == 4 and b._kind.count("bomb") == 4 and b._kind.count("gun") == 6)
	b.mark = Vector2(480, 470)
	b._phase_t = -99.0
	_steps(b, 1.0)
	assert(b.shield > 0.0, "the coils feed the ship")
	assert(b.lane.is_empty())
	b._next = 0
	b._send()
	assert(b.phase == b.SPEAR_UP and b._role.filter(func(r): return r >= 0).size() == b.SPEAR)
	_steps(b, b.GATHER + 0.2)
	assert(b.lane.size() == 2, "its lane is marked")
	assert(b._mid.x >= b.SPEAR_ROOM and b._mid.x <= b.view().x - b.SPEAR_ROOM, "there is a way past")
	var x: float = b._mid.x
	b.mark = Vector2(100, 470)
	_steps(b, b.AIM)
	assert(b.phase == b.SPEAR_GO and b._mid.x == x, "the lane stays where it was")
	_steps(b, 2.0)
	assert(b.phase == b.WALL and b.lane.is_empty(), "they come back")
	b._phase_t = -99.0
	_steps(b, 6.0)
	b.mark = Vector2(480, 400)
	b._next = 1
	b._send()
	_steps(b, b.GATHER + 1.0)
	assert(b.phase == b.RING_ON)
	var places := {}
	for i in 31:
		if b._role[i] >= 0:
			places[b._role[i]] = i
			assert(not b.tiles[i].aloft, "in its place it can be rammed")
	assert(places.size() == b.RING - 1, "one place is empty")
	b.tiles[places[4]]._go_down()
	b._all_back()
	b._phase_t = -99.0
	_steps(b, 4.0)
	b._next = 1
	b._send()
	assert(b._role.filter(func(r): return r == 4).size() == 1 and not b.up(b.tiles[b._role.find(4)]), "a lost shield leaves its place empty")
	b._all_back()
	b._phase_t = -99.0
	_steps(b, 4.0)
	var bomb: int = b._kind.find("bomb")
	var near := []
	for i in 31:
		if i != bomb and b.up(b.tiles[i]) and b._at[i].distance_to(b._at[bomb]) < b.BOMB_R:
			near.append([i, b.tiles[i].integrity()])
	assert(near.size() >= 3)
	b._burst(bomb)
	for n in near:
		var t = b.tiles[n[0]]
		assert(not b.up(t) or t.integrity() < n[1], "it wrecks what is locked to it")
	b.count[1] = 0
	_steps(b, 0.1)
	for i in range(0, 31, 6):
		assert(not b.up(b.tiles[i]), "without its mast a sixth falls")
	assert(b.tiles.filter(b.up).size() > b.LAST)
	for i in 31:
		if b._kind[i] == "coil" and b.up(b.tiles[i]):
			b.tiles[i]._go_down()
	_steps(b, 0.1)
	assert(b.shield == 0.0, "no coils, no shield")
	for i in 31:
		if b.up(b.tiles[i]) and b.tiles.filter(b.up).size() > b.LAST:
			b.tiles[i]._go_down()
	_steps(b, 3.0)
	assert(b.phase == b.SHELL)
	for i in 31:
		if b.up(b.tiles[i]):
			assert(absf(b._at[i].distance_to(b.mid()) - b.SHELL_R) < 12.0, "they close round the ship")
	b._go_down()
	assert(b.tiles.filter(b.up).is_empty() and b.health() == 0.0)


## Eight sides that turn, what stands on them, the power behind them, the heart.
func _zenith(b: Node2D) -> void:
	assert(b.sides.size() == 8 and b.prizes.size() == 38 and b.intangible, "the heart is out of reach")
	b.position.y = b.RISE
	b.mark = Vector2(480, 470)
	_steps(b, 0.1)
	assert(b.phase == b.FACING and b.front_side == 0)
	assert(b.sides[1].decks[0].visible and not b.sides[3].decks[0].visible and b.sides[3].decks[0].intangible, "what can't be seen sleeps")
	# a triple turret, and shots over the rim
	var t: Node2D = b.sides[0].arms[0]
	var rim: Node2D = null
	var p := Vector2.ZERO
	for y in range(270, 200, -1):
		p = Vector2(t.position.x, y)
		for d in b.sides[0].decks:
			if rim == null and d.part_at(d.to_local(p)) >= 0:
				rim = d
		if rim != null:
			break
	assert(rim != null and b.over(p) and not rim.hit(rim.to_local(p)), "shots fly over the rim to it")
	assert(not b.over(Vector2(480, 255)), "not beside it")
	var falling := [0]
	b.marked.connect(func(_p, _r, _w): falling[0] += 1)
	t.wait = 0.02
	_steps(b, 0.1)
	assert(falling[0] == 3, "three shells")
	t.wait = b.LOADING + 0.01
	_steps(b, 0.1)
	assert(t.charge > 0.0 and b.up(t))
	t.blast(Vector2(0, -20), 9)
	t.blast(Vector2(0, -20), 9)
	assert(t.left() > t.holds, "not enough to shake it loose")
	_steps(b, 0.1)
	assert(not b.up(t), "hit while it loads, it blows up")
	assert(b.sides[0].arms.filter(b.up).size() == 1 and not b.sides[0].open)
	# nothing left on this side: its power
	var other: Node2D = b.sides[0].arms[1]
	other._go_down()
	_steps(b, 0.1)
	assert(b.sides[0].open and b.sides[0].cell.visible and not b.sides[0].cell.intangible, "the power lies open")
	assert(b.over(Vector2(b.sides[0].cell.position.x, 255)))
	var bar: float = b.health()
	b.sides[0].decks[0].free()  # shot off earlier: that must not keep the side from going dark
	b.sides[0].cell._go_down()
	_steps(b, 0.1)
	assert(b.wrecked() == 1 and b.health() < bar and b.phase == b.TURNING and b.front_side == 1, "wrecked, on to the next")
	_steps(b, b.TURN_TIME + 0.1)
	assert(b.phase == b.FACING and absf(b._turned + b.STEP) < 0.01)
	# fighters
	var sent := []
	b.budded.connect(func(n): sent.append(n))
	b._wave_t = 0.0
	_steps(b, 0.1)
	assert(sent.size() == 1 and sent[0].load_error == "", "a fighter")
	# it turns away by itself, and what was broken stays so
	b.sides[1].arms[0]._go_down()
	b._side_t = b.TURN_EVERY
	_steps(b, b.TURN_TIME + 0.2)
	assert(b.front_side == 2 and b.sides[1].arms.filter(b.up).size() == 2)
	b._wave_t = 0.0
	_steps(b, 0.1)
	var opened: Array = b.sides[2].arms.filter(func(a): return a.visible)
	assert(opened.size() == 3 and not opened[0].intangible, "three silos open")
	_steps(b, b.LAUNCH + 0.1)
	assert(sent.size() == 4, "a missile from each")
	b._side_t = b.TURN_EVERY
	_steps(b, b.TURN_TIME + 0.2)
	assert(b.front_side == 3 and b.beams.size() == 2 and not b.beams[0].on, "the stones aim")
	_steps(b, b.AIM)
	assert(b.beams[0].on)
	# past the wrecked ones
	for i in [4, 5, 6]:
		b._wreck(b.sides[i])
	assert(b.wrecked() == b.WRECKS and b.phase == b.BREAKING)
	_steps(b, b.BREAK_TIME + 0.2)
	assert(b.phase == b.DROPPING and not b.intangible and b.shield > 0.0, "the disc breaks up")
	assert(b.bodies.filter(b.up).is_empty())
	_steps(b, 4.0)
	assert(b.phase == b.HEART and b.health() > 0.3)
	var rounds := [0]
	b.spat.connect(func(_p, _d): rounds[0] += 1)
	b._phase_t = b.BACK.y + 0.1
	b._spiral_t = 0.0
	b._heart(0.01)
	assert(rounds[0] == 8, "one from each turret")
	for m in sent:
		if is_instance_valid(m):
			m.free()


func _boss_step(bs: Node2D) -> void:
	for l in [bs] + (bs.bodies.duplicate() if "bodies" in bs else bs.front_blades + bs.rear_blades + [bs.eye] + bs.shutters):
		if is_instance_valid(l) and not l.is_queued_for_deletion():
			if l.dirty:
				l.dirty = false
				l.resolve()
			l._tick(1.0 / 60)


## The boss of the alien descent: its rotor, its eye, its thrown blades (cyclone.gd, blade.gd).
func _cyclone(bs: Node2D) -> void:
	assert(bs.front_blades.size() == 3 and bs.rear_blades.size() == 3 and bs.shutters.size() == 2, "all its bodies")
	for l in bs.front_blades + bs.rear_blades + [bs.eye] + bs.shutters:
		assert(l.load_error == "" and l.minor and l.kin == bs.kin, "a limb of it: " + l.load_error)
	assert(bs.gun_positions().is_empty() and bs.front_blades[0].gun_positions().size() == 6, "the guns are on the blades")
	assert(bs.phase == bs.TURNING and not bs._winding, "up to speed")

	# a hit pushes the way the shot flies: brakes it where the blades come down, speeds it up on the other side
	var down := Vector2(100.0 * bs.way, 60.0)
	bs.mark = bs.position + Vector2(down.x, 300.0)
	var was: float = absf(bs.rate)
	for k in 10:
		bs.pushed(bs.position + down, 1.0)
		_boss_step(bs)
	assert(absf(bs.rate) < was, "braked")
	was = absf(bs.rate)
	bs.mark = bs.position + Vector2(-down.x, 300.0)
	for k in 10:
		bs.pushed(bs.position + Vector2(-down.x, down.y), 1.0)
		_boss_step(bs)
	assert(absf(bs.rate) > was, "sped up")
	was = absf(bs.rate)
	bs._push = 0.0
	bs.mark = Vector2(bs.position.x, bs.position.y + 300.0)
	bs.pushed(bs.position + Vector2(0, 100), 1.0)
	assert(absf(bs._push) < 0.0001, "a hit in the middle does nothing")
	var tip: Node2D = bs.front_blades[0]
	bs.mark = tip.position + Vector2(5, 300)
	for y in range(-tip.H / 2, tip.H / 2, 3):
		tip.hit(Vector2(0, y))
	assert(bs._push != 0.0, "hits on a front blade are what pushes it")

	# shot to a standstill: the lane to the eye is free, the shutters aside, the eye can be hit
	bs._push = 0.0
	bs.rate = 0.0
	var turned: float = bs.way
	_boss_step(bs)
	assert(bs.phase == bs.OPEN, "stopped")
	for k in 90:
		_boss_step(bs)
	assert(bs.gape == 1.0 and bs.shutters.all(func(s): return s.intangible) and not bs.eye.intangible, "the eye is bare")
	for x in range(-8, 9, 4):
		var p: Vector2 = bs.position + Vector2(x, 260.0)
		var struck: Node2D = null
		while struck == null and p.y > bs.position.y - 100.0:
			p.y -= 1.0
			for l in bs.front_blades + bs.rear_blades + [bs, bs.eye]:
				if l.part_at(l.to_local(p)) >= 0:
					struck = l
		assert(struck == bs.eye, "nothing in the way of the eye, %d px off its middle" % x)

	# it stands only so much in one opening, then it is out of reach and the rotor starts the other way
	var hp: float = bs.eye.integrity()
	var k0 := 0
	while not bs._flinched and k0 < 60:
		k0 += 1
		bs.eye.blast(Vector2(randf_range(-20, 20), randf_range(-20, 20)), 5)
		_boss_step(bs)
	_boss_step(bs)
	assert(bs._flinched and bs.eye.intangible, "it flinches")
	assert(bs.eye.integrity() < hp - bs.FLINCH and bs.eye.integrity() > hp - bs.FLINCH - 0.1, "after a share of it")
	assert(is_equal_approx(bs.health(), bs.eye.integrity()), "which the boss bar shows")
	for k in 60:
		_boss_step(bs)
	assert(bs.phase == bs.TURNING and bs.gape == 0.0 and bs.way == -turned, "shut, and it turns the other way")

	# a thrown blade shows its path, goes round and comes home
	var b: Node2D = bs.front_blades[1]
	b.throw_out(bs.way)
	_boss_step(bs)
	assert(b.path.size() > 10, "the path is shown first")
	var far := 0.0
	for k in 60 * 7:
		_boss_step(bs)
		far = maxf(far, b.position.distance_to(bs.position))
		if b.state == b.OUT:
			for l in bs.front_blades + bs.rear_blades:
				for y in range(396, 477, 4):  # as tall as the player
					assert(l.part_at(l.to_local(Vector2(480, y))) < 0, "inside its loop, below the boss, you are safe")
		if b.state == b.OUT:
			for l in bs.front_blades + bs.rear_blades:
				for y in range(396, 477, 4):  # as tall as the player
					assert(l.part_at(l.to_local(Vector2(480, y))) < 0, "inside its loop, below the boss, you are safe")
	assert(far > 250.0 and b.state == b.HELD and b.position.distance_to(bs.position) < bs.SPAN, "round the screen and back")

	# without two of its front blades it can't close again, and the eye fires
	var shots := [0]
	bs.spat.connect(func(_p, _d): shots[0] += 1)
	for i in 2:
		for k in 4:  # its hull takes three
			bs.front_blades[i].blast(Vector2.ZERO, 300)
	for k in 60 * 5:
		_boss_step(bs)
	assert(bs.phase == bs.BARE and bs.gape == 1.0 and not bs.eye.intangible, "the eye stays bare")
	assert(shots[0] >= 9, "and fires")
	assert(bs.fury() > 1.5, "the last blade fires faster")

	# it goes down with its eye
	for k in 4:
		bs.eye.blast(Vector2.ZERO, 300)
	for k in 60 * 20:
		if bs.is_queued_for_deletion():
			break
		_boss_step(bs)


## The alternate boss of the ocean: torpedoes, hulls that sail on alone, the lid.
func _trident(b: Node2D) -> void:
	b.mark = Vector2(480, 470)
	var hits := []
	b.marked.connect(func(p, _r, _w): hits.append(p))
	b._salvo = 0.0
	_steps(b, 0.1)
	assert(not b.wakes.is_empty() and hits.is_empty(), "torpedoes, under the water")
	_steps(b, 6.0)
	assert(not hits.is_empty(), "and up again")
	assert(b.up(b.lid) and not b.alone())
	var h: Node2D = b.hulls[0]
	var bar: float = b.health()
	b.count[2] = int(0.5 * b.total[2])  # its foil
	_steps(b, 0.1)
	assert(b.state[0] == b.CRUISING and b.up(h) and h.bare and b.state[1] == b.JOINED, "the hull sails on, no shield over it")
	assert(is_equal_approx(b.health(), bar), "still a part of the bar")
	var seen := 0.0
	var laned := false
	for k in 60 * 12:
		_boss_step(b)
		laned = laned or b.state[0] == b.AIMING and h.lane.size() == 2
		seen = maxf(seen, h.position.y)
	assert(laned, "the lane it will take")
	assert(seen > main.VIEW.y, "it rammed right down the screen")
	b.count[3] = 0
	_steps(b, 0.1)
	assert(b.alone() and (not b.up(b.lid)) and b.speed > 200.0, "lid off, and fast")


## The alternate boss of the Earth: the slug down its lane, a short rail, the open chamber.
func _sunder(b: Node2D) -> void:
	b.mark = Vector2(480, 470)
	var slugs := []
	b.ploughed.connect(func(from, to, _half): slugs.append(from.direction_to(to)))
	b.position.y += b.HOVER * 0.6 - b.mid().y  # the kick of a shot can take it up there
	b._loading = 0.5
	_steps(b, 0.5)
	assert(b._loading > 0.9, "there it goes on loading")
	b._loading = b.LOAD - 0.3
	_steps(b, 0.1)
	assert(b.lane.size() == 2 and b.charge > 0.8 and slugs.is_empty(), "a lane first")
	_steps(b, 0.4)
	assert(slugs.size() == 1 and b.lane.is_empty() and b._loading < 0.0 and b._kick > 0.0)
	b.rails[0]._go_down()
	_steps(b, 0.1)
	assert(b.crooked() == -1 and absf(b.aim().angle_to(Vector2.DOWN.rotated(b.rotation))) > 0.2, "it shoots askew")
	var hot := [0]
	b.spat.connect(func(_p, _d): hot[0] += 1)
	b.rails[1]._go_down()
	b._loading = b.LOAD
	_steps(b, 2.0)
	assert(slugs.size() == 1 and hot[0] > 0, "no rails: no slugs, but the chamber")


## The alternate boss of the clouds: lightning with a gap, cells that are lift and tank in one.
func _thunderhead(b: Node2D) -> void:
	b.mark = Vector2(480, 470)
	b._storm = -0.01
	_steps(b, 0.5)
	assert(b.beams.size() == 3 and not b.beams.any(func(x): return x.on), "three of four, lines first")
	_steps(b, b.WARN)
	assert(b.beams.size() == 3 and b.beams.all(func(x): return x.on and x.bolt))
	b.cells["cell_in_l"]._go_down()
	_steps(b, 0.1)
	assert(b.cells_left() == 3 and not b.up(b.coils["coil_out_l"]) and b.up(b.coils["coil_out_r"]), "the outer cell and coil go with it")
	_steps(b, 4.0)
	assert(b.altitude < 0.9 and not b.falling, "it sinks")
	b.cells["cell_in_r"]._go_down()
	_steps(b, 0.1)
	assert(b.falling, "one cell doesn't carry it")


## The alternate boss of the edge of space: the beam, and the sails that feed it.
func _helios(b: Node2D) -> void:
	b.mark = Vector2(480, 470)
	b._gather = 0.0
	_steps(b, 0.5)
	assert(b.beams.size() == 1 and not b.beams[0].on)
	var full: float = b.beams[0].power
	_steps(b, b.AIM)
	assert(b.beams[0].on, "burning")
	var dir0: Vector2 = b.beams[0].dir
	_steps(b, 0.5)
	assert(absf(dir0.angle_to(b.beams[0].dir)) > 0.1, "it sweeps")
	b.sails[0].count[1] = 0  # the strut
	_steps(b, 0.1)
	assert(b.sails_left() == 5 and b.light() < full, "cut off at the strut, less light")
	var fire := [0]
	b.spat.connect(func(_p, _d): fire[0] += 1)
	for l in b.sails:
		if b.up(l):
			l._go_down()
	b._gather = -b.REST
	_steps(b, 0.2)
	assert(b.sails_left() == 0 and fire[0] > 0 and b.health() > 0.3, "the lens alone, throwing fire")


## The alternate boss of space: rocks caught and flung, rings that drift apart into rocks.
func _orrery(b: Node2D) -> void:
	b.mark = Vector2(480, 500)
	for r in main.get_tree().get_nodes_in_group("rocks"):
		r.free()
	assert(b.moons().size() == 3 and b.pieces() == 5)
	var r: Node2D = main.add_rock(main.Rock.image(16.0), b.mid() + Vector2(0, b.ORBIT))
	_steps(b, 0.1)
	assert(b.caught.has(r) and r.velocity == Vector2.ZERO, "caught")
	b._fling_t = 0.0
	b.caught[r] = PI / 2.0
	_steps(b, 0.2)
	assert(b.lane.size() == 2 and b.beams.size() == 1, "its lane, and what pulls it")
	_steps(b, b.AIM)
	assert(not b.caught.has(r) and r.velocity.length() > 300.0 and r.velocity.y > 0.0 and b.lane.is_empty(), "flung")
	r.free()
	var rocks0: int = main.get_tree().get_nodes_in_group("rocks").size()
	b.outer[0]._go_down()
	assert(main.get_tree().get_nodes_in_group("rocks").size() == rocks0 + 1, "a piece of a ring is a rock")
	r = main.add_rock(main.Rock.image(16.0), b.mid() + Vector2(0, b.ORBIT))
	_steps(b, 0.1)
	assert(b.caught.has(r))
	for o in b.outer:
		if b.up(o):
			o._go_down()
	_steps(b, 0.1)
	assert(b.moons().is_empty() and b.caught.is_empty(), "no moons: it lets go")
	for q in main.get_tree().get_nodes_in_group("rocks"):
		q.free()

	# a piece of a ring that is shot away whole leaves nothing behind; and the end of the ship frees the rocks it holds
	clear_sky()
	b = _bring("orrery")
	r = main.add_rock(main.Rock.image(16.0), b.mid() + Vector2(0, b.ORBIT))
	_steps(b, 0.1)
	assert(b.caught.has(r) and r.velocity == Vector2.ZERO)
	b.outer[0].img.fill(Color.TRANSPARENT)
	b.outer[0]._go_down()
	assert(main.get_tree().get_node_count_in_group("rocks") == 1, "no rock out of nothing")
	b._go_down()
	assert(b.caught.is_empty() and is_equal_approx(r.velocity.length(), 60.0), "they drift on")
	r.free()


## The alternate boss of the alien descent: blades thrown and called back, the spear.
func _splinter(b: Node2D) -> void:
	b.mark = Vector2(480, 500)
	assert(b.blades_left() == 14)
	b._throw = 0.0
	_steps(b, 0.1)
	var out: Array = range(14).filter(func(i): return b._state[i] == b.AIMING)
	assert(out.size() == 3 and out.all(func(i): return b.blades[i].lane.size() == 2), "three turn to you")
	_steps(b, b.AIM + 0.1)
	assert(out.all(func(i): return b._state[i] == b.OUT))
	b.blades[out[0]]._go_down()
	b._throw = 99.0
	_steps(b, 6.0)
	assert(b.blades_left() == 13 and b._state[out[1]] == b.HOME and b._state[out[2]] == b.HOME, "called back, but for the one shot down")
	for l in b.blades:
		if b.blades_left() > b.LAST and b.up(l):
			l._go_down()
	_steps(b, 0.1)
	assert(b.phase == b.OPEN)
	b._phase_t = b.REST
	_steps(b, b.GATHER + 0.5)
	assert(b.phase == b.FOLDED and b.lane.size() == 2, "a spear")
	_steps(b, b.DIVE_AIM)
	assert(b.phase == b.PLUNGE)
	_steps(b, 6.0)
	assert(b.phase == b.OPEN and b.blades_left() == b.LAST, "down the screen and back")


## The alternate boss of the alien city: the dark, the holes that light it, the loose fire.
func _black_sun(b: Node2D) -> void:
	b.mark = Vector2(480, 500)
	_steps(b, b.NIGHT + 0.5)
	assert(is_equal_approx(b.gloom.k, b.DARK) and Array(b.gloom.holes).max() < 0.05, "dark, and no light out of it")
	main._update_gloom()
	assert(main.gloom.visible)
	assert(b.glare.is_empty(), "the fire is held in")
	b.shells[0]._go_down()
	b.shells[1]._go_down()
	_steps(b, 0.1)
	assert(b.gloom.holes[0] == 1.0 and b.gloom.holes[2] < 0.05 and not b.up(b.caps[0]) and b.up(b.caps[1]), "a shaft of light")
	for k in range(2, 12 - b.OPEN):
		b.shells[k]._go_down()
	_steps(b, 0.1)
	assert(b.loose() and b.glare.shafts.size() == 1 and not b.glare.on, "loose: one wide shaft")
	_steps(b, b.DIM + 0.1)
	assert(b.glare.on, "it burns")
	b._go_down()
	main._update_gloom()
	assert(not main.gloom.visible, "light again")
