extends Sprite2D
## A chunk of pixels torn off a ship. Falls out of the sky like a stalled enemy (top-down view:
## it tumbles, shrinks toward ground size and meets its shadow), then hits the ground: `landed`
## lets main.gd pick a splash, dust cloud or fire sized by the chunk.
## Tank fragments first stay aloft for `air` s, flung outward at full size (main.gd checks them
## against ships), then fall like the rest; drop_now() ends that early when one hits something.
## The stage (stages/stages.gd `now`) sets how long the fall takes and how fast it slows; where it burns up
## the piece glows as it goes, and in space it never falls: it drifts and spins at a constant speed until it
## leaves the screen.

signal landed(pos: Vector2, size: float)

const Body := preload("res://destructible.gd")
const Stages := preload("res://stages/stages.gd")

const FALL_TIME := Vector2(1.0, 1.8)  # s, random per piece

var vel := Vector2.ZERO
var spin := 0.0
var size := 1.0  # ~ chunk edge in px; scales the impact
var air := 0.0
var glide := false  # a flung spine: keeps its speed and heading while aloft
var pace := 1.0  # how fast time runs for it (main: slow time, for a flung spine)
var _t := 0.0
var _fall := 1.4
var _shadow: Sprite2D


func _ready() -> void:
	_fall = randf_range(FALL_TIME.x, FALL_TIME.y) * Stages.now.fall
	_shadow = Body.make_shadow(self)


func airborne() -> bool:
	return _t < air


func drop_now() -> void:
	air = minf(air, _t)


## 0 while aloft, then up to 1 when it lands.
func fallen() -> float:
	return clampf((_t - air) / _fall, 0.0, 1.0)


func _process(delta: float) -> void:
	delta *= pace
	_t += delta
	position += vel * delta
	var drag: float = Stages.now.drag
	if _t < air:  # still flying out at full height
		if not glide:
			vel *= maxf(0.0, 1.0 - 0.6 * drag * delta)
			rotation += spin * 2.0 * delta
		if _shadow:
			Body.lift_to(self, _shadow, 1.0)
		return
	if Stages.now.falls == "drift":  # nothing to fall to: out of the picture at the speed it has
		rotation += spin * delta
		if _shadow:
			_shadow.visible = false
		if not get_viewport_rect().grow(60.0).has_point(position):
			queue_free()
		return
	var k := (_t - air) / _fall
	vel *= maxf(0.0, 1.0 - 0.8 * drag * delta)  # air drag
	rotation += spin * delta
	modulate = Color.WHITE.darkened(0.45 * minf(k, 1.0))
	if Stages.now.falls == "burn":  # glows hotter as it burns up, and is gone before the end
		modulate = Color.WHITE.lerp(Color(1.0, 0.55, 0.25), minf(k * 1.5, 1.0))
		modulate.a = clampf((1.0 - k) * 3.0, 0.0, 1.0)
	if _shadow:
		Body.lift_to(self, _shadow, maxf(0.0, 1.0 - k * k))
	if k >= 1.0:
		landed.emit(global_position, size)
		queue_free()
