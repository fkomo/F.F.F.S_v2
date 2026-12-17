extends Sprite2D
## A chunk of pixels torn off an enemy. Drifts, spins, fades out.

var vel := Vector2.ZERO
var spin := 0.0
var life := 2.5


func _process(delta: float) -> void:
	position += vel * delta
	vel.y += 30.0 * delta
	rotation += spin * delta
	life -= delta
	modulate.a = clampf(life, 0.0, 1.0)
	if life <= 0.0:
		queue_free()
