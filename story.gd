extends CanvasLayer
## The scenes without fighting around the stages (docs/todo/story.md), placeholders until the story is
## written: the intro (black, the game's title, then the first stage's name, fade in), an intermezzo after
## each boss (fade to black, the next stage's name for a few seconds, fade in on it) and the outro (fade to
## black, THE END; any key starts a new run). Text in the HUD's pixel font (pixui.gd), centred; any key or
## mouse button skips. main.gd doesn't fight while busy().
##
## A scene is a list of steps played in turn, each {t: s it lasts, from / to: how black the screen is at its
## start / end, title / text / sub: lines shown, call: run when the step starts, wait: stays until a key}.

const UI := preload("res://pixui.gd")
const Stages := preload("res://stages/stages.gd")
const TITLE := "F.F.F.S"
const FADE := 0.8  # s
const HOLD := 2.2  # s a stage's name stays

var main: Node
var steps := []
var t := 0.0
var black := 0.0  # 0..1: how dark the screen is
var _ui: Node2D
var _time := 0.0


func _ready() -> void:
	layer = 8  # over the HUD, under the pause menu
	_ui = Node2D.new()
	_ui.draw.connect(_draw_ui)
	add_child(_ui)


## True while a scene plays.
func busy() -> bool:
	return not steps.is_empty()


func intro(stage: String) -> void:
	_play([{"t": 1.8, "from": 1.0, "to": 1.0, "title": TITLE, "sub": "A PIXEL DAMAGE SHOOTER"},
		_name(stage), {"t": FADE, "from": 1.0, "to": 0.0}])


## Fades out, runs `call` (main enters the next stage) behind the black, shows its name, fades in.
func intermezzo(next: String, call: Callable) -> void:
	var shown := _name(next)
	shown.call = call
	_play([{"t": FADE, "from": 0.0, "to": 1.0}, shown, {"t": FADE, "from": 1.0, "to": 0.0}])


func outro() -> void:
	_play([{"t": FADE * 1.5, "from": 0.0, "to": 1.0}, {"t": 1.0, "from": 1.0, "to": 1.0, "title": "THE END",
		"sub": "ANY KEY: A NEW RUN", "wait": true, "call_key": main.new_run}])


func _name(stage: String) -> Dictionary:
	return {"t": HOLD, "from": 1.0, "to": 1.0, "text": stage, "sub": "STAGE %d" % (Stages.ORDER.find(stage) + 1)}


func _play(list: Array) -> void:
	steps = list
	t = 0.0
	black = list[0].from


## Skips to the end of the scene: whatever its steps run still runs, the last fade-in is quick.
func skip() -> void:
	if steps.is_empty():
		return
	if steps[0].get("wait", false):
		steps[0].call_key.call()
		return
	while steps.size() > 1:
		_start(steps.pop_front())
	t = 0.0
	if steps[0].to > 0.0:  # it ends black (the outro): go on to its last step
		_start(steps[0])
	else:
		steps[0].t = 0.25
		steps[0].from = black


func _start(step: Dictionary) -> void:
	if not step.get("started", false):
		step.started = true
		if step.has("call"):
			step.call.call()


func _process(delta: float) -> void:
	_time += delta
	if steps.is_empty():
		black = 0.0
		_ui.queue_redraw()
		return
	var s: Dictionary = steps[0]
	_start(s)
	t += delta
	black = lerpf(s.from, s.to, clampf(t / s.t, 0.0, 1.0))
	if t >= s.t and not s.get("wait", false):
		steps.pop_front()
		t = 0.0
	_ui.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if steps.is_empty() or event.is_action_pressed("ui_cancel"):  # Esc still pauses
		return
	if (event is InputEventKey or event is InputEventMouseButton) and event.pressed and not event.is_echo():
		skip()
		get_viewport().set_input_as_handled()


func _draw_ui() -> void:
	if black <= 0.0:
		return
	var view := _ui.get_viewport_rect().size
	_ui.draw_rect(Rect2(Vector2.ZERO, view), Color(0, 0, 0, black))
	if steps.is_empty():
		return
	var s: Dictionary = steps[0]
	var cx := view.x / 2.0
	var y := floorf((view.y - 540.0) / 2.0)  # the lines below are placed for 540 high
	if s.has("title"):
		UI.big_centered(_ui, cx, y + 220, s.title, UI.YELLOW, 4, UI.ORANGE, true)
	if s.has("text"):
		UI.big_centered(_ui, cx, y + 236, s.text, UI.WHITE, 3, UI.MIST, true)
	if s.has("sub") and (not s.get("wait", false) or fmod(_time, 1.0) < 0.65):
		UI.text_centered(_ui, cx, y + 300, s.sub, UI.STEEL)
