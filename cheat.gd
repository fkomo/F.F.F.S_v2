extends CanvasLayer
## The cheat-wheel: held open with Q, pauses the game. A click on a weapon puts it in its slot at tier 1 with
## full ammo; every further click raises its tier, and after tier 3 it starts over at 1.
## The inner ring holds the power-ups: a click starts one with its full time, another click ends it.
## The outer ring holds the formations (main.WAVES): a click sends one in, in place of the one that is there.
## The hub is two buttons, one over the other, that call the stage's boss (which comes by itself too) or its alternate one
## (which comes no other way): it is there once the formation that is there is gone.
## Runs while the tree is paused.

const UI := preload("res://pixui.gd")
const Stages := preload("res://stages/stages.gd")
const CENTER := Vector2(480, 270)
const R_HUB := 48.0  # the boss button inside it, the power-ups' ring from it to R_POWER
const R_POWER := 88.0
const R_IN := 92.0  # the weapons' ring
const R_OUT := 200.0
const R_ICON := 148.0
const R_WAVE := 204.0  # the formations' ring, to the edge of the screen
const R_RIM := 264.0
# What each ship of a formation does, for the tooltip; every ship in main.WAVES needs one
const ABOUT := {
	"war_halo": "SPINS, FOUR GUNS IN A PLATED RING",
	"warden": "HEAVY, SPINS, EIGHT GUNS, REACTOR BLOWS UP",
	"kite": "FIGHTER WITH A FUEL TANK",
	"lantern": "MAKES THE SHIELDS OF THE OTHERS STRONGER",
	"liner": "NO GUNS, CARRIES CRATES",
	"triskel": "SPINS, GUNS ON THREE ARMS",
	"rift": "TURNS TO YOU, FIRES STRAIGHT AHEAD",
	"eclipse": "TURNS TO YOU, FUEL TANK IN ITS TAIL",
	"skew": "TURNS ITS ARMOURED BLADE TO YOU",
	"prism": "TURNS TO YOU, FOUR PLATED SHARDS",
	"urchin": "FLINGS ITS SPINES",
	"hive": "NO GUNS, SENDS OUT SIX WASPS",
	"maw": "AIMS, THEN OPENS ITS JAWS AND BURNS A BEAM",
	"serpent": "CHAIN OF LINKS, CUT OFF ONES DIVE AT YOU",
	"lancer": "MARKS A LANE, THEN CHARGES DOWN IT",
	"wraith": "NEARLY INVISIBLE UNTIL IT FIRES",
	"lodestone": "BENDS YOUR SHOTS AND PULLS YOU IN",
	"facet": "ITS MIRRORS THROW ROUNDS AND LASERS BACK",
	"gemini": "TWO SHIPS SWEEPING A CUTTING WIRE",
	"colony": "CELLS YOU CUT OFF FLY ON AS SHIPS",
}

var main: Node  # the game whose slots it changes
var sel := -1  # weapon under the cursor, index into main.WEAPONS
var sel_power := -1  # power-up under the cursor, index into main.POWERS
var sel_wave := -1  # formation under the cursor, index into main.WAVES
var sel_boss := -1  # the half of the hub the cursor is on: 0 the upper, the stage's boss, 1 the lower, its alternate one; -1 off it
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
				and not get_tree().paused and main._alive() and not main.story.busy():
			open()
		return
	if event is InputEventMouse:
		_point(_ui.get_local_mouse_position())
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			if sel >= 0:
				pick(main.WEAPONS.keys()[sel])
			elif sel_power >= 0:
				pick_power(main.POWERS.keys()[sel_power])
			elif sel_wave >= 0 and main.can_send():
				main.send(main.WAVES.keys()[sel_wave])
				Sfx.play("menu_select")
			elif sel_boss >= 0 and main.can_call_boss(sel_boss == 1):
				main.call_boss(sel_boss == 1)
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
	if main.menu.visible:  # it opened over the wheel as the window lost the focus
		return
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CONFINED_HIDDEN


func _point(p: Vector2) -> void:
	sel = weapon_at(p)
	sel_wave = wave_at(p)
	sel_power = power_at(p)
	sel_boss = -1 if p.distance_to(CENTER) >= R_HUB else int(p.y >= CENTER.y)


## Index of the weapon whose wedge p is in, -1 outside their ring. The first is at the top.
func weapon_at(p: Vector2) -> int:
	var d := p.distance_to(CENTER)
	return -1 if d < R_IN or d >= R_WAVE else _wedge_at(p, main.WEAPONS.size())


## The same for the formations in the outer ring (wedges go on past the rim).
func wave_at(p: Vector2) -> int:
	return -1 if p.distance_to(CENTER) < R_WAVE else _wedge_at(p, main.WAVES.size())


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
	main._fresh(slot)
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
	var can: bool = main.can_send()
	var waves: Array = main.WAVES.keys()
	for i in waves.size():
		var lit: bool = can and i == sel_wave
		var here: bool = can and main.WAVES[waves[i]] == main.wave
		var a := _wedge(i, waves.size(), R_WAVE, R_RIM, lit, UI.ORANGE if lit or here else UI.SLATE, 2.0 if here else 1.0)
		var at := (CENTER + Vector2.from_angle(a) * (R_WAVE + R_RIM) / 2.0).round()
		UI.text_centered(_ui, at.x, at.y - 9, str(i + 1), UI.ORANGE if can else UI.STEEL)
		UI.text_centered(_ui, at.x, at.y + 2, waves[i], (UI.WHITE if lit else UI.MIST) if can else UI.STEEL)
	_ui.draw_circle(CENTER, R_HUB, Color(UI.INK, 0.8))  # keeps the text readable over a ship
	var idle: bool = sel < 0 and sel_power < 0 and sel_wave < 0
	if idle:
		_bosses(can)
	else:
		_ui.draw_arc(CENTER, R_HUB - 3.0, 0.0, TAU, 48, UI.SLATE, 1.0)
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
	if sel_wave >= 0:
		UI.text_centered(_ui, CENTER.x, CENTER.y + 2, "CLICK: SEND" if can else "NOT NOW", UI.MIST if can else UI.STEEL)
	if not idle:
		UI.big_centered(_ui, CENTER.x, CENTER.y - 24, "CHEATS", UI.YELLOW, 1, UI.ORANGE)
	if sel >= 0:
		var w: Dictionary = main.WEAPONS[names[sel]]
		var primary: bool = w.slot == main.PRIMARY
		UI.text_centered(_ui, CENTER.x, CENTER.y - 4, "PRIMARY" if primary else "SECONDARY", UI.YELLOW if primary else UI.CYAN)
		var carried: bool = main.slots[w.slot].weapon == names[sel]
		UI.text_centered(_ui, CENTER.x, CENTER.y + 10, "CLICK: TIER %d" % (main.slots[w.slot].tier % 3 + 1 if carried else 1), UI.MIST)
	if sel_wave >= 0:
		_tip(waves[sel_wave])


## The hub's two halves: the stage's boss above, its alternate one below. The one on its way is outlined.
func _bosses(can: bool) -> void:
	for i in 2:
		var free: bool = main.can_call_boss(i == 1)
		var called: bool = can and main.waves_done >= main.WAVES_PER_STAGE and main.alternate == (i == 1)
		var lit: bool = free and sel_boss == i
		var half := PackedVector2Array()
		for k in 25:
			half.append(CENTER + Vector2(0, 2 if i else -2) + Vector2.from_angle(PI * k / 24.0 + (0.0 if i else PI)) * (R_HUB - 4.0))
		if lit:
			_ui.draw_colored_polygon(half, UI.NAVY)
		half.append(half[0])
		_ui.draw_polyline(half, UI.ORANGE if called or lit else UI.SLATE, 2.0 if called else 1.0)
		var y := CENTER.y + (9 if i else -16)
		UI.text_centered(_ui, CENTER.x, y, Stages.title(main.rules.alt if i else main.rules.boss), (UI.WHITE if lit else UI.ORANGE) if can else UI.STEEL)
		var line := "COMING" if called else "NOT NOW" if not free else "CALL" if lit else "ALT BOSS" if i else "BOSS"
		UI.text_centered(_ui, CENTER.x, y + (13 if i else -13), line, UI.MIST if can else UI.STEEL)


## Tooltip at the cursor: the formation's ships, how many of each and what they do.
func _tip(formation: String) -> void:
	var ships: Array = main.WAVES[formation].map(func(s): return s[0])
	var kinds := []
	for s in ships:
		if not kinds.has(s):
			kinds.append(s)
	var r := tip_rect(_ui.get_local_mouse_position(), kinds)
	UI.shape(_ui, r, UI.ORANGE, [3, 3, 3, 3])
	UI.shape(_ui, r.grow(-1), UI.INK, [3, 3, 3, 3])
	var at := r.position + Vector2(8, 8)
	for s in kinds:
		UI.text(_ui, at, "%d %s" % [ships.count(s), s.replace("_", " ")], UI.ORANGE)
		UI.text(_ui, at + Vector2(0, 11), ABOUT[s], UI.WHITE)
		at.y += 28


## Where the tooltip for these kinds of ships goes: below the cursor, or above it where there is no room.
func tip_rect(p: Vector2, kinds: Array) -> Rect2:
	var w: int = kinds.map(func(s): return UI.text_width(ABOUT[s])).max()
	var size := Vector2(w + 16, kinds.size() * 28 + 6)
	var lo := -_ui.position + Vector2(4, 4)
	var hi: Vector2 = lo + main.VIEW - Vector2(8, 8) - size
	var y := p.y + 16 if p.y + 16 <= hi.y else p.y - 10 - size.y
	return Rect2(Vector2(p.x + 16, y).clamp(lo, hi), size)
