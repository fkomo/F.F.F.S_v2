extends CanvasLayer
## The cheat-wheel: held open with Q, pauses the game. A click on a weapon puts it in its slot at tier 1 with
## full ammo; every further click raises its tier, and after tier 3 it starts over at 1.
## The inner ring holds the power-ups: a click starts one with its full time, another click ends it.
## The button under it sends in one of every enemy ship as one formation (main.parade).
## Runs while the tree is paused.

const UI := preload("res://pixui.gd")
const CENTER := Vector2(480, 270)
const R_HUB := 48.0  # the power-ups' ring: R_HUB to R_POWER
const R_POWER := 88.0
const R_IN := 92.0  # the weapons' ring
const R_OUT := 200.0
const R_ICON := 148.0
const PARADE := Rect2(400, 486, 160, 24)

var main: Node  # the game whose slots it changes
var sel := -1  # weapon under the cursor, index into main.WEAPONS
var sel_power := -1  # power-up under the cursor, index into main.POWERS
var on_parade := false  # cursor on the PARADE button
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
		_point(_ui.get_local_mouse_position())
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			if sel >= 0:
				pick(main.WEAPONS.keys()[sel])
			elif sel_power >= 0:
				pick_power(main.POWERS.keys()[sel_power])
			elif on_parade and main.can_parade():
				main.parade()
				Sfx.play("menu_select")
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
	_ui.position = ((main.VIEW - Vector2(960, 540)) / 2.0).floor()  # CENTER is the middle of a 960 x 540 field
	_point(_ui.get_local_mouse_position())
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_CONFINED
	for n in Sfx.LOOPS:  # they would keep going: Sfx runs while paused
		Sfx.loop(n, false)
	Sfx.play("menu_select")


func close() -> void:
	visible = false
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CONFINED_HIDDEN


func _point(p: Vector2) -> void:
	on_parade = PARADE.has_point(p)
	sel = -1 if on_parade else weapon_at(p)
	sel_power = power_at(p)


## Index of the weapon whose wedge p is in (wedges go on past the rim), -1 further in. The first is at the top.
func weapon_at(p: Vector2) -> int:
	return -1 if p.distance_to(CENTER) < R_IN else _wedge_at(p, main.WEAPONS.size())


## The same for the power-ups in the inner ring.
func power_at(p: Vector2) -> int:
	var d := p.distance_to(CENTER)
	return -1 if d < R_HUB or d >= R_IN else _wedge_at(p, main.POWERS.size())


func _wedge_at(p: Vector2, n: int) -> int:
	return posmod(roundi(((p - CENTER).angle() + PI / 2) / TAU * n), n)


func pick_power(power: String) -> void:
	if not main.powers.erase(power):
		main.powers[power] = main.POWERS[power].time
	Sfx.play("pickup")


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


## Wedge i of n in the ring from r0 to r1; returns its middle angle.
func _wedge(i: int, n: int, r0: float, r1: float, lit: bool, edge: Color, width: float) -> float:
	var step := TAU / n
	var a := i * step - PI / 2
	var wedge := PackedVector2Array()
	for k in 9:
		wedge.append(CENTER + Vector2.from_angle(a + step * (k / 8.0 - 0.5) * 0.95) * r1)
	for k in range(8, -1, -1):
		wedge.append(CENTER + Vector2.from_angle(a + step * (k / 8.0 - 0.5) * 0.95) * r0)
	_ui.draw_colored_polygon(wedge, UI.NAVY if lit else UI.INK)
	wedge.append(wedge[0])
	_ui.draw_polyline(wedge, edge, width)
	return a


func _draw_ui() -> void:
	_ui.draw_rect(Rect2(-_ui.position, main.VIEW), Color(UI.INK, 0.6))
	var names: Array = main.WEAPONS.keys()
	for i in names.size():
		var w: Dictionary = main.WEAPONS[names[i]]
		var slot: Dictionary = main.slots[w.slot]
		var carried: bool = slot.weapon == names[i]
		var edge: Color = UI.YELLOW if w.slot == main.PRIMARY else UI.CYAN
		var a := _wedge(i, names.size(), R_IN, R_OUT, i == sel, edge if carried or i == sel else UI.SLATE, 2.0 if carried else 1.0)
		var at := (CENTER + Vector2.from_angle(a) * R_ICON).round()
		UI.icon13(_ui, at - Vector2(13, 22), names[i], 2)
		UI.text_centered(_ui, at.x, at.y + 8, w.name.to_upper(), UI.WHITE if i == sel else UI.MIST)
		for t in 3:  # tier pips
			_ui.draw_rect(Rect2(at.x - 11 + t * 8, at.y + 19, 6, 4), edge if carried and t < slot.tier else UI.SLATE)
	var can: bool = main.can_parade()
	UI.shape(_ui, PARADE, UI.YELLOW if on_parade and can else UI.SLATE, [3, 3, 3, 3])
	UI.shape(_ui, PARADE.grow(-1), UI.NAVY if on_parade and can else UI.INK, [3, 3, 3, 3])
	UI.text_centered(_ui, CENTER.x, PARADE.position.y + 9, "ONE OF EVERY SHIP" if can else "NOT NOW",
		(UI.WHITE if on_parade else UI.MIST) if can else UI.STEEL)
	_ui.draw_circle(CENTER, R_HUB, Color(UI.INK, 0.8))  # keeps the text readable over a ship
	var powers: Array = main.POWERS.keys()
	for i in powers.size():
		var on: bool = main.powers.has(powers[i])
		var col: Color = main.POWERS[powers[i]].color
		var a := _wedge(i, powers.size(), R_HUB, R_POWER, i == sel_power, col if on or i == sel_power else UI.SLATE, 2.0 if on else 1.0)
		UI.icon13(_ui, (CENTER + Vector2.from_angle(a) * (R_HUB + R_POWER) / 2.0).round() - Vector2(13, 13), powers[i], 2)
	if sel_power >= 0:
		var p: String = powers[sel_power]
		UI.text_centered(_ui, CENTER.x, CENTER.y - 4, p, main.POWERS[p].color)
		UI.text_centered(_ui, CENTER.x, CENTER.y + 10, "CLICK: %s" % ("OFF" if main.powers.has(p) else "ON"), UI.MIST)
	UI.big_centered(_ui, CENTER.x, CENTER.y - 24, "CHEATS", UI.YELLOW, 1, UI.ORANGE)
	if sel >= 0:
		var w: Dictionary = main.WEAPONS[names[sel]]
		var primary: bool = w.slot == main.PRIMARY
		UI.text_centered(_ui, CENTER.x, CENTER.y - 4, "PRIMARY" if primary else "SECONDARY", UI.YELLOW if primary else UI.CYAN)
		var carried: bool = main.slots[w.slot].weapon == names[sel]
		UI.text_centered(_ui, CENTER.x, CENTER.y + 10, "CLICK: TIER %d" % (main.slots[w.slot].tier % 3 + 1 if carried else 1), UI.MIST)
