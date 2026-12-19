extends CanvasLayer
## Cheat wheel: held open with Q, pauses the game. A click on a weapon puts it in its slot at tier 1 with
## full ammo; every further click raises its tier, and after tier 3 it starts over at 1.
## Runs while the tree is paused.

const UI := preload("res://pixui.gd")
const CENTER := Vector2(480, 270)
const R_IN := 78.0
const R_OUT := 190.0
const R_ICON := 138.0

var main: Node  # the game whose slots it changes
var sel := -1  # weapon under the cursor, index into main.WEAPONS
var _ui: Node2D


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	_ui = Node2D.new()
	_ui.draw.connect(_draw_ui)
	add_child(_ui)
	visible = false


func _input(event: InputEvent) -> void:
	if not visible:
		if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_Q \
				and not get_tree().paused and main._alive():
			open()
		return
	if event is InputEventMouse:
		sel = weapon_at(event.position)
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and sel >= 0:
			pick(main.WEAPONS.keys()[sel])
	get_viewport().set_input_as_handled()  # Esc too: the pause menu stays shut


func _process(_delta: float) -> void:
	if not visible:
		return
	if Input.is_physical_key_pressed(KEY_Q):
		_ui.queue_redraw()
	else:  # polled, so losing the window's focus closes it as well
		close()


func open() -> void:
	visible = true
	sel = weapon_at(_ui.get_local_mouse_position())
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_CONFINED
	for n in Sfx.LOOPS:  # they would keep going: Sfx runs while paused
		Sfx.loop(n, false)
	Sfx.play("menu_select")


func close() -> void:
	visible = false
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CONFINED_HIDDEN


## Index of the weapon whose wedge p is in (wedges go on past the rim), -1 in the hub. The first is at the top.
func weapon_at(p: Vector2) -> int:
	var d := p - CENTER
	var n: int = main.WEAPONS.size()
	return -1 if d.length() < R_IN else posmod(roundi((d.angle() + PI / 2) / TAU * n), n)


func pick(weapon: String) -> void:
	var w: Dictionary = main.WEAPONS[weapon]
	var slot: Dictionary = main.slots[w.slot]
	if slot.weapon == weapon:
		slot.tier = slot.tier % 3 + 1
	else:
		main.ammo.erase(slot.weapon)
		slot.weapon = weapon
		slot.tier = 1
	slot.charge = 0.0
	if w.has("ammo_max"):
		main.ammo[weapon] = w.ammo_max
	Sfx.play("pickup")


func _draw_ui() -> void:
	_ui.draw_rect(Rect2(Vector2.ZERO, main.VIEW), Color(UI.INK, 0.6))
	var names: Array = main.WEAPONS.keys()
	var step := TAU / names.size()
	for i in names.size():
		var w: Dictionary = main.WEAPONS[names[i]]
		var slot: Dictionary = main.slots[w.slot]
		var carried: bool = slot.weapon == names[i]
		var a := i * step - PI / 2
		var wedge := PackedVector2Array()
		for k in 9:
			wedge.append(CENTER + Vector2.from_angle(a + step * (k / 8.0 - 0.5) * 0.95) * R_OUT)
		for k in range(8, -1, -1):
			wedge.append(CENTER + Vector2.from_angle(a + step * (k / 8.0 - 0.5) * 0.95) * R_IN)
		_ui.draw_colored_polygon(wedge, UI.NAVY if i == sel else UI.INK)
		wedge.append(wedge[0])
		var edge: Color = UI.YELLOW if w.slot == main.PRIMARY else UI.CYAN
		_ui.draw_polyline(wedge, edge if carried or i == sel else UI.SLATE, 2.0 if carried else 1.0)
		var at := (CENTER + Vector2.from_angle(a) * R_ICON).round()
		UI.icon13(_ui, at - Vector2(13, 22), names[i], 2)
		UI.text_centered(_ui, at.x, at.y + 8, w.name.to_upper(), UI.WHITE if i == sel else UI.MIST)
		for t in 3:  # tier pips
			_ui.draw_rect(Rect2(at.x - 11 + t * 8, at.y + 19, 6, 4), edge if carried and t < slot.tier else UI.SLATE)
	UI.big_centered(_ui, CENTER.x, CENTER.y - 24, "CHEATS", UI.YELLOW, 1, UI.ORANGE)
	if sel >= 0:
		var w: Dictionary = main.WEAPONS[names[sel]]
		var primary: bool = w.slot == main.PRIMARY
		UI.text_centered(_ui, CENTER.x, CENTER.y - 4, "PRIMARY" if primary else "SECONDARY", UI.YELLOW if primary else UI.CYAN)
		var carried: bool = main.slots[w.slot].weapon == names[sel]
		UI.text_centered(_ui, CENTER.x, CENTER.y + 10, "CLICK: TIER %d" % (main.slots[w.slot].tier % 3 + 1 if carried else 1), UI.MIST)
