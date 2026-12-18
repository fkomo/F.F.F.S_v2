extends Node2D
## Game loop: player ship (flies toward the mouse; LMB fires the primary, RMB the secondary: one
## weapon per slot, no switching; the laser overheats), scrolling terrain,
## shots both ways, enemy spawner, debris, explosions, rocket ammo drops, game over + restart,
## Esc pause menu (menu.gd).
## Effects: particles (sparks, chips, smoke), muzzle flashes, tracers, explosions and the laser are
## drawn here; glowing ones on an additive layer (fx), the rest normally.

const Enemy := preload("res://enemy.gd")
const Player := preload("res://player.gd")
const Debris := preload("res://debris.gd")
const Terrain := preload("res://terrain.gd")

const VIEW := Vector2(960, 540)
const ENEMY_TYPES := ["res://enemies/war_halo/war_halo.json", "res://enemies/warden/warden.json",
	"res://enemies/hammer/hammer.json", "res://enemies/strider/strider.json", "res://enemies/kite/kite.json"]
const PLAYER_DEF := "res://player/player.json"
const BOSS := "res://enemies/crescent/crescent.json"
const BOSS_AFTER := 10  # kills: then no more enemies, and the boss comes once the sky is clear
const BOSS_Y := 140.0  # where the boss hovers
const BOSS_SHIELD := 500.0
const BOSS_SHIELD_REGEN := 30.0  # per s, after 2 s without hits
const LASER_W := 3  # weapon index of the beam
const HEAT_TIME := 2.5  # s of continuous beam until it overheats
const COOL_RATE := 0.6  # heat lost per s when not firing (overheated: must cool to 0)
const SCROLL_SPEED := 22.0  # ground px/s
const ROCKET_W := 2
const SPAWN_EVERY := 3.0  # s
const ENEMY_GAP := 0.9  # enemies keep this * (sum of half-widths) apart
const ROCKETS_START := 6
const ROCKETS_MAX := 20
const AMMO_DROP := 0.5  # chance a destroyed enemy drops a rocket crate
const AMMO_PER_CRATE := Vector2i(2, 4)
const PICKUP_R := 26.0  # px from the ship's centre

# rate: shots/s, energy: solid pixels a shot chews through, crater: hole radius per pixel hit,
# pellets/spread: shots per trigger fanned over that angle (rad), blast: explodes on first contact,
# shield: drain on an enemy forcefield per shot (laser: per s); a shielded hit stops the shot,
# sound: Sfx name played per trigger pull (the laser's loops while the beam is on)
const WEAPONS := [
	{"name": "Gun", "rate": 16.0, "speed": 760.0, "energy": 12, "crater": 1, "shield": 4.0, "sound": "gun", "color": Color("ffe066")},
	{"name": "Spread", "rate": 4.5, "speed": 620.0, "energy": 6, "crater": 1, "shield": 2.5, "sound": "spread", "pellets": 7,
		"spread": 0.6, "color": Color("ff9f43")},
	{"name": "Rocket", "rate": 2.5, "speed": 140.0, "accel": 900.0, "max_speed": 560.0, "energy": 1,
		"crater": 0, "blast": 42, "shield": 40.0, "sound": "rocket",  # radius 42: 2x the pixels of 30
		"color": Color("dfe6e9")},
	{"name": "Laser", "power": 400.0, "crater": 1, "shield": 90.0, "sound": "laser", "color": Color("7efff5")},  # power: px chewed / s
]
const ENEMY_SHOT := {"speed": 240.0, "energy": 3, "crater": 1, "aim_error": 0.12, "color": Color("ff4d6d")}

var player: Node2D
var primary := 0  # index into WEAPONS
var secondary := 2
var primary_tier := 1  # 1..3, shown on the HUD
var secondary_tier := 1
var heat := 0.0  # laser, 0..1
var overheated := false
var rockets := ROCKETS_START
var pickups := []  # rocket crates, each: {pos, vel, amount}
var kills := 0
var wave_kills := 0  # kills since the last boss
var boss: Node2D  # the boss while it fights
var boss_fight := false
var _boss_task := -1  # WorkerThreadPool task building the next boss
var _boss_next: Node2D
var hud: Node2D  # on its own CanvasLayer: screen shake doesn't move it
var bullets := []  # player shots, each: {pos, vel, energy, w}
var enemy_bullets := []  # each: {pos, vel, energy}
var cooldown := 0.0  # primary
var cooldown2 := 0.0  # secondary
var spawn_t := 1.0
var gun := 0
var time := 0.0
var ground: ColorRect
var blasts := []  # each: [pos: Vector2, radius: float, age: float]
var laser_from := Vector2.ZERO
var laser_end := Vector2.ZERO  # where the beam stops this frame
var laser_on := false
var laser_hit := false  # beam ends on a hull (not off screen)
var _laser_acc := 0.0
var particles := []  # each: {pos, vel, life, t, color, size, drag, grow, glow}
var muzzles := []  # muzzle / impact flashes, each: [pos, dir, age, color, size]
var shake := 0.0
var fx: Node2D  # additive-blended layer on top of everything
var cam: Camera2D
var terrain := Terrain.new()  # what lies under a crash site
var rings := []  # expanding splash / dust rings, each: {pos, r, grow, t, life, color}
var scars := []  # crash sites riding on the ground: crater + wreck + smoke, or an oil slick on water
var scar_layer: Node2D  # just above the ground, below debris and ships
var buildings := []  # each: {w: world px centre, size, style, roof, ruin, t}
var _gen_row := 0  # topmost building cell row generated so far
const CELL := 16  # building grid, world px
const ROOFS := [Color("8a3b2e"), Color("6e4a35"), Color("4d5866"), Color("7a6a4a")]
const MAX_SCARS := 80
const SLICK_TIME := 12.0  # s an oil slick takes to fade
const SMOKE_TIME := 7.0  # s a big wreck keeps smoking
const HIT_HULL := 1
const HIT_PLATE := 2
# Fuel tanks: their force is sqrt(tank pixels), so a bigger tank throws everything further
const SHOCK_REACH := 6.0  # shockwave reach, x force
const SHOCK_PUSH := 22.0  # px/s shove at point blank, x force
const SHOCK_SHIELD := 3.0  # shield drain at point blank, x force
const SHRAPNEL := 1.4  # flying fragments, x force
const SHRAPNEL_SPEED := Vector2(240.0, 13.0)  # px/s: base + x force
var flying := []  # tank fragments still aloft: {d: Debris, src: ship id, prev: last position}
var shrapnel := []  # tank fragments in the air: {pos, vel, t, life, color, size, src}
const AIR_SPEED := 70.0  # px/s the air streams down the screen past flying ships (smoke trails)
const MAX_PARTICLES := 1200
const MUZZLE_TIME := 0.07


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN
	ground = ColorRect.new()  # oversized so screen shake never shows its edge
	ground.position = Vector2(-8, -8)
	ground.size = VIEW + Vector2(16, 16)
	ground.z_index = -10
	ground.mouse_filter = Control.MOUSE_FILTER_IGNORE  # else it swallows clicks (LMB restart)
	ground.material = ShaderMaterial.new()
	ground.material.shader = preload("res://terrain.gdshader")
	ground.material.set_shader_parameter("size", ground.size)
	terrain.seed = randf()
	ground.material.set_shader_parameter("seed", terrain.seed)
	add_child(ground)
	scar_layer = Node2D.new()
	scar_layer.z_index = -9
	scar_layer.draw.connect(_draw_scars)
	add_child(scar_layer)
	player = Player.new(PLAYER_DEF)
	player.position = Vector2(VIEW.x / 2, VIEW.y - 60)
	player.target = player.position
	player.bounds = Rect2(Vector2.ZERO, VIEW)
	_add_body(player)
	player.destroyed.connect(func(_p: Vector2): Sfx.play("game_over"))
	fx = Node2D.new()
	fx.z_index = 1
	var mat := CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	fx.material = mat
	fx.draw.connect(_draw_fx)
	add_child(fx)
	cam = Camera2D.new()
	cam.anchor_mode = Camera2D.ANCHOR_MODE_FIXED_TOP_LEFT
	add_child(cam)
	add_child(preload("res://menu.gd").new())
	var hud_layer := CanvasLayer.new()
	hud_layer.layer = 5
	add_child(hud_layer)
	hud = Node2D.new()
	hud.draw.connect(_draw_hud)
	hud_layer.add_child(hud)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and not _alive():
		get_tree().reload_current_scene()


func _alive() -> bool:
	return is_instance_valid(player) and not player.is_queued_for_deletion()


func _process(delta: float) -> void:
	time += delta
	laser_on = false
	cooldown -= delta
	cooldown2 -= delta
	var lasering := false
	if _alive():
		player.target = get_global_mouse_position()
		if Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and cooldown <= 0.0:
			cooldown = 1.0 / WEAPONS[primary].rate
			_fire(WEAPONS[primary])
		if Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
			if secondary == LASER_W:
				lasering = _fire_laser(delta)
			elif cooldown2 <= 0.0:
				_fire_rocket()
	Sfx.loop("laser", laser_on, laser_from)
	if not lasering:
		heat = maxf(0.0, heat - COOL_RATE * delta)
		overheated = overheated and heat > 0.0
	ground.material.set_shader_parameter("scroll", time * SCROLL_SPEED)

	_move_bullets(delta)
	_move_enemy_bullets(delta)
	_move_shrapnel(delta)
	_move_flying()
	_rams()
	_separate()
	_update_pickups(delta)

	_spawning(delta)

	for b in blasts:
		b[2] += delta
	blasts = blasts.filter(func(b): return b[2] < 0.35)
	_update_fx(delta)
	queue_redraw()
	fx.queue_redraw()
	scar_layer.queue_redraw()
	hud.queue_redraw()


## Waves of enemies until BOSS_AFTER kills; then nothing new until the sky is clear, the boss comes
## and stays until it goes down, and the waves start over.
func _spawning(delta: float) -> void:
	if boss_fight:
		if is_instance_valid(boss):
			return
		boss_fight = false  # a freed node doesn't compare equal to null, hence the flag
		boss = null
		wave_kills = 0
	if wave_kills >= BOSS_AFTER:
		if _boss_task < 0:  # building it takes ~0.3 s: do it off the main thread while the sky clears
			_boss_task = WorkerThreadPool.add_task(func(): _boss_next = Enemy.new(BOSS))
		if WorkerThreadPool.is_task_completed(_boss_task) and get_tree().get_nodes_in_group("enemies").is_empty():
			WorkerThreadPool.wait_for_task_completion(_boss_task)
			_boss_task = -1
			boss = _add_enemy(_boss_next, Vector2(VIEW.x / 2.0, -_boss_next.H / 2.0))
			boss_fight = true
			boss.hover_y = BOSS_Y
			boss.speed = 70.0
			boss.fire_interval = Vector2(1.2, 2.2)
			boss.shield_max = BOSS_SHIELD
			boss.shield = BOSS_SHIELD
			boss.shield_regen = BOSS_SHIELD_REGEN
			boss.shield_delay = 2.0
			Sfx.play("shield_down", boss.position, 4.0)
		return
	spawn_t -= delta
	if spawn_t <= 0.0:
		spawn_t = SPAWN_EVERY
		var x := _free_spawn_x()
		if not is_nan(x):  # no room up top: skip this one
			spawn_enemy(ENEMY_TYPES.pick_random(), Vector2(x, -70.0))


## Shots leave from the player's surviving guns (lose a wing, lose its gun).
func _fire(w: Dictionary) -> void:
	var guns: PackedVector2Array = player.gun_positions()
	if guns.is_empty():
		return
	var n: int = w.get("pellets", 1)
	var spread: float = w.get("spread", 0.0)
	var from := guns[0] if n > 1 else guns[gun % guns.size()]
	gun += 1
	for i in n:
		var a := 0.0 if n == 1 else lerpf(-spread / 2, spread / 2, float(i) / (n - 1))
		var vel := Vector2(0, -w.speed).rotated(player.rotation + a)
		bullets.append({"pos": from, "vel": vel, "energy": w.energy, "w": w})
	_muzzle(from, Vector2.UP.rotated(player.rotation), w.color, 7.0 if n > 1 or w.has("blast") else 5.0)
	Sfx.play(w.sound, from)


## Secondary rocket: limited ammo. Returns true if one left.
func _fire_rocket() -> bool:
	if rockets <= 0 or player.gun_positions().is_empty():
		return false
	rockets -= 1
	cooldown2 = 1.0 / WEAPONS[ROCKET_W].rate
	_fire(WEAPONS[ROCKET_W])
	return true


func _on_enemy_destroyed(pos: Vector2) -> void:
	kills += 1
	wave_kills += 1
	if randf() < AMMO_DROP:
		pickups.append({"pos": pos, "vel": Vector2(randf_range(-20, 20), 45),
			"amount": randi_range(AMMO_PER_CRATE.x, AMMO_PER_CRATE.y)})


## Crates drift down; flying over one collects it (only up to ROCKETS_MAX, the rest stays).
func _update_pickups(delta: float) -> void:
	for c in pickups:
		c.pos += c.vel * delta
		c.vel.x = move_toward(c.vel.x, 0.0, delta * 20.0)
		if _alive() and c.pos.distance_to(player.position) < PICKUP_R and rockets < ROCKETS_MAX:
			var take: int = mini(c.amount, ROCKETS_MAX - rockets)
			rockets += take
			c.amount -= take
			Sfx.play("pickup", c.pos)
			_muzzle(c.pos, Vector2.UP, Color("ffe066"), 9.0)
			for i in 8:
				_spark(c.pos, Vector2.from_angle(i * TAU / 8) * 90.0, 0.3, Color("ffe066"))
	pickups = pickups.filter(func(c): return c.amount > 0 and c.pos.y < VIEW.y + 20)


## Pixel-perfect impact: damages whatever enemy pixel is at p. Returns 0 for a miss, HIT_HULL, or
## HIT_PLATE when it struck armor (the shot glances off: bright sparks, a ricochet ping).
## dir: travel direction of the shot (sparks fly back out of the hole); ZERO = no effects.
func _impact(enemies: Array, p: Vector2, w: Dictionary, dir := Vector2.ZERO) -> int:
	for e in enemies:
		var local: Vector2 = e.to_local(p)
		var c: Color = e.color_at(local)
		if e.hit(local, w.crater):
			var plate: bool = e.last_armored
			if w.has("blast"):
				e.blast(local, w.blast)
			elif plate and dir != Vector2.ZERO:
				_ricochet_fx(p, dir)
			elif dir != Vector2.ZERO:
				_hit_fx(p, dir, w.color, c)
				Sfx.play("hit", p)
			return HIT_PLATE if plate else HIT_HULL
	return 0


## A shot glancing off a plate: white-hot sparks skipping off at a shallow angle, a flash, a ping.
func _ricochet_fx(p: Vector2, dir: Vector2) -> void:
	var off := (-dir).rotated(randf_range(-1.0, 1.0) * 0.6 + (PI * 0.35 if randf() < 0.5 else -PI * 0.35))
	for i in 5:
		_spark(p, off.rotated(randf_range(-0.35, 0.35)) * randf_range(180, 380), randf_range(0.12, 0.3),
			Color(0.85, 0.95, 1.0), 1.0, 4.0)
	muzzles.append([p, off, 0.0, Color(0.8, 0.9, 1.0), 6.0])
	Sfx.play("ricochet", p)


## The enemy whose shield is up at global p, or null.
func _shield_at(enemies: Array, p: Vector2) -> Node2D:
	for e in enemies:
		if e.shield_covers(p):
			return e
	return null


func _on_screen(p: Vector2) -> bool:
	return Rect2(Vector2(-10, -10), VIEW + Vector2(20, 20)).has_point(p)


## Bullets move 1 px per step so they can't tunnel through thin parts.
func _move_bullets(delta: float) -> void:
	var enemies := get_tree().get_nodes_in_group("enemies")
	for b in bullets:
		if b.w.has("accel"):
			b.vel = b.vel.normalized() * minf(b.vel.length() + b.w.accel * delta, b.w.max_speed)
			var back: Vector2 = b.pos - b.vel.normalized() * 4.0
			_spark(back, -b.vel * 0.1 + _rnd(12.0), randf_range(0.4, 0.8), Color(0.6, 0.6, 0.65, 0.3), 2.0, 2.0, 8.0, false)
			_spark(back, -b.vel * 0.3 + _rnd(30.0), randf_range(0.08, 0.16), Color(1.0, 0.6, 0.2), 1.0, 4.0)
		var steps := maxi(1, ceili(b.vel.length() * delta))
		var step: Vector2 = b.vel * delta / steps
		for s in steps:
			b.pos += step
			var sh := _shield_at(enemies, b.pos)
			if sh:  # forcefield takes the whole shot
				sh.shield_hit(b.pos, b.w.shield)
				_hit_fx(b.pos, b.vel.normalized(), sh.shield_color, Color.TRANSPARENT)
				Sfx.play("shield", b.pos, -3.0)
				if b.w.has("blast"):
					_explosion(b.pos, 6.0)
				b.energy = 0
				break
			var got := _impact(enemies, b.pos, b.w, b.vel.normalized())
			if got:
				b.energy = 0 if got == HIT_PLATE else b.energy - 1  # plates stop a shot dead
				if b.energy <= 0:
					break
	bullets = bullets.filter(func(b): return b.energy > 0 and _on_screen(b.pos))


## Enemy shots: the shield bubble absorbs them; with the shield down they chew hull pixels.
func _move_enemy_bullets(delta: float) -> void:
	var alive := _alive()
	for b in enemy_bullets:
		var steps := maxi(1, ceili(b.vel.length() * delta))
		var step: Vector2 = b.vel * delta / steps
		for s in steps:
			b.pos += step
			if not alive:
				continue
			if player.shield_covers(b.pos) and player.shield_hit(b.pos):
				b.energy = 0
				_hit_fx(b.pos, b.vel.normalized(), Color("7efff5"), Color.TRANSPARENT)
				Sfx.play("shield_down" if player.shield <= 0.0 else "shield", b.pos)
			else:
				var c: Color = player.color_at(player.to_local(b.pos))
				if player.hit(player.to_local(b.pos), ENEMY_SHOT.crater):
					b.energy -= 1
					_hit_fx(b.pos, b.vel.normalized(), ENEMY_SHOT.color, c)
					Sfx.play("hit_player", b.pos)
			if b.energy <= 0:
				break
	enemy_bullets = enemy_bullets.filter(func(b): return b.energy > 0 and _on_screen(b.pos))


## A spawn x where the new enemy won't overlap one still near the top, NAN if there is none.
func _free_spawn_x() -> float:
	for attempt in 12:
		var x := randf_range(70.0, VIEW.x - 70.0)
		var ok := true
		for e in get_tree().get_nodes_in_group("enemies"):
			if e.position.y < 120.0 and absf(e.position.x - x) < e.W * 1.1:
				ok = false
				break
		if ok:
			return x
	return NAN


## Enemies push each other apart so they never overlap (falling wrecks don't count).
func _separate() -> void:
	var es := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.intangible)
	for i in es.size():
		for j in range(i + 1, es.size()):
			var a: Node2D = es[i]
			var b: Node2D = es[j]
			var min_d: float = (a.W + b.W) * 0.5 * ENEMY_GAP
			var d := a.position - b.position
			var l := d.length()
			if l < min_d:
				var push := (d / l if l > 0.01 else Vector2.RIGHT) * (min_d - l) * 0.5
				a.position += push
				b.position -= push


## Player vs enemy planes: overlapping pixels grind away (see player.ram). Falling planes are below us.
func _rams() -> void:
	if not _alive():
		return
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e.intangible and not e.is_queued_for_deletion() \
				and e.position.distance_to(player.position) < (e.W + player.W) * 0.71:
			player.ram(e)


func _on_enemy_shoot(from: Vector2) -> void:
	var dir := Vector2.DOWN
	if _alive():
		dir = from.direction_to(player.position)
	dir = dir.rotated(randf_range(-ENEMY_SHOT.aim_error, ENEMY_SHOT.aim_error))
	enemy_bullets.append({"pos": from, "vel": dir * ENEMY_SHOT.speed, "energy": ENEMY_SHOT.energy})
	_muzzle(from, dir, ENEMY_SHOT.color, 5.0)
	Sfx.play("enemy_shot", from)


## Hitscan beam from the nose gun along the ship's heading; burns `power` px/s, so sweeping it slices parts off.
## Heats up while held; at full heat it shuts off until it has cooled right down.
## Returns true if the beam fired this frame.
func _fire_laser(delta: float) -> bool:
	var guns: PackedVector2Array = player.gun_positions()
	if guns.is_empty() or overheated:
		return false
	heat = minf(1.0, heat + delta / HEAT_TIME)
	overheated = heat >= 1.0
	if overheated:
		Sfx.play("overheat", player.position)
	var w: Dictionary = WEAPONS[LASER_W]
	var enemies := get_tree().get_nodes_in_group("enemies")
	_laser_acc += w.power * delta
	var dir := Vector2.UP.rotated(player.rotation)
	laser_from = guns[0]
	laser_on = true
	laser_hit = false
	var p := laser_from
	while _on_screen(p):  # 1 px steps, like bullets
		var sh := _shield_at(enemies, p)
		if sh:  # the beam splashes on the forcefield until it gives
			sh.shield_hit(p, w.shield * delta)
			laser_hit = true
			_hit_fx(p - dir, dir, sh.shield_color, Color.TRANSPARENT, 1)
			break
		if _impact(enemies, p, w):
			laser_hit = true
			_laser_acc -= 1.0
			if _laser_acc < 1.0:
				break
		else:
			laser_hit = false
			p += dir
	laser_end = p
	_laser_acc = minf(_laser_acc, 1.0)  # no banking burn while the beam hits nothing
	if laser_hit:  # burning: a few sparks per frame at the contact point
		var tip := p - dir
		var c := Color.TRANSPARENT
		for e in enemies:
			c = e.color_at(e.to_local(p))
			if c.a > 0:
				break
		_hit_fx(tip, dir, w.color, c, 2)
	return true


func spawn_enemy(def_path: String, pos: Vector2) -> Node2D:
	var e := _add_enemy(Enemy.new(def_path), pos)
	e.speed = randf_range(25.0, 45.0)
	return e


func _add_enemy(e: Node2D, pos: Vector2) -> Node2D:
	e.position = pos
	e.shoot.connect(_on_enemy_shoot)
	e.destroyed.connect(_on_enemy_destroyed)
	e.crashed.connect(func(p: Vector2): _on_crash(p, clampf(e.W / 120.0, 1.0, 2.5), e.texture, e.rotation, e.scale.x))
	e.add_to_group("enemies")
	_add_body(e)
	return e


func _add_body(b: Node2D) -> void:
	b.z_index = -1  # bullets, beams and explosions draw on top
	b.add_to_group("bodies")
	b.debris.connect(_on_debris)
	b.exploded.connect(_explosion)
	b.tank_blew.connect(_shockwave)
	b.fragment.connect(_on_fragment.bind(b.get_instance_id()))
	add_child(b)


## A tank fragment (see destructible._fracture): debris that may first fly clear through the air.
func _on_fragment(img: Image, pos: Vector2, vel: Vector2, rot: float, air: float, src: int) -> void:
	var d := _on_debris(img, pos, vel, rot)
	d.air = air
	if air > 0.0:
		flying.append({"d": d, "src": src, "prev": pos})


## Thrown fragments still aloft smash into any ship but their own on the way (1 px steps along the
## path since last frame): a hole sized by the chunk, or a shield hit; the chunk then drops.
func _move_flying() -> void:
	var bodies := get_tree().get_nodes_in_group("bodies")
	for f in flying:
		var d: Node2D = f.d
		if not is_instance_valid(d) or not d.airborne():
			f.done = true
			continue
		var path: Vector2 = d.position - f.prev
		var steps := maxi(1, ceili(path.length()))
		for s in steps:
			var q: Vector2 = f.prev + path * float(s + 1) / steps
			for b in bodies:
				if b.get_instance_id() == f.src or b.is_queued_for_deletion():
					continue
				var hit := false
				if b.shield_covers(q):
					b.shield_hit(q, 4.0 + d.size)
					hit = true
				elif b.hit(b.to_local(q), clampi(int(d.size / 6.0), 1, 4)):
					_hit_fx(q, path.normalized(), Color(1.0, 0.6, 0.2), b.color_at(b.to_local(q)), 4)
					Sfx.play("hit", q)
					hit = true
				if hit:
					d.drop_now()
					d.vel *= 0.25
					f.done = true
					break
			if f.get("done", false):
				break
		f.prev = d.position
	flying = flying.filter(func(f): return not f.get("done", false))


func _on_debris(img: Image, pos: Vector2, vel: Vector2, rot: float) -> Node2D:
	var d := Debris.new()
	d.texture = ImageTexture.create_from_image(img)
	d.position = pos
	d.rotation = rot
	d.vel = vel
	d.spin = randf_range(-3.0, 3.0)
	d.z_index = -2
	d.size = sqrt(img.get_used_rect().get_area())
	d.landed.connect(func(p: Vector2, size: float):
		if size >= 4.0:  # specks vanish without a trace
			_on_crash(p, clampf(size / 60.0, 0.12, 0.7), d.texture, d.rotation, d.scale.x))
	add_child(d)
	return d


func _rnd(r: float) -> Vector2:
	return Vector2(randf_range(-r, r), randf_range(-r, r))


## One particle. glow: drawn additively (sparks, embers); else normal blend (smoke, chips).
## grow: size gained per second; drag: fraction of speed lost per second.
func _spark(pos: Vector2, vel: Vector2, life: float, color: Color, size := 1.0, drag := 3.0,
		grow := 0.0, glow := true) -> void:
	if particles.size() < MAX_PARTICLES:
		particles.append({"pos": pos, "vel": vel, "life": life, "t": 0.0, "color": color,
			"size": size, "drag": drag, "grow": grow, "glow": glow})


func _muzzle(pos: Vector2, dir: Vector2, color: Color, size: float) -> void:
	muzzles.append([pos, dir, 0.0, color, size])
	for i in 3:
		_spark(pos, dir.rotated(randf_range(-0.5, 0.5)) * randf_range(80, 200), randf_range(0.05, 0.12),
			color.lightened(0.4))


## Shot hitting a hull: hot sparks back out of the hole, a chip of the hit pixel's own colour, a flash.
func _hit_fx(p: Vector2, dir: Vector2, color: Color, chip: Color, sparks := 3) -> void:
	for i in sparks:
		_spark(p, (-dir).rotated(randf_range(-1.1, 1.1)) * randf_range(80, 260), randf_range(0.15, 0.35),
			color.lightened(0.3), 1.0, 5.0)
	if chip.a > 0:
		_spark(p, (-dir).rotated(randf_range(-1.5, 1.5)) * randf_range(20, 90), randf_range(0.4, 0.8),
			chip, 1.0, 2.0, 0.0, false)
	if randf() < 0.6:
		muzzles.append([p, -dir, 0.0, color, 5.0])


func _explosion(p: Vector2, r: float) -> void:
	blasts.append([p, r, 0.0])
	Sfx.play("boom_big" if r >= 20.0 else "boom", p, linear_to_db(clampf(r / 14.0, 0.35, 1.0)))
	shake = minf(shake + r * 0.2, 6.0)
	for i in int(r * 2.5):
		var v := Vector2.from_angle(randf() * TAU) * randf_range(0.3, 1.0) * r * 9.0
		_spark(p + _rnd(r * 0.3), v, randf_range(0.25, 0.7), Color(1.0, randf_range(0.4, 0.85), 0.15), 1.0, 3.0)
	for i in int(r * 0.8):
		var v := Vector2.from_angle(randf() * TAU) * randf_range(5, r * 2.5)
		_spark(p + _rnd(r * 0.5), v, randf_range(0.6, 1.2), Color(0.3, 0.3, 0.32, 0.6), r * 0.25, 1.5, r * 0.6, false)


## A fuel tank going up. Its force is sqrt(tank pixels): a fireball, a shock ring that shoves every
## ship within SHOCK_REACH x force and blasts a dent into its near side (what its shield can't
## soak), weaker with distance, and red-hot fragments of the ship flung outward through the air
## that hole whatever they hit before they drop. A dent or fragment reaching another tank sets it off.
func _shockwave(source: Node2D, p: Vector2, r: float, size: int) -> void:
	var force := sqrt(float(size))
	_explosion(p, maxf(r, force) * 1.4)
	var reach := force * SHOCK_REACH
	rings.append({"pos": p, "r": r, "grow": reach * 2.6, "t": 0.0, "life": 0.4, "color": Color(1.0, 0.95, 0.8, 0.9)})
	rings.append({"pos": p, "r": r * 0.5, "grow": reach * 1.6, "t": 0.0, "life": 0.55, "color": Color(1.0, 0.6, 0.25, 0.6)})
	shake = minf(shake + force * 0.5, 10.0)
	Sfx.play("boom_big", p, 3.0)
	_fling_shrapnel(source, p, r, force)
	for b in get_tree().get_nodes_in_group("bodies"):
		if b == source or b.is_queued_for_deletion() or b.intangible:
			continue
		var to: Vector2 = b.global_position - p
		var gap := maxf(0.0, to.length() - maxf(b.W, b.H) * 0.4)  # roughly to its near edge
		if gap > reach:
			continue
		var f := 1.0 - gap / reach
		var dir := to.normalized() if to.length() > 0.01 else Vector2.DOWN
		b.knock += dir * SHOCK_PUSH * force * f
		b.rotation += randf_range(-0.25, 0.25) * f
		var q := p
		for step in int(to.length()) + 1:  # first solid pixel facing the blast
			if b.color_at(b.to_local(q)).a > 0.0:
				break
			q += dir
		if b.shield_covers(q):  # the shield soaks what it can; the rest still dents the hull
			var held: float = b.shield
			b.shield_hit(q, SHOCK_SHIELD * force * f)
			f *= clampf(1.0 - held / (SHOCK_SHIELD * force * f), 0.0, 1.0)
		if f > 0.0 and b.color_at(b.to_local(q)).a > 0.0:
			b.blast(b.to_local(q), int(2.0 + force * 0.5 * f))


## Fragments of the ship's own hull (colours from around the tank) thrown out in all directions.
func _fling_shrapnel(source: Node2D, p: Vector2, r: float, force: float) -> void:
	var src_img: Image = source.img0
	var c0: Vector2 = source.to_local(p) + Vector2(source.W, source.H) / 2.0
	for i in int(force * SHRAPNEL):
		var col := Color(0.4, 0.4, 0.42)
		for tries in 6:  # a solid pixel near the tank
			var v := (c0 + Vector2.from_angle(randf() * TAU) * randf() * (r + 4.0)).floor()
			if v.x >= 0 and v.y >= 0 and v.x < source.W and v.y < source.H and src_img.get_pixelv(v).a > 0.5:
				col = src_img.get_pixelv(v)
				break
		var vel := Vector2.from_angle(randf() * TAU) * (SHRAPNEL_SPEED.x + SHRAPNEL_SPEED.y * force) * randf_range(0.5, 1.2)
		shrapnel.append({"pos": p + _rnd(r * 0.5), "vel": vel + source.velocity, "t": 0.0,
			"life": randf_range(0.5, 1.0), "color": col, "size": randi_range(2, 3), "src": source.get_instance_id(),
			"crater": 1 + int(force / 14.0)})


## Fragments fly 1 px per step like bullets; they hole any ship but their own (player: the shield
## takes it if up). Spent ones drop to the ground as tiny debris.
func _move_shrapnel(delta: float) -> void:
	var bodies := get_tree().get_nodes_in_group("bodies")
	for f in shrapnel:
		f.t += delta
		f.vel *= maxf(0.0, 1.0 - 1.0 * delta)
		var steps := maxi(1, ceili(f.vel.length() * delta))
		var step: Vector2 = f.vel * delta / steps
		for s in steps:
			f.pos += step
			for b in bodies:
				if b.get_instance_id() == f.src or b.is_queued_for_deletion():
					continue
				if b.shield_covers(f.pos):
					b.shield_hit(f.pos, 6.0)
					f.t = INF
				elif b.hit(b.to_local(f.pos), f.crater):
					_hit_fx(f.pos, f.vel.normalized(), Color(1.0, 0.6, 0.2), f.color, 2)
					f.t = INF
				if f.t == INF:
					break
			if f.t == INF:
				break
		if f.t >= f.life and f.t != INF and f.size >= 2:  # spent: falls out of the sky
			var img := Image.create(f.size, f.size, false, Image.FORMAT_RGBA8)
			img.fill(f.color)
			_on_debris(img, f.pos, f.vel * 0.3, randf() * TAU)
	shrapnel = shrapnel.filter(func(f): return f.t < f.life and _on_screen(f.pos))


## Something hits the ground: splash on water, sand cloud on sand, fire and dirt elsewhere.
## k: 1 = a whole stalled ship; debris passes less (by chunk size), so small bits make small hits.
## tex / rot / tex_scale: what fell, left lying burnt in the crater (sinks in water).
func _on_crash(p: Vector2, k := 1.0, tex: Texture2D = null, rot := 0.0, tex_scale := 0.3) -> void:
	var kind := terrain.kind(p - ground.position, time * SCROLL_SPEED)
	var specks := PackedVector2Array()  # scattered wreckage / dirt around the site
	for i in 4 + int(14 * k):
		specks.append(Vector2.from_angle(randf() * TAU) * 16.0 * k * randf_range(1.0, 1.9))
	_hit_buildings(p, 18.0 * k)
	scars.append({"x": p.x, "gy": p.y - floorf(time * SCROLL_SPEED), "r": 18.0 * k, "kind": kind, "t": 0.0,
		"tex": null if kind == "water" else tex, "rot": rot, "scale": tex_scale, "specks": specks,
		"pit": _blob(14, 0.7, 1.3, true), "rim": _blob(20, 1.25, 1.95, false),
		"smoke": SMOKE_TIME if k >= 0.5 and kind != "water" else 0.0})
	if scars.size() > MAX_SCARS:
		scars.pop_front()
	shake = minf(shake + 2.5 * k * k, 6.0)
	var n := func(count: float) -> int: return 2 + int(count * k)
	Sfx.play("splash" if kind == "water" else "thud", p, linear_to_db(clampf(k, 0.25, 1.0)))
	if kind == "water":
		rings.append({"pos": p, "r": 8.0 * k, "grow": 80.0 * k, "t": 0.0, "life": 1.0, "color": Color(0.85, 0.95, 1.0, 0.9)})
		rings.append({"pos": p, "r": 4.0 * k, "grow": 40.0 * k, "t": 0.0, "life": 1.6, "color": Color(0.55, 0.8, 0.9, 0.7)})
		for i in n.call(60):  # droplets thrown out
			var v := Vector2.from_angle(randf() * TAU) * randf_range(40, 200) * (0.4 + 0.6 * k)
			_spark(p + _rnd(4.0 * k), v, randf_range(0.4, 0.9), Color(0.8, 0.93, 1.0), 1.0, 2.5, 0.0, false)
		for i in n.call(16):  # spray and foam hanging over the spot
			_spark(p + _rnd(10.0 * k), _rnd(20.0 * k), randf_range(1.0, 1.8), Color(0.9, 0.97, 1.0, 0.55),
				1.0 + k, 2.0, 9.0 * k, false)
		return
	if k >= 0.5:  # big wrecks burn; small chunks just thud
		_explosion(p, (14.0 if kind == "land" else 10.0) * k)
	var dirt := Color(0.82, 0.7, 0.47) if kind == "sand" else Color(0.32, 0.26, 0.18)
	for i in n.call(14):  # clods
		_spark(p + _rnd(5.0 * k), Vector2.from_angle(randf() * TAU) * randf_range(50, 130) * (0.4 + 0.6 * k),
			randf_range(0.3, 0.7), dirt.darkened(randf() * 0.3), 1.0, 3.0, 0.0, false)
	if kind == "sand":
		rings.append({"pos": p, "r": 8.0 * k, "grow": 40.0 * k, "t": 0.0, "life": 1.1, "color": Color(dirt, 0.6)})
		for i in n.call(26):  # rolling dust cloud
			var v := Vector2.from_angle(randf() * TAU) * randf_range(15, 70) * k
			_spark(p + _rnd(6.0 * k), v, randf_range(1.2, 2.4), Color(dirt.lightened(randf() * 0.15), 0.45),
				randf_range(2.0, 4.0) * k + 1.0, 1.2, randf_range(6.0, 12.0) * k, false)
	elif k < 0.5:  # puff of smoke and earth
		for i in n.call(6):
			_spark(p + _rnd(3.0), _rnd(15.0), randf_range(0.6, 1.1), Color(0.3, 0.28, 0.25, 0.5), 1.5, 1.5, 6.0 * k, false)


## Unit outline of n points with radii in lo..hi: smooth = lumpy crater wall, else spiky ejecta rays.
## Stretched up to 1.4x along a random direction so no two crash sites look alike.
func _blob(n: int, lo: float, hi: float, smooth: bool) -> PackedVector2Array:
	var r := []
	for i in n:
		r.append(randf_range(lo, hi))
	var stretch := randf_range(1.0, 1.4)
	var ang := randf() * TAU
	var out := PackedVector2Array()
	for i in n:
		var ri: float = (r[i - 1] + 2.0 * r[i] + r[(i + 1) % n]) / 4.0 if smooth else r[i]
		var v := Vector2.from_angle(i * TAU / n) * ri
		v.x *= stretch
		out.append(v.rotated(ang))
	return out


## A unit outline placed at p, scaled by s.
func _place(shape: PackedVector2Array, p: Vector2, s: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	for v in shape:
		out.append(p + v * s)
	return out


## Damaged spots on every ship trail smoke into the air stream; badly hit ones throw embers.
func _smoke_trails(delta: float) -> void:
	for b in get_tree().get_nodes_in_group("bodies"):
		if b.is_queued_for_deletion():
			continue
		for i in b.smoke.size():
			var heat: float = minf(b.smoke_heat[i], 10.0)
			if randf() >= delta * (3.0 + 2.5 * heat):
				continue
			var at: Vector2 = b.to_global(b.smoke[i] + Vector2(0.5, 0.5) - Vector2(b.W, b.H) / 2.0)
			var g := randf_range(0.16, 0.3) if heat > 6.0 else randf_range(0.55, 0.72)  # light wisps, then black
			_spark(at, Vector2(randf_range(-6, 6), AIR_SPEED * randf_range(0.8, 1.1)), randf_range(0.9, 1.5),
				Color(g, g, g * 0.95, 0.95), 2.0, 0.0, 2.0 + 0.3 * heat, false)
			if heat >= 5.0 and randf() < 0.3:
				_spark(at, Vector2(randf_range(-20, 20), AIR_SPEED * 1.3), randf_range(0.15, 0.35),
					Color(1.0, randf_range(0.4, 0.7), 0.15), 1.0, 1.0)


func _update_fx(delta: float) -> void:
	_smoke_trails(delta)
	for g in rings:
		g.t += delta
	rings = rings.filter(func(g): return g.t < g.life)
	var sy := floorf(time * SCROLL_SPEED)
	for c in scars:
		c.t += delta
		if c.t < c.smoke and randf() < delta * 14.0:  # smoke column drifting off with the wind
			var at := Vector2(c.x, c.gy + sy) + _rnd(c.r * 0.3)
			var fade: float = 1.0 - c.t / c.smoke
			_spark(at, Vector2(7.0, SCROLL_SPEED) + _rnd(4.0), randf_range(1.8, 3.0), Color(0.18, 0.17, 0.16, 0.4 * fade),
				2.0, 0.0, 7.0, false)
			if randf() < 0.4 * fade:
				_spark(at, Vector2(0, SCROLL_SPEED) + _rnd(10.0), randf_range(0.2, 0.5), Color(1.0, 0.55, 0.15), 1.0, 1.0)
	scars = scars.filter(func(c): return c.gy + sy < VIEW.y + 60 and (c.kind != "water" or c.t < SLICK_TIME))
	_grow_buildings()
	for b in buildings:
		if b.ruin:
			b.t += delta
			if b.t < SMOKE_TIME * 1.5 and randf() < delta * 10.0:  # burning ruin
				var at := _screen(b.w) + _rnd(b.size.x * 0.3)
				_spark(at, Vector2(6.0, SCROLL_SPEED) + _rnd(4.0), randf_range(1.5, 2.6), Color(0.2, 0.19, 0.18, 0.45),
					2.0, 0.0, 6.0, false)
	buildings = buildings.filter(func(b): return _screen(b.w).y < VIEW.y + 40)
	for q in particles:
		q.t += delta
		q.pos += q.vel * delta
		q.vel *= maxf(0.0, 1.0 - q.drag * delta)
	particles = particles.filter(func(q): return q.t < q.life)
	for m in muzzles:
		m[2] += delta
	muzzles = muzzles.filter(func(m): return m[2] < MUZZLE_TIME)
	shake = move_toward(shake, 0.0, delta * 25.0)
	cam.offset = _rnd(shake).round()


func _draw_particle(c: CanvasItem, q: Dictionary) -> void:
	var k: float = q.t / q.life
	var col: Color = q.color
	col.a *= 1.0 - k
	var size: float = q.size + q.grow * q.t
	if q.glow and q.vel.length() > 50.0:  # fast sparks streak
		c.draw_line(q.pos - q.vel * 0.035, q.pos, col, 1.0)
	elif size <= 1.5:
		c.draw_rect(Rect2(q.pos.floor(), Vector2.ONE), col)
	else:
		c.draw_circle(q.pos.floor(), size, col)


## Additive layer: everything that glows.
func _draw_fx() -> void:
	for b in bullets:
		var w: Dictionary = b.w
		var head: Vector2 = b.pos.floor() + Vector2(0.5, 0.5)
		if w.has("blast"):  # rocket exhaust flame
			var back: Vector2 = head - b.vel.normalized() * 4.0
			fx.draw_circle(back, randf_range(1.5, 3.0), Color(1.0, 0.55, 0.15, 0.8))
			fx.draw_circle(back, 6.0, Color(1.0, 0.4, 0.1, 0.15))
			continue
		var tail: Vector2 = head - b.vel * 0.03  # tracer length scales with speed
		fx.draw_line(tail, head, Color(w.color, 0.22), 4.0)
		fx.draw_line(tail.lerp(head, 0.3), head, Color(w.color, 0.9), 2.0)
		fx.draw_line(tail.lerp(head, 0.75), head, Color.WHITE, 1.0)
		fx.draw_circle(head, 2.5, Color(w.color, 0.35))
	for b in enemy_bullets:
		var head: Vector2 = b.pos.floor() + Vector2(0.5, 0.5)
		fx.draw_line(head - b.vel * 0.05, head, Color(ENEMY_SHOT.color, 0.35), 2.0)
		fx.draw_circle(head, 3.5, Color(ENEMY_SHOT.color, 0.25))
		fx.draw_circle(head, 1.5, ENEMY_SHOT.color.lightened(0.5))
	if laser_on:
		var c: Color = WEAPONS[LASER_W].color
		var a := laser_from
		var z := laser_end
		fx.draw_line(a, z, Color(c, randf_range(0.08, 0.16)), 9.0)
		fx.draw_line(a, z, Color(c, 0.45), 3.0)
		fx.draw_line(a, z, Color(1, 1, 1, 0.9), 1.0)
		fx.draw_circle(a, randf_range(2.5, 4.0), Color(c, 0.7))
		if laser_hit:
			fx.draw_circle(z, randf_range(3.0, 6.0), Color(c, 0.5))
			fx.draw_circle(z, 2.0, Color.WHITE)
	for m in muzzles:
		var k: float = m[2] / MUZZLE_TIME
		var col: Color = (m[3] as Color).lightened(0.5)
		col.a = 1.0 - k
		var d: Vector2 = m[1]
		var s: float = m[4] * (1.0 - 0.5 * k)
		fx.draw_line(m[0], m[0] + d * s * 1.8, col, 2.0)  # long spike forward
		fx.draw_line(m[0] - d.orthogonal() * s * 0.7, m[0] + d.orthogonal() * s * 0.7, col, 1.0)
		fx.draw_circle(m[0], s * 0.6, Color(col, col.a * 0.7))
		fx.draw_circle(m[0], s * 1.4, Color(col, col.a * 0.2))
	for q in particles:
		if q.glow:
			_draw_particle(fx, q)
	for f in shrapnel:  # red-hot streak behind each fragment
		var heat: float = 1.0 - f.t / f.life
		fx.draw_line(f.pos, f.pos - f.vel * 0.04, Color(1.0, 0.5, 0.15, 0.7 * heat), 2.0)
	for c in pickups:  # pulsing glow so crates stand out on any ground
		var k := 0.5 + 0.5 * sin(time * 6.0)
		fx.draw_circle(c.pos.floor(), 13.0 + 3.0 * k, Color(1.0, 0.85, 0.3, 0.12 + 0.1 * k))
	for b in blasts:
		var k: float = b[2] / 0.35
		var r: float = b[1]
		fx.draw_circle(b[0], r * (0.5 + 0.5 * k), Color(1.0, 0.7 - 0.4 * k, 0.25, 0.8 * (1.0 - k)))
		fx.draw_circle(b[0], r * 0.5 * (1.0 - k), Color(1, 1, 0.9, 1.0 - k))  # white-hot core
		fx.draw_arc(b[0], r * (0.8 + 2.2 * k), 0, TAU, 32, Color(1.0, 0.8, 0.5, 0.5 * (1.0 - k)), 1.0)


## World ground pixel -> screen (the ground rect sits at ground.position and scrolls down).
func _screen(w: Vector2) -> Vector2:
	return w + ground.position + Vector2(0, floorf(time * SCROLL_SPEED))


## Fills building cells down from the top of the screen as new ground scrolls in. Each candidate
## cell asks terrain.site() (CPU copy of the shader) whether a building fits beside a road there.
func _grow_buildings() -> void:
	var top := -40.0 - ground.position.y - floorf(time * SCROLL_SPEED)  # world y just above the screen
	if buildings.is_empty() and _gen_row == 0:
		_gen_row = int(ceil((VIEW.y + 40.0 - ground.position.y - floorf(time * SCROLL_SPEED)) / CELL))
	while _gen_row * CELL > top:
		_gen_row -= 1
		for cx in int(ground.size.x / CELL) + 1:
			if randf() < 0.45:
				continue
			var w := Vector2(cx * CELL, _gen_row * CELL) + Vector2(randf_range(3, CELL - 3), randf_range(3, CELL - 3)).floor()
			var style := terrain.site(w) - 1
			if style < 0:
				continue
			var size := Vector2(randi_range(7, 10), randi_range(6, 8)) if style == 0 else \
				(Vector2(randi_range(10, 15), randi_range(8, 11)) if style == 1 else Vector2.ONE * randi_range(6, 8))
			if randf() < 0.5:
				size = Vector2(size.y, size.x)
			buildings.append({"w": w, "size": size, "style": style, "roof": ROOFS.pick_random(), "ruin": false, "t": 0.0})


## A crash of radius r at screen point p flattens every building it touches: each one blows up.
func _hit_buildings(p: Vector2, r: float) -> void:
	for b in buildings:
		if b.ruin:
			continue
		var at := _screen(b.w)
		if at.distance_to(p) > r + b.size.length() * 0.5:
			continue
		b.ruin = true
		var s: float = b.size.length()
		_explosion(at, 5.0 + s * 0.5)
		for i in int(6 + s):  # roof tiles and bricks flying
			_spark(at + _rnd(s * 0.3), Vector2.from_angle(randf() * TAU) * randf_range(30, 120), randf_range(0.4, 0.9),
				(b.roof as Color).darkened(randf() * 0.4), 1.0, 3.0, 0.0, false)


## Buildings, top-down pixel art lit from the top-left like the ground (dimmed to sit in it):
## pitched roofs (light and dark halves along the ridge), flat roofs with a vent, round tanks.
## Ruins: a scorched heap of rubble with a few roof chunks.
func _draw_buildings() -> void:
	const DIM := 0.75
	for b in buildings:
		var at := _screen(b.w).floor()
		var sz: Vector2 = b.size
		var r := Rect2(at - (sz / 2.0).floor(), sz)
		var roof: Color = b.roof
		if b.ruin:
			scar_layer.draw_rect(r.grow(2), Color(0.06, 0.05, 0.04, 0.75))
			for i in 7:
				var q := r.position + Vector2((i * 37) % int(sz.x), (i * 23) % int(sz.y))
				scar_layer.draw_rect(Rect2(q, Vector2(2, 1 + i % 2)), (roof * DIM).darkened(0.2 + 0.1 * (i % 3)))
			continue
		scar_layer.draw_rect(Rect2(r.position + Vector2(2, 2), sz), Color(0, 0, 0, 0.35))  # shadow
		match b.style:
			0:  # house: ridge along the long side
				scar_layer.draw_rect(r, (roof * 0.55) * DIM)
				var inner := r.grow(-1)
				if sz.x >= sz.y:
					var half := floorf(inner.size.y / 2.0)
					scar_layer.draw_rect(Rect2(inner.position, Vector2(inner.size.x, half)), roof.lightened(0.15) * DIM)
					scar_layer.draw_rect(Rect2(inner.position + Vector2(0, half), Vector2(inner.size.x, inner.size.y - half)), roof * 0.8 * DIM)
					scar_layer.draw_rect(Rect2(inner.position + Vector2(0, half), Vector2(inner.size.x, 1)), roof.lightened(0.35) * DIM)
				else:
					var half := floorf(inner.size.x / 2.0)
					scar_layer.draw_rect(Rect2(inner.position, Vector2(half, inner.size.y)), roof.lightened(0.15) * DIM)
					scar_layer.draw_rect(Rect2(inner.position + Vector2(half, 0), Vector2(inner.size.x - half, inner.size.y)), roof * 0.8 * DIM)
					scar_layer.draw_rect(Rect2(inner.position + Vector2(half, 0), Vector2(1, inner.size.y)), roof.lightened(0.35) * DIM)
			1:  # flat roof with a raised rim and a vent box
				var g := Color(0.55, 0.56, 0.55)
				scar_layer.draw_rect(r, g * 0.6 * DIM)
				scar_layer.draw_rect(r.grow(-1), g * 0.85 * DIM)
				scar_layer.draw_rect(Rect2(r.position, Vector2(sz.x, 1)), g * 1.15 * DIM)
				scar_layer.draw_rect(Rect2(r.position, Vector2(1, sz.y)), g * 1.1 * DIM)
				scar_layer.draw_rect(Rect2(r.position + Vector2(2, 2), Vector2(3, 2)), g * 0.5 * DIM)
			2:  # round tank
				var c := r.get_center()
				var rad := sz.x / 2.0
				scar_layer.draw_circle(c, rad, Color(0.45, 0.46, 0.44) * DIM)
				scar_layer.draw_circle(c, rad - 1.0, Color(0.68, 0.68, 0.64) * DIM)
				scar_layer.draw_circle(c - Vector2(1, 1), rad * 0.4, Color(0.85, 0.85, 0.8) * DIM)


## Crash sites, drawn on the ground layer so they scroll away with it.
func _draw_scars() -> void:
	_draw_buildings()
	var sy := floorf(time * SCROLL_SPEED)
	for c in scars:
		var p := Vector2(c.x, c.gy + sy).floor()
		var r: float = c.r
		if c.kind == "water":  # oil slick with a sheen and floating bits
			var a: float = 1.0 - c.t / SLICK_TIME
			scar_layer.draw_colored_polygon(_place(c.pit, p, r * 1.4 + c.t * 0.8), Color(0.04, 0.06, 0.09, 0.35 * a))
			scar_layer.draw_colored_polygon(_place(c.pit, p + Vector2(r * 0.3, -r * 0.2), r * 0.7 + c.t * 0.5),
				Color(0.35, 0.25, 0.45, 0.16 * a))
			for q in c.specks:
				scar_layer.draw_rect(Rect2((p + q * 0.7).floor(), Vector2.ONE), Color(0.15, 0.15, 0.17, a))
			continue
		var ejecta := Color(0.85, 0.75, 0.52, 0.35) if c.kind == "sand" else Color(0.2, 0.16, 0.1, 0.45)
		scar_layer.draw_colored_polygon(_place(c.rim, p, r), ejecta)  # thrown-out earth, ragged rays
		var wall := _place(c.pit, p, r)
		scar_layer.draw_colored_polygon(wall, Color(0.07, 0.06, 0.05, 0.7))
		scar_layer.draw_colored_polygon(_place(c.pit, p + Vector2(r, r) * 0.08, r * 0.55), Color(0.02, 0.02, 0.02, 0.8))
		wall.append(wall[0])
		scar_layer.draw_polyline(_place(wall, Vector2(-1, -1), 1.0), Color(ejecta.lightened(0.25), 0.5), 1.0)  # sunlit lip
		for q in c.specks:
			scar_layer.draw_rect(Rect2((p + q).floor(), Vector2.ONE), Color(0.05, 0.05, 0.05, 0.8))
		if c.tex:  # the burnt wreck itself
			scar_layer.draw_set_transform(p, c.rot, Vector2.ONE * c.scale)
			scar_layer.draw_texture(c.tex, -c.tex.get_size() / 2.0, Color(0.3, 0.27, 0.25))
			scar_layer.draw_set_transform(Vector2.ZERO)


func _draw() -> void:
	for g in rings:
		var k: float = g.t / g.life
		var col: Color = g.color
		col.a *= 1.0 - k
		draw_arc(g.pos.floor(), g.r + g.grow * g.t * (1.0 - 0.5 * k), 0, TAU, 40, col, 2.0 if k < 0.5 else 1.0)
	for q in particles:
		if not q.glow:
			_draw_particle(self, q)
	for f in shrapnel:
		draw_rect(Rect2(f.pos.floor() - Vector2.ONE * floorf(f.size / 2.0), Vector2.ONE * f.size), f.color)
	for c in pickups:  # rocket crate: box with a little rocket, blinking rim
		var p: Vector2 = c.pos.floor()
		draw_rect(Rect2(p + Vector2(-4, 0), Vector2(16, 16)), Color(0, 0, 0, 0.3))  # shadow
		draw_rect(Rect2(p - Vector2(8, 8), Vector2(16, 16)), Color("4a5a3a"))
		draw_rect(Rect2(p - Vector2(8, 8), Vector2(16, 16)), Color("ffe066") if fmod(time, 0.5) < 0.25 else Color("a08a3a"), false, 1.0)
		draw_line(p + Vector2(0, -5), p + Vector2(0, 5), Color("dfe6e9"), 2.0)
		draw_line(p + Vector2(0, -5), p + Vector2(0, -2), Color("e84a3c"), 2.0)
		draw_line(p + Vector2(-2, 5), p + Vector2(2, 5), Color("8a8f98"), 1.0)  # fins
	for b in bullets:
		if b.w.has("blast"):  # rocket body
			var d: Vector2 = b.vel.normalized()
			draw_line(b.pos - d * 4.0, b.pos, Color("8a8f98"), 2.0)
			draw_line(b.pos - d * 1.0, b.pos + d, Color("e84a3c"), 2.0)


## Oldschool cockpit HUD (pixui.gd): riveted frames with title plates, icon gauges, an LCD kill
## counter with boss-wave progress; one weapon per slot (icon well, name, tier badge), and the
## secondary's own ammo readout (rocket rack, laser heat).
const UI := preload("res://pixui.gd")
const ICON := {"Gun": "gun", "Spread": "spread", "Rocket": "rocket", "Laser": "laser"}
const KIND := {"Gun": "KINETIC", "Spread": "SCATTER", "Rocket": "EXPLOSIVE", "Laser": "BEAM"}


## Weapon block inside a frame's screen s: icon well on the left, tier badge on the right, name
## between them at y (relative). Returns the free strip under the name (for ammo readouts).
func _hud_weapon(s: Rect2, w: Dictionary, tier: int, y: float) -> Rect2:
	var well := Rect2(s.position + Vector2(4, 4), Vector2(34, 34))
	UI.slot(hud, well, true, w.color)
	UI.icon(hud, well.position + Vector2(10, 10), ICON[w.name], w.color.lightened(0.25), 2)
	var badge := Rect2(s.end.x - 32, s.position.y + 4, 28, 34)
	UI.insignia(hud, badge, tier, time)
	var x := well.end.x + 6
	UI.big(hud, Vector2(x, s.position.y + y), w.name.to_upper(), UI.WHITE, 1, UI.MIST)
	return Rect2(x, s.position.y + y + 13, badge.position.x - 6 - x, s.end.y - 4 - (s.position.y + y + 13))


func _draw_hud() -> void:
	var alive := _alive()
	var blink := fmod(time, 0.4) < 0.2
	var sh: float = player.shield / player.SHIELD_MAX if alive else 0.0
	var hull: float = player.integrity() if alive else 0.0  # cockpit / core, whichever is closest to failing

	# top left: status
	var hc := UI.GREEN if hull > 0.5 else (UI.YELLOW if hull > 0.25 else UI.RED)
	var s := UI.frame(hud, Rect2(6, 6, 178, 58), UI.CYAN, hc if hull > 0.25 or blink else UI.SLATE)
	for row in 2:
		var y := s.position.y + 7 + row * 20
		var k := sh if row == 0 else hull
		var col := UI.CYAN if row == 0 else hc
		UI.icon(hud, Vector2(s.position.x + 4, y), "shield" if row == 0 else "hull", col)
		if row == 0 or hull > 0.25 or blink:
			UI.gauge(hud, Vector2(s.position.x + 15, y - 1), 16, k, col, 5, 6)
		var v := "%d" % roundi(k * 100)
		UI.text(hud, Vector2(s.end.x - 4 - UI.text_width(v), y), v, col)
	hud.draw_rect(Rect2(s.position.x + 4, s.position.y + 20, s.size.x - 8, 1), Color.BLACK)  # row divider
	hud.draw_rect(Rect2(s.position.x + 4, s.position.y + 21, s.size.x - 8, 1), Color(UI.STEEL, 0.35))

	# top right: kills, and progress toward the next boss under it
	s = UI.frame(hud, Rect2(VIEW.x - 6 - 138, 6, 138, 58), UI.YELLOW)
	UI.icon(hud, s.position + Vector2(6, 7), "skull", UI.MIST, 2)
	UI.lcd(hud, Vector2(s.end.x - 7 - UI.big_width("00000", 2), s.position.y + 5), "%05d" % kills, UI.YELLOW, 2, UI.ORANGE)
	var by := s.position.y + 29
	if boss_fight:
		UI.text(hud, Vector2(s.position.x + 6, by), "BOSS", UI.RED if blink else UI.ORANGE)
	else:
		UI.text(hud, Vector2(s.position.x + 6, by), "WAVE", UI.STEEL)
	UI.gauge(hud, Vector2(s.position.x + 33, by - 1), BOSS_AFTER, 1.0 if boss_fight else float(wave_kills) / BOSS_AFTER,
		UI.RED if boss_fight else UI.ORANGE, 7, 4)

	# top centre: the boss's hull and shield while it fights
	if boss_fight and is_instance_valid(boss):
		s = UI.frame(hud, Rect2(VIEW.x / 2 - 173, 6, 346, 58), UI.RED, UI.RED if blink else UI.ORANGE)
		for row in 2:
			var y := s.position.y + 7 + row * 20
			var k: float = boss.health() if row == 0 else boss.shield / boss.shield_max
			var col: Color = UI.ORANGE if row == 0 else boss.shield_color
			UI.icon(hud, Vector2(s.position.x + 4, y), "hull" if row == 0 else "shield", col)
			UI.gauge(hud, Vector2(s.position.x + 15, y - 1), 40, k, col, 6, 6)
			var v := "%d" % roundi(k * 100)
			UI.text(hud, Vector2(s.end.x - 4 - UI.text_width(v), y), v, col)
		hud.draw_rect(Rect2(s.position.x + 4, s.position.y + 20, s.size.x - 8, 1), Color.BLACK)

	# bottom left: primary
	var w: Dictionary = WEAPONS[primary]
	s = UI.frame(hud, Rect2(6, VIEW.y - 6 - 58, 182, 58), w.color)
	var strip := _hud_weapon(s, w, primary_tier, 10)
	UI.text(hud, strip.position + Vector2(0, 2), KIND[w.name], UI.STEEL)

	# bottom right: secondary, with its own ammo readout
	w = WEAPONS[secondary]
	s = UI.frame(hud, Rect2(VIEW.x - 6 - 232, VIEW.y - 6 - 58, 232, 58), w.color,
		UI.RED if (overheated or (secondary == ROCKET_W and rockets == 0)) and blink else Color(0, 0, 0, 0))
	strip = _hud_weapon(s, w, secondary_tier, 6)
	if secondary == ROCKET_W:  # rocket rack: one little rocket per round, count on the right
		var n := "%02d" % rockets
		UI.text(hud, Vector2(strip.end.x - UI.text_width(n), strip.position.y + 6), n, UI.RED if rockets == 0 and blink else UI.WHITE)
		for i in ROCKETS_MAX:
			var rp := strip.position + Vector2(i * 6 % 60, 1 + i / 10 * 9)
			if i < rockets:
				hud.draw_rect(Rect2(rp + Vector2(1, 0), Vector2(1, 1)), UI.RED)
				hud.draw_rect(Rect2(rp + Vector2(0, 1), Vector2(3, 5)), UI.WHITE)
				hud.draw_rect(Rect2(rp + Vector2(2, 1), Vector2(1, 5)), UI.MIST)
				hud.draw_rect(Rect2(rp + Vector2(0, 6), Vector2(3, 1)), UI.STEEL)
			else:
				hud.draw_rect(Rect2(rp + Vector2(0, 1), Vector2(3, 6)), Color(UI.SLATE, 0.6))
	else:  # laser heat
		var heat_col := UI.ORANGE if heat < 0.7 else UI.RED
		UI.icon(hud, strip.position + Vector2(0, 2), "heat", heat_col if heat > 0.05 else UI.STEEL)
		if not overheated or blink:
			UI.gauge(hud, strip.position + Vector2(10, 1), 12, heat, heat_col, 4, 6)
		UI.text(hud, strip.position + Vector2(78, 2), "OVERHEAT" if overheated else "%d%%" % roundi(heat * 100), UI.RED if overheated else UI.STEEL)

	if not alive:
		s = UI.frame(hud, Rect2(VIEW.x / 2 - 163, VIEW.y / 2 - 43, 326, 88), UI.RED, UI.RED if blink else UI.SLATE)
		UI.stripes(hud, Rect2(s.position.x + 4, s.position.y + 4, s.size.x - 8, 4), UI.YELLOW, Color.BLACK)
		UI.big_centered(hud, s.get_center().x, s.position.y + 14, "SHIP DESTROYED", UI.ORANGE, 2, UI.RED, true)
		var cap := "LMB"
		var lw := UI.text_width("  RESTART") + UI.text_width(cap) + 8
		var lx := floorf(s.get_center().x - lw / 2.0)
		UI.keycap(hud, Vector2(lx, s.position.y + 46), cap, blink)
		UI.text(hud, Vector2(lx + UI.text_width(cap) + 8, s.position.y + 49), "  RESTART", UI.MIST)
		UI.stripes(hud, Rect2(s.position.x + 4, s.end.y - 8, s.size.x - 8, 4), UI.YELLOW, Color.BLACK)
