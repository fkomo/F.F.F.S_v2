extends "res://enemy.gd"
## The Hive: an unarmed, turning honeycomb with a wasp in each of its six cells, which it launches one by one (`launched`; main
## makes the wasp.gd). A wasp still in its cell is a tank: one hit blows the cell off. A launched one leaves an open ring.

const LAUNCH_EVERY := 3.0  # s
const OUT_MAX := 3  # wasps in the air at once
const WARN := 0.8  # s the cell glows first

var out := []  # its wasps in the air (main adds them)
var _next := -1  # wasp (part) that goes next


func _ready_wasp(p: int) -> bool:
	return explosive[p] > 0 and count[p] == total[p] and count[skeleton[p]] > 0


func _fire(delta: float) -> void:
	out = out.filter(func(w): return is_instance_valid(w) and not w.falling)
	if _next < 0 or not _ready_wasp(_next):  # the full cell nearest the player
		var full := range(skeleton.size()).filter(_ready_wasp)
		_next = -1
		for p in full:
			if _next < 0 or not mark.is_finite() or _cell(p).distance_to(mark) < _cell(_next).distance_to(mark):
				_next = p
	if _next < 0 or out.size() >= OUT_MAX or not mark.is_finite() or squad.get("fast", false):
		_fire_t = maxf(_fire_t, WARN)
		return
	if not _reload(delta, WARN):
		return
	_fire_t = LAUNCH_EVERY
	var at := _cell(_next)
	explosive[_next] = 0  # gone, not blown
	for i in W * H:
		if part[i] == _next + 1:
			_clear(i % W, i / W)
	dirty = true
	_next = -1
	launched.emit(at, rotation)


func _cell(p: int) -> Vector2:
	return to_global(centroid[p] + Vector2(0.5, 0.5) - Vector2(W, H) / 2.0)


func charge_points() -> PackedVector2Array:
	return PackedVector2Array([_cell(_next)]) if _next >= 0 else PackedVector2Array()


## Its wasps are no fuel: with all of them gone it still flies on its cells.
func out_of_fuel() -> bool:
	return false
