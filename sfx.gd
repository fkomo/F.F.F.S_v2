extends Node
## Sound effects (autoload `Sfx`). The WAVs in res://sfx/ come from tools/gen_sfx.py.
## play() takes a free voice from a small pool of AudioStreamPlayer2D, so sounds pan with where
## they happen; GAP keeps rapid repeats (bullet hits, enemy volleys) from stacking into noise.
## Runs while the game is paused so the pause menu can beep.
## volume (0..1, set_volume) drives the Master bus and is kept in user://settings.cfg.

const SETTINGS := "user://settings.cfg"
const VOICES := 24
const CENTER := Vector2(480, 270)
const NAMES := ["gun", "rocket", "laser", "overheat", "enemy_shot", "hit", "hit_player",
	"shield", "shield_down", "boom", "boom_big", "splash", "thud", "pickup", "menu_move",
	"menu_select", "game_over", "ricochet", "flak", "railgun", "arc", "gravity",
	"flamer", "broadside", "tailgun", "mines", "nova", "drones", "beam_up", "grind", "talk", "static", "light"]
const LOOPS := ["laser", "arc", "gravity", "flamer"]  # these hum on while their weapon works
const VOLUME := {"gun": -12.0, "rocket": -5.0, "laser": -10.0, "overheat": -6.0,
	"enemy_shot": -13.0, "hit": -15.0, "hit_player": -5.0, "shield": -9.0, "shield_down": -4.0,
	"boom": -4.0, "boom_big": -1.0, "splash": -5.0, "thud": -6.0, "pickup": -5.0,
	"menu_move": -8.0, "menu_select": -6.0, "game_over": -3.0, "ricochet": -11.0,
	"flak": -6.0, "railgun": -4.0, "arc": -10.0, "gravity": -8.0, "flamer": -10.0,
	"broadside": -11.0, "tailgun": -12.0, "mines": -8.0, "nova": -4.0, "drones": -17.0, "beam_up": -9.0, "grind": -9.0,
	"talk": -17.0, "static": -9.0, "light": -4.0}
const GAP := {"hit": 0.035, "enemy_shot": 0.06, "shield": 0.05, "boom": 0.04, "boom_big": 0.08,
	"splash": 0.08, "thud": 0.05, "hit_player": 0.05, "ricochet": 0.05, "drones": 0.05, "broadside": 0.05, "grind": 0.12}  # s before the same sound may start again

var volume := 0.8
var streams := {}
var _pool: Array[AudioStreamPlayer2D] = []
var _next := 0
var _last := {}
var _loops := {}  # name -> its own player


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var cfg := ConfigFile.new()
	cfg.load(SETTINGS)  # missing on first run: keeps the default
	set_volume(cfg.get_value("audio", "volume", volume), false)
	set_fullscreen(cfg.get_value("video", "fullscreen", false), false)
	for n in NAMES:
		streams[n] = load("res://sfx/%s.wav" % n)
	for n in LOOPS:
		var hum: AudioStreamWAV = streams[n]
		hum.loop_mode = AudioStreamWAV.LOOP_FORWARD
		hum.loop_end = int(hum.get_length() * hum.mix_rate)
	for i in VOICES:
		var p := AudioStreamPlayer2D.new()
		p.max_distance = 4000.0
		add_child(p)
		_pool.append(p)


## Master volume 0..1 (0 mutes); save: write it to SETTINGS for the next run.
func set_volume(v: float, save := true) -> void:
	volume = clampf(v, 0.0, 1.0)
	AudioServer.set_bus_volume_db(0, linear_to_db(volume))
	AudioServer.set_bus_mute(0, volume <= 0.0)
	if save:
		var cfg := ConfigFile.new()
		cfg.load(SETTINGS)
		cfg.set_value("audio", "volume", volume)
		cfg.save(SETTINGS)


## Borderless window over the whole screen, or the normal window; save: write it to SETTINGS.
## (The settings file lives here with the volume.)
func set_fullscreen(on: bool, save := true) -> void:
	if on == fullscreen():
		return
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if on else DisplayServer.WINDOW_MODE_WINDOWED)
	if not on:  # back to the starting window, centred, not whatever size the OS restores
		var screen := DisplayServer.screen_get_usable_rect(DisplayServer.window_get_current_screen())
		var size := Vector2i(1920, 1080).min(screen.size)
		DisplayServer.window_set_size(size)
		DisplayServer.window_set_position(screen.position + (screen.size - size) / 2)
	if save:
		var cfg := ConfigFile.new()
		cfg.load(SETTINGS)
		cfg.set_value("video", "fullscreen", on)
		cfg.save(SETTINGS)


func fullscreen() -> bool:
	return DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN


## One-shot sound at a world position; db adds to its base volume. pitch: x as high.
func play(name: String, pos := CENTER, db := 0.0, pitch_var := 0.07, pitch := 1.0) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if now - _last.get(name, -99.0) < GAP.get(name, 0.0):
		return
	_last[name] = now
	if pos == CENTER:  # the middle of the screen, which is wider than CENTER on a wide window
		pos = get_viewport().get_visible_rect().get_center()
	var p := _pool[_next]  # oldest voice gets cut if all are busy
	_next = (_next + 1) % VOICES
	p.stream = streams[name]
	p.global_position = pos
	p.volume_db = VOLUME[name] + db
	p.pitch_scale = pitch * (1.0 + randf_range(-pitch_var, pitch_var))
	p.play()


## Starts / stops a looping sound (one of LOOPS) and keeps it at pos.
func loop(name: String, on: bool, pos := CENTER) -> void:
	if not _loops.has(name):
		var p := AudioStreamPlayer2D.new()
		p.stream = streams[name]
		p.volume_db = VOLUME[name]
		p.max_distance = 4000.0
		add_child(p)
		_loops[name] = p
	var lp: AudioStreamPlayer2D = _loops[name]
	lp.global_position = pos
	if on and not lp.playing:
		lp.play()
	elif not on and lp.playing:
		lp.stop()
