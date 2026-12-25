extends CanvasLayer
## Plays the story between the stages (docs/story-design.md): what is said comes from story/script.gd, the pictures behind it from
## story/pictures.gd. Every stage has a scene that leads to it: one picture after another, each with a few lines in a box at the
## bottom, then a card with the stage's name. main.gd doesn't fight while busy().
##
## A line is typed, stays long enough to read, and goes on by itself; a click goes on at once, Space or Enter skips the rest of
## the scene. Esc still pauses.
##
## A scene is a list of steps played in turn, each {t: s it lasts, show: the picture behind it, "" = black, GAME = the game,
## from / to: how much a veil of dots covers it at the start / end, white: the veil is white, not black}, and one of
## line: [who, text, what happens as it ends], card: [loop, stage], title: true. call: run as the step starts.

const UI := preload("res://pixui.gd")
const Lines := preload("res://story/script.gd")
const Pictures := preload("res://story/pictures.gd")
const Stages := preload("res://stages/stages.gd")
const GAME := "game"
const FADE := 0.8  # s
const TITLE := 3.0  # s, the title before the first scene
const CARD := 2.4  # s a stage's name stays
const TYPING := 45.0  # letters/s
const READING := [1.6, 0.05]  # s a line stays once it is typed: this long, and this much more for every letter
const BREAK := 0.9  # s the radio takes to break up ("static")
const LIGHT := 1.6  # s until everything is white ("light")
const DEAF := 0.3  # s after a step began in which clicks don't count: they were meant for the one before
const BOX := Rect2(8, 196, 464, 60)  # of the talk, in the pictures' 480 x 270
const WIDE := 384  # px a row of text may take

static var told := ""  # the stage and loop the last scene led to: starting there again needs no more than its card

var main: Node
var steps := []
var t := 0.0  # s into the step
var _time := 0.0
var _field := Vector2.ZERO  # main.VIEW it was fitted to
var _k := 1  # game px a pixel of the pictures is wide
var _typed := 0  # letters of the line so far
var _glitch := 0.0
var _faces := {}  # who -> their portrait
var _view: SubViewport  # the picture and what is written over it, in the pictures' pixels
var _pictures: Node2D
var _ui: Node2D
var _screen: TextureRect
var _veil: ColorRect


func _ready() -> void:
	layer = 8  # over the HUD, under the pause menu
	for who in Lines.CAST:
		_faces[who] = load("res://story/%s.png" % who.to_lower())
	_view = SubViewport.new()
	_view.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_view.gui_disable_input = true
	add_child(_view)
	_pictures = Pictures.new()
	_pictures.main = main
	_view.add_child(_pictures)
	_ui = Node2D.new()
	_ui.draw.connect(_draw_ui)
	_view.add_child(_ui)
	_screen = TextureRect.new()
	_screen.texture = _view.get_texture()
	_screen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_screen.material = ShaderMaterial.new()
	_screen.material.shader = preload("res://story/screen.gdshader")
	_veil = ColorRect.new()
	_veil.material = ShaderMaterial.new()
	_veil.material.shader = preload("res://story/veil.gdshader")
	for c: Control in [_screen, _veil]:
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.visible = false
		add_child(c)


## True while a scene plays.
func busy() -> bool:
	return not steps.is_empty()


## A run starts: the title once, the scene that leads to its first stage, unless it was the last one played, and the stage's card.
func begin(stage: String, loop: int) -> void:
	var list := []
	if told == "":
		var first: String = Lines.scene(stage, loop).keys()[0]
		list.append({"t": FADE * 1.5, "show": first, "from": 1.0, "to": 0.0, "title": true})
		list.append({"t": TITLE, "show": first, "title": true})
		list.append({"t": FADE * 0.6, "show": first, "from": 0.0, "to": 1.0, "title": true})
	if told != _key(stage, loop):
		list.append_array(_talk(stage, loop))
	_play(list + _arrive(stage, loop))


## The ship has left a stage: the game goes dark, the scene that leads to `stage` plays, and `call` (main enters it) runs behind
## its card.
func leave(stage: String, loop: int, call: Callable) -> void:
	_play([{"t": FADE, "show": GAME, "from": 0.0, "to": 1.0}] + _talk(stage, loop) + _arrive(stage, loop, call))


func _key(stage: String, loop: int) -> String:
	return "%s %d" % [stage, loop]


## The pictures and lines that lead to a stage.
func _talk(stage: String, loop: int) -> Array:
	var list := []
	var scene: Dictionary = Lines.scene(stage, loop)
	var white := false
	for picture in scene:
		var lines: Array = scene[picture]
		list.append({"t": FADE * (2.0 if white else 1.0), "show": picture, "from": 1.0, "to": 0.0, "white": white})
		for i in lines.size():
			var text: String = Lines.words(lines[i], main.player.share_lost())
			var end: String = lines[i][2] if lines[i].size() > 2 else ""
			var typing: float = text.length() / TYPING
			list.append({"t": typing + (BREAK if end == "static" else READING[0] + READING[1] * text.length()), "typing": typing,
				"show": picture, "line": [lines[i][0], text, end], "told": [float(i) / lines.size(), (i + 1.0) / lines.size()]})
		white = lines[-1].size() > 2 and lines[-1][2] == "light"
		list.append({"t": LIGHT if white else FADE * 0.6, "show": picture, "from": 0.0, "to": 1.0, "white": white})
	return list


func _arrive(stage: String, loop: int, call := Callable()) -> Array:
	return [{"t": CARD, "show": "", "card": [loop, stage], "call": func():
			told = _key(stage, loop)
			if call.is_valid():
				call.call()},
		{"t": FADE, "show": GAME, "from": 1.0, "to": 0.0}]


func _play(list: Array) -> void:
	steps = list
	_begin_step()


func _begin_step() -> void:
	t = 0.0
	_typed = 0
	if steps.is_empty():
		_pictures.put("")
		_show()
		return
	var s: Dictionary = steps[0]
	if s.show != GAME:
		_pictures.put(s.show)
	if s.has("call"):
		s.call.call()
	if s.has("card"):
		Sfx.play("menu_select")
	elif s.get("white", false) and s.to > 0.0:
		Sfx.play("light")
	_show()


func _next() -> void:
	steps.pop_front()
	_begin_step()


## Skips what is left of the scene: on to the stage's card, which then stays only for a moment, and from there into the game.
func skip() -> void:
	if not busy():
		return
	if not steps.any(func(s): return s.has("card")) or steps[0].has("card"):
		while steps.size() > 1:
			steps.pop_front()
		steps[0].t = 0.25
	else:
		while not steps[0].has("card"):
			steps.pop_front()
		steps[0].t = CARD * 0.5
	_begin_step()


func _process(delta: float) -> void:
	if not busy():
		if _screen.visible or _veil.visible:
			_show()
		return
	_time += delta
	t += delta
	var s: Dictionary = steps[0]
	if s.has("line"):
		_type(s)
	if t >= s.t:
		_next()
	else:
		_show()
	_pictures.run(delta)


## Types a line, letter by letter, with a blip for every few of them.
func _type(s: Dictionary) -> void:
	var text: String = s.line[1]
	var n := mini(int(t * TYPING), text.length())
	if n / 3 != _typed / 3 and text[n - 1] != " ":
		Sfx.play("talk", Sfx.CENTER, 0.0, 0.05, Lines.CAST[s.line[0]].pitch)
	if s.line[2] == "static" and n == text.length() and _typed < n:
		Sfx.play("static")
	_typed = n


## Puts everything where it belongs at this moment.
func _show() -> void:
	if _field != main.VIEW:
		_fit()
	var s: Dictionary = steps[0] if busy() else {"show": GAME, "t": 1.0}
	var k := clampf(t / s.t, 0.0, 1.0)
	var on: bool = s.show != GAME
	_screen.visible = on
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	var cover := lerpf(s.get("from", 0.0), s.get("to", 0.0), k)
	_veil.visible = cover > 0.0
	_veil.material.set_shader_parameter("cover", cover)
	_veil.material.set_shader_parameter("tint", Color("fff8e4") if s.get("white", false) else Color.BLACK)
	var talks := 0.0
	var broken := 0.0
	if s.has("line"):
		_pictures.told = lerpf(s.told[0], s.told[1], smoothstep(0.0, 1.0, minf(1.0, t / (s.typing + 1.2))))
		talks = 1.0 if s.line[0] == "ZENITH" else 0.0
		if s.line[2] == "static" and t > s.typing:
			broken = clampf((t - s.typing) / (BREAK * 0.6), 0.0, 1.0)
	_pictures.voice = move_toward(_pictures.voice, talks, get_process_delta_time() * 2.5)
	_glitch = maxf(broken, move_toward(_glitch, 0.06 * _pictures.voice, get_process_delta_time() * 1.6))
	_screen.material.set_shader_parameter("glitch", _glitch if on else 0.0)
	_screen.material.set_shader_parameter("time", _time)
	_ui.queue_redraw()


## Whole pixels as big as fit 480 x 270 of them on the field, and the picture as much larger as there is room for.
func _fit() -> void:
	_field = main.VIEW
	_k = maxi(1, int(minf(_field.x / Pictures.FRAME.x, _field.y / Pictures.FRAME.y)))
	var size := (_field / _k).ceil()
	_view.size = Vector2i(size)
	_pictures.fit(size)
	_ui.position = ((size - Pictures.FRAME) / 2.0).floor()
	_screen.size = size * _k
	_screen.material.set_shader_parameter("size", size)
	_veil.size = _field
	_veil.material.set_shader_parameter("size", _field)
	_veil.material.set_shader_parameter("dot_", float(_k))


func _unhandled_input(event: InputEvent) -> void:
	if not busy() or event.is_action_pressed("ui_cancel"):  # Esc pauses
		return
	if event is InputEventMouseButton and event.pressed:
		if event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE] and t > DEAF and steps[0].show != GAME:
			_next()
		get_viewport().set_input_as_handled()
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode in [KEY_SPACE, KEY_ENTER, KEY_KP_ENTER]:
		skip()
		get_viewport().set_input_as_handled()


func _draw_ui() -> void:
	if not busy():
		return
	var s: Dictionary = steps[0]
	var cx := Pictures.FRAME.x / 2.0
	if s.has("title"):
		UI.big_centered(_ui, cx, 74, Lines.TITLE, UI.YELLOW, 5, UI.ORANGE, true)
		UI.text_centered(_ui, cx, 130, Lines.SUBTITLE, UI.WHITE)
	elif s.has("card"):
		_ui.draw_rect(Rect2(-_ui.position, Vector2(_view.size)), Color.BLACK)
		var name: String = s.card[1]
		UI.big_centered(_ui, cx, 118, name, UI.WHITE, 2, UI.MIST, true)
		UI.text_centered(_ui, cx, 146, "STAGE %d" % (Stages.ORDER.find(name) + 1), UI.STEEL)
		if s.card[0] > 1:
			UI.text_centered(_ui, cx, 102, "LOOP %d" % s.card[0], UI.ORANGE)
	elif s.has("line"):
		_draw_line(s)


## The box with who speaks and what they have said so far.
func _draw_line(s: Dictionary) -> void:
	var who: String = s.line[0]
	var cast: Dictionary = Lines.CAST[who]
	var box := BOX
	UI.frame(_ui, box, cast.color)
	var p := box.position + Vector2(6, 6)
	_ui.draw_rect(Rect2(p, Vector2(50, 48)), Color.BLACK)
	_ui.draw_texture(_faces[who], p)
	_ui.draw_rect(Rect2(p + Vector2(49, 0), Vector2(1, 48)), Color(cast.color, 0.6))
	p += Vector2(57, 3)
	UI.big(_ui, p, who, cast.color, 1, cast.color.darkened(0.25))
	var talking: bool = t < s.typing
	for i in 5:  # how loud
		var h := 2.0 + 6.0 * absf(sin(_time * (9.0 + 3.0 * i) + i * 2.0)) if talking else 1.0
		_ui.draw_rect(Rect2(p.x + UI.big_width(who) + 7 + i * 3, p.y + 8 - floorf(h), 2, floorf(h) + 1), Color(cast.color, 0.8))
	var n := _typed
	var y := p.y + 13
	for row in UI.speech_lines(s.line[1], WIDE):
		var shake := Vector2(randi_range(-1, 1), 0) if who == "ZENITH" and randf() < 0.12 else Vector2.ZERO
		UI.speech(_ui, Vector2(p.x, y) + shake, row, UI.WHITE, n)
		n = maxi(0, n - row.length() - 1)
		y += UI.SPEECH_H
	if not talking and fmod(_time, 0.8) < 0.5:
		UI.big(_ui, box.end - Vector2(28, 17), ">", cast.color)
	UI.text_centered(_ui, box.get_center().x, box.end.y + 4, "CLICK: NEXT     SPACE: SKIP", UI.STEEL)
