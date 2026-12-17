extends CanvasLayer
## Esc pause menu: pauses the game behind a blurred, darkened backdrop, with a card offering
## resume / restart / exit and a controls reminder. Runs while the tree is paused.

const ACCENT := Color("7efff5")
const BLUR := """
shader_type canvas_item;
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap;
void fragment() {
	vec3 c = textureLod(screen, SCREEN_UV, 2.5).rgb;
	COLOR = vec4(c * vec3(0.38, 0.44, 0.55), 1.0);
}
"""

var _root: Control
var _first: Button


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	_root = ColorRect.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	var sh := Shader.new()
	sh.code = BLUR
	_root.material = ShaderMaterial.new()
	_root.material.shader = sh
	_root.theme = _theme()
	add_child(_root)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(center)
	var card := PanelContainer.new()
	center.add_child(card)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 6)
	card.add_child(col)

	var title := Label.new()
	title.text = "PAUSED"
	title.add_theme_font_size_override("font_size", 26)
	title.add_theme_color_override("font_color", ACCENT)
	col.add_child(title)
	var line := ColorRect.new()  # accent underline
	line.color = ACCENT
	line.custom_minimum_size = Vector2(36, 2)
	line.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	col.add_child(line)
	col.add_child(_spacer(8))

	for b in [["Resume", close], ["Restart", _restart], ["Exit game", func(): get_tree().quit()]]:
		var btn := Button.new()
		btn.text = b[0]
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.custom_minimum_size = Vector2(200, 30)
		btn.pressed.connect(b[1])
		col.add_child(btn)
		if _first == null:
			_first = btn

	col.add_child(_spacer(8))
	var help := Label.new()
	help.text = "Mouse  fly\nLMB  primary   1 / 2  switch\nRMB  secondary   wheel  switch\nEsc  resume"
	help.add_theme_font_size_override("font_size", 8)
	help.add_theme_color_override("font_color", Color(0.6, 0.7, 0.8))
	col.add_child(help)
	_root.visible = false


func _spacer(h: float) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(0, h)
	return c


func _box(bg: Color, border: Color, bw := 1) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(bw)
	s.set_corner_radius_all(6)
	s.content_margin_left = 12
	s.content_margin_right = 12
	s.content_margin_top = 4
	s.content_margin_bottom = 4
	return s


func _theme() -> Theme:
	var t := Theme.new()
	t.default_font_size = 12
	var card := _box(Color(0.05, 0.07, 0.11, 0.88), Color(ACCENT, 0.35))
	card.set_content_margin_all(20)
	card.shadow_color = Color(0, 0, 0, 0.5)
	card.shadow_size = 12
	t.set_stylebox("panel", "PanelContainer", card)
	t.set_stylebox("normal", "Button", _box(Color(1, 1, 1, 0.04), Color(1, 1, 1, 0.08)))
	t.set_stylebox("hover", "Button", _box(Color(ACCENT, 0.16), Color(ACCENT, 0.7)))
	t.set_stylebox("pressed", "Button", _box(Color(ACCENT, 0.32), ACCENT))
	t.set_stylebox("focus", "Button", _box(Color(0, 0, 0, 0), Color(ACCENT, 0.9)))
	t.set_color("font_color", "Button", Color(0.82, 0.88, 0.95))
	t.set_color("font_hover_color", "Button", Color.WHITE)
	t.set_color("font_focus_color", "Button", Color.WHITE)
	t.set_color("font_pressed_color", "Button", Color.WHITE)
	return t


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):  # Esc
		close() if _root.visible else open()
		get_viewport().set_input_as_handled()


func open() -> void:
	_root.visible = true
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_first.grab_focus()


func close() -> void:
	_root.visible = false
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN


func _restart() -> void:
	get_tree().paused = false
	get_tree().reload_current_scene()
