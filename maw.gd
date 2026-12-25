extends "res://enemy.gd"
## The Maw: a skull that turns slowly to face the player, its burning throat (a tank) shut behind two plated jaws. It aims with a
## thin line, opens and burns a beam straight ahead (`beam`; main._move_beams does the damage), then shuts again. The jaws are limbs
## (limb.gd) swinging round their hinges; one shot off leaves the throat bare.

const Limb := preload("res://limb.gd")
const HINGE := Vector2(-22.0, -27.0)  # of the left jaw, from the middle of the skull
const PIN := Vector2(3.5, -35.5)  # the same point, from the middle of the jaw
const GAPE := 0.5  # rad each jaw swings out
const SHUT_TIME := Vector2(2.0, 3.5)  # s between beams
const AIM_TIME := 1.1  # s the line shows; the jaws open in the second half of it
const BEAM_TIME := 1.5
const TURN := 0.5  # rad/s it follows the player at ...
const TURN_BEAM := 0.22  # ... and while it burns

enum { SHUT, AIM, BEAM }
var phase := SHUT
var gape := 0.0  # 0 shut .. 1 open
var jaws := []
var _phase_t := 2.0


func limbs() -> Array:
	kin = get_instance_id()
	jaws = [Limb.new("res://enemies/maw/jaw.json", self), Limb.new("res://enemies/maw/jaw.json", self, true)]
	_place()
	return jaws


func _fly(delta: float) -> void:
	face_turn = TURN_BEAM if phase == BEAM else TURN
	super(delta)
	if falling or diving:
		phase = SHUT
	var open: bool = phase == BEAM or diving or (phase == AIM and _phase_t < AIM_TIME * 0.5)
	gape = move_toward(gape, 1.0 if open else 0.0, delta * (3.0 if open else 1.5))
	veiled = gape < 0.2 and jaws.any(func(j): return is_instance_valid(j) and not j.is_queued_for_deletion())
	_place()


func _place() -> void:
	for i in jaws.size():
		if not is_instance_valid(jaws[i]) or jaws[i].is_queued_for_deletion():
			continue
		if falling and is_queued_for_deletion():  # crashed: they went down with it
			jaws[i].queue_free()
			continue
		var s := 1.0 if i == 0 else -1.0
		var rot: float = rotation + s * GAPE * gape
		var pin := Vector2(PIN.x * s, PIN.y)
		jaws[i].pin(position + (Vector2(HINGE.x * s, HINGE.y).rotated(rotation) - pin.rotated(rot)) * scale.x, rot)


func _fire(delta: float) -> void:
	var muzzle := gun_positions()
	if stun > 0.0 or muzzle.is_empty() or position.y <= 0.0:  # stunned: it has to start over
		phase = SHUT
		_phase_t = maxf(_phase_t, 1.0)
		beam = {}
		return
	_phase_t -= delta * (1.6 if run > 0.0 and phase == SHUT else 1.0)
	if _phase_t <= 0.0:
		match phase:
			SHUT:
				phase = AIM
				_phase_t = AIM_TIME
				Sfx.play("beam_up", position)
			AIM:
				phase = BEAM
				_phase_t = BEAM_TIME
			BEAM:
				phase = SHUT
				_phase_t = randf_range(SHUT_TIME.x, SHUT_TIME.y)
	if phase == SHUT:
		beam = {}
		return
	charge = 1.0 - _phase_t / AIM_TIME if phase == AIM else 1.0
	beam.merge({"from": muzzle[0], "dir": front.rotated(rotation), "on": phase == BEAM}, true)  # keeps the `end` main put in


func takes_refit() -> bool:
	return false
