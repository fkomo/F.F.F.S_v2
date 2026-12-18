extends Sprite2D
## A chunk of pixels torn off a ship. Falls out of the sky like a stalled enemy (top-down view:
## it tumbles, shrinks toward ground size and meets its shadow), then hits the ground: `landed`
## lets main.gd pick a splash, dust cloud or fire sized by the chunk.

signal landed(pos: Vector2, size: float)

const Body := preload("res://destructible.gd")

const FALL_TIME := Vector2(1.0, 1.8)  # s, random per piece

var vel := Vector2.ZERO
var spin := 0.0
var size := 1.0  # ~ chunk edge in px; scales the impact
var _t := 0.0
var _fall := 1.4
var _shadow: Sprite2D


func _ready() -> void:
	_fall = randf_range(FALL_TIME.x, FALL_TIME.y)
	_shadow = Body.make_shadow(self)


func _process(delta: float) -> void:
	_t += delta
	var k := _t / _fall
	position += vel * delta
	vel *= maxf(0.0, 1.0 - 0.8 * delta)  # air drag
	rotation += spin * delta
	modulate = Color.WHITE.darkened(0.45 * minf(k, 1.0))
	if _shadow:
		Body.lift_to(self, _shadow, maxf(0.0, 1.0 - k * k))
	if k >= 1.0:
		landed.emit(global_position, size)
		queue_free()
