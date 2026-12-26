extends "res://enemy.gd"
## A body with its own pixels that belongs to another ship, its `host`, and goes where that puts it: a jaw of the Maw
## (maw.gd), a link of the Serpent (serpent_link.gd), a blade of the Cyclone (blade.gd). Shots, blasts and rams treat it like any ship. While the
## host lives they share one shield, the host's. It is no kill of its own; without its host it falls.

var host: Node2D


func _init(def_path: String, owner_ship: Node2D, flip := false) -> void:
	super(def_path, flip)
	host = owner_ship
	kin = host.kin
	minor = true
	led = true
	shield_regen = 0.0  # the host's recharges
	_share()


func hosted() -> bool:
	return is_instance_valid(host) and not host.is_queued_for_deletion()


## The share of its pixels that is left.
func left() -> float:
	var n := 0.0
	var all := 0.0
	for p in count.size():
		n += count[p]
		all += total[p]
	return n / all


func _share() -> void:
	shield = host.shield if hosted() and not falling else 0.0
	shield_max = host.shield_max if hosted() else 0.0
	shield_color = host.shield_color if hosted() else shield_color


func shield_hit(p: Vector2, cost := -1.0) -> bool:
	_share()
	if not super(p, cost):
		return false
	host.shield = shield
	_struck()
	return true


## It is the host's shield that waits.
func _struck() -> void:
	super()
	if hosted():
		host._struck()


func _shield_tick(delta: float) -> void:
	super(delta)
	_share()


## What its host doesn't fire for it has ways of its own (blade.gd); a turret can (battery.gd).
func takes_refit() -> bool:
	return false


## Pinned to its host: at `at`, turned to `rot`, as high and as dark as it.
func pin(at: Vector2, rot: float) -> void:
	position = at
	rotation = rot
	velocity = host.velocity
	altitude = host.altitude
	modulate = host.modulate
	z_index = host.z_index
	intangible = host.intangible
	stun = maxf(stun, host.stun)  # stunned together, whichever was struck
	host.stun = stun


## Pinned with its pivot (destructible.gd) at global `at`, turned to `rot`.
func hold(at: Vector2, rot: float) -> void:
	pin(at - (pivot - Vector2(W, H) / 2.0).rotated(rot) * host.scale.x, rot)


func _fly(delta: float) -> void:
	stun -= delta
	if falling:
		super(delta)
	elif not hosted():
		led = false
		_go_down()
