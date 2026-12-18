extends CanvasLayer
## Esc pause menu, oldschool pixel style (pixui.gd): the paused game shows through a coarse
## mosaic with scanlines; a bevelled box lists resume / restart / exit with a blinking cursor,
## plus a controls reminder. Mouse hover/click, Up/Down + Enter/Space, Esc resumes.
## Runs while the tree is paused.

const UI := preload("res://pixui.gd")
const BACKDROP := """
shader_type canvas_item;
uniform sampler2D screen : hint_screen_texture, filter_nearest;
void fragment() {
	vec2 cells = vec2(240.0, 135.0);  // 4x4 viewport px blocks
	vec3 c = texture(screen, (floor(SCREEN_UV * cells) + 0.5) / cells).rgb;
	c = mix(vec3(0.16, 0.21, 0.44), c, 0.35) * 0.55;  // dim + navy tint
	if (mod(floor(SCREEN_UV.y * 540.0), 2.0) < 1.0) c *= 0.7;  // scanlines
	COLOR = vec4(c, 1.0);
}
"""
const ITEMS := ["RESUME", "RESTART", "EXIT GAME"]
# key caps + what they do; "|" separates caps in one row
const HELP := [["MOUSE", "FLY"], ["LMB|1|2", "PRIMARY"], ["RMB|WHEEL", "SECONDARY"], ["ESC", "RESUME"]]
const BOX := Rect2(316, 150, 328, 204)
const ROW0 := 220  # y of the first item plate
const ROW_H := 24

var sel := 0
var _back: ColorRect
var _ui: Node2D
var _t := 0.0


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	_back = ColorRect.new()
	_back.set_anchors_preset(Control.PRESET_FULL_RECT)
	_back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh := Shader.new()
	sh.code = BACKDROP
	_back.material = ShaderMaterial.new()
	_back.material.shader = sh
	add_child(_back)
	_ui = Node2D.new()
	_ui.draw.connect(_draw_ui)
	add_child(_ui)
	visible = false


func _process(delta: float) -> void:
	if visible:
		_t += delta
		_ui.queue_redraw()


func _item_rect(i: int) -> Rect2:
	return Rect2(BOX.get_center().x - 96, ROW0 + i * ROW_H, 192, 19)


func _draw_ui() -> void:
	var blink := fmod(_t, 0.6) < 0.35
	var s := UI.frame(_ui, BOX, "SYSTEM", UI.BLUE, UI.GREEN if blink else UI.SLATE)
	var c := s.get_center().x
	UI.stripes(_ui, Rect2(s.position.x + 3, s.position.y + 4, s.size.x - 6, 4), UI.YELLOW, Color.BLACK)
	UI.big_centered(_ui, c, s.position.y + 13, "PAUSED", UI.YELLOW, 3, UI.ORANGE, true)
	var sub := "ALL SYSTEMS HOLDING"
	var sw := UI.text_width(sub)
	UI.text_centered(_ui, c, s.position.y + 46, sub, UI.STEEL)
	for side in [-1, 1]:  # little dashes either side of the subtitle
		var x0: float = c + side * (sw / 2.0 + 6) - (12 if side < 0 else 0)
		_ui.draw_rect(Rect2(x0, s.position.y + 49, 12, 1), UI.SLATE)
		_ui.draw_rect(Rect2(x0 + (12 if side < 0 else -2), s.position.y + 48, 2, 3), UI.STEEL)
	for i in ITEMS.size():
		var r := _item_rect(i)
		var on := i == sel
		UI.slot(_ui, r, on, UI.BLUE, 0.4)
		var tc := c + 4  # the slant pushes the plate's visual centre right
		UI.big_centered(_ui, tc, r.position.y + 5, ITEMS[i], UI.WHITE if on else UI.STEEL, 1, UI.MIST if on else UI.SLATE)
		if on:
			var bob := int(_t * 8.0) % 3  # cursors nudge in and out
			UI.big(_ui, Vector2(r.position.x - 9 + bob, r.position.y + 5), ">", UI.YELLOW, 1, UI.ORANGE)
			UI.big(_ui, Vector2(r.end.x + 5 - bob, r.position.y + 5), "<", UI.YELLOW, 1, UI.ORANGE)
	var y := ROW0 + ITEMS.size() * ROW_H + 6
	_ui.draw_rect(Rect2(s.position.x + 10, y, s.size.x - 20, 1), UI.SLATE)
	_ui.draw_rect(Rect2(s.position.x + 10, y + 1, s.size.x - 20, 1), Color.BLACK)
	y += 8
	for h in HELP:  # two columns
		var k: int = HELP.find(h)
		var x := s.position.x + 14 + (k % 2) * 152
		var yy := y + (k / 2) * 15
		for cap in h[0].split("|"):
			x += UI.keycap(_ui, Vector2(x, yy), cap) + 3
		UI.text(_ui, Vector2(x + 2, yy + 2), h[1], UI.MIST)
	UI.stripes(_ui, Rect2(s.position.x + 3, s.end.y - 8, s.size.x - 6, 4), UI.YELLOW, Color.BLACK)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):  # Esc
		close() if visible else open()
	elif not visible:
		return
	elif event.is_action_pressed("ui_up") or event.is_action_pressed("ui_down"):
		sel = posmod(sel + (1 if event.is_action_pressed("ui_down") else -1), ITEMS.size())
		Sfx.play("menu_move")
	elif event.is_action_pressed("ui_accept"):
		_activate()
	elif event is InputEventMouseMotion or (event is InputEventMouseButton and event.pressed
			and event.button_index == MOUSE_BUTTON_LEFT):
		var m := _ui.get_local_mouse_position()
		for i in ITEMS.size():
			if _item_rect(i).has_point(m):
				if sel != i:
					Sfx.play("menu_move")
				sel = i
				if event is InputEventMouseButton:
					_activate()
	else:
		return
	get_viewport().set_input_as_handled()


func _activate() -> void:
	Sfx.play("menu_select")
	match sel:
		0: close()
		1: _restart()
		2: get_tree().quit()


func open() -> void:
	visible = true
	sel = 0
	_t = 0.0
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Sfx.loop("laser", false)  # the hum would keep going: Sfx runs while paused
	Sfx.play("menu_select")


func close() -> void:
	visible = false
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN


func _restart() -> void:
	get_tree().paused = false
	get_tree().reload_current_scene()
