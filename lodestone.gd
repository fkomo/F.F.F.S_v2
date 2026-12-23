extends "res://enemy.gd"
## The Lodestone: bends the player's rounds and rockets toward itself (main._bend) and drags the player's ship in (main._lure), as
## strongly as `lode` says: half for each of its two poles. Beams and the Railgun stay straight. An Arc stun turns it off.

const POLE_DEATH := 0.5  # a pole with less than this share left doesn't pull

var _poles := []  # parts


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	for g in guns:
		var p := _part_at(int(g.x), int(g.y))
		if not _poles.has(p):
			_poles.append(p)


func _fly(delta: float) -> void:
	super(delta)
	lode = 0.0
	if not falling and stun <= 0.0:
		for p in _poles:
			lode += (1.0 if count[p] >= POLE_DEATH * total[p] else 0.0) / _poles.size()
