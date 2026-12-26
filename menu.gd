extends CanvasLayer
## Esc pause menu, oldschool pixel style (pixui.gd): the paused game shows through a coarse
## mosaic with scanlines; a bevelled box lists resume / volume / screen / ship / stage / loop / restart / exit with a
## blinking cursor, plus a controls reminder. It stays in the middle of a bigger field.
## Screen: Left/Right, the wheel, Enter or a click picks window / borderless full screen; it is applied (and
## saved) by a restart on leaving the menu, since the field's size, and so where everything is, changes with it. Mouse hover/click, Up/Down + Enter/Space, Esc resumes.
## Volume: Left/Right or the wheel over its row, Enter steps up (wrapping), click sets it.
## Ship: Left/Right, the wheel, Enter or a click switches; the new one flies after a restart.
## Stage and loop (for testing): picked the same way; closing the menu on new ones begins a new run there.
## Restart: the stage again; it takes a life and says so.
## It opens by itself when the window loses the focus.
## Runs while the tree is paused.

const UI := preload("res://pixui.gd")
const BACKDROP := """
shader_type canvas_item;
uniform sampler2D screen : hint_screen_texture, filter_nearest;
uniform vec2 view = vec2(960.0, 540.0);
void fragment() {
	vec2 cells = view / 4.0;  // 4x4 viewport px blocks
	vec3 c = texture(screen, (floor(SCREEN_UV * cells) + 0.5) / cells).rgb;
	c = mix(vec3(0.16, 0.21, 0.44), c, 0.35) * 0.55;  // dim + navy tint
	if (mod(floor(SCREEN_UV.y * view.y), 2.0) < 1.0) c *= 0.7;  // scanlines
	COLOR = vec4(c, 1.0);
}
"""
const ITEMS := ["RESUME", "VOLUME", "SCREEN", "SHIP", "STAGE", "LOOP", "RESTART", "EXIT GAME"]
const VOL_ROW := 1
const SCREEN_ROW := 2
const SHIP_ROW := 3
const STAGE_ROW := 4
const LOOP_ROW := 5
const RESTART_ROW := 6
const VOL_STEPS := 10
const LOOPS := 9  # to pick from
const DEAF := 0.2  # s after the window got the focus back in which a click doesn't count: it was only meant to bring it back
# key caps + what they do; "|" separates caps in one row
const HELP := [["MOUSE", "FLY"], ["LMB", "PRIMARY"], ["RMB", "SECONDARY"],
	["ESC", "RESUME"], ["Q", "HOLD: CHEATS"]]
const BOX := Rect2(313, 94, 334, 345)
const ROW0 := 167  # y of the first item plate
const ROW_H := 24

var main: Node  # the game whose ship it picks
var sel := 0
var full := false  # the SCREEN choice; differs from the window until the restart
var _back: ColorRect
var _ui: Node2D
var _pic: Texture2D  # of the ship picked; kept, or it is gone before it is drawn
var _t := 0.0
var _back_t := INF  # s since the window got the focus back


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


## Without the focus nobody flies the ship.
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and not visible:
		open()
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_back_t = 0.0


func _process(delta: float) -> void:
	_back_t += delta
	if visible:
		_t += delta
		main._fit()  # the game is paused, and SCREEN resizes the window
		_ui.position = ((main.VIEW - Vector2(960, 540)) / 2.0).floor()
		_back.material.set_shader_parameter("view", main.VIEW)
		_ui.queue_redraw()


func _item_rect(i: int) -> Rect2:
	return Rect2(BOX.get_center().x - 96, ROW0 + i * ROW_H, 192, 19)


func _draw_ui() -> void:
	var blink := fmod(_t, 0.6) < 0.35
	var s := UI.frame(_ui, BOX, UI.BLUE, UI.GREEN if blink else UI.SLATE)
	var c := s.get_center().x
	UI.stripes(_ui, Rect2(s.position.x + 3, s.position.y + 4, s.size.x - 6, 4), UI.YELLOW, Color.BLACK)
	UI.big_centered(_ui, c, s.position.y + 13, "PAUSED", UI.YELLOW, 3, UI.ORANGE, true)
	var sub := "ALL SYSTEMS HOLDING" if main.ship == main.flown else "NEW SHIP AFTER RESTART"
	if main.picked():
		sub = "NEW STAGE: RESUME RESTARTS"
	if full != Sfx.fullscreen():
		sub = "NEW SCREEN: RESUME RESTARTS"
	var sw := UI.text_width(sub)
	UI.text_centered(_ui, c, s.position.y + 46, sub, UI.YELLOW if _restarts() else UI.STEEL)
	for side in [-1, 1]:  # little dashes either side of the subtitle
		var x0: float = c + side * (sw / 2.0 + 6) - (12 if side < 0 else 0)
		_ui.draw_rect(Rect2(x0, s.position.y + 49, 12, 1), UI.SLATE)
		_ui.draw_rect(Rect2(x0 + (12 if side < 0 else -2), s.position.y + 48, 2, 3), UI.STEEL)
	for i in ITEMS.size():
		var r := _item_rect(i)
		var on := i == sel
		var v := _value(i)
		UI.slot(_ui, r, on, UI.BLUE)
		var tc := c
		if i == VOL_ROW:  # label left, level gauge right
			UI.big(_ui, Vector2(r.position.x + 22, r.position.y + 5), ITEMS[i], UI.WHITE if on else UI.STEEL, 1,
				UI.MIST if on else UI.SLATE)
			var k: float = Sfx.volume
			UI.gauge(_ui, _vol_gauge(r), VOL_STEPS, k, UI.GREEN if k > 0.0 else UI.RED)
			if k <= 0.0:
				UI.text(_ui, _vol_gauge(r) + Vector2(-22, 1), "OFF", UI.RED)
		elif v:
			UI.big(_ui, Vector2(r.position.x + 22, r.position.y + 5), ITEMS[i], UI.WHITE if on else UI.STEEL, 1,
				UI.MIST if on else UI.SLATE)
			UI.text(_ui, Vector2(r.end.x - 22 - UI.text_width(v), r.position.y + 6), v, UI.CYAN if _picks(i) else UI.YELLOW)
		else:
			UI.big_centered(_ui, tc, r.position.y + 5, ITEMS[i], UI.WHITE if on else UI.STEEL, 1, UI.MIST if on else UI.SLATE)
		if on:
			var bob := int(_t * 8.0) % 3  # cursors nudge in and out
			UI.big(_ui, Vector2(r.position.x - 9 + bob, r.position.y + 5), ">", UI.YELLOW, 1, UI.ORANGE)
			UI.big(_ui, Vector2(r.end.x + 5 - bob, r.position.y + 5), "<", UI.YELLOW, 1, UI.ORANGE)
	if sel == SHIP_ROW:
		_draw_ship()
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
		UI.text(_ui, Vector2(x + 2, yy + 3), h[1], UI.MIST)
	UI.stripes(_ui, Rect2(s.position.x + 3, s.end.y - 8, s.size.x - 6, 4), UI.YELLOW, Color.BLACK)


## The ship picked, beside its row.
func _draw_ship() -> void:
	var path: String = main.PLAYER_SHIPS[main.ship]
	_pic = load(path.get_base_dir() + "/sprite.png")
	var s := UI.frame(_ui, Rect2(BOX.end.x + 10, ROW0 + SHIP_ROW * ROW_H - 70, 156, 156), UI.CYAN)
	_ui.draw_texture_rect(_pic, Rect2(s.get_center() - _pic.get_size(), _pic.get_size() * 2.0), false)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):  # Esc
		close() if visible else open()
	elif not visible or event is InputEventMouseButton and _back_t < DEAF:
		return
	elif event.is_action_pressed("ui_up") or event.is_action_pressed("ui_down"):
		sel = posmod(sel + (1 if event.is_action_pressed("ui_down") else -1), ITEMS.size())
		Sfx.play("menu_move")
	elif (sel == VOL_ROW or _picks(sel)) and (event.is_action_pressed("ui_left") or event.is_action_pressed("ui_right")):
		_step(1 if event.is_action_pressed("ui_right") else -1)
	elif event.is_action_pressed("ui_accept"):
		_activate()
	elif event is InputEventMouseButton and event.pressed and (sel == VOL_ROW or _picks(sel)) \
			and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN] \
			and _item_rect(sel).has_point(_ui.get_local_mouse_position()):
		_step(1 if event.button_index == MOUSE_BUTTON_WHEEL_UP else -1)
	elif event is InputEventMouseMotion or (event is InputEventMouseButton and event.pressed
			and event.button_index == MOUSE_BUTTON_LEFT):
		var m := _ui.get_local_mouse_position()
		for i in ITEMS.size():
			if _item_rect(i).has_point(m):
				if sel != i:
					Sfx.play("menu_move")
				sel = i
				if event is InputEventMouseButton and i == VOL_ROW:  # click on the gauge sets the level
					var g := _vol_gauge(_item_rect(i))
					var cell := floorf((m.x - g.x - 1) / 6.0) + 1
					_set_volume(clampf(cell, 0, VOL_STEPS) / VOL_STEPS)
				elif event is InputEventMouseButton:
					_activate()
	else:
		return
	if is_inside_tree():  # a restart has taken it out
		get_viewport().set_input_as_handled()


func _activate() -> void:
	if sel == VOL_ROW:  # Enter steps up and wraps to off
		_set_volume(0.0 if Sfx.volume >= 0.999 else Sfx.volume + 1.0 / VOL_STEPS)
		return
	if _picks(sel):
		_step(1)
		return
	Sfx.play("menu_select")
	match ITEMS[sel]:
		"RESUME": close()
		"RESTART": _give_up()
		"EXIT GAME": get_tree().quit()


## True for the rows that show a value and step through it.
func _picks(row: int) -> bool:
	return row in [SCREEN_ROW, SHIP_ROW, STAGE_ROW, LOOP_ROW]


## What a row shows at its right: what is picked, and what RESTART costs.
func _value(row: int) -> String:
	match row:
		SCREEN_ROW: return "FULL" if full else "WINDOW"
		SHIP_ROW: return main.ship
		STAGE_ROW: return main.stage
		LOOP_ROW: return str(main.loop)
		RESTART_ROW:
			if main.picked():
				return ""
			if main.lives - int(main._alive()) <= 0:
				return "NEW GAME"
			return "-1 LIFE" if main._alive() else ""
	return ""


## The selected row's value one up or down.
func _step(d: int) -> void:
	match sel:
		VOL_ROW: _step_volume(d)
		SCREEN_ROW: _toggle_screen()
		SHIP_ROW: _step_ship(d)
		STAGE_ROW: _step_stage(d)
		LOOP_ROW: _step_loop(d)


## Top-left of the volume gauge inside its plate.
func _vol_gauge(r: Rect2) -> Vector2:
	return Vector2(r.end.x - 86, r.position.y + 6)


func _step_volume(d: int) -> void:
	_set_volume(Sfx.volume + float(d) / VOL_STEPS)


func _toggle_screen() -> void:
	full = not full
	Sfx.play("menu_move")


## Picks the next or previous ship, wrapping.
func _step_ship(d: int) -> void:
	var names: Array = main.PLAYER_SHIPS.keys()
	main.ship = names[posmod(names.find(main.ship) + d, names.size())]
	Sfx.play("menu_move")


## Picks the next or previous stage to play, wrapping; a new run begins there when the menu closes.
func _step_stage(d: int) -> void:
	var names: Array = main.Stages.ORDER
	main.stage = names[posmod(names.find(main.stage) + d, names.size())]
	Sfx.play("menu_move")


## Picks the next or previous time round, wrapping; a new run begins there when the menu closes.
func _step_loop(d: int) -> void:
	main.loop = posmod(main.loop - 1 + d, maxi(LOOPS, main.due[1])) + 1
	Sfx.play("menu_move")


## Snaps to the gauge steps, applies, saves, and beeps at the new level.
func _set_volume(v: float) -> void:
	Sfx.set_volume(roundf(clampf(v, 0.0, 1.0) * VOL_STEPS) / VOL_STEPS)
	Sfx.play("menu_move", Sfx.CENTER, 0.0, 0.0)


func open() -> void:
	visible = true
	sel = 0
	full = Sfx.fullscreen()
	_t = 0.0
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	for n in Sfx.LOOPS:  # they would keep going: Sfx runs while paused
		Sfx.loop(n, false)
	Sfx.play("menu_select")


func close() -> void:
	visible = false
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CONFINED_HIDDEN
	if _restarts():  # a new stage, loop or screen was picked: start over with it
		_restart()


func _restarts() -> bool:
	return main.picked() or full != Sfx.fullscreen()


## RESTART costs a life like a defeat, or it would be the way out of one. Not after a defeat, nor when it is a new run.
func _give_up() -> void:
	if main._alive() and not main.picked():
		main.lives -= 1
	_restart()


func _restart() -> void:
	Sfx.set_fullscreen(full)  # before the reload, so the new field is fitted to the new window
	get_tree().paused = false
	main.restart()
