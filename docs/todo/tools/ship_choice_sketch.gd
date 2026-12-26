extends SceneTree
## Sketch of the choice of a ship before a new game (docs/todo/player-ships.md), drawn with the game's own UI kit (pixui.gd).
## Nothing of it is in the game: it stands still, and its bars and weapons are only the proposal of that plan.
##
## Run:  godot --path . -s docs/todo/tools/ship_choice_sketch.gd [-- three ships]   -> docs/todo/sketches/ship_choice.png
## The ships: an all-rounder, a quick and a heavy one, of those in player/ or in docs/todo/sketches/ships/. The one in the middle is picked.

const UI := preload("res://pixui.gd")
const Fx := preload("res://weapon_fx.gd")
const OUT := "res://docs/todo/sketches/ship_choice.png"
const NEW := "res://docs/todo/sketches/ships/"
const VIEW := Vector2(960, 540)
const BAND := Rect2(0, 34, 960, 472)
const CARD := Vector2(236, 366)
const GAP := 18
const CARDS_Y := 94
const FULL := 10  # segments of a bar
# what a ship can be: its colour, how fast it is, what its shield holds and how soon that is back (of FULL), its weapons, what it says
const ROLES := [
	{"col": UI.CYAN, "bars": [6, 6, 6], "arms": ["Gun", "Rocket"], "about": "GOOD AT EVERYTHING, BEST AT NOTHING"},
	{"col": UI.YELLOW, "bars": [9, 3, 8], "arms": ["Gun", "Arc"], "about": "FAST, BUT ITS SHIELD IS THIN"},
	{"col": UI.ORANGE, "bars": [4, 10, 8], "arms": ["Flamer", "Flak"], "about": "A STRONG SHIELD ON A SLOW, BIG SHIP"}]
const BARS := ["SPEED", "SHIELD", "RECHARGE"]

var ships := ["forktail", "swift", "warthog"]
var pics := []  # of each: {tex, props, jets}
var weapons: Dictionary
var pointer: Array  # of the cards after a boss
var ui: Node2D
var sel := 1
var frames := 0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() == 3:
		ships = Array(args)
	weapons = load("res://main.gd").WEAPONS  # not preloaded: they need the autoloads, which come after this script
	pointer = load("res://reward.gd").POINTER
	for n in ships:
		pics.append(_load(n))
	var sea := ColorRect.new()  # the first stage, where the run will begin
	sea.size = VIEW
	sea.material = ShaderMaterial.new()
	sea.material.shader = load("res://stages/ocean.gdshader")
	sea.material.set_shader_parameter("size", VIEW)
	sea.material.set_shader_parameter("scroll", 900.0)
	root.add_child(sea)
	ui = Node2D.new()
	ui.draw.connect(_draw_ui)
	root.add_child(ui)


func _process(_delta: float) -> bool:
	frames += 1
	if frames == 5:
		root.get_texture().get_image().save_png(ProjectSettings.globalize_path(OUT))
		print("drawn: ", OUT)
	return frames >= 5


## A ship's sprite, its propellers, and the rear end of each of its jets.
func _load(name: String) -> Dictionary:
	var dir := NEW + name + "/"
	if not DirAccess.dir_exists_absolute(ProjectSettings.globalize_path(dir)):
		dir = "res://player/" + ("" if name == "classic" else name + "/")
	var def: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + ("player" if name == "classic" else name) + ".json"))
	var im := Image.load_from_file(ProjectSettings.globalize_path(dir + def.sprite))
	var mask := Image.load_from_file(ProjectSettings.globalize_path(dir + def.mask))
	var jets := []
	for p in def.parts:
		if not p.has("thrust") or def.has("props"):
			continue
		var at := []
		for y in mask.get_height():
			for x in mask.get_width():
				if mask.get_pixel(x, y).a > 0 and mask.get_pixel(x, y).to_html(false) == p.color.trim_prefix("#"):
					at.append(Vector2i(x, y))
		var mid := 0
		for q in at:
			mid += q.x
		mid /= at.size()
		var end := 0
		for q in at:
			if q.x == mid:
				end = maxi(end, q.y)
		while end + 1 < im.get_height() and im.get_pixel(mid, end + 1).a > 0:  # out from under the tail
			end += 1
		jets.append(Vector2(mid + 0.5, end + 1.0))
	return {"tex": ImageTexture.create_from_image(im), "props": def.get("props", []), "jets": jets}


func _draw_ui() -> void:
	ui.draw_rect(BAND, Color("10121e", 0.86))
	for y in range(0, int(BAND.size.y), 2):
		ui.draw_rect(Rect2(0, BAND.position.y + y, VIEW.x, 1), Color(UI.NAVY, 0.25))
	for s in [-1, 1]:  # its edges
		var y: float = BAND.position.y if s < 0 else BAND.end.y - 1
		ui.draw_rect(Rect2(0, y - s, VIEW.x, 1), Color(UI.CYAN, 0.35))
		ui.draw_rect(Rect2(0, y, VIEW.x, 1), UI.CYAN)
		ui.draw_rect(Rect2(0, y + s, VIEW.x, 1), Color.BLACK)
	UI.big_centered(ui, VIEW.x / 2, BAND.position.y + 11, "CHOOSE YOUR SHIP", UI.YELLOW, 2, UI.ORANGE, true)
	UI.text_centered(ui, VIEW.x / 2, BAND.position.y + 38, "YOU FLY IT TO THE END OF THE RUN", UI.WHITE)
	for i in ships.size():
		_card(i, Rect2(Vector2(floorf(VIEW.x / 2 + (i - 1.5) * (CARD.x + GAP) + GAP / 2.0), CARDS_Y - (4 if i == sel else 0)), CARD), i == sel)
	var hints := [["<", ">", "CHOOSE"], ["ENTER", "TAKE OFF"]]
	var wide := 0
	for h in hints:
		wide += UI.text_width(h[-1]) + 24
		for k in h.size() - 1:
			wide += UI.text_width(h[k]) + 11
	var x := floorf((VIEW.x - wide + 18) / 2)
	for h in hints:
		for k in h.size() - 1:
			x += UI.keycap(ui, Vector2(x, BAND.end.y - 26), h[k]) + 3
		UI.text(ui, Vector2(x + 2, BAND.end.y - 23), h[-1], UI.MIST)
		x += UI.text_width(h[-1]) + 24
	_pointer(Vector2(536, 438))


func _pointer(at: Vector2) -> void:
	for y in pointer.size():
		for x in pointer[y].length():
			if pointer[y][x] != ".":
				ui.draw_rect(Rect2(at + Vector2(x, y), Vector2.ONE), UI.WHITE if pointer[y][x] == "w" else Color.BLACK)


## One ship: itself, its name, what it is like, its bars, the weapons it starts with, and the button that says what a click does.
func _card(i: int, r: Rect2, lit: bool) -> void:
	var role: Dictionary = ROLES[i]
	var col: Color = role.col
	if lit:
		for g in [3, 2]:
			UI.shape(ui, r.grow(g), Color(col, 0.3), [12 + g, 3 + g, 12 + g, 3 + g])
		UI.brackets(ui, r.grow(7), UI.YELLOW, 10)
	var s := UI.frame(ui, r, col, UI.GREEN if lit else Color(0, 0, 0, 0))
	var cx := s.get_center().x
	var well := Rect2(s.position + Vector2(8, 6), Vector2(s.size.x - 16, 154))
	UI.plate(ui, well, Color("0b0d16"), col, col.darkened(0.7), 3)  # like UI.well(), which glows only as far as a square
	for k in 5:
		ui.draw_circle(well.get_center(), (well.size.y / 2.0 - 2.0) * (1.0 - 0.15 * k), Color(col, 0.05))
	_ship(pics[i], well.get_center().floor() - Vector2(0, 6), lit)
	var y := well.end.y + 8
	UI.big_centered(ui, cx, y, ships[i], UI.WHITE, 2, UI.MIST)
	_rule(s, y + 24)
	y += 32
	var lines := UI.text_lines(role.about, int(s.size.x) - 24)
	for k in lines.size():
		UI.text_centered(ui, cx, y + (2 - lines.size()) * 5 + k * 10, lines[k], UI.MIST)
	y += 26
	for k in BARS.size():
		var v: int = role.bars[k]
		UI.text(ui, Vector2(s.position.x + 12, y + 1), BARS[k], UI.WHITE if lit else UI.MIST)
		UI.gauge(ui, Vector2(s.end.x - 12 - 133, y), FULL, float(v) / FULL, col, 12, 6)
		y += 15
	_rule(s, y + 2)
	y += 9
	for k in 2:
		var n: String = role.arms[k]
		var p := Vector2(s.position.x + 12 + k * 98, y)
		UI.well(ui, Rect2(p, Vector2(34, 34)), weapons[n].color)
		UI.pic(ui, p + Vector2(17, 17), n)
		UI.keycap(ui, p + Vector2(39, 2), ["LMB", "RMB"][k])
		UI.big(ui, p + Vector2(39, 21), n, UI.WHITE, 1, UI.MIST)
	var b := Rect2(cx - 64, s.end.y - 22, 128, 19)
	UI.slot(ui, b, lit, col)
	if lit:
		var x := floorf(cx - (UI.big_width("TAKE OFF") + 31) / 2.0)
		UI.keycap(ui, Vector2(x, b.position.y + 3), "LMB", true)
		UI.big(ui, Vector2(x + 31, b.position.y + 5), "TAKE OFF", UI.WHITE, 1, UI.MIST)
	else:
		UI.big_centered(ui, cx, b.position.y + 5, "TAKE OFF", UI.STEEL, 1, UI.SLATE)


func _rule(s: Rect2, y: float) -> void:
	ui.draw_rect(Rect2(s.position.x + 8, y, s.size.x - 16, 1), Color.BLACK)
	ui.draw_rect(Rect2(s.position.x + 8, y + 1, s.size.x - 16, 1), Color(UI.STEEL, 0.35))


## A ship at 2x around p. The engines of the one picked run.
func _ship(pic: Dictionary, p: Vector2, on: bool) -> void:
	var half: Vector2 = pic.tex.get_size() / 2.0
	ui.draw_set_transform(p, 0.0, Vector2(2, 2))
	if on:
		for q in pic.jets:
			Fx.exhaust(ui, q - half, Vector2.DOWN, 0.8, 0.0)
	ui.draw_texture(pic.tex, -half)
	for q in pic.props:
		Fx.prop(ui, Vector2(q[0] + 0.5, q[1] + 0.5) - half, q[2], 0.07 if on else 0.02)
	ui.draw_set_transform(Vector2.ZERO)
