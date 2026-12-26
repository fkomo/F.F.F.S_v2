extends RefCounted
## The stages of a run, in order, and the rules each one plays by (docs/game-design.md, "Stages").
## main.gd picks one with enter(); `now` holds the rules of the one being played, so that ships,
## debris and shadows (destructible.gd, enemy.gd, debris.gd) can read them without a reference to main.
##
## Keys of a stage:
## - shader: its background, a full-screen ground rect (stages/*.gdshader, Earth: terrain.gdshader)
## - ground: script that says what lies under a point (kind(): "water", "sand", "land"; site(): buildings),
##   "" when nothing below matters: the ground is too far down, or there is none
## - scroll: px/s the background moves down (its own layers may move faster or slower)
## - shadow: how far ships' shadows fall, x destructible.SHADOW (0 = no shadows); dark: their darkness, x;
##   tint: their colour; on_clouds: they show only where a cloud is under them (cloud_shadow.gdshader)
## - falls: what happens to whatever goes down: "ground" (crashes on the ground: splash, dust or fire, by
##   kind), "far" (a long drop through the clouds, a tiny hazed puff far below and nothing left), "burn"
##   (burns up on the way as a glowing streak), "drift" (space: no falling at all, it drifts off)
## - fall: how long a fall takes, x; sink: how small a falling thing gets by its end (destructible.lift_to);
##   drag: how fast debris slows, x (0 = never)
## - smoke: how much smoke trails and explosions make, x; fire: embers and flames licking off hulls, and air for the
##   player's Flamer (main._burns)
## - air: px/s, x main.AIR_SPEED, that smoke and exhaust stream down the screen
## - splash_all: every falling bit splashes, down to specks (the ocean)
## - buildings: destructible buildings beside the roads or streets (main._grow_buildings)
## - rocks: asteroids drift through the action (main._spawn_rocks)
## - boss: the boss at its end; every stage has its own. alt: its alternate one, which comes only when called with the cheat-wheel

const ORDER := ["OCEAN", "EARTH", "CLOUDS", "EDGE OF SPACE", "SPACE", "ALIEN DESCENT", "ALIEN WASTES", "ALIEN CITY"]
const CYCLONE := "res://enemies/cyclone/cyclone.json"
const SOLSTICE := "res://enemies/solstice/solstice.json"
const AMETHYST := "res://enemies/amethyst/amethyst.json"
const GORDIAN := "res://enemies/gordian/gordian.json"
const NIGHTFALL := "res://enemies/nightfall/nightfall.json"
const PHALANX := "res://enemies/phalanx/phalanx.json"
const ZENITH := "res://enemies/zenith/zenith.json"
const VERTIGO := "res://enemies/vertigo/vertigo.json"
# the alternate ones
const TRIDENT := "res://enemies/trident/trident.json"
const SUNDER := "res://enemies/sunder/sunder.json"
const THUNDERHEAD := "res://enemies/thunderhead/thunderhead.json"
const HELIOS := "res://enemies/helios/helios.json"
const ORRERY := "res://enemies/orrery/orrery.json"
const SPLINTER := "res://enemies/splinter/splinter.json"
const CRESCENT := "res://enemies/crescent/crescent.json"  # the first boss of all
const BLACK_SUN := "res://enemies/black_sun/black_sun.json"
const BASE := {"ground": "", "scroll": 22.0, "shadow": 1.0, "dark": 1.0, "tint": Color.BLACK, "on_clouds": false,
	"falls": "ground", "fall": 1.0, "sink": 0.6, "drag": 1.0, "smoke": 1.0, "fire": true, "air": 1.0, "splash_all": false,
	"buildings": false, "rocks": false, "boss": "", "alt": ""}
const STAGES := {
	"OCEAN": {"shader": "res://stages/ocean.gdshader", "ground": "res://stages/ocean.gd", "scroll": 34.0,
		"shadow": 0.6, "dark": 1.3, "splash_all": true, "boss": SOLSTICE, "alt": TRIDENT},
	"EARTH": {"shader": "res://terrain.gdshader", "ground": "res://terrain.gd", "buildings": true, "boss": AMETHYST, "alt": SUNDER},
	"CLOUDS": {"shader": "res://stages/clouds.gdshader", "shadow": 0.45, "on_clouds": true, "falls": "far", "fall": 2.2,
		"sink": 0.2, "boss": NIGHTFALL, "alt": THUNDERHEAD},
	"EDGE OF SPACE": {"shader": "res://stages/edge.gdshader", "shadow": 0.0, "falls": "burn", "fall": 1.6, "sink": 0.3, "drag": 0.4,
		"smoke": 0.12, "air": 0.5, "boss": GORDIAN, "alt": HELIOS},
	"SPACE": {"shader": "res://stages/space.gdshader", "scroll": 30.0, "shadow": 0.0, "falls": "drift", "drag": 0.0,
		"smoke": 0.0, "fire": false, "air": 0.0, "rocks": true, "boss": PHALANX, "alt": ORRERY},
	"ALIEN DESCENT": {"shader": "res://stages/descent.gdshader", "shadow": 0.0, "falls": "burn", "fall": 1.6, "sink": 0.3, "boss": CYCLONE, "alt": SPLINTER},
	"ALIEN WASTES": {"shader": "res://stages/wastes.gdshader", "ground": "res://stages/wastes.gd",
		"tint": Color(0.16, 0.0, 0.02), "boss": VERTIGO, "alt": CRESCENT},
	"ALIEN CITY": {"shader": "res://stages/city.gdshader", "ground": "res://stages/city.gd", "buildings": true,
		"boss": ZENITH, "alt": BLACK_SUN},
}

static var now: Dictionary = rules("EARTH")


## Every rule of a stage, its own on top of BASE.
static func rules(stage: String) -> Dictionary:
	return BASE.merged(STAGES[stage], true)


## What the boss of a def is called.
static func title(def_path: String) -> String:
	return def_path.get_file().get_basename().to_upper().replace("_", " ")


## The stage after this one, "" after the last.
static func after(stage: String) -> String:
	var i := ORDER.find(stage)
	return ORDER[i + 1] if i >= 0 and i + 1 < ORDER.size() else ""
