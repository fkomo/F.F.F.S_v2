extends "res://enemy.gd"
## The Urchin: turns, and flings the spines on the player's side as real pieces of itself (`flung`; main._on_flung lets them hole
## whatever they meet). A flung spine grows back; one that was shot off doesn't. With no spines left its eye is bare.

const FLING := 5  # spines per volley, at most
const SIDE := 1.2  # rad off the player a spine may point and still go
const LEAN := 0.35  # how much of that it is turned toward the player as it goes
const SPINE_SPEED := 200.0
const WARN := 0.6  # s the spines glow first
const GROW_WAIT := 4.0  # s until a flung spine starts to grow back ...
const GROW_TIME := 2.0  # ... and until it is whole

var _spines := []  # per gun: {p: part, px: its pixels from the root out, wait: s, grown: how many of px are back; -1 = not growing}


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	fire_interval = Vector2(2.0, 3.2)
	var px := {}  # part + 1 -> the pixels of that spine
	for g in guns:
		var p := _part_at(int(g.x), int(g.y))
		_spines.append({"p": p, "px": px.get_or_add(p + 1, []), "wait": 0.0, "grown": -1})
	var mid := Vector2(W, H) / 2.0
	for i in W * H:
		if px.has(part[i]):
			px[part[i]].append(i)
	for s in _spines:
		s.px.sort_custom(func(a, b): return Vector2(a % W, a / W).distance_squared_to(mid) < Vector2(b % W, b / W).distance_squared_to(mid))


## The spines that would go now: whole enough to have a tip, and pointing at the player's side.
func _loaded_spines() -> Array:
	var aim := position.direction_to(mark) if mark.is_finite() else Vector2.DOWN
	var able := range(guns.size()).filter(func(g): return _spines[g].grown < 0 and _gun_solid(guns[g]) * 2 > gun_px[g] \
		and absf(_dir(g).angle_to(aim)) < SIDE)
	able.sort_custom(func(a, b): return absf(_dir(a).angle_to(aim)) < absf(_dir(b).angle_to(aim)))
	return able.slice(0, FLING)


func _dir(g: int) -> Vector2:
	return (guns[g] + Vector2(0.5, 0.5) - Vector2(W, H) / 2.0).rotated(rotation).normalized()


func charge_points() -> PackedVector2Array:
	var out := PackedVector2Array()
	for g in _loaded_spines():
		out.append(to_global(guns[g] + Vector2(0.5, 0.5) - Vector2(W, H) / 2.0))
	return out


func _fire(delta: float) -> void:
	_grow(delta)
	if not _reload(delta, WARN):
		return
	var go := _loaded_spines()
	if go.is_empty():
		_fire_t = 0.3
		return
	_fire_t = randf_range(fire_interval.x, fire_interval.y)
	var aim := position.direction_to(mark) if mark.is_finite() else Vector2.DOWN
	for g in go:
		var s: Dictionary = _spines[g]
		var px := PackedInt32Array(s.px.filter(func(i): return part[i] != 0))
		var lean := _dir(g).angle_to(aim) * LEAN
		var cut := _cut_out(px)
		s.wait = GROW_WAIT
		s.grown = 0
		flung.emit(cut[0], to_global(cut[1]), _dir(g).rotated(lean) * SPINE_SPEED, rotation + lean)
	dirty = true


## Flung spines grow back from their roots, as long as the rim there still stands.
func _grow(delta: float) -> void:
	for s in _spines:
		if s.grown < 0:
			continue
		s.wait -= delta
		if s.wait > 0.0:
			continue
		var upto := mini(s.px.size(), int(s.px.size() * -s.wait / GROW_TIME) + 1)
		while s.grown < upto:
			var i: int = s.px[s.grown]
			if part[i] == 0 and _touches(i):
				_restore(i)
				dirty = true
			s.grown += 1
		if s.grown >= s.px.size():
			s.grown = -1


func takes_refit() -> bool:
	return false
