extends "res://enemy.gd"
## The Wraith: fades out while it slips from place to place and is solid only around its bursts (`unseen`: homing shots, drones
## and the like lose it). It can be hit all the time, and what is damaged never fades (faded.gdshader). It has no shield.

const FAINT := 0.13  # how much of it shows when faded
const FADE := 3.0  # per s
const WARN := 0.7  # s it is solid before a burst ...
const AFTER := 0.8  # ... and after it
const VOLLEYS := 3
const VOLLEY_GAP := 0.14  # s
const STRAY := Vector2(150.0, 50.0)  # px from its place in the formation it slips to
const GLIMMER := 0.35  # its lamps, faded, where it has no shadow to give it away

var fade := 1.0  # 1 = solid
var _left := 0  # volleys left of this burst
var _solid := 0.0  # s it still stays solid
var _home := Vector2.INF  # its real place


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	shield_max = 0.0
	shield = 0.0
	fire_interval = Vector2(2.4, 3.8)
	_fire_t = 2.5
	material = ShaderMaterial.new()
	material.shader = preload("res://faded.gdshader")
	material.set_shader_parameter("whole", ImageTexture.create_from_image(img0))


func _tick(delta: float) -> void:
	super(delta)
	_solid -= delta
	var show_it := falling or diving or _solid > 0.0 or charge > 0.0 or stun > 0.0
	fade = move_toward(fade, 1.0 if show_it else 0.0, FADE * delta)
	unseen = fade < 0.5
	lamp_power = minf(lamp_power, maxf(fade, GLIMMER if Stages.now.shadow == 0.0 else 0.0))
	material.set_shader_parameter("show", lerpf(FAINT, 1.0, fade))


func _fire(delta: float) -> void:
	if not _reload(delta, VOLLEY_GAP if _left > 0 else WARN):
		return
	if _left == 0:
		_left = VOLLEYS
	_left -= 1
	_solid = AFTER
	for g in gun_positions():
		shoot.emit(g, front.rotated(rotation))
	_fire_t = VOLLEY_GAP
	if _left == 0:
		_fire_t = randf_range(fire_interval.x, fire_interval.y)
		_slip()


## Picks the next spot to appear at.
func _slip() -> void:
	if squad.is_empty():
		return
	if not _home.is_finite():
		_home = slot
	var view := get_viewport_rect().size if is_inside_tree() else Vector2(960, 540)
	slot = _home + Vector2(randf_range(-STRAY.x, STRAY.x), randf_range(-STRAY.y, STRAY.y))
	slot.x = clampf(squad.at.x + slot.x, 60.0, view.x - 60.0) - squad.at.x


func takes_refit() -> bool:
	return false
