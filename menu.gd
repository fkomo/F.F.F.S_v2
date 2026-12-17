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
const HELP := [["MOUSE", "FLY"], ["LMB", "PRIMARY   1/2 SWITCH"], ["RMB", "SECONDARY   WHEEL SWITCH"], ["ESC", "RESUME"]]
const BOX := Rect2(330, 150, 300, 228)
const ROW0 := 226  # y of the first item
const ROW_H := 22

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
	return Rect2(BOX.position.x + 40, ROW0 + i * ROW_H - 5, BOX.size.x - 80, 18)


func _draw_ui() -> void:
	var c := BOX.get_center().x
	UI.panel(_ui, BOX, UI.INK, UI.STEEL)
	UI.panel(_ui, Rect2(BOX.position.x, BOX.position.y, BOX.size.x, 52), UI.NAVY, UI.BLUE)  # title bar
	UI.text_centered(_ui, c, BOX.position.y + 16, "PAUSED", UI.YELLOW, 3)
	for i in ITEMS.size():
		var r := _item_rect(i)
		var on := i == sel
		if on:
			_ui.draw_rect(r, UI.SLATE)
			if fmod(_t, 0.5) < 0.3:
				UI.text(_ui, Vector2(r.position.x + 8, r.position.y + 2), ">", UI.YELLOW, 2)
		UI.text_centered(_ui, c, r.position.y + 2, ITEMS[i], UI.WHITE if on else UI.STEEL, 2)
	var y := BOX.end.y - 66
	_ui.draw_rect(Rect2(BOX.position.x + 12, y - 9, BOX.size.x - 24, 1), UI.SLATE)
	for h in HELP:
		UI.text(_ui, Vector2(BOX.position.x + 20, y), h[0], UI.CYAN)
		UI.text(_ui, Vector2(BOX.position.x + 72, y), h[1], UI.MIST)
		y += 12


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):  # Esc
		close() if visible else open()
	elif not visible:
		return
	elif event.is_action_pressed("ui_up") or event.is_action_pressed("ui_down"):
		sel = posmod(sel + (1 if event.is_action_pressed("ui_down") else -1), ITEMS.size())
	elif event.is_action_pressed("ui_accept"):
		_activate()
	elif event is InputEventMouseMotion or (event is InputEventMouseButton and event.pressed
			and event.button_index == MOUSE_BUTTON_LEFT):
		var m := _ui.get_local_mouse_position()
		for i in ITEMS.size():
			if _item_rect(i).has_point(m):
				sel = i
				if event is InputEventMouseButton:
					_activate()
	else:
		return
	get_viewport().set_input_as_handled()


func _activate() -> void:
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


func close() -> void:
	visible = false
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN


func _restart() -> void:
	get_tree().paused = false
	get_tree().reload_current_scene()
