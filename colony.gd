extends "res://enemy.gd"
## The Colony: seven cells on necks, each with a nucleus that is its gun. A cell that comes off with its nucleus alive flies on as a
## ship of its own (`budded`, cell.gd), and when the middle one dies all the others go free at once. One kill, whatever is left of it.

const Cell := preload("res://cell.gd")
const CELL_MIN := 150  # px; a smaller piece just falls
const PUSH := 90.0  # px/s it leaves at


func _init(def_path: String, flip := false) -> void:
	super(def_path, flip)
	fire_interval = Vector2(2.4, 3.8)


func resolve() -> void:
	if integrity() <= 0.0:
		for g in guns.size():
			var c := _cell(g)
			if c > 0:
				_unload(PackedInt32Array(range(W * H).filter(func(i): return part[i] > 0 and (part[i] == c + 1 or skeleton[part[i] - 1] == c))))
	super()


## The cell (part) that gun g's nucleus sits in; the middle one is 0.
func _cell(g: int) -> int:
	return skeleton[part0[int(guns[g].y) * W + int(guns[g].x)] - 1]


func _unload(px: PackedInt32Array) -> bool:
	for g in guns.size():
		var c := _cell(g)
		var n := part0[int(guns[g].y) * W + int(guns[g].x)] - 1
		if c == 0 or px.size() < CELL_MIN:
			continue
		var live_px := 0
		var lo := Vector2i(W, H)
		var hi := Vector2i.ZERO
		for i in px:
			live_px += int(part[i] == n + 1)
			lo = lo.min(Vector2i(i % W, i / W))
			hi = hi.max(Vector2i(i % W, i / W))
		if live_px * 2 <= total[n]:
			continue
		var w := hi.x - lo.x + 1
		var kinds := PackedByteArray()  # per pixel of the piece, what it is there (cell.gd)
		kinds.resize(w * (hi.y - lo.y + 1))
		var tough := 0
		for i in px:
			var p := part[i] - 1
			var k: int = Cell.NUCLEUS if p == n else (Cell.PLATE if armor[p] > 0 else Cell.BODY)
			kinds[(i / W - lo.y) * w + i % W - lo.x] = k
			tough = maxi(tough, armor[p])
		var cut := _cut_out(px)
		var cell := Cell.new(cut[0], kinds, tough)
		cell.position = to_global(cut[1])
		cell.rotation = rotation
		cell.velocity = position.direction_to(cell.position) * PUSH
		budded.emit(cell)
		if not cell.is_inside_tree():  # nobody took it
			cell.free()
		return true
	return super(px)
