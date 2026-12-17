extends Sprite2D
## A chunk of pixels torn off a ship. Falls out of the sky like a stalled enemy (top-down view:
## it tumbles, shrinks and darkens), then hits the ground: `landed` lets main.gd pick a splash,
## dust cloud or fire sized by the chunk.

signal landed(pos: Vector2, size: float)

const FALL_TIME := Vector2(1.0, 1.8)  # s, random per piece

var vel := Vector2.ZERO
var spin := 0.0
var size := 1.0  # ~ chunk edge in px; scales the impact
var _t := 0.0
var _fall := 1.4


func _ready() -> void:
	_fall = randf_range(FALL_TIME.x, FALL_TIME.y)


func _process(delta: float) -> void:
	_t += delta
	var k := _t / _fall
	position += vel * delta
	vel *= maxf(0.0, 1.0 - 0.8 * delta)  # air drag
	rotation += spin * delta
	scale = Vector2.ONE * lerpf(1.0, 0.3, k)
	modulate = Color.WHITE.darkened(0.6 * k)
	if k >= 1.0:
		landed.emit(global_position, size)
		queue_free()
