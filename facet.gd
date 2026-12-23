extends "res://enemy.gd"
## The Facet: two mirrors in front ("glass" parts; main._glance throws rounds and lasers off them). They are all the protection it
## has: no shield, and it turns after the player slowly, so its side can be reached.


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	shield_max = 0.0
	shield = 0.0
	face_turn = 0.4
