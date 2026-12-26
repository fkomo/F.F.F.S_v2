extends "res://limb.gd"
## A link of the Serpent (serpent.gd): trails the one ahead of it at a fixed distance, so the chain winds after the head, and fires its
## own guns if it has any. When the link ahead is shot out the rest is cut off: it loses the head's shield and dives at the
## player, once, led by its first link. When the head is lost, or the link ahead goes down, it goes down too.

const GAP := 35.0  # px between links

var ahead: Node2D
var _first := false  # right behind the head
var cut := false  # no longer on the head's part of the chain


func _init(def_path: String, head: Node2D, before: Node2D) -> void:
	super(def_path, head)
	ahead = before
	_first = before == head
	position = before.position - Vector2(0, GAP)
	velocity = head.velocity


func _fly(delta: float) -> void:
	if falling:
		super(delta)
		return
	_t += delta
	stun -= delta
	charge = 0.0
	if diving:
		if not _dive(delta):
			_go_down()
		return
	if out_of_fuel():
		_go_down()
		return
	if not is_instance_valid(ahead) or ahead.is_queued_for_deletion():  # shot out, maybe by its own tank
		_cut_off()
		if _first or not is_instance_valid(quarry) or quarry.is_queued_for_deletion():
			_go_down()
			return
		led = false
		prey = quarry
		if not _dive(delta):
			_go_down()
		return
	if ahead.falling:
		_go_down()
		return
	if not _first and ahead.cut and not cut:
		_cut_off()
	var was := position
	var back := position - ahead.position
	if back.length() < 1.0:
		back = Vector2.UP
	position = ahead.position + back.normalized() * GAP
	rotation = (-back).angle() - front.angle()
	velocity = (position - was) / maxf(delta, 0.001)
	if not cut:
		_fire(delta)


func _cut_off() -> void:
	cut = true
	host = null
	_share()
