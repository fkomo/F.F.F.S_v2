extends "res://wasp.gd"
## A cell that came off the Colony (colony.gd) with a live nucleus: made from its own pixels, damage and all. It flies like a wasp, but
## fires at the player whatever way it faces. It dies with its nucleus.

enum { BODY, NUCLEUS, PLATE }


## kinds: per pixel of image, what it is. tough: hits a plate pixel takes.
func _init(image: Image, kinds: PackedByteArray, tough: int) -> void:
	super("a cell of the Colony", false, image)
	fire_interval = Vector2(2.2, 3.6)
	critical[0] = 0.3
	for k in [NUCLEUS, PLATE] if kinds.has(PLATE) else [NUCLEUS]:
		skeleton.append(0)
		lift.append(0.0)
		thrust.append(0.0)
		explosive.append(0)
		_tank0.append(false)
		cargo.append("")
		armor.append(tough if k == PLATE else 0)
		critical.append(0.5 if k == NUCLEUS else 0.0)
		side.append(0.0)
		count.append(0)
		centroid.append(Vector2.ZERO)
		joints.append([])
	for i in W * H:
		var k := kinds[i]
		if part[i] == 0 or k == BODY:
			continue
		part[i] = k + 1
		count[0] -= 1
		count[k] += 1
		centroid[k] += Vector2(i % W, i / W)
		hp[i] = armor[k]
	total = count.duplicate()
	part0 = part.duplicate()
	grafted.resize(skeleton.size())
	for k in range(1, skeleton.size()):
		centroid[k] /= total[k]
	guns = PackedVector2Array([centroid[NUCLEUS].round()])
	gun_px = PackedInt32Array([_gun_solid(guns[0])])
