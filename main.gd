extends Node2D
## Game loop: player ship (flies toward the mouse; LMB fires the primary, RMB the secondary: one
## weapon per slot, no switching; see WEAPONS), the stages of a run (stages/stages.gd: each its own
## scrolling background and rules; WAVES_PER_STAGE waves, its boss, the ship flies off, a scene of the story
## (story.gd), the next one; after the last the first again, harder: stages/loops.gd), asteroids in space (rock.gd),
## shots both ways, enemy spawner (most ships are enemy.gd, MINDS lists those with a script of their own), debris, explosions, crates (ammo, weapons, tiers),
## lives (a defeat takes one and starts the stage again, with none left the whole game: restart),
## moves (A / D dash left / right, E ram boost; switched off: MOVES), timed power-ups (POWERS), repair crates and scrap,
## the choice after a boss (reward.gd),
## Esc pause menu (menu.gd), hold Q for the cheat-wheel (cheat.gd).
## Effects: particles (sparks, chips, smoke), muzzle flashes, tracers, explosions and the laser are
## drawn here, the special weapons by weapon_fx.gd; glowing ones on an additive layer (fx), the rest normally.

const Enemy := preload("res://enemy.gd")
const Player := preload("res://player.gd")
const Debris := preload("res://debris.gd")
const Terrain := preload("res://terrain.gd")
const Fx := preload("res://weapon_fx.gd")
const Stages := preload("res://stages/stages.gd")
const Loops := preload("res://stages/loops.gd")
const Rock := preload("res://rock.gd")
const Body := preload("res://destructible.gd")

var VIEW := Vector2(960, 540)  # the play field: at least 960 x 540, grown to fill the window (_fit)
var _fitted := Vector2i.ZERO  # window size VIEW was fitted to
# Every ship in WAVES. Not in here, but kept: the Hammer and the Strider, which don't fit the alien style for now
const ENEMY_TYPES := ["res://enemies/war_halo/war_halo.json", "res://enemies/warden/warden.json",
	"res://enemies/kite/kite.json",
	"res://enemies/lantern/lantern.json", "res://enemies/liner/liner.json", "res://enemies/triskel/triskel.json",
	"res://enemies/rift/rift.json", "res://enemies/eclipse/eclipse.json", "res://enemies/skew/skew.json",
	"res://enemies/prism/prism.json", "res://enemies/urchin/urchin.json", "res://enemies/hive/hive.json",
	"res://enemies/maw/maw.json", "res://enemies/serpent/serpent.json",
	"res://enemies/lancer/lancer.json", "res://enemies/wraith/wraith.json", "res://enemies/lodestone/lodestone.json",
	"res://enemies/facet/facet.json", "res://enemies/gemini/gemini.json", "res://enemies/colony/colony.json"]
# Ships with ways of their own; every other one is a plain enemy.gd
const MINDS := {"urchin": preload("res://urchin.gd"), "hive": preload("res://hive.gd"), "wasp": preload("res://wasp.gd"),
	"maw": preload("res://maw.gd"), "serpent": preload("res://serpent.gd"),
	"lancer": preload("res://lancer.gd"), "wraith": preload("res://wraith.gd"), "lodestone": preload("res://lodestone.gd"),
	"facet": preload("res://facet.gd"), "gemini": preload("res://gemini.gd"), "colony": preload("res://colony.gd"),
	"cyclone": preload("res://cyclone.gd"),
	"vertigo": preload("res://vertigo.gd"), "solstice": preload("res://solstice.gd"),
	"amethyst": preload("res://amethyst.gd"),
	"nightfall": preload("res://nightfall.gd"),
	"gordian": preload("res://gordian.gd"),
	"phalanx": preload("res://phalanx.gd"), "zenith": preload("res://zenith.gd"),
	"trident": preload("res://trident.gd"), "sunder": preload("res://sunder.gd"), "thunderhead": preload("res://thunderhead.gd"),
	"helios": preload("res://helios.gd"), "orrery": preload("res://orrery.gd"), "splinter": preload("res://splinter.gd"),
	"black_sun": preload("res://black_sun.gd")}
const WASP := "res://enemies/hive/wasp.json"
const PLAYER_SHIPS := {"CLASSIC": "res://player/player.json", "TALON": "res://player/talon/talon.json",
	"WARBIRD": "res://player/warbird/warbird.json", "BIPLANE": "res://player/biplane/biplane.json",
	"JUMBO": "res://player/jumbo/jumbo.json", "SEAPLANE": "res://player/seaplane/seaplane.json",
	"SHUTTLE": "res://player/shuttle/shuttle.json"}
const WAVES_PER_STAGE := 10  # then no more enemies, and the stage's boss comes once the sky is clear
const LEAVE_WAIT := 25.0  # s the ship waits for the boss's reward to be picked before it flies off anyway
const BOSS_Y := 140.0  # where a boss hovers that has no height of its own (hover_y)
const BOSS_SHIELD := 500.0
const BOSS_SHIELD_REGEN := 30.0  # per s, after 2 s without hits
const COOL_RATE := 0.6  # heat lost per s when the weapon is not firing (overheated: must cool to 0)
const WAVE_GAP := 1.0  # s after the last ship of a wave is gone until the next comes
const SEA_SPLASH := 1.8  # splashes this x bigger on the ocean: we fly much lower over it than over land
const COMING_GAP := 0.15  # s between the ships of a wave: building one takes a moment
const HOLD_Y := Vector2(100.0, 170.0)  # the formation's middle settles at a height between these
const ROAM_Y := Vector2(90.0, 250.0)  # once in, it wanders up and down between these heights ...
const ROAM_EVERY := Vector2(3.0, 7.0)  # ... picking a new one every so many s
const SQUAD_SPEED := 60.0  # px/s the formation's middle moves at after the player, once it is in
const ENTRY_SPEED := 300.0  # px/s it comes in from the top at, until all its ships are in sight
const RUN_EVERY := Vector2(2.0, 4.5)  # s between attack runs: one armed ship breaks formation for the player
const RUN_TIME := 3.5  # s an attack run lasts before the ship goes back to its place
const RUN_GAP := 150.0  # an attack run aims this far above the player
# Formations by the short name the cheat-wheel shows, each ship: [name, x, y] px from the middle of it, y ahead. One is picked at random.
# Their place here is their number on the wheel, from 1: add new ones at the end, so the others keep theirs
const WAVES := {
	"ESCORT": [["lantern", 0, 0], ["kite", -120, 40], ["kite", 120, 40]],  # escort, shields fed by the lantern
	"CONVOY": [["liner", 0, 60], ["lantern", 0, -50], ["rift", -125, 10], ["rift", 125, 10]],  # convoy, shields fed by the lantern
	"CARGO": [["liner", 0, 0], ["eclipse", -115, 20], ["eclipse", 115, 20]],  # convoy
	"PATROL": [["skew", -70, 0], ["skew", 70, 0]],  # patrol
	"SPEARHEAD": [["eclipse", 0, 40], ["kite", -120, -40], ["kite", 120, -40]],  # spearhead
	"PRISM": [["prism", 0, 60], ["triskel", -110, -20], ["triskel", 110, -20]],
	"WARDEN": [["warden", 0, 0], ["skew", -125, 40], ["skew", 125, 40]],  # heavy with fighters
	"WAR HALO": [["war_halo", 0, 0], ["rift", -130, 30], ["rift", 130, 30]],
	"SIEGE": [["lantern", 0, 0], ["war_halo", 0, 110], ["prism", -125, 30], ["prism", 125, 30]],  # siege
	"WEDGE": [["kite", 0, 60], ["kite", -115, 0], ["kite", 115, 0], ["skew", -230, -60], ["skew", 230, -60]],  # wedge
	"URCHIN": [["urchin", 0, 40], ["eclipse", -130, -20], ["eclipse", 130, -20]],
	"URCHINS": [["urchin", -90, 0], ["urchin", 90, 0]],
	"HIVE": [["hive", 0, 0], ["rift", -130, 40], ["rift", 130, 40]],  # carrier with escort
	"MAW": [["maw", 0, 0], ["triskel", -145, 0], ["triskel", 145, 0]],
	"CROSSFIRE": [["maw", -110, 0], ["lantern", 0, 0], ["maw", 110, 0]],  # crossfire, shields fed by the lantern
	"SERPENT": [["serpent", 0, 50], ["kite", -190, 0], ["kite", 190, 0]],
	"LANCERS": [["lancer", -100, 0], ["lancer", 100, 0]],
	"LANCER": [["lancer", 0, 50], ["prism", -120, -20], ["prism", 120, -20]],
	"WRAITHS": [["wraith", -110, 0], ["wraith", 110, 0]],  # ambush
	"WRAITH": [["wraith", 0, 30], ["eclipse", -130, -20], ["eclipse", 130, -20]],
	"LODESTONE": [["lodestone", 0, 30], ["rift", -130, 0], ["rift", 130, 0]],  # draws the fire meant for its escorts
	"FACETS": [["facet", -90, 0], ["facet", 90, 0]],
	"FACET": [["facet", 0, 50], ["skew", -125, 0], ["skew", 125, 0]],
	"GEMINI": [["gemini", 0, 60], ["triskel", -90, -60], ["triskel", 90, -60]],
	"COLONY": [["colony", 0, 0], ["kite", -140, 20], ["kite", 140, 20]],
}
# Fighters that join a formation in later loops (Loops.now.escorts), and how far beside its outermost ship they fly
const ESCORTS := ["kite", "rift", "eclipse", "skew", "prism", "triskel"]
const ESCORT_X := 115.0
const KAMIKAZE := 0.35  # share of the armed ships that dive at the player instead of stalling
const ENEMY_GAP := 0.9  # enemies keep this * (sum of half-widths) apart
# What a destroyed enemy drops, one roll per kill (the boss: a choice, see _offer). A tier
# case for a secondary already at tier 3 becomes a weapon case with another secondary
const AMMO_DROP := 0.5
const WEAPON_DROP := 0.06
const TIER_DROP := 0.04
const POWER_DROP := 0.12
const REPAIR_DROP := 0.12
const LIFE_DROP := 0.01  # about one in three stages
const REPAIR_BOX := 0.15  # a repair crate regrows this share of the ship's pixels
const LIVES := 3  # ships a run begins with
const LIVES_MAX := 9
const DEFEAT_WAIT := 0.6  # s after a defeat before a click restarts: it may still be one meant to fire
const SCRAP_AREA := 300  # px of torn-off piece (its box) per piece of scrap
const SCRAP_MAX := 6  # pieces from one part
const SCRAP_HEAL := 3  # px a piece regrows
const SCRAP_TIME := 9.0  # s it lasts
const SCRAP_REACH := 70.0  # px from which it flies to the ship
const PULL_SPEED := 260.0  # px/s of what is drawn to the ship
# Timed power-ups. time: s it lasts; the keys are also the names shown and the icons (pixui.gd ICONS13)
const POWERS := {
	"POINTER": {"time": 15.0, "color": Color("ff4d6d")},  # line to where the nose gun hits
	"INVULNERABLE": {"time": 5.0, "color": Color("ffcd75")},  # no pixel loss, rams hurt more
	"SLOW TIME": {"time": 8.0, "color": Color("41a6f6")},  # enemies and their shots
	"MAGNET": {"time": 15.0, "color": Color("b55cff")},  # crates and scrap come to the ship
	"REFLECTOR": {"time": 12.0, "color": Color("e0b0ff")},  # the shield throws shots back
}
const SLOW := 0.35  # speed of time for enemies in SLOW TIME
const AMMO_BOX := 0.25  # an ammo box holds this share of each weapon's ammo_max
const SWAP_TIME := 4.0  # s the case of a swapped-out weapon lasts
const SWAP_WAIT := 0.5  # s before it can be picked up
const SWAP_DIST := 48.0  # px beside the ship, clear of PICKUP_R
const TOAST_TIME := 2.0  # s a pickup message shows
const PICKUP_R := 26.0  # px from the ship's centre
const MOVES := false  # the keys for the side-dash and the ram boost: off for now (docs/todo/moves.md)

# rate: shots/s, energy: solid pixels a shot chews through, crater: hole radius per pixel hit,
# pellets/spread: shots per trigger fanned over that angle (rad), wings: fires from all wing guns
# instead of the nose, homing: turns toward enemies at up to that many rad/s, blast: explodes on first contact,
# shield: drain on an enemy forcefield per shot (laser: per s); a shielded hit stops the shot,
# sound: Sfx name played per trigger pull (the laser's loops while the beam is on)
# slot: which one it goes in
# fire: method called with (weapon, delta) when the trigger is held and the throttle allows it
# Throttles, any mix (see _trigger): rate; ammo / ammo_max: rounds at the start and at most, one per
# pull (or `cost`), regen: rounds/s that come back while it isn't firing; heat_time: s of continuous fire
# until it overheats; charge: s to hold before letting go fires it (_release)
# range: px a shot flies, fuse: px from an enemy's shield or hull, or an asteroid; at either, or on contact, it goes off (_go_off): burst / cluster
# (Flak) or well (Gravity); end_blast: crater it blows into ships next to it (_blast_near)
# Beam: power, width (drawn), split / reach (see _fire_laser)
# from: where it leaves the ship: "sides" (wing guns), "tail" or "hull" (needs no gun); default the guns
# tap: once per pull, however long the trigger is held
# Mines: string (mines per pull), arm (s), magnet (px it is drawn to a hull from), latch (s stuck on it);
# Nova: reach, throw, reflect;
# Drones: drones, hits, rebuild (s), blocks, hunt
# tiers: optional [{}, {}, {}], what each tier overrides in the entry (see _tiered)
const WEAPONS := {
	"Gun": {"name": "Gun", "slot": PRIMARY, "fire": "_fire", "rate": 16.0, "speed": 760.0, "energy": 12, "crater": 1, "shield": 4.0, "sound": "gun", "color": Color("ffe066"),
		"tiers": [{}, {"wings": true}, {"pellets": 5, "spread": 0.56, "energy": 10}]},
	"Rocket": {"name": "Rocket", "slot": SECONDARY, "fire": "_fire", "rate": 2.5, "ammo": 6, "ammo_max": 20, "speed": 140.0, "accel": 900.0, "max_speed": 560.0, "energy": 1,
		"crater": 0, "blast": 27, "shield": 16.0, "sound": "rocket",
		"color": Color("dfe6e9"),
		"tiers": [{}, {"wings": true}, {"pellets": 4, "spread": 1.6, "homing": 2.5, "blast": 14, "shield": 5.0}]},
	"Laser": {"name": "Laser", "slot": SECONDARY, "fire": "_fire_laser", "heat_time": 2.5, "power": 400.0, "crater": 1, "shield": 90.0, "sound": "laser", "color": Color("7efff5"),  # power: px chewed / s
		"tiers": [{}, {"width": 3.0, "crater": 2, "heat_time": 2.5 / 1.5}, {"split": [-0.7, 0.0, 0.7], "reach": 40.0}]},
	"Flamer": {"name": "Flamer", "slot": PRIMARY, "fire": "_fire", "rate": 10.0, "ammo": 100, "ammo_max": 100, "regen": 5.0,
		"speed": 400.0, "range": 150.0, "pellets": 3, "spread": 0.2, "jitter": 0.12, "energy": 1, "crater": 0,
		"flame": 1.2, "flame_r": 3, "flame_spread": 0.0, "shield": 4.0, "sound": "flamer", "color": Color("ef7d57"),
		"tiers": [{}, {"range": 200.0, "spread": 0.45, "pellets": 4, "flame_r": 4, "flame_spread": 0.08, "shield": 3.5},
			{"rate": 3.0, "cost": 3, "pellets": 1, "spread": 0.0, "jitter": 0.2, "range": 300.0, "flame": 2.5,
				"flame_r": 8, "flame_spread": 0.05, "shield": 35.0}]},
	"Flak": {"name": "Flak", "slot": SECONDARY, "fire": "_fire", "rate": 2.0, "ammo": 8, "ammo_max": 20, "speed": 420.0,
		"energy": 1, "crater": 1, "fuse": 16.0, "range": 300.0, "burst": 20, "burst_life": 0.4, "end_blast": 18,
		"shield": 12.0, "sound": "flak", "color": Color("ffb35c"),
		"tiers": [{}, {"burst": 32, "burst_life": 0.55, "end_blast": 25}, {"cluster": 3, "burst": 16, "end_blast": 16}]},
	"Railgun": {"name": "Railgun", "slot": SECONDARY, "fire": "_fire", "charge": 0.8, "speed": 2400.0, "energy": 200,
		"crater": 1, "plate_cost": 5, "shield": 60.0, "sound": "railgun", "color": Color("a04bff"),
		"tiers": [{}, {"wake": 4.0}, {"full": {"pellets": 3, "spread": 0.3}}]},
	"Arc": {"name": "Arc", "slot": SECONDARY, "fire": "_fire_arc", "heat_time": 3.0, "power": 120.0, "crater": 1,
		"reach": 260.0, "stun": 1.0, "shield": 120.0, "sound": "arc", "color": Color("9be7ff"),
		"tiers": [{}, {"jumps": 2}, {"jumps": 5, "debris": true}]},
	"Gravity": {"name": "Gravity", "slot": SECONDARY, "fire": "_fire", "rate": 1.0, "ammo": 2, "ammo_max": 4, "speed": 240.0,
		"energy": 1, "crater": 0, "fuse": 8.0, "range": 200.0, "well": 2.0, "reach": 150.0, "pull": 110.0, "end_blast": 12,
		"shield": 20.0, "sound": "gravity", "color": Color("b55cff"),
		"tiers": [{}, {"well": 3.0, "reach": 210.0, "pull": 140.0}, {"mirror": 70.0}]},
	"Broadside": {"name": "Broadside", "slot": SECONDARY, "fire": "_fire_sides", "from": "sides", "rate": 12.0, "heat_time": 3.0, "speed": 620.0,
		"energy": 16, "crater": 3, "shield": 5.0, "sound": "broadside", "color": Color("ef7d57"),
		"tiers": [{}, {"pellets": 3, "energy": 12, "crater": 2, "shield": 3.0},
			{"pellets": 5, "spread": 0.7, "energy": 12, "crater": 2, "shield": 2.0}]},
	"Tailgun": {"name": "Tailgun", "slot": SECONDARY, "fire": "_fire_tail", "from": "tail", "rate": 12.0, "heat_time": 3.0,
		"speed": 700.0, "energy": 10, "crater": 1, "shield": 5.0, "sound": "tailgun", "color": Color("ffcd75"),
		"tiers": [{}, {"aim": PI / 3}, {"aim": PI / 1.8, "barrels": 2}]},
	"Mines": {"name": "Mines", "slot": SECONDARY, "fire": "_fire_mines", "from": "tail", "tap": true, "rate": 2.0, "ammo": 4, "ammo_max": 8,
		"arm": 0.5, "fuse": 16.0, "end_blast": 30, "crater": 0, "shield": 40.0, "sound": "mines", "color": Color("e8505b"),
		"tiers": [{}, {"string": 4}, {"string": 4, "magnet": 110.0, "latch": 1.2, "end_blast": 20}]},
	"Nova": {"name": "Nova", "slot": SECONDARY, "fire": "_fire_nova", "from": "hull", "rate": 2.0, "ammo": 6, "ammo_max": 20, "reach": 127.5,
		"energy": 4, "crater": 1, "shield": 40.0, "sound": "nova", "color": Color("73eff7"),
		"tiers": [{}, {"reach": 165.0, "throw": 260.0}, {"reach": 165.0, "throw": 260.0, "reflect": true}]},
	"Drones": {"name": "Drones", "slot": SECONDARY, "fire": "_fire_drones", "from": "hull", "tap": true, "rate": 8.0, "drones": 1, "hits": 2,
		"rebuild": 6.0, "reach": 260.0, "speed": 600.0, "energy": 7, "crater": 1, "shield": 3.0, "sound": "drones", "color": Color("73eff7"),
		"tiers": [{}, {"drones": 2, "blocks": true}, {"drones": 3, "blocks": true, "hunt": true}]},
}
# enemy shots a Gravity mirror or a Nova throws back
const SPAT := {"crater": 2, "shield": 10.0, "color": Color("b55cff")}
const ENEMY_SHOT := {"speed": 240.0, "energy": 3, "crater": 1, "aim_error": 0.12, "color": Color("ff4d6d")}
const BEAM := {"shield": 65.0, "power": 45.0, "crater": 1, "color": Color("ff8a3c")}  # the Maw's: shield drained, holes burnt / s
const GLARE := {"shield": 45.0, "power": 26.0, "color": Color("ffb860")}  # the light of the Solstice's star, per s in full light
const BOMB := {"full": 44.0, "shield": 35.0, "crater": 5}  # what a bomb or a shell does to the ship in its circle
const SLUG := {"shield": 55.0, "crater": 7}  # the Sunder's
const BEAM_SIDES := [0.0, -4.0, 4.0]  # its rays, px off the middle
const WIRE := {"shield": 65.0, "power": 55.0, "crater": 1, "color": Color("ff7ae8")}  # Gemini's, as BEAM
const BEND_R := 160.0  # px from a Lodestone its pull on shots begins at ...
const BEND := 1.0 / 90.0  # ... and rad per px flown it turns them at, close to it
const LURE_R := 280.0  # px from which it drags the player
const LURE_SPEED := 40.0  # px/s
const LURE_MAX := 110.0  # px off the cursor at most
const SPINE_AIR := 3.0  # s a flung spine flies before it drops

static var ship := "CLASSIC"  # key into PLAYER_SHIPS, picked in the pause menu; static: survives the restart
var flown := ship  # the one this run started with
static var stage: String = Stages.ORDER[0]  # where a restart begins: the stage reached, or one picked in the pause menu
static var loop := 1  # ... and the time round: after the last stage the run starts over, harder (stages/loops.gd)
static var again := {}  # what a restart of the stage goes on with: lives, kills, slots, ammo (_hand_over). Empty: a new run
var due := []  # [stage, loop] a restart begins with unless others are picked: those being played, the next once the boss is down
var begun := {}  # slots and ammo as the stage began: what the next ship gets after a defeat
var lives := LIVES  # with the ship that flies
var _down_t := 0.0  # s since it was destroyed
var level := ""  # the stage being played
var rules: Dictionary  # its rules, Stages.rules(level)
var scroll := 0.0  # px the background has moved down since the stage began
var story: CanvasLayer  # the scenes between the stages (story.gd); no fighting while one plays
var menu: CanvasLayer  # the pause menu (menu.gd)
var cleared := false  # the stage's boss is down: its reward, then the ship flies off
var _cleared_t := 0.0
var _touch_t := 0.0  # s since what touches took its last hit
var reward: Node2D  # what there is to choose from then (reward.gd)
var _seed := 0.0  # of the backgrounds
var _cloud_shadow: ShaderMaterial  # shadows on the cloud tops, in the clouds stage
var rock_max := 0  # asteroids at once in this wave (space)
var rock_t := 0.0  # s until the next one may come
var player: Node2D
# One weapon per slot. weapon: key into WEAPONS, tier: 1..3, cooldown: s until it can fire again
var slots: Array[Dictionary] = [{"weapon": "Gun", "tier": 1, "cooldown": 0.0}, {"weapon": "Rocket", "tier": 1, "cooldown": 0.0}]
const PRIMARY := 0  # index into slots
const SECONDARY := 1
const TRIGGERS := [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]
var ammo := {"Rocket": WEAPONS.Rocket.ammo}  # rounds left, only for carried weapons that use ammo
var heat := 0.0  # 0..1, of the one weapon with a heat_time
var heating := false  # it fired this frame
var overheated := false
var pickups := []  # crates, see _crate
var toast := {}  # last pickup message: {text, t: s left}, plus weapon and tier unless it was ammo
var powers := {}  # power-ups at work: key into POWERS -> s left
var scrap := []  # each: {pos, vel, left}
var wave := []  # the last formation, an entry of WAVES
var coming := []  # ships of it still to be launched, each: [path, place in the formation]
var squad := {}  # the formation flying now, shared with its ships: {at: its middle, y: height it holds,
	# left / right: its widest places, run_t: s to the next attack run}
var wave_speed := 0.0
var kills := 0
var waves_done := 0  # formations launched in this stage
var boss: Node2D  # the boss while it fights
var boss_fight := false
var alternate := false  # the stage's other boss comes (`alt` in stages.gd), only for this once: called with the cheat-wheel
var _boss_thread: Thread  # builds the next boss, null when none is on its way
var _boss_next: Node2D
var _boss_limbs := []  # the bodies that belong to it
static var _read := false  # every ship of the formations has been read from its files; static: that lasts until the game is quit
var _reader: Thread  # reads them during the title or the first scene: else the first of each kind stops the game for 30 to 70 ms
var _leaving := false  # it has to stop, this scene goes
var hud: Node2D  # on its own CanvasLayer: screen shake doesn't move it
var bullets := []  # player shots, each: {pos, vel, energy, w}
var enemy_bullets := []  # each: {pos, vel, energy}
var spawn_t := 1.0
var time := 0.0
var ground: ColorRect
var blasts := []  # each: [pos: Vector2, radius: float, age: float]
var laser_from := Vector2.ZERO
var laser_end := Vector2.ZERO  # where the beam stops this frame
var laser_on := false
var laser_via := Vector2.INF  # where it glanced off a mirror on the way
var laser_hit := false  # beam ends on a hull or shield (not off screen)
var laser_width := 1.0
var arcs := []  # this frame's lightning, each: [from, to]
var wells := []  # gravity wells, each: {pos, t: s left, w, eaten: enemy shots swallowed}
var mines := []  # each: {pos, t: s until armed (or, latched, until it blows), w, ship: hull it sits on, at: local position there}
var strings := []  # mines still to be dropped, each: {left, t: s to the next, w}
var novas := []  # rings, each: {pos, t, w, met: ships it has reached, cuts: the ones it eats into (_meet)}
var drones := []  # each: {pos, hits, cool, prey: ship it circles, a: angle on that circle, dir: where it aims}
var drone_t := 0.0  # s the next drone has been under construction
var drone_tier := 0  # tier the drones were launched at, 0 = not carried
var drones_out := false  # sent out to circle ships
var flames := []  # fire, only for show, each: {pos, vel, t, life, size}
var rails := []  # railgun discharges, each: {a: from, b: the slug, t}
var gloom: ColorRect  # gloom.gdshader, shown while the Black Sun keeps it dark
var trenches := []  # torn up by the Sunder, each: {pts: [ground px, water?], half, t}
var distort: ColorRect  # distort.gdshader, shown while something bends the picture
var loops := {}  # looping weapon sounds: name -> [time it stops, position]
var laser_cuts := []  # ends of the cutters a split beam throws from laser_end
var _laser_acc := 0.0
var particles := []  # each: {pos, vel, life, t, color, size, drag, grow, glow}
var bombs := []  # places about to be hit by a bomb or a shell, each: {pos, r, t, life: s until it bursts}
var muzzles := []  # muzzle / impact flashes, each: [pos, dir, age, color, size]
var shake := 0.0
var fx: Node2D  # additive-blended layer on top of everything
var cam: Camera2D
var terrain := Terrain.new()  # what lies under a crash site
var rings := []  # expanding splash / dust rings, each: {pos, r, grow, t, life, color}
var scars := []  # crash sites riding on the ground: crater + wreck + smoke, or an oil slick on water
var scar_layer: Node2D  # just above the ground, below debris and ships
var buildings := []  # each: {w: world px centre, size, style, roof, ruin, t}
var _gen_row := 0  # topmost building cell row generated so far
const CELL := 16  # building grid, world px
const ROOFS := [Color("8a3b2e"), Color("6e4a35"), Color("4d5866"), Color("7a6a4a")]
const ALIEN_ROOFS := [Color("4c4360"), Color("5b5172"), Color("433e57")]  # the alien city's towers
const MAX_SCARS := 80
const SLICK_TIME := 12.0  # s an oil slick takes to fade
const TRENCH_HOT := 6.0  # s a slug's trench glows
const SMOKE_TIME := 7.0  # s a big wreck keeps smoking
const ARC_HOP := 120.0  # px a bolt jumps from hull to hull
const PULLING := 0.9  # Enemy.pulled above this: being dragged right now
const SHIELD_GRIND := 40.0  # drain per s on two shielded ships pressed together
const TOUCH := 1.0 / 60  # s between two hits on the pixels of what touches: as much is ground away at every frame rate
const BLAST_REACH := 30.0  # px from a flak burst or a closing well to hull its blast still reaches
const STRING_GAP := 0.15  # s between the mines of a string
const MAGNET_SPEED := 170.0  # px/s of a mine drawn to a hull
const NOVA_SPEED := 420.0  # px/s the ring grows
const NOVA_TIME := 0.6  # s it throws ships outward
const DRONE_PLACES := [Vector2(46, 4), Vector2(-46, 4), Vector2(0, 52)]  # beside and behind the ship
const DRONE_SPEED := 700.0
const DRONE_R := 7.0  # px
const HIT_HULL := 1
const HIT_PLATE := 2
# Fuel tanks: their force is sqrt(tank pixels), so a bigger tank throws everything further
const SHOCK_REACH := 6.0  # shockwave reach, x force
const SHOCK_PUSH := 22.0  # px/s shove at point blank, x force
const SHOCK_SHIELD := 3.0  # shield drain at point blank, x force
const SHRAPNEL := 1.4  # flying fragments, x force
const SHRAPNEL_SPEED := Vector2(240.0, 13.0)  # px/s: base + x force
var flying := []  # tank fragments still aloft: {d: Debris, src: ship id, prev: last position}
var shrapnel := []  # tank fragments in the air: {pos, vel, t, life, color, size, src}
const AIR_SPEED := 70.0  # px/s the air streams down the screen past flying ships (smoke trails), x the stage's `air`
const MAX_PARTICLES := 1200
const MAX_FLAMES := 700
const SPECK := 4.0  # px across: smaller debris leaves no trace where it lands
const MAX_DEBRIS := 400  # with that many pieces about, the specks that come off just vanish
const JET := 900.0  # flames per s out of the flamer
const RAIL_TIME := 0.5  # s a railgun discharge hangs in the air
const WELL_LOOK := 0.36  # a well's drawn radius, as a share of its reach
const ORB_LOOK := 15.0  # px, the same for one still flying
const MUZZLE_TIME := 0.07


func _ready() -> void:
	for k in again:
		set(k, again[k])
	again = {}
	Input.mouse_mode = Input.MOUSE_MODE_CONFINED_HIDDEN  # can't leave the window; menu.gd frees it
	ground = ColorRect.new()  # oversized so screen shake never shows its edge
	ground.position = Vector2(-8, -8)
	ground.size = VIEW + Vector2(16, 16)
	ground.z_index = -10
	ground.mouse_filter = Control.MOUSE_FILTER_IGNORE  # else it swallows clicks (LMB restart)
	ground.material = ShaderMaterial.new()
	_seed = randf()
	_cloud_shadow = ShaderMaterial.new()
	_cloud_shadow.shader = preload("res://stages/cloud_shadow.gdshader")
	_cloud_shadow.set_shader_parameter("seed", _seed)
	_cloud_shadow.set_shader_parameter("origin", ground.position)
	add_child(ground)
	scar_layer = Node2D.new()
	scar_layer.z_index = -9
	scar_layer.draw.connect(_draw_scars)
	add_child(scar_layer)
	player = Player.new(PLAYER_SHIPS[ship])
	player.position = Vector2(VIEW.x / 2, VIEW.y - 60)
	player.target = player.position
	player.bounds = Rect2(Vector2.ZERO, VIEW)
	_add_body(player)
	player.destroyed.connect(_on_player_destroyed, CONNECT_ONE_SHOT)
	distort = ColorRect.new()
	distort.size = VIEW
	distort.z_index = 1  # bends ships and ground; fx, added after it, glows undisturbed on top
	distort.mouse_filter = Control.MOUSE_FILTER_IGNORE
	distort.material = ShaderMaterial.new()
	distort.material.shader = preload("res://distort.gdshader")
	distort.visible = false
	add_child(distort)
	gloom = ColorRect.new()
	gloom.size = VIEW
	gloom.z_index = 1  # over the ships, under what glows
	gloom.mouse_filter = Control.MOUSE_FILTER_IGNORE
	gloom.material = ShaderMaterial.new()
	gloom.material.shader = preload("res://gloom.gdshader")
	gloom.visible = false
	add_child(gloom)
	fx = Node2D.new()
	fx.z_index = 1
	var mat := CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	fx.material = mat
	fx.draw.connect(_draw_fx)
	add_child(fx)
	reward = preload("res://reward.gd").new()
	reward.main = self
	add_child(reward)
	cam = Camera2D.new()
	cam.anchor_mode = Camera2D.ANCHOR_MODE_FIXED_TOP_LEFT
	add_child(cam)
	menu = preload("res://menu.gd").new()
	menu.main = self
	add_child(menu)
	var cheat := preload("res://cheat.gd").new()
	cheat.main = self
	add_child(cheat)
	var hud_layer := CanvasLayer.new()
	hud_layer.layer = 5
	add_child(hud_layer)
	hud = Node2D.new()
	hud.draw.connect(_draw_hud)
	hud_layer.add_child(hud)
	story = preload("res://story.gd").new()
	story.main = self
	add_child(story)
	_fit()
	_enter(stage)
	story.begin(stage, loop)
	if not _read and DisplayServer.get_name() != "headless":
		_reader = Thread.new()
		_reader.start(_read_ships)


## Fits the play field to the window: the largest whole pixel scale that fits 960x540, and the field
## grown at that scale to fill the whole window, so any screen shape gets a bigger field with square
## pixels and no black bars (an odd window size leaves at most scale-1 px). Polled each frame (the
## menu polls it while paused): once content_scale_size is set, a window resize fires no size_changed.
func _fit() -> void:
	if get_tree().root.size == _fitted:
		return
	_fitted = get_tree().root.size
	var win := Vector2(_fitted)
	var k := maxf(1.0, minf(floorf(win.x / 960.0), floorf(win.y / 540.0)))
	VIEW = (win / k).floor().max(Vector2(960, 540))  # never smaller (and a headless run has no real window)
	if get_tree().root.content_scale_size != Vector2i(VIEW):  # setting it fires size_changed again
		get_tree().root.content_scale_size = Vector2i(VIEW)
	ground.size = VIEW + Vector2(16, 16)
	ground.material.set_shader_parameter("size", ground.size)
	distort.size = VIEW
	distort.material.set_shader_parameter("view", VIEW)
	gloom.size = VIEW
	gloom.material.set_shader_parameter("view", VIEW)
	player.bounds = Rect2(Vector2.ZERO, VIEW)


## Starts stage `name`: its background and rules, an empty sky, and the ship back at the bottom as it came out of
## the last one, with its damage, weapons and ammo.
func _enter(name: String) -> void:
	level = name
	stage = name  # a restart begins here again
	rules = Stages.rules(name)
	Stages.now = rules
	Loops.now = Loops.rules(loop)
	ground.material.shader = load(rules.shader)
	ground.material.set_shader_parameter("size", ground.size)
	ground.material.set_shader_parameter("seed", _seed)
	terrain = load(rules.ground).new() if rules.ground else Terrain.new()
	terrain.seed = _seed
	Body.shadow_material = _cloud_shadow if rules.on_clouds else null
	scroll = 0.0
	for g in ["enemies", "debris", "rocks"]:
		for n in get_tree().get_nodes_in_group(g):
			n.queue_free()
	for a in [scars, buildings, bullets, enemy_bullets, pickups, scrap, particles, flames, shrapnel, flying, rings,
			wells, mines, strings, novas, coming, blasts, bombs, muzzles, rails, trenches]:
		a.clear()
	_gen_row = 0
	wave = []
	squad = {}
	waves_done = 0
	spawn_t = 2.0
	boss_fight = false
	alternate = false
	boss = null
	cleared = false
	rock_max = 0
	reward.clear()
	_keep()
	if _alive():
		player.away = false
		player.settle()
		player.position = Vector2(VIEW.x / 2, VIEW.y - 60)
		player.target = player.position
		player.rotation = 0.0
		player.shadow.material = Body.shadow_material
		if is_inside_tree() and DisplayServer.get_name() != "headless":
			get_viewport().warp_mouse(get_canvas_transform() * player.position)
		heat = 0.0
		overheated = false


## From here on a restart begins here, with what the ship carries now.
func _keep() -> void:
	due = [stage, loop]
	begun = {"slots": slots.duplicate(true), "ammo": ammo.duplicate()}


func _on_player_destroyed(_pos: Vector2) -> void:
	lives -= 1
	reward.close()
	Sfx.play("game_over")


## The stage again, with a new ship; without lives a new run from the very start.
func restart() -> void:
	_hand_over()
	get_tree().reload_current_scene()


## Leaves the game that comes after a restart what it goes on with.
func _hand_over() -> void:
	again = {}
	if picked():
		return
	if lives > 0:
		again = {"lives": lives, "kills": kills}.merged(begun)
	else:
		stage = Stages.ORDER[0]
		loop = 1
		story.told = ""  # the title and the first scene again


## Another stage or loop is picked in the pause menu: a restart is a new run there.
func picked() -> bool:
	return [stage, loop] != due


## Fighting goes on: no scene of the story on the screen and the ship not on its way out.
func _fighting() -> bool:
	return not story.busy() and not cleared


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if _alive():
			reward.click()
		elif _down_t > DEFEAT_WAIT:
			restart()
	elif MOVES and event is InputEventKey and event.pressed and not event.echo and _alive() and _fighting():
		match event.physical_keycode:
			KEY_A: _move(player.dash(Vector2.LEFT), "rocket")
			KEY_D: _move(player.dash(Vector2.RIGHT), "rocket")
			KEY_E: _move(player.charge(), "nova")


func _move(done: bool, sound: String) -> void:
	if done:
		Sfx.play(sound, player.position, -4.0)


func _alive() -> bool:
	return is_instance_valid(player) and not player.is_queued_for_deletion()


func _process(delta: float) -> void:
	_fit()
	time += delta
	laser_on = false
	arcs.clear()
	heating = false
	for s in slots:
		s.cooldown -= delta
	_update_powers(delta)
	if not _alive():
		_down_t += delta
	scroll += rules.scroll * delta
	if _alive() and not player.away:
		if player.dashing:
			if (player.target - player.position).dot(player.dash_vel) < 0.0:  # flew past the cursor: take it along
				get_viewport().warp_mouse(get_canvas_transform() * player.position)
			for i in 3:
				_spark(player.position + _rnd(14.0), -player.dash_vel * 0.15, 0.25, UI.YELLOW if player.ramming else UI.CYAN, 1.0, 1.0)
		player.target = reward.steer(get_global_mouse_position())
		for i in slots.size():
			var pressed := Input.is_mouse_button_pressed(TRIGGERS[i])
			if not _fighting():  # a charge is lost: letting go would fire it as the boss falls or a scene begins
				slots[i].charge = 0.0
				slots[i].held = pressed
			elif pressed:
				_trigger(slots[i], delta)
			else:
				_release(slots[i])
			_refuel(slots[i], delta)
	for n in Sfx.LOOPS:
		var l: Array = loops.get(n, [0.0, Vector2.ZERO])
		Sfx.loop(n, l[0] > time, l[1])
	if not heating:
		heat = maxf(0.0, heat - COOL_RATE * delta)
		overheated = overheated and heat > 0.0
	ground.material.set_shader_parameter("scroll", scroll)
	_cloud_shadow.set_shader_parameter("scroll", scroll)

	_move_bullets(delta)
	_move_wells(delta)
	_move_mines(delta)
	_move_novas(delta)
	_move_drones(delta)
	_move_enemy_bullets(delta * Enemy.slow)
	_move_shrapnel(delta)
	_move_flying()
	_move_beams(delta * Enemy.slow)
	_move_wires(delta * Enemy.slow)
	_move_bombs(delta * Enemy.slow)
	_move_glare(delta * Enemy.slow)
	_lure(delta)
	_touch(delta)
	_hunt(delta)
	_separate(delta)
	_update_pickups(delta)
	_move_scrap(delta)
	reward.update(delta)
	if not toast.is_empty():
		toast.t -= delta
		if toast.t <= 0.0:
			toast = {}

	if not story.busy():
		_spawning(delta)
		_spawn_rocks(delta)

	for b in blasts:
		b[2] += delta
	blasts = blasts.filter(func(b): return b[2] < 0.35)
	_update_fx(delta)
	queue_redraw()
	fx.queue_redraw()
	scar_layer.queue_redraw()
	hud.queue_redraw()


## Formations (WAVES), one at a time: the next comes only once every ship of the last is gone (_hunt: they
## don't fly past). After WAVES_PER_STAGE of them the stage's boss comes and stays until it goes down, and the
## stage is won (_leave).
func _spawning(delta: float) -> void:
	if boss_fight:
		if is_instance_valid(boss):
			return
		boss_fight = false
		boss = null
		cleared = true
		_cleared_t = 0.0
	if cleared:
		_leave(delta)
		return
	if waves_done >= WAVES_PER_STAGE and coming.is_empty():
		if _boss_thread == null:  # building it takes ~0.3 s: do it off the main thread while the sky clears
			var path: String = rules.alt if alternate else rules.boss
			_boss_thread = Thread.new()  # no WorkerThreadPool task: each load() in one leaves another behind, and quitting then hangs
			_boss_thread.start(func():
				_boss_next = _mind(path).new(path)
				_boss_limbs = _boss_next.limbs())
		if not _boss_thread.is_alive() and get_tree().get_nodes_in_group("enemies").is_empty():
			_boss_thread.wait_to_finish()
			_boss_thread = null
			boss = _add_enemy(_boss_next, Vector2(VIEW.x / 2.0, -_boss_next.reach()))
			_add_limbs(boss, _boss_limbs)
			if boss.has_method("_place"):  # not one frame where they were built
				boss._place(0.0)
			for l in _boss_limbs:  # what comes off them leaves scrap too
				l.debris.connect(_drop_scrap.bind(l))
				_refit(l)
			_boss_limbs = []
			boss_fight = true
			if is_nan(boss.hover_y):
				boss.hover_y = BOSS_Y
			boss.speed = 70.0
			boss.fire_interval = Vector2(1.2, 2.2)
			boss.shield_max = BOSS_SHIELD
			boss.shield = BOSS_SHIELD
			boss.shield_regen = BOSS_SHIELD_REGEN
			boss.shield_delay = 2.0
			Sfx.play("shield_down", boss.position, 4.0)
		return
	if coming.is_empty():
		if not get_tree().get_nodes_in_group("enemies").is_empty():  # this wave first
			spawn_t = WAVE_GAP
			return
		spawn_t = minf(spawn_t, WAVE_GAP)
	spawn_t -= delta
	if spawn_t > 0.0:
		return
	if coming.is_empty():
		_next_wave()
	_launch()
	spawn_t = COMING_GAP


## Frees the boss that is still being built, or that waits for the sky to clear: this scene goes (a restart, or the game is quit) and
## would leave it behind.
func _drop_boss() -> void:
	if _boss_thread == null:
		return
	_join(_boss_thread)
	_boss_thread = null
	for b in [_boss_next] + _boss_limbs:
		b.free()
	_boss_next = null
	_boss_limbs = []


## Waits for a thread that builds ships. Just waiting would hang: it gets their pictures from the main thread.
func _join(t: Thread) -> void:
	while t.is_alive():
		RenderingServer.force_sync()
		OS.delay_msec(1)
	t.wait_to_finish()


## Builds every ship of the formations once, with its parts, and throws it away: destructible.gd keeps what it has read.
func _read_ships() -> void:
	for path in ENEMY_TYPES + [WASP, Enemy.MISSILE]:
		if _leaving:
			return
		var e: Node2D = _mind(path).new(path)
		var built: Array = e.limbs() + [e]
		if e.mirrors:
			built.append(_mind(path).new(path, true))
		for b in built:
			b.free()
	_read = true


func _exit_tree() -> void:
	_leaving = true
	_drop_boss()
	if _reader != null:
		_join(_reader)


## The boss is down: once its reward is picked (or after LEAVE_WAIT s) the ship flies off the top of the screen, and a scene
## of the story leads to the next stage; after the last one to the first again, a loop further.
func _leave(delta: float) -> void:
	_cleared_t += delta
	if not _alive() or (not reward.cards.is_empty() and _cleared_t < LEAVE_WAIT):
		return
	if not player.away:
		player.away = true
		reward.close()  # waited too long: none
		Sfx.play("rocket", player.position)
		return
	if player.position.y > -player.H:
		return
	player.settle()  # some lines of the story depend on what is still missing then
	if not _alive():  # burnt down at the last moment
		return
	cleared = false
	player.away = false
	player.position.y = -1000.0  # out of sight until the next stage puts it back
	player.set_process(false)
	stage = Stages.after(level)
	if stage == "":
		stage = Stages.ORDER[0]
		loop += 1
	_keep()
	story.leave(stage, loop, func():
		player.set_process(true)
		_enter(stage))


## Picks a formation, not the last one again.
func _next_wave() -> void:
	waves_done += 1
	rock_max = randi_range(0, 4)
	_line_up(WAVES.values().filter(func(w): return w != wave).pick_random())


## The cheat-wheel sends formations only while waves come, not with the boss there, the stage won or a scene playing.
func can_send() -> bool:
	return _fighting() and not boss_fight


## The formation of that name in place of the one that is there (cheat-wheel). Doesn't count as one of the stage's waves.
func send(formation: String) -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		e.queue_free()
	coming.clear()
	_line_up(WAVES[formation])
	spawn_t = 0.0


## One of the stage's two bosses can still be called: waves come, and it isn't that one that is on its way, nor any being built already.
func can_call_boss(other := false) -> bool:
	return can_send() and (waves_done < WAVES_PER_STAGE or other != alternate and _boss_thread == null)


## No more waves in this stage: its boss, or its alternate one, comes once the formation that is there is gone (cheat-wheel).
func call_boss(other := false) -> void:
	alternate = other
	waves_done = WAVES_PER_STAGE


## Lines a formation up above the screen where all of it fits; _spawning launches its ships.
func _line_up(ships: Array) -> void:
	wave = ships
	ships = ships + _escorts(ships)
	wave_speed = randf_range(25.0, 45.0)
	var xs := ships.map(func(s): return s[1])
	var x := randf_range(70.0 - xs.min(), VIEW.x - 70.0 - xs.max())
	var front: float = ships.map(func(s): return s[2]).max()
	squad = {"fast": true, "in": false, "at": Vector2(x, -70.0 - front), "y": randf_range(HOLD_Y.x, HOLD_Y.y),
		"left": xs.min(), "right": xs.max(), "front": front, "run_t": randf_range(RUN_EVERY.x, RUN_EVERY.y),
		"roam_t": randf_range(ROAM_EVERY.x, ROAM_EVERY.y)}
	for s in ships:
		coming.append(["res://enemies/%s/%s.json" % [s[0], s[0]], Vector2(s[1], s[2])])


## The fighters a later loop adds to a formation, on one flank and then the other.
func _escorts(ships: Array) -> Array:
	var xs := ships.map(func(s): return s[1])
	var right := randf() < 0.5
	var out := []
	for i in Loops.now.escorts:
		out.append([ESCORTS.pick_random(), xs.max() + ESCORT_X if right else xs.min() - ESCORT_X, randi_range(-20, 40)])
		right = not right
	return out


func _launch() -> void:
	var s: Array = coming.pop_front()
	var e := spawn_enemy(s[0], squad.at + s[1])
	e.speed = wave_speed
	e.squad = squad
	e.slot = s[1]
	if _alive() and e.emitter < 0 and e.kin == 0 and not e.guns.is_empty() and randf() < KAMIKAZE + Loops.now.dives:
		e.prey = player
	_refit(e)


## In later loops an armed ship may come with another weapon in place of one of its guns.
func _refit(e: Node2D) -> void:
	if e.takes_refit() and randf() < Loops.now.refits:
		e.fit(Loops.now.kinds.pick_random())


## The formation once a frame: once all of it is launched its middle comes down to its height and follows
## the player across, keeping all of it on screen, and from then on wanders up and down too; the ships fly to
## their places in it (enemy._fly). Every few seconds one armed ship that feeds no shields breaks formation for an
## attack run at the player.
func _hunt(delta: float) -> void:
	if squad.is_empty() or not coming.is_empty():
		return
	delta *= Enemy.slow
	var tx: float = player.position.x if _alive() else VIEW.x / 2.0
	tx = clampf(tx + sin(time * 0.7) * 60.0, 60.0 - squad.left, VIEW.x - 60.0 - squad.right)
	var ships := get_tree().get_nodes_in_group("enemies").filter(func(e): return is_same(e.squad, squad) and not e.falling)
	if squad.fast and (squad.at.y >= squad.y - 10.0 or ships.all(func(e): return e.position.y - e.H / 4.0 >= 0.0)):
		squad.fast = false  # every ship mostly in sight (or it has arrived): from here at the hunting pace
	squad.in = squad.in or squad.at.y >= squad.y - 10.0
	if squad.in:
		squad.roam_t -= delta
		if squad.roam_t <= 0.0:
			squad.roam_t = randf_range(ROAM_EVERY.x, ROAM_EVERY.y)
			squad.y = minf(randf_range(ROAM_Y.x, ROAM_Y.y), VIEW.y * 0.6 - squad.front)  # well above the player
	squad.at += (Vector2(tx, squad.y) - squad.at).limit_length((ENTRY_SPEED if squad.fast else SQUAD_SPEED) * delta)
	for e in ships:
		if e.run > 0.0 and _alive():
			e.run_to = (player.position + Vector2(e.run_side, -RUN_GAP)).clamp(Vector2(40, 40), VIEW - Vector2(40, 40))
	squad.run_t -= delta
	if squad.run_t > 0.0 or not _alive() or not squad.in:
		return
	squad.run_t = randf_range(RUN_EVERY.x, RUN_EVERY.y) / Loops.now.runs
	var idle := ships.filter(func(e): return e.run <= 0.0 and e.emitter < 0 and not e.guns.is_empty() and not e.diving)
	if not idle.is_empty():
		var e: Node2D = idle.pick_random()
		e.run = RUN_TIME
		e.run_side = randf_range(40.0, 140.0) * (1.0 if randf() < 0.5 else -1.0)
		e.run_to = e.position


## A WEAPONS entry at a tier: the base entry with that tier's overrides on top.
func _tiered(w: Dictionary, tier: int) -> Dictionary:
	return w.merged(w.tiers[tier - 1], true) if w.has("tiers") else w


func _slot_weapon(slot: Dictionary) -> Dictionary:
	return _tiered(WEAPONS[slot.weapon], slot.tier)


## Where a weapon's shots can leave the ship, empty if all of that is shot away.
func _outlets(w: Dictionary) -> PackedVector2Array:
	match w.get("from", ""):
		"sides": return player.gun_positions(1)
		"tail": return player.tail_position()
		"hull": return PackedVector2Array([player.position])
	return player.gun_positions()


## True while that power-up works.
func _on(power: String) -> bool:
	return powers.has(power)


## Runs the power-ups down and hands their state, and where the player is, to the ships.
func _update_powers(delta: float) -> void:
	for n in powers.keys():
		powers[n] -= delta
		if powers[n] <= 0.0:
			powers.erase(n)
	Enemy.slow = SLOW if _on("SLOW TIME") else 1.0
	Enemy.quarry = player if _alive() else null
	Enemy.mark = player.position if _alive() and not player.away else Vector2.INF
	if _alive():
		player.invulnerable = _on("INVULNERABLE") or cleared  # the stage is won: nothing still in the air takes that back
		player.shield_color = POWERS.REFLECTOR.color if _on("REFLECTOR") else Color(0.45, 0.85, 1.0)


## What the player's shots and beams hit: the enemies, and asteroids (cover until they are shot away).
func _shootable() -> Array:
	return get_tree().get_nodes_in_group("enemies") + get_tree().get_nodes_in_group("rocks")


## Where a shot from p along dir first meets a shield or hull. Returns [point, whether it does].
func _aim_end(p: Vector2, dir: Vector2) -> Array:
	var ships := _shootable().filter(func(e): return not e.intangible)
	while _on_screen(p):
		if ships.any(func(e): return e.shield_covers(p) or e.part_at(e.to_local(p)) >= 0):
			return [p, true]
		p += dir
	return [p, false]


## One frame with a slot's trigger held: fires its weapon if every throttle it has (cooldown, ammo,
## heat) and a surviving gun allow it, and pays for the shot. At full heat the weapon locks until it
## has cooled right down. Returns true if it fired.
func _trigger(slot: Dictionary, delta: float) -> bool:
	var w := _slot_weapon(slot)
	if slot.cooldown > 0.0:
		heating = heating or (w.has("heat_time") and not overheated)  # no cooling between two shots
		return false
	if _outlets(w).is_empty() or (w.has("tap") and slot.get("held", false)) or not _burns(w.name):
		return false
	if (w.has("ammo_max") and ammo[w.name] < w.get("cost", 1)) or (w.has("heat_time") and overheated):
		return false
	if w.has("charge"):  # fires on release
		slot.charge = minf(1.0, slot.get("charge", 0.0) + delta / w.charge)
		return false
	if w.has("rate"):
		slot.cooldown = 1.0 / w.rate + maxf(slot.cooldown, -delta)  # what is left over of this frame counts, or the frame rate would set the pace
	if w.has("ammo_max"):
		ammo[w.name] -= w.get("cost", 1)
	if w.has("heat_time"):
		heating = true
		heat = minf(1.0, heat + (1.0 / w.rate if w.has("rate") else delta) / w.heat_time)
		overheated = heat >= 1.0
		if overheated:
			Sfx.play("overheat", player.position)
	slot.held = true
	call(w.fire, w, delta)
	return true


## Letting go of the trigger fires a weapon that charges: from half charge one weaker shot, at full
## charge the whole one (with the overrides in `full`).
func _release(slot: Dictionary) -> void:
	var k: float = slot.get("charge", 0.0)
	slot.charge = 0.0
	slot.held = false
	if k < 0.5 or player.gun_positions().is_empty():
		return
	var w := _slot_weapon(slot)
	_fire(w.merged(w.get("full", {}) if k >= 1.0 else {"energy": int(w.energy * k)}, true))
	shake = minf(shake + 2.0 * k, 6.0)


## Fuel comes back while its weapon isn't firing, so a primary is never dead for good.
func _refuel(slot: Dictionary, delta: float) -> void:
	var w := _slot_weapon(slot)
	if w.has("regen") and slot.cooldown < -0.3:
		ammo[w.name] = minf(w.ammo_max, ammo[w.name] + w.regen * delta)


## Plays a weapon's sound; the ones in Sfx.LOOPS keep going while this is called at least every 0.15 s.
func _weapon_sound(w: Dictionary, pos: Vector2) -> void:
	if Sfx.LOOPS.has(w.sound):
		loops[w.sound] = [time + 0.15, pos]
	else:
		Sfx.play(w.sound, pos)


## Shots leave from the nose gun, or with `wings` from every surviving wing gun at once (lose a wing,
## lose its stream). If those are gone, the first gun still working takes over.
func _fire(w: Dictionary, _delta := 0.0) -> void:
	var guns := PackedVector2Array()
	if w.has("wings"):
		guns = player.gun_positions(1)
	if guns.is_empty():
		guns = player.gun_positions().slice(0, 1)
	var n: int = w.get("pellets", 1)
	var spread: float = w.get("spread", 0.0)
	for from in guns:
		for i in n:
			var a := 0.0 if n == 1 else lerpf(-spread / 2, spread / 2, float(i) / (n - 1))
			if w.has("jitter"):
				a += randf_range(-w.jitter, w.jitter)
			var vel := Vector2(0, -w.speed).rotated(player.rotation + a)
			bullets.append({"pos": from, "vel": vel, "energy": w.energy, "w": w, "gone": 0.0})
			if w.has("charge"):
				rails.append({"a": from, "b": bullets[-1], "t": 0.0})
		_muzzle(from, Vector2.UP.rotated(player.rotation), w.color, 7.0 if n > 1 or w.has("blast") else 5.0)
	_weapon_sound(w, guns[0])


## Broadside: `pellets` shells out of each wing, side by side (or fanned over `spread`). Lose a wing, lose
## that side.
func _fire_sides(w: Dictionary, _delta := 0.0) -> void:
	var fwd := Vector2.UP.rotated(player.rotation)
	var n: int = w.get("pellets", 1)
	for from in _outlets(w):
		var side := signf(player.to_local(from).x)
		for i in n:
			var k := i - (n - 1) / 2.0
			var dir := fwd.rotated(side * (PI / 2 + k * w.get("spread", 0.0) / maxi(n - 1, 1)))
			var at: Vector2 = from - fwd * k * 5.0
			bullets.append({"pos": at, "vel": dir * w.speed, "energy": w.energy, "w": w, "gone": 0.0})
			_muzzle(at, dir, w.color, 8.0)
	_weapon_sound(w, player.position)
	shake = minf(shake + 0.5, 6.0)


## Ships within `arc` rad of direction dir and `reach` px (to the hull, roughly) of p, nearest first.
func _targets(p: Vector2, dir: Vector2, arc := PI, reach := INF) -> Array:
	var out := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.intangible and not e.unseen and _on_screen(e.position) \
		and p.distance_to(e.position) - e.W * 0.4 < reach and absf(dir.angle_to(e.position - p)) <= arc)
	out.sort_custom(func(a, b): return p.distance_squared_to(a.position) < p.distance_squared_to(b.position))
	return out


## Tailgun: straight back, or with `aim` at the nearest ship within that angle of the tail. Each barrel
## picks its own ship if there are enough.
func _fire_tail(w: Dictionary, _delta := 0.0) -> void:
	var from: Vector2 = _outlets(w)[0]
	var back := Vector2.DOWN.rotated(player.rotation)
	var prey := _targets(from, back, w.aim) if w.has("aim") else []
	var n: int = w.get("barrels", 1)
	for i in n:
		var at := from + back.orthogonal() * (i - (n - 1) / 2.0) * 8.0
		var dir: Vector2 = back if prey.is_empty() else at.direction_to(prey[i % prey.size()].position)
		bullets.append({"pos": at, "vel": dir * w.speed, "energy": w.energy, "w": w, "gone": 0.0})
		_muzzle(at, dir, w.color, 5.0)
	_weapon_sound(w, from)


func _fire_mines(w: Dictionary, _delta := 0.0) -> void:
	strings.append({"left": w.get("string", 1), "t": 0.0, "w": w})


## Drops strings of mines along the ship's path. An armed mine goes off near a ship or an asteroid; a magnetic one flies to
## a ship and latches on instead, and when one on a hull goes off, so do all the others there.
func _move_mines(delta: float) -> void:
	for s in strings:
		s.t -= delta
		if s.t > 0.0:
			continue
		var tail := _outlets(s.w) if _alive() else PackedVector2Array()
		if tail.is_empty():
			s.left = 0
			continue
		s.left -= 1
		s.t = STRING_GAP
		mines.append({"pos": tail[0], "t": s.w.arm, "w": s.w, "ship": null, "at": Vector2.ZERO})
		_weapon_sound(s.w, tail[0])
	strings = strings.filter(func(s): return s.left > 0)
	var enemies := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.intangible)
	var rocks := get_tree().get_nodes_in_group("rocks")
	var due := []  # ships whose mines go off now
	var gone := []
	for m in mines:
		var w: Dictionary = m.w
		m.t -= delta
		if m.ship != null:
			if is_instance_valid(m.ship) and enemies.has(m.ship):
				m.pos = m.ship.to_global(m.at)
				if m.t <= 0.0:
					due.append(m.ship)
				continue
			m.ship = null  # that ship went down: loose again
			m.t = 0.0
		if m.t > 0.0:
			continue
		if not w.has("magnet"):
			if _near_enemy(enemies, m.pos, w.fuse) or _near_enemy(rocks, m.pos, w.fuse):
				gone.append(m)
			continue
		var prey := _targets(m.pos, Vector2.UP, PI, w.magnet)
		if prey.is_empty():
			continue
		var to := _edge(prey[0], m.pos)
		m.pos = m.pos.move_toward(to, MAGNET_SPEED * delta)
		if m.pos.distance_to(to) < 1.0:
			m.ship = prey[0]
			m.at = m.ship.to_local(to)
			m.t = w.latch
	for m in mines:
		if m.ship != null and due.has(m.ship):
			gone.append(m)
	for m in gone:
		_explosion(m.pos, 14.0)
		_blast_near(m.pos, m.w)
		m.w = {}
	mines = mines.filter(func(m): return not m.w.is_empty())


func _fire_nova(w: Dictionary, _delta := 0.0) -> void:
	novas.append({"pos": player.position, "t": 0.0, "w": w, "met": [], "cuts": []})
	_weapon_sound(w, player.position)
	shake = minf(shake + 4.0, 6.0)
	for i in 48:  # what the wave sweeps along
		var dir := Vector2.from_angle(randf() * TAU)
		_spark(player.position + dir * 14.0, dir * w.reach * randf_range(1.2, 3.4), randf_range(0.25, 0.5), w.color.lightened(randf() * 0.7), 1.0, 2.5)


## Px a nova's ring has reached.
func _nova_r(g: Dictionary) -> float:
	return minf(g.w.reach, g.t * NOVA_SPEED)


## Rings strip each ship and asteroid they reach once, as they pass over it. With `throw` they push it outward for a while, so it
## rams others; with `reflect` they turn enemy shots back.
func _move_novas(delta: float) -> void:
	for g in novas:
		var growing: bool = _nova_r(g) < g.w.reach
		g.t += delta
		var r := _nova_r(g)
		if growing:
			for e in _in_reach(_shootable(), g.pos, r):
				if not e.intangible and not g.met.has(e) and g.pos.distance_to(_edge(e, g.pos)) <= r:
					_meet(g, e)
			_strip(g, r)
			if g.w.has("reflect"):
				for b in enemy_bullets:
					if b.energy > 0 and b.pos.distance_to(g.pos) <= r:
						_throw_back(b)
		if g.w.has("throw"):
			for e in g.met:
				if is_instance_valid(e) and not e.intangible:
					_pull(e, g.pos, -g.w.throw * (1.0 - g.t / NOVA_TIME), delta)
	novas = novas.filter(func(g): return g.t < NOVA_TIME)


## Turns enemy shot b into one of the player's, flying back the way it came.
func _throw_back(b: Dictionary) -> void:
	b.energy = 0
	bullets.append({"pos": b.pos, "vel": -b.vel.normalized() * 420.0, "energy": 6, "w": SPAT, "gone": 0.0})


## Ring g reaches ship e: its shield takes it, or a fan of rays as wide as the ship starts to eat into the side that faces it.
func _meet(g: Dictionary, e: Node2D) -> void:
	g.met.append(e)
	var at := _edge(e, g.pos)
	if _soak(e, at, g.w.shield):
		Sfx.play("shield", at)
		return
	var to: Vector2 = e.position - g.pos
	var half := Vector2(e.W, e.H).length() / 2.0
	var wide := asin(half / to.length()) if to.length() > half else PI
	var left := PackedInt32Array()  # px each ray still takes
	left.resize(ceili(2.0 * wide * g.w.reach / 3.0))  # a ray every 3 px at the rim
	left.fill(g.w.energy)
	g.cuts.append({"e": e, "from": to.angle() - wide, "wide": 2.0 * wide, "left": left, "d": maxf(0.0, to.length() - half)})


## Its rays go on to where ring g is now, r px out: each takes `energy` px off what it passes, a plate ends it. (Not all of it at
## once as it reaches the ship: with a big one that would stop the game for a moment.)
func _strip(g: Dictionary, r: float) -> void:
	for c in g.cuts:
		if not is_instance_valid(c.e) or c.e.intangible:
			continue
		var into: Transform2D = c.e.global_transform.affine_inverse()
		var at: Vector2 = into * g.pos
		var half := Vector2(c.e.W, c.e.H) / 2.0
		for i in c.left.size():
			var left: int = c.left[i]
			if left == 0:
				continue
			var dir := Vector2.from_angle(c.from + c.wide * (i + 0.5) / c.left.size())
			var way := into.basis_xform(dir)
			var a := (-half - at) / way  # how far out it crosses the four sides of the ship's sprite
			var b := (half - at) / way
			var d := maxf(c.d, maxf(minf(a.x, b.x), minf(a.y, b.y)))
			var end := minf(r, minf(maxf(a.x, b.x), maxf(a.y, b.y)))
			while d < end and left > 0:
				if c.e.part_at(at + way * d) >= 0:
					var got := _impact([c.e], g.pos + dir * d, g.w, dir if left == g.w.energy and i % 4 == 0 else Vector2.ZERO)
					left = 0 if got == HIT_PLATE else left - got
				d += 1.0
			c.left[i] = left
		c.d = r


## The trigger only matters to drones that `hunt`: it sends them out and calls them back.
func _fire_drones(w: Dictionary, _delta := 0.0) -> void:
	if w.has("hunt"):
		drones_out = not drones_out
		Sfx.play("menu_move", player.position)


## Wingmen fly beside the ship, or circle a ship each when sent out, and shoot on their own at the nearest
## ship in reach. Shot ones are replaced one at a time; a fresh pickup or a new tier comes with all of them.
func _move_drones(delta: float) -> void:
	var slot: Dictionary = slots[SECONDARY]
	var w := _slot_weapon(slot)
	if not w.has("drones") or not _alive():
		drones.clear()
		drone_tier = 0
		return
	if drone_tier != slot.tier:
		drone_tier = slot.tier
		drones_out = false
		drones.clear()
		for i in w.drones:
			_add_drone(w)
	drone_t = drone_t + delta if drones.size() < w.drones else 0.0
	if drone_t >= w.rebuild:
		drone_t = 0.0
		_add_drone(w)
	var ships := _targets(player.position, Vector2.UP) if drones_out else []
	for i in drones.size():
		var d: Dictionary = drones[i]
		var to: Vector2 = player.position + DRONE_PLACES[i].rotated(player.rotation)
		if ships.is_empty():
			d.prey = null
		else:
			if not is_instance_valid(d.prey) or not ships.has(d.prey):  # one nobody else circles, if there is one
				var free := ships.filter(func(e): return drones.all(func(o): return not is_instance_valid(o.prey) or o.prey != e))
				d.prey = ships[i % ships.size()] if free.is_empty() else free[0]
			d.a += delta * 1.8
			to = d.prey.position + Vector2.from_angle(d.a) * (maxf(d.prey.W, d.prey.H) / 2.0 + 30.0)
			to = to.clamp(Vector2(12, 12), VIEW - Vector2(12, 12))
		d.pos = d.pos.move_toward(to, DRONE_SPEED * delta)
		if d.hits < w.hits and randf() < 12.0 * delta:  # the next shot kills it
			_spark(d.pos, Vector2(0, _air()) + _rnd(40.0), randf_range(0.2, 0.5), UI.ORANGE)
		d.cool -= delta
		var near: Array = [d.prey] if d.prey != null else _targets(d.pos, Vector2.UP, PI, w.reach)
		d.dir = Vector2.UP.rotated(player.rotation) if near.is_empty() else d.pos.direction_to(near[0].position)
		if d.cool <= 0.0 and not near.is_empty():
			d.cool = 1.0 / w.rate + maxf(d.cool, -delta)
			bullets.append({"pos": d.pos + d.dir * 7.0, "vel": d.dir * w.speed, "energy": w.energy, "w": w, "gone": 0.0})
			_muzzle(d.pos + d.dir * 9.0, d.dir, w.color, 5.0)
			_weapon_sound(w, d.pos)


func _add_drone(w: Dictionary) -> void:
	drones.append({"pos": player.position, "hits": w.hits, "cool": randf() / w.rate, "prey": null,
		"a": drones.size() * TAU / 3, "dir": Vector2.UP})


## An enemy shot at b.pos against the drones: each shot hurts one drone, and only `blocks` stops it.
func _hit_drones(b: Dictionary) -> void:
	if b.has("through"):
		return
	for d in drones:
		if d.hits > 0 and b.pos.distance_to(d.pos) < DRONE_R:
			d.hits -= 1
			_hit_fx(b.pos, b.vel.normalized(), ENEMY_SHOT.color, Color("94b0c2"))
			if d.hits <= 0:
				_explosion(d.pos, 8.0)
			if _slot_weapon(slots[SECONDARY]).has("blocks"):
				b.energy = 0
			b.through = true
			return


## Turns a homing shot toward the enemy closest to straight ahead of it, at most `homing` rad/s. Shots
## fanned out this way pick different ships; one with nothing ahead flies straight on.
func _home(b: Dictionary, enemies: Array, delta: float) -> void:
	var best := PI / 2
	var turn := 0.0
	for e in enemies:
		if e.intangible or e.unseen or not _on_screen(e.position):
			continue
		var off: float = b.vel.angle_to(e.position - b.pos)
		if absf(off) < best:
			best = absf(off)
			turn = off
	b.vel = b.vel.rotated(clampf(turn, -b.w.homing * delta, b.w.homing * delta))


func _on_enemy_destroyed(pos: Vector2) -> void:
	kills += 1
	if boss_fight:
		if _alive():  # else they went down together
			_offer()
		return
	var roll := randf()
	if roll < AMMO_DROP:
		pickups.append(_crate("ammo", pos))
	elif roll < AMMO_DROP + WEAPON_DROP:
		pickups.append(_weapon_case(WEAPONS.keys(), pos))
	elif roll < AMMO_DROP + WEAPON_DROP + TIER_DROP:
		pickups.append(_tier_case(pos))
	elif roll < AMMO_DROP + WEAPON_DROP + TIER_DROP + POWER_DROP:
		var c := _crate("power", pos)
		c.power = POWERS.keys().pick_random()
		pickups.append(c)
	elif roll < AMMO_DROP + WEAPON_DROP + TIER_DROP + POWER_DROP + REPAIR_DROP:
		pickups.append(_crate("repair", pos))
	elif roll < AMMO_DROP + WEAPON_DROP + TIER_DROP + POWER_DROP + REPAIR_DROP + LIFE_DROP and lives < LIVES_MAX:
		pickups.append(_crate("life", pos))


## The boss is down: a repair, a tier or a new weapon.
func _offer() -> void:
	var tiers := _crate("tier", Vector2.ZERO)
	tiers.slot = SECONDARY if slots[SECONDARY].tier < slots[PRIMARY].tier else PRIMARY  # the one further behind
	var whole := _crate("repair", Vector2.ZERO)
	whole.amount = 1.0
	reward.open([whole, tiers, _crate("gamble", Vector2.ZERO)], level + " CLEARED", "CHOOSE ONE BEFORE YOU FLY ON")


## What the random weapon turned out to be, next to the one it would replace: nobody has to swap.
func _offer_swap(c: Dictionary) -> void:
	var slot: Dictionary = slots[WEAPONS[c.weapon].slot]
	var own := _crate("keep", Vector2.ZERO)
	own.merge({"weapon": slot.weapon, "tier": slot.tier}, true)
	c.chosen = true
	reward.open([c, own], "A NEW WEAPON", "TAKE IT, OR KEEP YOURS")
	_cleared_t = 0.0  # time to think about it


## An intact container off a cargo ship: ammo, or ("prize") a weapon or a tier.
func _on_unloaded(kind: String, pos: Vector2) -> void:
	if kind == "ammo":
		pickups.append(_crate("ammo", pos))
	else:
		pickups.append(_weapon_case(WEAPONS.keys(), pos) if randf() < 0.5 else _tier_case(pos))


## A tier case for a random slot.
func _tier_case(pos: Vector2) -> Dictionary:
	var c := _crate("tier", pos)
	c.slot = randi() % slots.size()
	if c.slot == SECONDARY and slots[SECONDARY].tier >= 3:  # nothing left to raise: another secondary instead
		c = _weapon_case(WEAPONS.keys().filter(func(n): return WEAPONS[n].slot == SECONDARY and n != slots[SECONDARY].weapon), pos)
	return c


## A case with one of the named weapons at tier 1, with its starting ammo.
func _weapon_case(names: Array, pos: Vector2) -> Dictionary:
	var c := _crate("weapon", pos)
	c.weapon = names.filter(_burns).pick_random()
	c.rounds = WEAPONS[c.weapon].get("ammo", 0)
	return c


## A crate at pos, within reach of the player. kind: "ammo", "weapon" (weapon, tier and rounds say what
## is inside), "tier" (upgrades the weapon in slot), "power" (a power-up), "life" (one more), "repair" (amount: share of the
## ship), "gamble" (shows a weapon you don't carry) or "keep" (the weapon you have); the last two only on the cards of
## reward.gd. chosen: a weapon taken there. wait: s until it can be picked up, left: s it lasts.
func _crate(kind: String, pos: Vector2) -> Dictionary:
	return {"kind": kind, "pos": Vector2(clampf(pos.x, 20.0, VIEW.x - 20.0), minf(pos.y, VIEW.y - 60.0)), "vel": Vector2(randf_range(-20, 20), 45),
		"weapon": "", "tier": 1, "rounds": 0, "slot": PRIMARY, "power": "",
		"amount": REPAIR_BOX, "chosen": false, "wait": 0.0, "left": INF}


## Gives the player what is in a crate. Returns false if they can't use it (ammo full, ship whole): it stays.
func _open(c: Dictionary) -> bool:
	match c.kind:
		"ammo":
			var got := PackedStringArray()
			for n in ammo:
				var top: int = WEAPONS[n].ammo_max
				var add := mini(ceili(top * AMMO_BOX), int(top - ammo[n]))
				if add > 0:
					ammo[n] += add
					got.append("%s +%d" % [n, add])
			if got.is_empty():
				return false
			toast = {"text": ", ".join(got), "t": TOAST_TIME}
		"tier":
			_tier_up(slots[c.slot])
		"power":
			powers[c.power] = POWERS[c.power].time
			toast = {"text": c.power, "t": TOAST_TIME}
		"repair":
			if player.missing() == 0:
				return false
			player.repair(ceili(Array(player.total).reduce(func(a, n): return a + n, 0) * c.amount))
			toast = {"text": "REPAIRED", "t": TOAST_TIME}
		"life":
			if lives >= LIVES_MAX:
				return false
			lives += 1
			toast = {"text": "+1 LIFE", "t": TOAST_TIME}
		"gamble":
			_offer_swap(_weapon_case(WEAPONS.keys().filter(func(n): return slots.all(func(s): return s.weapon != n)), c.pos))
		"keep":
			toast = {"text": "KEPT", "t": TOAST_TIME, "weapon": c.weapon, "tier": c.tier}
		"weapon":
			var slot: Dictionary = slots[WEAPONS[c.weapon].slot]
			if slot.weapon == c.weapon:
				_tier_up(slot)
			else:
				_swap(slot, c)
	return true


func _tier_up(slot: Dictionary) -> void:
	toast = {"text": "ALREADY AT TOP TIER" if slot.tier >= 3 else "TIER UP", "t": TOAST_TIME}
	slot.tier = mini(slot.tier + 1, 3)
	toast.merge({"weapon": slot.weapon, "tier": slot.tier})


## Puts the weapon in case c into the slot. The old one drops beside the ship (on the side with more
## room) in a case that remembers its tier and rounds, so the swap can be undone for SWAP_TIME; not after a
## choice (_offer_swap), where it was there to be kept.
func _swap(slot: Dictionary, c: Dictionary) -> void:
	var old: String = slot.weapon
	if not c.chosen:
		var drop := _crate("weapon", player.position + Vector2(SWAP_DIST if player.position.x < VIEW.x / 2 else -SWAP_DIST, 20))
		drop.merge({"vel": Vector2(0, 10), "weapon": old, "tier": slot.tier, "rounds": ammo.get(old, 0),
			"wait": SWAP_WAIT, "left": SWAP_TIME}, true)
		pickups.append(drop)
	ammo.erase(old)
	if WEAPONS[c.weapon].has("ammo_max"):
		ammo[c.weapon] = c.rounds
	slot.weapon = c.weapon
	slot.tier = c.tier
	_fresh(slot)
	toast = {"text": "%s DROPPED" % old, "t": TOAST_TIME, "weapon": slot.weapon, "tier": slot.tier}


## The weapon just put into a slot starts without what the one before it left: its charge, and its heat.
func _fresh(slot: Dictionary) -> void:
	slot.charge = 0.0
	if WEAPONS[slot.weapon].slot == SECONDARY:  # only those heat up
		heat = 0.0
		overheated = false


func _crate_color(c: Dictionary) -> Color:
	match c.kind:
		"weapon", "keep": return WEAPONS[c.weapon].color
		"tier": return UI.YELLOW if c.slot == PRIMARY else UI.CYAN
		"power": return POWERS[c.power].color
		"repair": return UI.GREEN
		"life": return UI.RED
		"gamble": return Color("b55cff")
	return Color("6b7d52")


## A part torn off a ship that still flies leaves scrap; one blown to pieces whole leaves none.
func _drop_scrap(img: Image, pos: Vector2, vel: Vector2, _rot: float, e: Node2D) -> void:
	if e.integrity() <= 0.0:
		return
	for i in mini(img.get_width() * img.get_height() / SCRAP_AREA, SCRAP_MAX):
		scrap.append({"pos": pos + _rnd(10.0), "vel": vel * 0.5 + _rnd(50.0), "left": SCRAP_TIME})


## Scrap drifts down, flies to a ship that comes near, and slowly regrows its pixels.
func _move_scrap(delta: float) -> void:
	for s in scrap:
		s.left -= delta
		s.vel = s.vel.move_toward(Vector2(0, 30), 60.0 * delta)
		s.pos += s.vel * delta
		if not _alive():
			continue
		var d: float = s.pos.distance_to(player.position)
		if d < PICKUP_R:
			s.left = 0.0
			player.repair(SCRAP_HEAL)
			_spark(s.pos, _rnd(60.0), 0.3, UI.YELLOW)
		elif d < SCRAP_REACH or _on("MAGNET"):
			s.pos = s.pos.move_toward(player.position, PULL_SPEED * delta)
	scrap = scrap.filter(func(s): return s.left > 0.0 and s.pos.y < VIEW.y + 10)


## Crates drift down; flying over one opens it. The magnet leaves a weapon just swapped out alone.
func _update_pickups(delta: float) -> void:
	var there := pickups.duplicate()  # opening one can add more
	for c in there:
		c.pos += c.vel * delta
		c.vel.x = move_toward(c.vel.x, 0.0, delta * 20.0)
		c.wait -= delta
		c.left -= delta
		if _on("MAGNET") and _alive() and c.left == INF:
			c.pos = c.pos.move_toward(player.position, PULL_SPEED * delta)
		if c.wait <= 0.0 and c.left > 0.0 and _alive() and c.pos.distance_to(player.position) < PICKUP_R and _open(c):
			c.left = 0.0
			Sfx.play("pickup", c.pos)
			_muzzle(c.pos, Vector2.UP, _crate_color(c), 9.0)
			for i in 8:
				_spark(c.pos, Vector2.from_angle(i * TAU / 8) * 90.0, 0.3, _crate_color(c))
	pickups = pickups.filter(func(c): return c.left > 0.0 and c.pos.y < VIEW.y + 20)


## Pixel-perfect impact: damages whatever enemy pixel is at p. Returns 0 for a miss, HIT_HULL, or
## HIT_PLATE when it struck armor (the shot glances off: bright sparks, a ricochet ping).
## dir: travel direction of the shot (sparks fly back out of the hole); ZERO = no effects.
func _impact(enemies: Array, p: Vector2, w: Dictionary, dir := Vector2.ZERO) -> int:
	for e in enemies:
		var local: Vector2 = e.to_local(p)
		var c: Color = e.color_at(local)
		if w.has("flame"):  # sets the hull alight instead of holing it
			if c.a > 0.0 and not e.intangible:
				e.ignite(local, w.flame_r, w.flame, w.flame_spread)
				return HIT_HULL
			continue
		if e.hit(local, w.crater):
			var plate: bool = e.last_armored
			if w.has("blast"):
				e.blast(local, w.blast)
			elif plate and dir != Vector2.ZERO:
				_ricochet_fx(p, dir)
			elif dir != Vector2.ZERO:
				_hit_fx(p, dir, w.color, c)
				Sfx.play("hit", p)
			return HIT_PLATE if plate else HIT_HULL
	return 0


## A shot glancing off a plate: white-hot sparks skipping off at a shallow angle, a flash, a ping.
func _ricochet_fx(p: Vector2, dir: Vector2) -> void:
	var off := (-dir).rotated(randf_range(-1.0, 1.0) * 0.6 + (PI * 0.35 if randf() < 0.5 else -PI * 0.35))
	for i in 5:
		_spark(p, off.rotated(randf_range(-0.35, 0.35)) * randf_range(180, 380), randf_range(0.12, 0.3),
			Color(0.85, 0.95, 1.0), 1.0, 4.0)
	muzzles.append([p, off, 0.0, Color(0.8, 0.9, 1.0), 6.0])
	Sfx.play("ricochet", p)


## What stops a shot at global p: the shield of a ship. Drains it by cost and returns whose it is, null if
## nothing is there.
func _absorb(enemies: Array, p: Vector2, cost: float) -> Node2D:
	for e in enemies:
		if e.shield_covers(p):
			e.shield_hit(p, cost)
			return e
	return null


## A blast or bolt reaching ship e at q: its shield takes it. false = the hull is open.
func _soak(e: Node2D, q: Vector2, cost: float) -> bool:
	if e.shield_covers(q):
		e.shield_hit(q, cost)
	else:
		return false
	return true


func _on_screen(p: Vector2) -> bool:
	return Rect2(Vector2(-10, -10), VIEW + Vector2(20, 20)).has_point(p)


## The ships a shot at p can meet within d px: a big one is many bodies, and every px of its way asks each of them.
func _in_reach(enemies: Array, p: Vector2, d: float) -> Array:
	return enemies.filter(func(e): return e.position.distance_to(p) < maxf(e.W, e.H) * 0.75 + 12.0 + d)


## The same for a beam from p along dir.
func _along(enemies: Array, p: Vector2, dir: Vector2, reach: float) -> Array:
	var end := p + dir * minf(reach, VIEW.length())
	return enemies.filter(func(e):
		return Geometry2D.get_closest_point_to_segment(e.position, p, end).distance_to(e.position) < maxf(e.W, e.H) * 0.75 + 12.0)


## Bullets move 1 px per step so they can't tunnel through thin parts.
func _move_bullets(delta: float) -> void:
	var all := _shootable()
	var ships := get_tree().get_nodes_in_group("enemies")
	var lodes := ships.filter(func(e): return e.lode > 0.0)
	var mirrors := _mirrors(ships)
	for b in bullets.duplicate():  # a cluster shell adds some
		var enemies := all if not b.has("bounced") else _bystanders(all)
		if b.w.has("fuse") and _near_enemy(enemies, b.pos, b.w.fuse):
			_go_off(b)
			continue
		if b.w.has("homing"):
			_home(b, ships, delta)
		for e in lodes:
			_bend(b, e, delta)
		if b.w.has("accel"):
			b.vel = b.vel.normalized() * minf(b.vel.length() + b.w.accel * delta, b.w.max_speed)
			var back: Vector2 = b.pos - b.vel.normalized() * 4.0
			_spark(back, -b.vel * 0.1 + _rnd(12.0), randf_range(0.4, 0.8), Color(0.6, 0.6, 0.65, 0.3), 2.0, 2.0, 8.0, false)
			_spark(back, -b.vel * 0.3 + _rnd(30.0), randf_range(0.08, 0.16), Color(1.0, 0.6, 0.2), 1.0, 4.0)
		var steps := maxi(1, ceili(b.vel.length() * delta))
		var step: Vector2 = b.vel * delta / steps
		enemies = _in_reach(enemies, b.pos, steps)
		for s in steps:
			b.pos += step
			var n := _glance(mirrors, b.pos, b.vel) if _bounces(b) else Vector2.ZERO
			if n != Vector2.ZERO:
				_glint(b.pos, n)
				b.vel = b.vel.bounce(n)
				b.pos += n * 2.0 - step
				step = step.bounce(n)
				b.energy = maxi(1, b.energy / 2)
				b.bounced = true
				enemies = _in_reach(_bystanders(all), b.pos, steps)
				continue
			var sh := _absorb(enemies, b.pos, b.w.shield)
			if sh:  # forcefield takes the whole shot
				b.pos -= step  # what it sets off there happens outside
				_hit_fx(b.pos, b.vel.normalized(), sh.shield_color, Color.TRANSPARENT)
				Sfx.play("shield", b.pos, -3.0)
				if b.w.has("blast"):
					_explosion(b.pos, 6.0)
				b.energy = 0
				break
			var got := _impact(enemies, b.pos, b.w, b.vel.normalized())
			if got:
				if got == HIT_HULL:
					b.energy -= 1
					if b.w.has("wake"):  # pocks the hull on either side of its path
						var off: Vector2 = b.vel.normalized().orthogonal() * b.w.wake * randf_range(0.6, 1.2)
						for p in [b.pos + off, b.pos - off]:
							if randf() < 0.4:
								_impact(enemies, p, b.w)
				elif b.w.has("plate_cost"):  # punches through, for a price
					b.energy -= b.w.plate_cost
					for k in b.w.plate_cost - 1:
						if not _impact(enemies, b.pos, b.w):
							break
				else:  # plates stop a shot dead
					b.energy = 0
				if b.energy <= 0:
					break
		if b.w.has("range"):
			b.gone += b.vel.length() * delta
			if b.gone >= b.w.range if b.energy > 0 else b.w.has("fuse"):  # a fuse also works on contact
				_go_off(b)
	bullets = bullets.filter(func(b): return b.energy > 0 and _on_screen(b.pos))


## The ships with mirrors (Facet).
func _mirrors(ships: Array) -> Array:
	return ships.filter(func(e): return Array(e.glass).any(func(n): return n != Vector2.ZERO))


## What a shot that glanced off a mirror can hit: anyone, the player too.
func _bystanders(enemies: Array) -> Array:
	return enemies + [player] if _alive() and not player.away else enemies


## Plain rounds glance off a mirror, once. What bursts, burns or punches through doesn't.
func _bounces(b: Dictionary) -> bool:
	return not b.has("bounced") and not (b.w.has("blast") or b.w.has("fuse") or b.w.has("flame") or b.w.has("charge"))


## The way the mirror at p faces, if there is one and a shot along dir comes at its front; else zero.
func _glance(mirrors: Array, p: Vector2, dir: Vector2) -> Vector2:
	for e in mirrors:
		var n: Vector2 = e.glass_at(p)
		if n != Vector2.ZERO:
			return n if dir.dot(n) < 0.0 else Vector2.ZERO
	return Vector2.ZERO


func _glint(p: Vector2, n: Vector2) -> void:
	_hit_fx(p, -n, Color("7efff5"), Color.TRANSPARENT, 2)
	Sfx.play("ricochet", p)


## Lodestone e turns a shot that passes it, the more the closer. The Railgun's is too fast, and flames just burn out.
func _bend(b: Dictionary, e: Node2D, delta: float) -> void:
	var d: float = b.pos.distance_to(e.position)
	if d >= BEND_R or b.w.has("charge") or b.w.has("flame"):
		return
	var most: float = b.vel.length() * delta * BEND * e.lode * minf(1.0, 1.5 * (1.0 - d / BEND_R))
	b.vel = b.vel.rotated(clampf(b.vel.angle_to(e.position - b.pos), -most, most))


## Lodestones drag the player's ship off its cursor; it drifts back once it is out of their reach.
func _lure(delta: float) -> void:
	if not _alive():
		return
	var to := Vector2.ZERO
	for e in get_tree().get_nodes_in_group("enemies"):
		var d: float = e.position.distance_to(player.position)
		if e.lode > 0.0 and d < LURE_R and not e.is_queued_for_deletion():
			to += player.position.direction_to(e.position) * LURE_SPEED * e.lode * minf(1.0, 2.0 * (1.0 - d / LURE_R))
	if to == Vector2.ZERO or player.away:
		player.lure = player.lure.move_toward(Vector2.ZERO, LURE_SPEED * 3.0 * delta)
	else:
		player.lure = (player.lure + to * delta * Enemy.slow).limit_length(LURE_MAX)


## True within d px of an enemy's shield or hull.
func _near_enemy(enemies: Array, p: Vector2, d: float) -> bool:
	for e in enemies:
		if not e.intangible and ((e.to_local(p).abs() - Vector2(e.W, e.H) / 2.0).max(Vector2.ZERO).length() < d + e.SHIELD_GAP) \
				and _edge(e, p).distance_to(p) < d:
			return true
	return false


## A shot reaching its range or its fuse: Flak bursts (a cluster shell into smaller shells first),
## Gravity opens a well, flames just die.
func _go_off(b: Dictionary) -> void:
	var w: Dictionary = b.w
	b.energy = 0
	if w.get("cluster", 0) > 0:
		var small := w.merged({"cluster": 0, "range": 80.0, "fuse": 6.0}, true)
		for i in w.cluster:
			bullets.append({"pos": b.pos, "vel": b.vel.rotated(lerpf(-0.8, 0.8, float(i) / (w.cluster - 1))),
				"energy": 1, "w": small, "gone": 0.0})
		_muzzle(b.pos, b.vel.normalized(), w.color, 8.0)
	elif w.has("burst"):
		_explosion(b.pos, 14.0)
		_blast_near(b.pos, w)
		for i in w.burst:  # src: the player's own fragments pass through the player
			var a: float = TAU * (i + randf_range(-0.3, 0.3)) / w.burst
			shrapnel.append({"pos": b.pos, "vel": Vector2.from_angle(a) * randf_range(250, 330), "t": 0.0,
				"life": w.burst_life * randf_range(0.8, 1.1), "color": w.color, "size": 1,
				"src": player.get_instance_id() if _alive() else 0, "crater": 4, "shield": w.shield})
	elif w.has("well"):
		wells.append({"pos": b.pos, "t": w.well, "w": w, "eaten": 0})
		_implode(b.pos, w.color)


## Blows an `end_blast` crater into the near side of every ship and asteroid within BLAST_REACH, or drains its shield.
func _blast_near(p: Vector2, w: Dictionary) -> void:
	var piles := {}  # kin -> the nearest of the bodies that lie on top of each other
	var struck := []  # [ship, where]
	for e in _shootable():
		if e.intangible:
			continue
		var q := _edge(e, p)
		if q.distance_to(p) > BLAST_REACH:
			continue
		if e is Rock or not e.stacked:
			struck.append([e, q])
		elif not piles.has(e.kin) or q.distance_to(p) < piles[e.kin][1].distance_to(p):
			piles[e.kin] = [e, q]
	for hit in struck + piles.values():
		var e: Node2D = hit[0]
		var q: Vector2 = hit[1]
		if not _soak(e, q, w.shield):
			e.blast(e.to_local(q), w.end_blast)


## Where a line from p toward ship e first meets its shield or its hull (its centre if none).
func _edge(e: Node2D, p: Vector2) -> Vector2:
	var to: Vector2 = e.position - p
	var dir := to.normalized()
	var d := maxf(0.0, to.length() - maxf(e.W, e.H) * 0.75)
	while d < to.length():
		var q := p + dir * d
		if e.shield_covers(q) or e.part_at(e.to_local(q)) >= 0:
			return q
		d += 1.0
	return e.position


## The nearest of the nodes whose hull (of wreckage the middle) is less than reach px from p, and where: [node, point], [] if none is.
func _nearest(nodes: Array, p: Vector2, reach: float) -> Array:
	var best := []
	for e in nodes:
		var wreck: bool = e is Debris
		if p.distance_to(e.position) - (0.0 if wreck else maxf(e.W, e.H) * 0.75) > reach:
			continue
		var q: Vector2 = e.position if wreck else _edge(e, p)
		if p.distance_to(q) < reach:
			reach = p.distance_to(q)
			best = [e, q]
	return best


## Arc: lightning to the nearest ship in reach of the nose gun (with none there, to an asteroid), then `jumps` times on to the
## nearest ship (or, with `debris`, falling wreckage) within ARC_HOP of that one's hull, 70 % as strong each
## time. An asteroid in its way takes the bolt. Drains shields fast; on bare hull it burns small holes and silences the guns.
func _fire_arc(w: Dictionary, delta: float) -> void:
	var nodes := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.intangible)
	var rocks := get_tree().get_nodes_in_group("rocks")
	var from: Vector2 = player.gun_positions()[0]
	var shown := from
	_weapon_sound(w, from)
	var reach: float = w.reach
	var k := 1.0
	for j in 1 + w.get("jumps", 0):
		if j == 1 and w.has("debris"):
			nodes += get_tree().get_nodes_in_group("debris")
		var found := _nearest(nodes, from, reach)
		if found.is_empty() and j == 0:
			found = _nearest(rocks, from, reach)
		if found.is_empty():
			break
		var best: Node2D = found[0]
		var at: Vector2 = found[1]
		var way := _beam_end(from, from.direction_to(at), from.distance_to(at), rocks)
		if way[1] != null:
			best = way[1]
			at = way[0]
		arcs.append([shown, at])
		shown = at  # drawn from strike to strike
		nodes.erase(best)
		rocks.erase(best)
		from = best.position
		reach = ARC_HOP
		if best is Debris:
			continue
		reach += maxf(best.W, best.H) / 2.0
		if _soak(best, at, w.shield * k * delta):
			Sfx.play("shield", at, -6.0)
		else:
			if not best is Rock:
				best.stun = w.stun
			for i in int(w.power * k * delta + randf()):  # on average that many px
				_impact([best], _edge(best, at + _rnd(14.0)), w, (at - player.position).normalized())
		if randf() < 0.5:
			_spark(at, _rnd(160.0), randf_range(0.1, 0.3), w.color)
		k *= 0.7
	if arcs.is_empty():  # nothing in reach: it fizzles off the nose
		var a: float = player.rotation + randf_range(-0.6, 0.6)
		arcs.append([from, from + Vector2.UP.rotated(a) * randf_range(15.0, 35.0)])


## Drags a ship or an asteroid toward a point. The boss is too heavy.
func _pull(e: Node2D, to: Vector2, speed: float, delta: float) -> void:
	if not e is Rock:
		if e.led or not is_nan(e.hover_y):
			return
		e.pulled = 1.0
	e.position += (to - e.position).limit_length(speed * delta)


## Gravity wells pull ships, asteroids and debris in and end in a small blast. A mirror also swallows enemy shots and
## throws them back when it ends.
func _move_wells(delta: float) -> void:
	var enemies := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.intangible)
	var rocks := get_tree().get_nodes_in_group("rocks")
	for g in wells:
		var w: Dictionary = g.w
		g.t -= delta
		_weapon_sound(w, g.pos)
		for e in enemies + rocks:
			var d: float = e.position.distance_to(g.pos)
			if d < w.reach:
				_pull(e, g.pos, w.pull * (1.0 - 0.6 * d / w.reach), delta)
		for d in get_tree().get_nodes_in_group("debris"):
			if d.position.distance_to(g.pos) < w.reach:
				d.vel += d.position.direction_to(g.pos) * 400.0 * delta
		if w.has("mirror"):
			for b in enemy_bullets:
				if b.energy > 0 and b.pos.distance_to(g.pos) < w.mirror:
					b.energy = 0
					g.eaten += 1
					_spark(b.pos, (g.pos - b.pos) * 4.0, 0.25, ENEMY_SHOT.color, 1.0, 0.0)
		if g.t > 0.0:
			continue
		_explosion(g.pos, 14.0)
		_blast_near(g.pos, w)
		_implode(g.pos, w.color)
		for i in g.eaten:
			var dir := Vector2.UP
			if not enemies.is_empty():
				dir = g.pos.direction_to(enemies[i % enemies.size()].position)
			bullets.append({"pos": g.pos, "vel": dir.rotated(randf_range(-0.1, 0.1)) * 420.0, "energy": 6,
				"w": SPAT, "gone": 0.0})
	wells = wells.filter(func(g): return g.t > 0.0)


## Everything solid that touches grinds away. hits: how many each pixel that touches takes.
func _touch(delta: float) -> void:
	_touch_t = minf(_touch_t + delta, 4.0 * TOUCH)  # not all of a long hitch at once
	var hits := int(_touch_t / TOUCH + 0.01)
	if hits > 0:
		_touch_t -= hits * TOUCH
		_rams(hits)
		_crashes_between(hits)
		_move_rocks(hits)


## Whether two bodies are near enough for their pixels to touch, however long and turned they are.
static func _near(a: Node2D, b: Node2D) -> bool:
	return a.position.distance_to(b.position) < (maxf(a.W, a.H) + maxf(b.W, b.H)) * 0.71


## Ships being pulled ram each other: overlapping hull grinds away on both. A shield that is up takes it
## for its ship instead.
func _crashes_between(hits: int) -> void:
	var es := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.intangible)
	for i in es.size():
		for j in range(i + 1, es.size()):
			var a: Node2D = es[i]
			var b: Node2D = es[j]
			if maxf(a.pulled, b.pulled) < PULLING or (a.kin != 0 and a.kin == b.kin) or not _near(a, b) \
					or a.is_queued_for_deletion() or b.is_queued_for_deletion():
				continue
			if a.shield > 0.0 and b.shield > 0.0:
				if a.position.distance_to(b.position) < (a.W + b.W) * 0.45:
					a.shield_hit((a.position + b.position) / 2.0, SHIELD_GRIND * hits * TOUCH)
					b.shield_hit((a.position + b.position) / 2.0, SHIELD_GRIND * hits * TOUCH)
				continue
			if b.shield > 0.0:  # a is the one that may be protected
				var t := a
				a = b
				b = t
			var r: Array = a.collide(b, a.shield > 0.0, hits, hits)
			if r[0] > 0:
				if a.shield > 0.0:
					a.shield_hit(r[1], Player.SHIELD_RAM * r[0] * hits)
				_hit_fx(r[1], Vector2.UP, Color("ffcd75"), Color.TRANSPARENT, 4)
				Sfx.play("hit", r[1], 4.0)


## Enemy shots: the shield bubble absorbs them; with the shield down they chew hull pixels.
func _move_enemy_bullets(delta: float) -> void:
	var alive := _alive()
	var rocks := get_tree().get_nodes_in_group("rocks")
	for b in enemy_bullets:
		var steps := maxi(1, ceili(b.vel.length() * delta))
		var step: Vector2 = b.vel * delta / steps
		for s in steps:
			b.pos += step
			for r in rocks:  # an asteroid in the way takes the shot
				if r.hit(r.to_local(b.pos), ENEMY_SHOT.crater):
					b.energy -= 1
					_hit_fx(b.pos, b.vel.normalized(), ENEMY_SHOT.color, r.color_at(r.to_local(b.pos)), 2)
			if b.energy <= 0:
				break
			if not alive:
				continue
			_hit_drones(b)
			if b.energy <= 0:
				break
			if _on("REFLECTOR") and player.shield_covers(b.pos):
				_throw_back(b)
				Sfx.play("shield", b.pos)
			elif player.shield_covers(b.pos) and player.shield_hit(b.pos):
				b.energy = 0
				_hit_fx(b.pos, b.vel.normalized(), Color("7efff5"), Color.TRANSPARENT)
				Sfx.play("shield_down" if player.shield <= 0.0 else "shield", b.pos)
			else:
				var c: Color = player.color_at(player.to_local(b.pos))
				if player.hit(player.to_local(b.pos), ENEMY_SHOT.crater):
					b.energy -= 1
					_hit_fx(b.pos, b.vel.normalized(), ENEMY_SHOT.color, c)
					Sfx.play("hit_player", b.pos)
			if b.energy <= 0:
				break
	drones = drones.filter(func(d): return d.hits > 0)
	enemy_bullets = enemy_bullets.filter(func(b): return b.energy > 0 and _on_screen(b.pos))


## Asteroids now and then in the space stage: up to rock_max of this wave at once, from above the screen.
func _spawn_rocks(delta: float) -> void:
	if not rules.rocks:
		return
	rock_t -= delta
	if rock_t > 0.0 or get_tree().get_nodes_in_group("rocks").size() >= (_boss_rocks() if boss_fight else rock_max):
		return
	var many := boss_fight and _boss_rocks() > 1
	rock_t = randf_range(0.8, 1.6) if many else randf_range(2.0, 6.0)
	var r := add_rock(Rock.image(randf_range(12.0, 21.0) if many else randf_range(10.0, 30.0)), Vector2(randf_range(40, VIEW.x - 40), -40))
	r.velocity = Vector2(randf_range(-25, 25), randf_range(25, 55))
	r.big = true


func _boss_rocks() -> int:
	return boss.rocks_wanted if is_instance_valid(boss) else 1


func add_rock(img: Image, pos: Vector2) -> Node2D:
	var r := Rock.new(img)
	r.position = pos
	r.z_index = -1
	r.add_to_group("bodies")
	r.add_to_group("rocks")
	r.debris.connect(_on_rock_piece)  # a piece shot off
	r.broke.connect(_on_rock_piece)  # worn down: it splits
	add_child(r)
	return r


## A piece of an asteroid: big enough, a rock of its own; else small debris that drifts off.
func _on_rock_piece(img: Image, pos: Vector2, vel: Vector2, rot: float) -> void:
	var n := 0
	for y in img.get_height():
		for x in img.get_width():
			n += int(img.get_pixel(x, y).a > 0.5)
	if n >= Rock.MIN_PX:
		var r := add_rock(img, pos)
		r.velocity = vel
		r.rotation = rot
	else:
		_on_debris(img, pos, vel, rot)
	for i in 3:  # rock dust
		_spark(pos + _rnd(4.0), vel + _rnd(40.0), randf_range(0.5, 1.0), Color(Rock.COLORS[2], 0.6), 1.0, 0.0, 0.0, false)
	if n >= Rock.SCRAP_PX:  # a big rock breaking up leaves a little scrap
		scrap.append({"pos": pos, "vel": vel * 0.5 + _rnd(30.0), "left": SCRAP_TIME})


## Asteroids against ships: where they touch both lose pixels (the player's shield takes it for the
## ship while up), and the rock is nudged away. Enemies don't steer around them.
func _move_rocks(hits: int) -> void:
	var ships := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.intangible and not e.is_queued_for_deletion())
	if _alive() and not player.away:
		ships.append(player)
	for r in get_tree().get_nodes_in_group("rocks"):
		if r.is_queued_for_deletion():
			continue
		for b in ships:
			if not _near(r, b):
				continue
			var got: Array = [player.ram(r, hits), Vector2.ZERO] if b == player else r.collide(b, false, hits, hits)
			if got[0] > 0:
				var at: Vector2 = b.position.lerp(r.position, 0.5)
				r.velocity += b.position.direction_to(r.position) * minf(got[0], 20) * 40.0 * hits * TOUCH
				if randf() < 0.3:
					_hit_fx(at, r.position.direction_to(b.position), Color("ffcd75"), r.color_at(r.to_local(at)), 2)
				if randf() < 0.1:
					Sfx.play("hit", at, -2.0)


## Enemies push each other apart so they never overlap (falling wrecks and what flies over the others, like a missile, don't count).
func _separate(delta: float) -> void:
	var es := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.intangible and not e.aloft)
	for i in es.size():
		for j in range(i + 1, es.size()):
			var a: Node2D = es[i]
			var b: Node2D = es[j]
			if (a.kin != 0 and a.kin == b.kin) or (a.led and b.led):
				continue
			var dragged := maxf(a.pulled, b.pulled)
			if dragged >= PULLING:  # meant to collide, see _crashes_between
				continue
			var min_d: float = (a.W + b.W) * 0.5 * ENEMY_GAP
			var d := a.position - b.position
			var l := d.length()
			if l < min_d:
				var push := (d / l if l > 0.01 else Vector2.RIGHT) * (min_d - l) * 0.5
				if dragged > 0.0:  # just let go: drift apart instead of jumping
					push = push.limit_length(120.0 * delta)
				if a.led or b.led:  # a limb stays where its ship puts it, so the other one gives way alone
					push *= 2.0
				if not a.led:
					a.position += push
				if not b.led:
					b.position -= push


## Player vs enemy planes: overlapping pixels grind away (see player.ram). Falling planes are below us.
func _rams(hits: int) -> void:
	if not _alive():
		return
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e.intangible and not e.aloft and not e.is_queued_for_deletion() and _near(e, player):
			player.ram(e, hits)


## A shot from an enemy gun: along dir (straight ahead of a ship that faces the player), or with dir zero aimed
## at the player. error: rad it may miss by.
func _on_enemy_shoot(from: Vector2, dir: Vector2, error: float = ENEMY_SHOT.aim_error) -> void:
	if dir == Vector2.ZERO:
		dir = from.direction_to(player.position) if _alive() else Vector2.DOWN
	dir = dir.rotated(randf_range(-error, error))
	enemy_bullets.append({"pos": from, "vel": dir * ENEMY_SHOT.speed * Loops.now.shot, "energy": ENEMY_SHOT.energy})
	_muzzle(from, dir, ENEMY_SHOT.color, 5.0)
	Sfx.play("enemy_shot", from)


## A mortar fires: its shell is on its way to where the player is now.
func _on_lobbed(from: Vector2, p: Vector2, r: float, wait: float) -> void:
	bombs.append({"pos": p, "r": r, "t": 0.0, "life": wait, "from": from})
	_muzzle(from, Vector2.UP, Enemy.REFITS.MORTAR, 8.0)
	Sfx.play("thud", from)


## The Cyclone's rotor grinds against the shots that brake it: sparks thrown off where they hit.
func _on_strained(p: Vector2) -> void:
	for i in 4:
		_spark(p, Vector2.DOWN.rotated(randf_range(-1.3, 1.3)) * randf_range(90, 260), randf_range(0.2, 0.45),
			Color(0.48, 0.89, 1.0) if i % 2 else Color.WHITE, 1.0, 2.0)
	Sfx.play("grind", p)


## Hitscan beam from the nose gun along the ship's heading; burns `power` px/s, so sweeping it slices
## parts off. With `split` (angles) it only marks the first hull pixel it meets, and a cutter `reach`
## px long burns on from there at each angle.
func _fire_laser(w: Dictionary, delta: float) -> void:
	var enemies := _shootable()
	_laser_acc += w.power * delta
	var burn := maxi(1, int(_laser_acc))
	_laser_acc = maxf(0.0, _laser_acc - burn)
	var dir := Vector2.UP.rotated(player.rotation)
	laser_from = player.gun_positions()[0]
	_weapon_sound(w, laser_from)
	laser_on = true
	laser_width = w.get("width", 1.0)
	laser_cuts.clear()
	var r := _ray(enemies, w, laser_from, dir, INF, 1 if w.has("split") else burn, delta)
	laser_end = r.end
	laser_via = r.via
	dir = r.dir
	laser_hit = r.on != ""
	if r.on != "hull":
		return
	_hit_fx(laser_end - dir, dir, w.color, Color.TRANSPARENT, 2)
	for angle in w.get("split", []):
		var d := dir.rotated(angle)
		var cut := _ray(enemies, w, laser_end, d, w.reach, burn, delta)
		laser_cuts.append(cut.end)
		if cut.on == "hull":
			_hit_fx(cut.end - d, d, w.color, Color.TRANSPARENT, 1)


## Follows a beam from p in 1 px steps, like bullets, for up to reach px, until it has burned `burn`
## pixels or meets a shield. Returns where it ends and on what: "hull", "shield" or "" (nothing).
## A mirror throws it off once, half as strong: `via` is where, `dir` the way it goes on.
func _ray(enemies: Array, w: Dictionary, p: Vector2, dir: Vector2, reach: float, burn: int, delta: float) -> Dictionary:
	var gone := 0.0
	var via := Vector2.INF
	var mirrors := _mirrors(get_tree().get_nodes_in_group("enemies"))
	var near := _along(enemies, p, dir, reach)
	while gone < reach and _on_screen(p):
		var n := _glance(mirrors, p, dir) if via == Vector2.INF else Vector2.ZERO
		if n != Vector2.ZERO:
			via = p
			_glint(p, n)
			dir = dir.bounce(n)
			p += n * 2.0
			burn = maxi(1, burn / 2)
			near = _along(_bystanders(enemies), p, dir, reach)
			continue
		var sh := _absorb(near, p, w.shield * delta)
		if sh:  # the beam splashes on the forcefield until it gives
			_hit_fx(p - dir, dir, sh.shield_color, Color.TRANSPARENT, 1)
			return {"end": p, "on": "shield", "via": via, "dir": dir}
		if _impact(near, p, w):
			burn -= 1
			if burn <= 0:
				return {"end": p, "on": "hull", "via": via, "dir": dir}
		else:
			p += dir
			gone += 1.0
	return {"end": p, "on": "", "via": via, "dir": dir}


## Which script flies a ship.
func _mind(def_path: String) -> GDScript:
	return MINDS.get(def_path.get_file().get_basename(), Enemy)


## A ship with "mirror" comes x-mirrored half the time (destructible `flipped`).
func spawn_enemy(def_path: String, pos: Vector2) -> Node2D:
	var mind := _mind(def_path)
	var ship: Node2D = mind.new(def_path)
	if ship.mirrors and randf() < 0.5:
		ship.free()
		ship = mind.new(def_path, true)
	var e := _add_enemy(ship, pos)
	e.speed = randf_range(25.0, 45.0)
	_add_limbs(e, e.limbs())
	return e


func _add_limbs(e: Node2D, limbs: Array) -> void:
	for l in limbs:
		_add_enemy(l, l.position)
		if not l.above:
			move_child(l, e.get_index())  # drawn under it, the later ones over the earlier


func _add_enemy(e: Node2D, pos: Vector2) -> Node2D:
	e.position = pos
	e.shoot.connect(_on_enemy_shoot)
	e.spat.connect(_on_enemy_shoot.bind(0.0))
	e.strained.connect(_on_strained)
	e.ploughed.connect(_on_ploughed)
	e.adrift.connect(_on_adrift)
	e.marked.connect(func(p: Vector2, r: float, wait: float): bombs.append({"pos": p, "r": r, "t": 0.0, "life": wait}))
	e.lobbed.connect(_on_lobbed)
	if not e.minor:
		e.destroyed.connect(_on_enemy_destroyed)
		e.debris.connect(_drop_scrap.bind(e))
	e.unloaded.connect(_on_unloaded)
	e.flung.connect(_on_flung.bind(e.get_instance_id()))
	e.launched.connect(_on_launched.bind(e))
	e.budded.connect(func(c: Node2D): _add_enemy(c, c.position))
	e.dived.connect(func(p: Vector2): Sfx.play("overheat", p))
	e.crashed.connect(func(p: Vector2): _on_crash(p, clampf(e.W / 120.0, 0.25, 2.5), e.texture, e.rotation, e.scale.x))
	e.add_to_group("enemies")
	_add_body(e)
	return e


func _add_body(b: Node2D) -> void:
	b.z_index = -1  # bullets, beams and explosions draw on top
	b.add_to_group("bodies")
	b.debris.connect(_on_debris)
	b.exploded.connect(_explosion)
	b.tank_blew.connect(_shockwave)
	b.fragment.connect(_on_fragment.bind(b.get_instance_id()))
	add_child(b)


## A tank fragment (see destructible._fracture): debris that may first fly clear through the air.
func _on_fragment(img: Image, pos: Vector2, vel: Vector2, rot: float, air: float, src: int) -> void:
	var d := _add_debris(img, pos, vel, rot)
	d.air = air
	if air > 0.0:
		flying.append({"d": d, "src": src, "prev": pos})


## An Urchin's spine: a piece of it that flies on straight, tip first, and holes any ship but its own.
func _on_flung(img: Image, pos: Vector2, vel: Vector2, rot: float, src: int) -> void:
	var d := _add_debris(img, pos, vel, rot)
	d.air = SPINE_AIR
	d.glide = true
	flying.append({"d": d, "src": src, "prev": pos, "spine": true})
	_muzzle(pos, vel.normalized(), Color("b4ff6a"), 5.0)
	Sfx.play("rocket", pos, -6.0)


## A wasp leaves its cell in the Hive, facing the way it sat in it.
func _on_launched(pos: Vector2, rot: float, hive: Node2D) -> void:
	var e := spawn_enemy(WASP, pos)
	e.rotation = rot
	hive.out.append(e)
	_muzzle(pos, Vector2.DOWN.rotated(rot), Color("ffcd75"), 8.0)
	Sfx.play("drones", pos, 6.0)


## What the Maws and the bosses aim and burn: each beam runs from its muzzle to the first asteroid, shield or hull of the player's in
## its way (`end`), or as far as it reaches (`len`). It drains the shield, then burns holes; a Reflector just stops it.
func _move_beams(delta: float) -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e.is_queued_for_deletion():
			if not e.beam.is_empty():
				_move_beam(e.beam, delta)
			for b in e.beams:
				_move_beam(b, delta)


func _move_beam(b: Dictionary, delta: float) -> void:
	var hits := 0
	if b.on:
		loops["beam"] = [time + 0.15, b.from]
		b.burn = b.get("burn", 0.0) + BEAM.power * b.get("power", 1.0) * delta
		hits = int(b.burn)
		b.burn -= hits
	var drained := false
	var things := get_tree().get_nodes_in_group("rocks")
	if _alive() and not player.away:
		things.append(player)
	for i in BEAM_SIDES.size() if b.on else 1:
		var p: Vector2 = b.from + b.dir.orthogonal() * BEAM_SIDES[i]
		var on := _beam_end(p, b.dir, b.get("len", VIEW.length()), things)
		if i == 0:
			b.end = on[0]
		if not b.on or on[1] == null:
			continue
		var at: Vector2 = on[0]
		if on[1] == player and player.shield_covers(at):
			if not drained and not _on("REFLECTOR") and not player.invulnerable:
				player.shield_hit(at, BEAM.shield * b.get("power", 1.0) * delta)
			drained = true
			if randf() < 0.4:
				_hit_fx(at, b.dir, player.shield_color, Color.TRANSPARENT, 1)
			continue
		if (hits + i) % BEAM_SIDES.size() == 0 and hits > 0 or hits >= BEAM_SIDES.size():  # the rays take turns
			var c: Color = on[1].color_at(on[1].to_local(at))
			if on[1].hit(on[1].to_local(at), BEAM.crater):
				_hit_fx(at, b.dir, b.get("color", BEAM.color), c, 2)
				if on[1] == player:
					Sfx.play("hit_player", at)


## The star in the Solstice: wherever one of its shafts of light falls on the player, the shield drains, then the hull burns.
func _move_glare(delta: float) -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.glare.is_empty() or not e.glare.on or not _alive() or player.away:
			continue
		var lit := 0.0
		for o in [Vector2.ZERO, Vector2(0, -22), Vector2(-20, 10), Vector2(20, 10)]:
			lit += 0.25 * float(in_glare(e.glare, player.position + o))
		if lit == 0.0:
			continue
		loops["beam"] = [time + 0.15, player.position]
		if player.invulnerable or _on("REFLECTOR") and player.shield > 0.0:
			continue
		if player.shield > 0.0:
			player.shield_hit(player.position + (e.glare.from as Vector2).direction_to(player.position) * -26.0, GLARE.shield * lit * delta)
			continue
		var burn: float = e.get_meta("glare", 0.0) + GLARE.power * lit * delta
		e.set_meta("glare", fmod(burn, 1.0))
		for i in int(burn):
			var q := player.position + _rnd(30.0)
			var c: Color = player.color_at(player.to_local(q))
			if in_glare(e.glare, q) and player.hit(player.to_local(q), 1):
				_hit_fx(q, (e.glare.from as Vector2).direction_to(q), GLARE.color, c, 2)
				Sfx.play("hit_player", q)


static func in_glare(g: Dictionary, p: Vector2) -> bool:
	var to: Vector2 = p - g.from
	if to.length() > g.reach:
		return false
	for s in g.shafts:
		if fposmod(to.angle() - s.x, TAU) < s.y - s.x:
			return true
	return false


## The circles bombs and shells are about to burst in: whoever is still inside then loses shield, or a piece of hull.
func _move_bombs(delta: float) -> void:
	for b in bombs:
		b.t += delta
		if b.t < b.life:
			continue
		_explosion(b.pos, b.r * 0.6)
		if rules.splash_all:
			_spout(b.pos, b.r)
		if not _alive() or player.away:
			continue
		var q := _edge(player, b.pos)
		if q.distance_to(b.pos) > b.r or player.invulnerable or _on("REFLECTOR") and player.shield > 0.0:
			continue
		var k := minf(1.0, b.r / BOMB.full)
		if not _soak(player, q, BOMB.shield * k):
			player.blast(player.to_local(q), roundi(BOMB.crater * k))
			Sfx.play("hit_player", q)
	bombs = bombs.filter(func(b): return b.t < b.life)


## A column of water thrown up by what bursts in the sea.
func _spout(p: Vector2, r: float) -> void:
	for k in 2:
		rings.append({"pos": p, "r": r * 0.3, "grow": r * (2.2 - k), "t": 0.0, "life": 0.9 + 0.5 * k, "color": Color(0.85, 0.95, 1.0, 0.85 - 0.25 * k)})
	for i in int(r):
		_spark(p + _rnd(r * 0.3), Vector2.from_angle(randf() * TAU) * randf_range(30, 190), randf_range(0.4, 0.9), Color(0.85, 0.95, 1.0), 1.0 + i % 2, 2.5, 0.0, false)
	Sfx.play("splash", p)


## The Sunder's slug: a flash down its lane, a trench that glows and smokes in the ground (over water only spray), every building in its way flat,
## and the player, if still in the lane, hit as by a bomb.
func _on_ploughed(from: Vector2, to: Vector2, half: float) -> void:
	rails.append({"a": from, "b": {"pos": to}, "t": 0.0})
	shake = minf(shake + 5.0, 8.0)
	var dir := from.direction_to(to)
	var pts := []
	for d in range(20, int(from.distance_to(to)), 12):
		var p := from + dir * d
		if not _on_screen(p):
			continue
		var wet := terrain.kind(p - ground.position, scroll) == "water"
		pts.append([p - ground.position - Vector2(0, floorf(scroll)), wet, randf_range(0.7, 1.15)])
		if wet:
			for i in 6:
				_spark(p + _rnd(half * 0.5), dir.orthogonal() * randf_range(-120, 120) + _rnd(20.0), randf_range(0.4, 0.9), Color(0.85, 0.95, 1.0), 2.0, 2.5, 0.0, false)
		else:
			_hit_buildings(p, half)
			for i in 4:
				_spark(p + _rnd(half * 0.5), dir.orthogonal() * randf_range(-150, 150) + _rnd(30.0), randf_range(0.3, 0.8), Color(1.0, 0.55, 0.15), 1.0 + i % 2, 3.0, 0.0, i < 2)
	if rules.falls == "ground":
		trenches.append({"pts": pts, "half": half, "t": 0.0, "side": dir.orthogonal()})
	if not _alive() or player.away or player.invulnerable or _on("REFLECTOR") and player.shield > 0.0:
		return
	var near := Geometry2D.get_closest_point_to_segment(player.position, from, to)
	var q := _edge(player, near) if near.distance_to(player.position) > 1.0 else near
	if near.distance_to(q) < half and not _soak(player, q, SLUG.shield):
		player.blast(player.to_local(q), SLUG.crater)
		Sfx.play("hit_player", q)


## A piece of the Orrery's rings: an asteroid from now on.
func _on_adrift(img: Image, pos: Vector2, vel: Vector2, rot: float) -> void:
	var r := add_rock(img, pos)
	r.velocity = vel
	r.rotation = rot
	r.turn = randf_range(-0.3, 0.3)
	_explosion(pos, 10.0)


## Gemini's wires: whatever lies across a live one, enemies too, loses its shield and is then cut. A Reflector takes it at no cost.
func _move_wires(delta: float) -> void:
	var ships := get_tree().get_nodes_in_group("enemies")
	for e in ships:
		if e.wire.is_empty() or not e.live or e.is_queued_for_deletion():
			continue
		var a: Vector2 = e.wire[0]
		var b: Vector2 = e.wire[1]
		loops["beam"] = [time + 0.15, (a + b) / 2.0]
		var burn: float = e.get_meta("burn", 0.0) + WIRE.power * delta
		e.set_meta("burn", fmod(burn, 1.0))
		for t in _bystanders(_shootable()):
			if t.get("kin") == e.kin or t.intangible or t.is_queued_for_deletion() \
					or Geometry2D.get_closest_point_to_segment(t.position, a, b).distance_to(t.position) > maxf(t.W, t.H) * 0.75 + 10.0:
				continue
			var on := []  # where it lies on the hull
			var held := false
			for d in range(0, int(a.distance_to(b)), 2):
				var q := a + a.direction_to(b) * d
				if t.shield_covers(q):
					if not (t == player and (_on("REFLECTOR") or player.invulnerable)):
						t.shield_hit(q, WIRE.shield * delta)
					_hit_fx(q, Vector2.UP, t.shield_color, Color.TRANSPARENT, 1)
					held = true
					break
				if t.part_at(t.to_local(q)) >= 0:
					on.append(q)
			if held or on.is_empty():
				continue
			for k in int(burn):
				var q: Vector2 = on.pick_random()
				var c: Color = t.color_at(t.to_local(q))
				if t.hit(t.to_local(q), WIRE.crater):
					_hit_fx(q, Vector2.UP, WIRE.color, c, 2)
					if t == player:
						Sfx.play("hit_player", q)


## Follows a beam from p for up to `far` px. Returns [where it ends, which of the things it meets first or null].
func _beam_end(p: Vector2, dir: Vector2, far: float, things: Array) -> Array:
	var met: Node2D = null
	for t in things:  # only the stretch of the beam that passes a thing is followed px by px
		var to: Vector2 = t.position - p
		var reach := maxf(t.W, t.H) * 0.75 + 10.0
		if absf(to.cross(dir)) > reach:
			continue
		var d := maxf(0.0, to.dot(dir) - reach)
		while d < minf(far, to.dot(dir) + reach):
			var q := p + dir * d
			if t.shield_covers(q) or t.part_at(t.to_local(q)) >= 0:
				far = d
				met = t
				break
			d += 1.0
	return [p + dir * far, met]


## Thrown fragments still aloft smash into any ship but their own on the way (1 px steps along the
## path since last frame): a hole sized by the chunk, or a shield hit; the chunk then drops.
func _move_flying() -> void:
	var bodies := get_tree().get_nodes_in_group("bodies")
	for f in flying:
		if not is_instance_valid(f.d) or not f.d.airborne():  # gone (in space it may leave the screen aloft)
			f.done = true
			continue
		var d: Node2D = f.d
		if f.has("spine"):
			d.pace = Enemy.slow
		var path: Vector2 = d.position - f.prev
		var steps := maxi(1, ceili(path.length()))
		var near := _in_reach(bodies, d.position, steps)
		for s in steps:
			var q: Vector2 = f.prev + path * float(s + 1) / steps
			for b in near:
				if b.get_instance_id() == f.src or b.is_queued_for_deletion():
					continue
				var hit := false
				if b.shield_covers(q):
					b.shield_hit(q, 4.0 + d.size)
					hit = true
				elif b.hit(b.to_local(q), 4 if f.has("spine") else clampi(int(d.size / 6.0), 1, 4)):
					_hit_fx(q, path.normalized(), Color(1.0, 0.6, 0.2), b.color_at(b.to_local(q)), 4)
					Sfx.play("hit", q)
					hit = true
				if hit:
					d.drop_now()
					d.vel *= 0.25
					f.done = true
					break
			if f.get("done", false):
				break
		f.prev = d.position
	flying = flying.filter(func(f): return not f.get("done", false))


func _on_debris(img: Image, pos: Vector2, vel: Vector2, rot: float) -> void:
	if get_tree().get_node_count_in_group("debris") < MAX_DEBRIS or img.get_used_rect().get_area() >= SPECK * SPECK:
		_add_debris(img, pos, vel, rot)


func _add_debris(img: Image, pos: Vector2, vel: Vector2, rot: float) -> Node2D:
	var d := Debris.new()
	d.texture = ImageTexture.create_from_image(img)
	d.position = pos
	d.rotation = rot
	d.vel = vel
	d.spin = randf_range(-3.0, 3.0)
	d.z_index = -2
	d.size = sqrt(img.get_used_rect().get_area())
	d.add_to_group("debris")
	d.landed.connect(func(p: Vector2, size: float):
		if size >= SPECK or rules.splash_all:  # specks vanish without a trace, but on the sea everything splashes
			_on_crash(p, clampf(size / 60.0, 0.04 if rules.splash_all else 0.12, 0.7), d.texture, d.rotation, d.scale.x))
	add_child(d)
	return d


## px/s the air streams down the screen here (none in space).
func _air() -> float:
	return AIR_SPEED * rules.air


func _rnd(r: float) -> Vector2:
	return Vector2(randf_range(-r, r), randf_range(-r, r))


## One particle. glow: drawn additively (sparks, embers); else normal blend (smoke, chips).
## grow: size gained per second; drag: fraction of speed lost per second.
func _spark(pos: Vector2, vel: Vector2, life: float, color: Color, size := 1.0, drag := 3.0,
		grow := 0.0, glow := true) -> void:
	if particles.size() < MAX_PARTICLES:
		particles.append({"pos": pos, "vel": vel, "life": life, "t": 0.0, "color": color,
			"size": size, "drag": drag, "grow": grow, "glow": glow})


func _muzzle(pos: Vector2, dir: Vector2, color: Color, size: float) -> void:
	muzzles.append([pos, dir, 0.0, color, size])
	for i in 3:
		_spark(pos, dir.rotated(randf_range(-0.5, 0.5)) * randf_range(80, 200), randf_range(0.05, 0.12),
			color.lightened(0.4))


## Shot hitting a hull: hot sparks back out of the hole, a chip of the hit pixel's own colour, a flash.
func _hit_fx(p: Vector2, dir: Vector2, color: Color, chip: Color, sparks := 3) -> void:
	for i in sparks:
		_spark(p, (-dir).rotated(randf_range(-1.1, 1.1)) * randf_range(80, 260), randf_range(0.15, 0.35),
			color.lightened(0.3), 1.0, 5.0)
	if chip.a > 0:
		_spark(p, (-dir).rotated(randf_range(-1.5, 1.5)) * randf_range(20, 90), randf_range(0.4, 0.8),
			chip, 1.0, 2.0, 0.0, false)
		if rules.drag <= 0.0:  # space: a spray of small bits that fly on and on
			for i in 3:
				_spark(p, (-dir).rotated(randf_range(-1.8, 1.8)) * randf_range(25, 110), randf_range(2.5, 4.0),
					chip.darkened(randf() * 0.4), 1.0, 0.0, 0.0, false)
	if randf() < 0.6:
		muzzles.append([p, -dir, 0.0, color, 5.0])


func _explosion(p: Vector2, r: float) -> void:
	blasts.append([p, r, 0.0])
	Sfx.play("boom_big" if r >= 20.0 else "boom", p, linear_to_db(clampf(r / 14.0, 0.35, 1.0)))
	shake = minf(shake + r * 0.2, 6.0)
	for i in int(r * 2.5):
		var v := Vector2.from_angle(randf() * TAU) * randf_range(0.3, 1.0) * r * 9.0
		_spark(p + _rnd(r * 0.3), v, randf_range(0.25, 0.7), Color(1.0, randf_range(0.4, 0.85), 0.15), 1.0, 3.0)
	for i in int(r * 0.8 * rules.smoke):
		var v := Vector2.from_angle(randf() * TAU) * randf_range(5, r * 2.5)
		_spark(p + _rnd(r * 0.5), v, randf_range(0.6, 1.2), Color(0.3, 0.3, 0.32, 0.6), r * 0.25, 1.5, r * 0.6, false)


## A fuel tank going up. Its force is sqrt(tank pixels): a fireball, a shock ring that shoves every
## ship within SHOCK_REACH x force and blasts a dent into its near side (what its shield can't
## soak), weaker with distance, and red-hot fragments of the ship flung outward through the air
## that hole whatever they hit before they drop. A dent or fragment reaching another tank sets it off.
func _shockwave(source: Node2D, p: Vector2, r: float, size: int) -> void:
	var force := sqrt(float(size))
	_explosion(p, maxf(r, force) * 1.4)
	var reach := force * SHOCK_REACH
	rings.append({"pos": p, "r": r, "grow": reach * 2.6, "t": 0.0, "life": 0.4, "color": Color(1.0, 0.95, 0.8, 0.9)})
	rings.append({"pos": p, "r": r * 0.5, "grow": reach * 1.6, "t": 0.0, "life": 0.55, "color": Color(1.0, 0.6, 0.25, 0.6)})
	shake = minf(shake + force * 0.5, 10.0)
	Sfx.play("boom_big", p, 3.0)
	_fling_shrapnel(source, p, r, force)
	for b in get_tree().get_nodes_in_group("bodies"):
		if b == source or b.is_queued_for_deletion() or b.intangible:
			continue
		var to: Vector2 = b.global_position - p
		var gap := maxf(0.0, to.length() - maxf(b.W, b.H) * 0.4)  # roughly to its near edge
		if gap > reach:
			continue
		var f := 1.0 - gap / reach
		var dir := to.normalized() if to.length() > 0.01 else Vector2.DOWN
		b.knock += dir * SHOCK_PUSH * force * f
		b.rotation += randf_range(-0.25, 0.25) * f
		var q := p
		for step in int(to.length()) + 1:  # first solid pixel facing the blast
			if b.color_at(b.to_local(q)).a > 0.0:
				break
			q += dir
		if b.shield_covers(q):  # the shield soaks what it can; the rest still dents the hull
			var held: float = b.shield_left()
			b.shield_hit(q, SHOCK_SHIELD * force * f)
			f *= clampf(1.0 - held / (SHOCK_SHIELD * force * f), 0.0, 1.0)
		if f > 0.0 and b.color_at(b.to_local(q)).a > 0.0:
			b.blast(b.to_local(q), int(2.0 + force * 0.5 * f))


## Fragments of the ship's own hull (colours from around the tank) thrown out in all directions.
func _fling_shrapnel(source: Node2D, p: Vector2, r: float, force: float) -> void:
	var src_img: Image = source.img0
	var c0: Vector2 = source.to_local(p) + Vector2(source.W, source.H) / 2.0
	for i in int(force * SHRAPNEL):
		var col := Color(0.4, 0.4, 0.42)
		for tries in 6:  # a solid pixel near the tank
			var v := (c0 + Vector2.from_angle(randf() * TAU) * randf() * (r + 4.0)).floor()
			if v.x >= 0 and v.y >= 0 and v.x < source.W and v.y < source.H and src_img.get_pixelv(v).a > 0.5:
				col = src_img.get_pixelv(v)
				break
		var vel := Vector2.from_angle(randf() * TAU) * (SHRAPNEL_SPEED.x + SHRAPNEL_SPEED.y * force) * randf_range(0.5, 1.2)
		shrapnel.append({"pos": p + _rnd(r * 0.5), "vel": vel + source.velocity, "t": 0.0,
			"life": randf_range(0.5, 1.0), "color": col, "size": randi_range(2, 3), "src": source.get_instance_id(),
			"crater": 1 + int(force / 14.0)})


## Fragments fly 1 px per step like bullets; they hole any ship but their own (player: the shield
## takes it if up). Spent ones drop to the ground as tiny debris.
func _move_shrapnel(delta: float) -> void:
	var bodies := get_tree().get_nodes_in_group("bodies")
	for f in shrapnel:
		f.t += delta
		f.vel *= maxf(0.0, 1.0 - 1.0 * delta)
		var steps := maxi(1, ceili(f.vel.length() * delta))
		var step: Vector2 = f.vel * delta / steps
		var near := _in_reach(bodies, f.pos, steps)
		for s in steps:
			f.pos += step
			for b in near:
				if b.get_instance_id() == f.src or b.is_queued_for_deletion():
					continue
				if b.shield_covers(f.pos):
					b.shield_hit(f.pos, f.get("shield", 6.0))
					f.t = INF
				elif b.hit(b.to_local(f.pos), f.crater):
					_hit_fx(f.pos, f.vel.normalized(), Color(1.0, 0.6, 0.2), f.color, 2)
					f.t = INF
				if f.t == INF:
					break
			if f.t == INF:
				break
		if f.t >= f.life and f.t != INF and (f.size >= 2 or rules.splash_all):  # spent: falls out of the sky
			var img := Image.create(f.size, f.size, false, Image.FORMAT_RGBA8)
			img.fill(f.color)
			_on_debris(img, f.pos, f.vel * 0.3, randf() * TAU)
	shrapnel = shrapnel.filter(func(f): return f.t < f.life and _on_screen(f.pos))


## Something hits the ground: splash on water, sand cloud on sand, fire and dirt elsewhere.
## k: 1 = a whole stalled ship; debris passes less (by chunk size), so small bits make small hits.
## tex / rot / tex_scale: what fell, left lying burnt in the crater (sinks in water).
## Where the ground is too far down or there is none, the stage decides instead (_far_end).
func _on_crash(p: Vector2, k := 1.0, tex: Texture2D = null, rot := 0.0, tex_scale := 0.3) -> void:
	if rules.falls != "ground":
		_far_end(p, k)
		return
	var kind := terrain.kind(p - ground.position, scroll)
	var specks := PackedVector2Array()  # scattered wreckage / dirt around the site
	for i in 4 + int(14 * k):
		specks.append(Vector2.from_angle(randf() * TAU) * 16.0 * k * randf_range(1.0, 1.9))
	_hit_buildings(p, 18.0 * k)
	var b := SEA_SPLASH if rules.splash_all else 1.0  # low over the sea a splash looks bigger
	var z := k * b
	if kind == "water" and k < 0.12:  # a bit of debris: a little splash, no slick
		rings.append({"pos": p, "r": 2.0 * b, "grow": 26.0 * b, "t": 0.0, "life": 0.6, "color": Color(0.8, 0.93, 1.0, 0.7)})
		for i in 4 + int(2 * b):
			_spark(p, Vector2.from_angle(randf() * TAU) * randf_range(20, 60) * b, randf_range(0.2, 0.4), Color(0.85, 0.95, 1.0), 1.0, 3.0, 0.0, false)
		return
	scars.append({"x": p.x, "gy": p.y - floorf(scroll), "r": 18.0 * k, "kind": kind, "t": 0.0,
		"tex": null if kind == "water" else tex, "rot": rot, "scale": tex_scale, "specks": specks,
		"pit": _blob(14, 0.7, 1.3, true), "rim": _blob(20, 1.25, 1.95, false),
		"smoke": SMOKE_TIME if k >= 0.5 and kind != "water" else 0.0})
	if scars.size() > MAX_SCARS:
		scars.pop_front()
	shake = minf(shake + 2.5 * k * k, 6.0)
	var n := func(count: float) -> int: return 2 + int(count * k)
	Sfx.play("splash" if kind == "water" else "thud", p, linear_to_db(clampf(k, 0.25, 1.0)))
	if kind == "water":
		rings.append({"pos": p, "r": 8.0 * z, "grow": 80.0 * z, "t": 0.0, "life": 1.0, "color": Color(0.85, 0.95, 1.0, 0.9)})
		rings.append({"pos": p, "r": 4.0 * z, "grow": 40.0 * z, "t": 0.0, "life": 1.6, "color": Color(0.55, 0.8, 0.9, 0.7)})
		if k >= 0.5 and rules.splash_all:  # a wreck at sea: a broken foam ring and irregular bursts
			rings.append({"pos": p, "r": 12.0 * z, "grow": 55.0 * z, "t": 0.0, "life": 1.4, "color": Color(0.92, 0.97, 1.0, 0.8),
				"broken": randf() * TAU})
			for i in 7:
				var at := p + Vector2.from_angle(randf() * TAU) * randf_range(6.0, 16.0) * z
				for j in 6:
					_spark(at + _rnd(3.0 * z), _rnd(25.0 * z), randf_range(0.8, 1.6), Color(0.95, 0.98, 1.0, 0.6),
						1.5 + z, 2.0, 6.0 * z, false)
		for i in n.call(60 * b):  # droplets thrown out
			var v := Vector2.from_angle(randf() * TAU) * randf_range(40, 200) * (0.4 + 0.6 * z)
			_spark(p + _rnd(4.0 * z), v, randf_range(0.4, 0.9), Color(0.8, 0.93, 1.0), 1.0, 2.5, 0.0, false)
		for i in n.call(16 * b):  # spray and foam hanging over the spot
			_spark(p + _rnd(10.0 * z), _rnd(20.0 * z), randf_range(1.0, 1.8), Color(0.9, 0.97, 1.0, 0.55),
				1.0 + z, 2.0, 9.0 * z, false)
		return
	if k >= 0.5:  # big wrecks burn; small chunks just thud
		_explosion(p, (14.0 if kind == "land" else 10.0) * k)
	var dirt := Color(0.82, 0.7, 0.47) if kind == "sand" else Color(0.32, 0.26, 0.18)
	for i in n.call(14):  # clods
		_spark(p + _rnd(5.0 * k), Vector2.from_angle(randf() * TAU) * randf_range(50, 130) * (0.4 + 0.6 * k),
			randf_range(0.3, 0.7), dirt.darkened(randf() * 0.3), 1.0, 3.0, 0.0, false)
	if kind == "sand":
		rings.append({"pos": p, "r": 8.0 * k, "grow": 40.0 * k, "t": 0.0, "life": 1.1, "color": Color(dirt, 0.6)})
		for i in n.call(26):  # rolling dust cloud
			var v := Vector2.from_angle(randf() * TAU) * randf_range(15, 70) * k
			_spark(p + _rnd(6.0 * k), v, randf_range(1.2, 2.4), Color(dirt.lightened(randf() * 0.15), 0.45),
				randf_range(2.0, 4.0) * k + 1.0, 1.2, randf_range(6.0, 12.0) * k, false)
	elif k < 0.5:  # puff of smoke and earth
		for i in n.call(6):
			_spark(p + _rnd(3.0), _rnd(15.0), randf_range(0.6, 1.1), Color(0.3, 0.28, 0.25, 0.5), 1.5, 1.5, 6.0 * k, false)


## What is left of a fall where the ground doesn't matter. "far" (clouds): far below, hazed, a tiny pale
## puff and nothing that lasts; "burn": it has burnt up on the way, a last few embers; "drift" (space):
## a wreck that drifted on blows up where it is, without smoke or fire.
func _far_end(p: Vector2, k: float) -> void:
	match rules.falls:
		"far":
			for i in 2 + int(6 * k):
				_spark(p + _rnd(2.0 * k + 1.0), _rnd(6.0), randf_range(0.6, 1.2), Color(0.78, 0.8, 0.84, 0.35), 1.0, 1.0, 2.0 * k, false)
			if k >= 0.5:
				Sfx.play("thud", p, -16.0)
		"burn":
			for i in 3 + int(10 * k):
				_spark(p + _rnd(4.0 * k), _rnd(40.0 * k + 10.0), randf_range(0.2, 0.5), Color(1.0, randf_range(0.45, 0.75), 0.2), 1.0, 2.0)
		"drift":
			if k >= 0.5:
				_explosion(p, 16.0 * k)


## Glowing streaks behind whatever burns up as it falls (stages where `falls` is "burn").
func _burn_streaks() -> void:
	if rules.falls != "burn":
		return
	for d in get_tree().get_nodes_in_group("debris"):
		var k: float = d.fallen()
		if k > 0.15 and k < 0.9 and randf() < 0.7:
			_spark(d.position + _rnd(d.size * 0.2), Vector2(0, -randf_range(60, 120)) * d.scale.x, randf_range(0.1, 0.25),
				Color(1.0, randf_range(0.5, 0.8), 0.25), 1.0, 0.0)
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.falling and e.fallen() > 0.1:
			for i in 3:
				_spark(e.position + _rnd(e.W * 0.25 * e.scale.x), Vector2(0, -randf_range(80, 160)), randf_range(0.1, 0.3),
					Color(1.0, randf_range(0.45, 0.8), 0.2), 1.0, 0.0)


## Unit outline of n points with radii in lo..hi: smooth = lumpy crater wall, else spiky ejecta rays.
## Stretched up to 1.4x along a random direction so no two crash sites look alike.
func _blob(n: int, lo: float, hi: float, smooth: bool) -> PackedVector2Array:
	var r := []
	for i in n:
		r.append(randf_range(lo, hi))
	var stretch := randf_range(1.0, 1.4)
	var ang := randf() * TAU
	var out := PackedVector2Array()
	for i in n:
		var ri: float = (r[i - 1] + 2.0 * r[i] + r[(i + 1) % n]) / 4.0 if smooth else r[i]
		var v := Vector2.from_angle(i * TAU / n) * ri
		v.x *= stretch
		out.append(v.rotated(ang))
	return out


## A unit outline placed at p, scaled by s.
func _place(shape: PackedVector2Array, p: Vector2, s: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	for v in shape:
		out.append(p + v * s)
	return out


## Damaged spots on every ship trail smoke into the air stream; badly hit ones throw embers. As much as
## the stage's `smoke` and `fire` allow: thin air makes little smoke, space none.
func _smoke_trails(delta: float) -> void:
	if rules.smoke <= 0.0:
		return
	for b in get_tree().get_nodes_in_group("bodies"):
		if b.is_queued_for_deletion():
			continue
		for i in b.smoke.size():
			var heat: float = minf(b.smoke_heat[i], 10.0)
			if randf() >= delta * (3.0 + 2.5 * heat) * rules.smoke:
				continue
			var at: Vector2 = b.to_global(b.smoke[i] + Vector2(0.5, 0.5) - Vector2(b.W, b.H) / 2.0)
			var g := randf_range(0.16, 0.3) if heat > 6.0 else randf_range(0.55, 0.72)  # light wisps, then black
			_spark(at, Vector2(randf_range(-6, 6), _air() * randf_range(0.8, 1.1)), randf_range(0.9, 1.5),
				Color(g, g, g * 0.95, 0.95), 2.0, 0.0, 2.0 + 0.3 * heat, false)
			if heat >= 5.0 and randf() < 0.3 and rules.fire:
				_spark(at, Vector2(randf_range(-20, 20), _air() * 1.3), randf_range(0.15, 0.35),
					Color(1.0, randf_range(0.4, 0.7), 0.15), 1.0, 1.0)


## A ring running outward and sparks rushing in: a well opening or closing.
func _implode(p: Vector2, col: Color) -> void:
	rings.append({"pos": p, "r": 8.0, "grow": 220.0, "t": 0.0, "life": 0.35, "color": Color(col.lightened(0.4), 0.9)})
	for i in 26:
		var d := Vector2.from_angle(randf() * TAU) * randf_range(30.0, 80.0)
		_spark(p + d, -d * 3.0 + d.orthogonal() * 2.0, 0.3, col.lightened(randf() * 0.6), 1.0, 0.0)


func _flame(pos: Vector2, vel: Vector2, life: float, size: float) -> void:
	if flames.size() < MAX_FLAMES:
		flames.append({"pos": pos, "vel": vel, "t": 0.0, "life": life, "size": size})


## Feeds and moves the fire: the jet while the flamer is on, a tail on every napalm blob, flames licking
## off burning hull. The jet splashes off ships and shields and ends in wisps of smoke.
func _move_flames(delta: float) -> void:
	var enemies := get_tree().get_nodes_in_group("enemies").filter(func(e): return not e.intangible)
	var w := _slot_weapon(slots[PRIMARY])
	if w.has("flame") and slots[PRIMARY].cooldown > 0.0 and _alive() and not player.gun_positions().is_empty():
		var from: Vector2 = player.gun_positions()[0]
		var reach := minf(w.range, 200.0)
		for i in int(JET * delta + randf()):
			var life := randf_range(0.3, 0.5)
			var a: float = player.rotation + randfn(0.0, 0.08 + w.spread * 0.4)
			var vel := Vector2.UP.rotated(a) * reach / life * randf_range(0.6, 1.05)
			_flame(from + vel * delta * randf(), vel, life, randf_range(3.0, 6.0) * (1.0 + w.spread))
	for b in bullets:
		if b.w.get("flame_r", 0) > 4:
			for i in 4:
				_flame(b.pos + _rnd(4.0), b.vel * 0.35 + _rnd(35.0), randf_range(0.15, 0.4), randf_range(4.0, 7.0))
	for e in get_tree().get_nodes_in_group("bodies"):
		if e.fire.is_empty() or not rules.fire:
			continue
		var burning: Array = e.fire.keys()
		for k in clampi(burning.size() / 25, 1, 7):
			var i: int = burning.pick_random()
			var at: Vector2 = e.to_global(Vector2(i % e.W, i / e.W) + Vector2(0.5, 0.5) - Vector2(e.W, e.H) / 2.0)
			_flame(at, Vector2(randf_range(-14, 14), randf_range(0.3, 1.0) * _air()), randf_range(0.2, 0.5), randf_range(2.0, 5.0))
	for f in flames:
		f.t += delta
		f.pos += f.vel * delta
		f.vel *= maxf(0.0, 1.0 - 1.2 * delta)
		if f.vel.length_squared() > 10000.0:  # only the jet is this fast
			for e in enemies:
				if f.pos.distance_squared_to(e.position) < e.W * e.W + e.H * e.H \
						and (e.shield_covers(f.pos) or e.part_at(e.to_local(f.pos)) >= 0):
					f.vel = f.vel.rotated(randf_range(1.2, 2.2) * (1 if randf() < 0.5 else -1)) * 0.25
					break
		if f.t >= f.life and randf() < 0.07 * rules.smoke:
			_spark(f.pos, Vector2(0, _air() * 0.4) + _rnd(8.0), randf_range(0.4, 0.8), Color(0.2, 0.18, 0.17, 0.3),
				2.0, 0.5, 7.0, false)
	flames = flames.filter(func(f): return f.t < f.life)


## Hands the shader what bends the picture now; with nothing there the whole pass is off.
func _update_distort() -> void:
	var holes := PackedVector4Array()
	for g in wells:
		holes.append(Vector4(g.pos.x, g.pos.y, g.w.reach * WELL_LOOK * _well_open(g), 1.0))
	for b in bullets:
		if b.w.has("well"):
			holes.append(Vector4(b.pos.x, b.pos.y, ORB_LOOK, 0.8))
	var lines := PackedVector4Array()
	var ks := PackedFloat32Array()
	for r in rails:
		lines.append(Vector4(r.a.x, r.a.y, r.b.pos.x, r.b.pos.y))
		ks.append(1.0 - r.t / RAIL_TIME)
	var waves := PackedVector4Array()
	for g in novas:
		waves.append(Vector4(g.pos.x, g.pos.y, _nova_r(g), 1.0 - g.t / NOVA_TIME))
	distort.visible = not holes.is_empty() or not lines.is_empty() or not waves.is_empty()
	if distort.visible:  # the shader's arrays are 4, 6 and 4 long; the rest is zero = unused
		waves.resize(4)
		distort.material.set_shader_parameter("waves", waves)
		holes.resize(4)
		lines.resize(6)
		ks.resize(6)
		distort.material.set_shader_parameter("wells", holes)
		distort.material.set_shader_parameter("rails", lines)
		distort.material.set_shader_parameter("rail_k", ks)
		distort.material.set_shader_parameter("time", time)


## The dark the Black Sun makes, and what is seen in it: the lamp of the ship, crates, blasts and bursts.
func _update_gloom() -> void:
	var g := {}
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e.gloom.is_empty() and not e.is_queued_for_deletion():
			g = e.gloom
	gloom.visible = not g.is_empty() and g.k > 0.0
	if not gloom.visible:
		return
	var lamps := PackedVector3Array()
	if _alive():
		lamps.append(Vector3(player.position.x, player.position.y - 10.0, 105.0))
	for b in blasts:
		lamps.append(Vector3(b[0].x, b[0].y, b[1] * 5.0 * (1.0 - b[2] / 0.35) + 1.0))
	for c in pickups:
		lamps.append(Vector3(c.pos.x, c.pos.y, 40.0))
	for b in bombs:
		lamps.append(Vector3(b.pos.x, b.pos.y, b.r * 1.5))
	lamps.resize(16)
	var m: ShaderMaterial = gloom.material
	m.set_shader_parameter("dark", g.k)
	m.set_shader_parameter("sun", g.from)
	m.set_shader_parameter("turned", g.turned)
	m.set_shader_parameter("holes", g.holes)
	m.set_shader_parameter("lamps", lamps)


## 0 to 1: a well opens and closes over a quarter second.
func _well_open(g: Dictionary) -> float:
	return clampf(minf(g.t, g.w.well - g.t) * 4.0, 0.0, 1.0)


func _update_fx(delta: float) -> void:
	_move_flames(delta)
	_burn_streaks()
	for r in rails:
		r.t += delta
	rails = rails.filter(func(r): return r.t < RAIL_TIME)
	_update_distort()
	_update_gloom()
	_smoke_trails(delta)
	for g in rings:
		g.t += delta
	rings = rings.filter(func(g): return g.t < g.life)
	var sy := floorf(scroll)
	for c in scars:
		c.t += delta
		if c.t < c.smoke and randf() < delta * 14.0:  # smoke column drifting off with the wind
			var at := Vector2(c.x, c.gy + sy) + _rnd(c.r * 0.3)
			var fade: float = 1.0 - c.t / c.smoke
			_spark(at, Vector2(7.0, rules.scroll) + _rnd(4.0), randf_range(1.8, 3.0), Color(0.18, 0.17, 0.16, 0.4 * fade),
				2.0, 0.0, 7.0, false)
			if randf() < 0.4 * fade:
				_spark(at, Vector2(0, rules.scroll) + _rnd(10.0), randf_range(0.2, 0.5), Color(1.0, 0.55, 0.15), 1.0, 1.0)
	for g in trenches:
		g.t += delta
		for p in g.pts:
			if not p[1] and g.t < TRENCH_HOT and randf() < delta * 1.5:
				_spark(_screen(p[0]) + _rnd(g.half * 0.5), Vector2(7.0, rules.scroll) + _rnd(5.0), randf_range(0.8, 1.6), Color(0.16, 0.14, 0.13, 0.35), 2.0, 0.0, 6.0, false)
	trenches = trenches.filter(func(g): return g.pts.any(func(p): return _screen(p[0]).y < VIEW.y + 30.0))
	scars = scars.filter(func(c): return c.gy + sy < VIEW.y + 60 and (c.kind != "water" or c.t < SLICK_TIME))
	if rules.buildings:
		_grow_buildings()
	for b in buildings:
		if b.ruin:
			b.t += delta
			if b.t < SMOKE_TIME * 1.5 and randf() < delta * 10.0:  # burning ruin
				var at := _screen(b.w) + _rnd(b.size.x * 0.3)
				_spark(at, Vector2(6.0, rules.scroll) + _rnd(4.0), randf_range(1.5, 2.6), Color(0.2, 0.19, 0.18, 0.45),
					2.0, 0.0, 6.0, false)
	buildings = buildings.filter(func(b): return _screen(b.w).y < VIEW.y + 40)
	for q in particles:
		q.t += delta
		q.pos += q.vel * delta
		q.vel *= maxf(0.0, 1.0 - q.drag * delta)
	particles = particles.filter(func(q): return q.t < q.life)
	for m in muzzles:
		m[2] += delta
	muzzles = muzzles.filter(func(m): return m[2] < MUZZLE_TIME)
	shake = move_toward(shake, 0.0, delta * 25.0)
	cam.offset = _rnd(shake).round()


func _draw_particle(c: CanvasItem, q: Dictionary) -> void:
	var k: float = q.t / q.life
	var col: Color = q.color
	col.a *= 1.0 - k
	var size: float = q.size + q.grow * q.t
	if q.glow and q.vel.length() > 50.0:  # fast sparks streak
		c.draw_line(q.pos - q.vel * 0.035, q.pos, col, 1.0)
	elif size <= 1.5:
		c.draw_rect(Rect2(q.pos.floor(), Vector2.ONE), col)
	else:
		c.draw_circle(q.pos.floor(), size, col)


## Additive layer: everything that glows.
func _draw_fx() -> void:
	for b in bullets:
		var w: Dictionary = b.w
		var head: Vector2 = b.pos.floor() + Vector2(0.5, 0.5)
		if w.has("blast"):  # rocket exhaust flame
			var back: Vector2 = head - b.vel.normalized() * 4.0
			fx.draw_circle(back, randf_range(1.5, 3.0), Color(1.0, 0.55, 0.15, 0.8))
			fx.draw_circle(back, 6.0, Color(1.0, 0.4, 0.1, 0.15))
			continue
		if w.has("well"):
			Fx.well(fx, b.pos, ORB_LOOK, 1.0, w.color, time)
			continue
		if w.has("flame") or w.has("charge"):  # drawn as flames and rails
			continue
		var tail: Vector2 = head - b.vel * 0.03  # tracer length scales with speed
		fx.draw_line(tail, head, Color(w.color, 0.22), 4.0)
		fx.draw_line(tail.lerp(head, 0.3), head, Color(w.color, 0.9), 2.0)
		fx.draw_line(tail.lerp(head, 0.75), head, Color.WHITE, 1.0)
		fx.draw_circle(head, 2.5, Color(w.color, 0.35))
	for b in enemy_bullets:
		Fx.enemy_shot_glow(fx, b.pos.floor() + Vector2(0.5, 0.5), b.vel, ENEMY_SHOT.color)
	if laser_on:
		var c: Color = WEAPONS.Laser.color
		var a := laser_from
		var z := laser_end
		var path := PackedVector2Array([a, z] if laser_via == Vector2.INF else [a, laser_via, z])
		fx.draw_polyline(path, Color(c, randf_range(0.08, 0.16)), 8.0 + laser_width)
		fx.draw_polyline(path, Color(c, 0.45), 2.0 + laser_width)
		fx.draw_polyline(path, Color(1, 1, 1, 0.9), laser_width)
		for q in laser_cuts:
			fx.draw_line(z, q, Color(c, 0.45), 3.0)
			fx.draw_line(z, q, Color(1, 1, 1, 0.9), 1.0)
		fx.draw_circle(a, randf_range(2.5, 4.0), Color(c, 0.7))
		if laser_hit:
			fx.draw_circle(z, randf_range(3.0, 6.0), Color(c, 0.5))
			fx.draw_circle(z, 2.0, Color.WHITE)
	Fx.flames(fx, flames)
	for r in rails:
		Fx.rail(fx, r.a, r.b.pos, r.t / RAIL_TIME, WEAPONS.Railgun.color)
	for i in arcs.size():  # a new shape 20 times a second
		Fx.bolt(fx, arcs[i][0], arcs[i][1], WEAPONS.Arc.color, int(time * 20.0) * 31 + i)
	for g in wells:
		Fx.well(fx, g.pos, g.w.reach * WELL_LOOK, _well_open(g), g.w.color, time, g.w.get("mirror", 0.0), g.eaten)
	for m in mines:
		Fx.mine_light(fx, m.pos, m.w.color, time, m.t <= 0.0, m.ship != null)
	for g in novas:
		Fx.nova(fx, g.pos, g.t * NOVA_SPEED, g.w.reach, g.t / NOVA_TIME, g.w.color, g.w.has("reflect"))
	for d in drones:
		Fx.drone_glow(fx, d.pos, WEAPONS.Drones.color, time)
	for s in slots:
		if s.get("charge", 0.0) > 0.0 and _alive() and not player.gun_positions().is_empty():
			Fx.charge(fx, player.gun_positions()[0], s.charge, WEAPONS[s.weapon].color, time)
	if _alive():
		if _on("POINTER") and not player.gun_positions().is_empty():
			var from: Vector2 = player.gun_positions()[0]
			var aim := _aim_end(from, Vector2.UP.rotated(player.rotation))
			fx.draw_line(from, aim[0], Color(POWERS.POINTER.color, 0.6), 1.0)
			if aim[1]:
				fx.draw_circle(aim[0], 2.5, POWERS.POINTER.color)
		if _on("INVULNERABLE") or player.ramming:
			fx.draw_circle(player.position, 42.0, Color(UI.YELLOW, 0.1))
			fx.draw_arc(player.position, 42.0, 0, TAU, 40, Color(UI.YELLOW, 0.8), 2.0)
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e.links.is_empty():
			var from: Vector2 = e.emitter_pos()
			Fx.links(fx, from, e.links.filter(func(l): return is_instance_valid(l)).map(func(l): return _edge(l, from)), e.LINK_COLOR, time)
		if e.charge > 0.0 and not e.intangible:
			for q in e.charge_points():
				Fx.warm_up(fx, q, e.charge, ENEMY_SHOT.color)
		if e.refit and not e.intangible and e.gun_at(e.refit_gun).is_finite():
			Fx.refit(fx, e.gun_at(e.refit_gun), e.REFITS[e.refit], e.charge, time)
		if not e.lane.is_empty():
			Fx.lane(fx, e.lane[0], e.lane[1], e.lane_w if e.lane_w > 0.0 else e.W * 0.3, e.charge, ENEMY_SHOT.color, time)
		if not e.path.is_empty():
			Fx.path(fx, e.path, e.charge, ENEMY_SHOT.color, time)
		if not e.wire.is_empty():
			Fx.wire(fx, e.wire[0], e.wire[1], e.live, e.charge, WIRE.color, time)
		if e.lode > 0.0:
			Fx.lode(fx, e.position, LURE_R, e.lode, Color("b55cff"), time)
		if not e.glare.is_empty():
			Fx.glare(fx, e.glare, GLARE.color, time)
		for b in [e.beam] + e.beams:
			if b.has("end"):
				if b.on and b.has("bolt"):
					for i in 2:
						Fx.bolt(fx, b.from, b.end, b.color, int(time * 18.0) * 31 + i + int(b.from.x))
				else:
					Fx.maw_beam(fx, b.from, b.end, b.on, b.get("charge", e.charge), b.get("color", BEAM.color), time, b.get("power", 1.0))
		if not e.intangible and not e.veiled:
			for p in e.skeleton.size():
				if e.explosive[p] > 0:  # a tank that hasn't blown yet
					Fx.tank(fx, e.to_global(e.centroid[p] - Vector2(e.W, e.H) / 2.0), sqrt(e.total[p] / PI), time)
		if e.diving:  # closing brackets: this one is coming for you
			for i in 4:
				fx.draw_arc(e.position, 62.0, time * 4.0 + i * PI / 2, time * 4.0 + i * PI / 2 + 0.8, 10, Color(1.0, 0.3, 0.35, 0.9), 2.0)
	for b in bombs:
		Fx.bomb_mark(fx, b.pos, b.r, b.t / b.life, ENEMY_SHOT.color)
		if b.has("from"):
			Fx.shell(fx, b.from, b.pos, b.t / b.life, Enemy.REFITS.MORTAR)
	for f in flying:
		if f.has("spine") and is_instance_valid(f.d):
			Fx.spine(fx, f.d.position, f.d.vel.normalized(), f.d.size * 0.5)
	if _alive():
		for q in player.exhausts():
			Fx.exhaust(fx, q[0], Vector2.DOWN.rotated(player.rotation), q[1], time)
	for m in muzzles:
		var k: float = m[2] / MUZZLE_TIME
		var col: Color = (m[3] as Color).lightened(0.5)
		col.a = 1.0 - k
		var d: Vector2 = m[1]
		var s: float = m[4] * (1.0 - 0.5 * k)
		fx.draw_line(m[0], m[0] + d * s * 1.8, col, 2.0)  # long spike forward
		fx.draw_line(m[0] - d.orthogonal() * s * 0.7, m[0] + d.orthogonal() * s * 0.7, col, 1.0)
		fx.draw_circle(m[0], s * 0.6, Color(col, col.a * 0.7))
		fx.draw_circle(m[0], s * 1.4, Color(col, col.a * 0.2))
	for q in particles:
		if q.glow:
			_draw_particle(fx, q)
	for f in shrapnel:  # red-hot streak behind each fragment
		var heat: float = 1.0 - f.t / f.life
		fx.draw_line(f.pos, f.pos - f.vel * 0.04, Color(1.0, 0.5, 0.15, 0.7 * heat), 2.0)
	for c in pickups:  # pulsing glow so crates stand out on any ground
		var k := 0.5 + 0.5 * sin(time * 6.0)
		var col := _crate_color(c)
		fx.draw_circle(c.pos.floor(), 17.0 + 3.0 * k, Color(col, 0.1 + 0.1 * k))
		var part: float = minf(c.left / SWAP_TIME, 1.0)  # a swapped-out weapon's ring runs down
		fx.draw_arc(c.pos.floor(), 20.0, -PI / 2, -PI / 2 + TAU * part, 32, Color(col, 0.6), 1.0)
	for b in blasts:
		var k: float = b[2] / 0.35
		var r: float = b[1]
		fx.draw_circle(b[0], r * (0.5 + 0.5 * k), Color(1.0, 0.7 - 0.4 * k, 0.25, 0.8 * (1.0 - k)))
		fx.draw_circle(b[0], r * 0.5 * (1.0 - k), Color(1, 1, 0.9, 1.0 - k))  # white-hot core
		fx.draw_arc(b[0], r * (0.8 + 2.2 * k), 0, TAU, 32, Color(1.0, 0.8, 0.5, 0.5 * (1.0 - k)), 1.0)


## World ground pixel -> screen (the ground rect sits at ground.position and scrolls down).
func _screen(w: Vector2) -> Vector2:
	return w + ground.position + Vector2(0, floorf(scroll))


## Fills building cells down from the top of the screen as new ground scrolls in. Each candidate
## cell asks terrain.site() (CPU copy of the shader) whether a building fits beside a road there.
func _grow_buildings() -> void:
	var top := -40.0 - ground.position.y - floorf(scroll)  # world y just above the screen
	if buildings.is_empty() and _gen_row == 0:
		_gen_row = int(ceil((VIEW.y + 40.0 - ground.position.y - floorf(scroll)) / CELL))
	while _gen_row * CELL > top:
		_gen_row -= 1
		for cx in int(ground.size.x / CELL) + 1:
			if randf() < 0.45:
				continue
			var w := Vector2(cx * CELL, _gen_row * CELL) + Vector2(randf_range(3, CELL - 3), randf_range(3, CELL - 3)).floor()
			var style := terrain.site(w) - 1
			if style < 0:
				continue
			var size: Vector2 = [Vector2(randi_range(7, 10), randi_range(6, 8)), Vector2(randi_range(10, 15), randi_range(8, 11)),
				Vector2.ONE * randi_range(6, 8), Vector2(randi_range(7, 11), randi_range(7, 11)), Vector2.ONE * randi_range(7, 9)][style]
			if randf() < 0.5:
				size = Vector2(size.y, size.x)
			var roof: Color = (ALIEN_ROOFS if style >= 3 else ROOFS).pick_random()
			buildings.append({"w": w, "size": size, "style": style, "roof": roof, "ruin": false, "t": 0.0})


## A crash of radius r at screen point p flattens every building it touches: each one blows up.
func _hit_buildings(p: Vector2, r: float) -> void:
	for b in buildings:
		if b.ruin:
			continue
		var at := _screen(b.w)
		if at.distance_to(p) > r + b.size.length() * 0.5:
			continue
		b.ruin = true
		var s: float = b.size.length()
		_explosion(at, 5.0 + s * 0.5)
		for i in int(6 + s):  # roof tiles and bricks flying
			_spark(at + _rnd(s * 0.3), Vector2.from_angle(randf() * TAU) * randf_range(30, 120), randf_range(0.4, 0.9),
				(b.roof as Color).darkened(randf() * 0.4), 1.0, 3.0, 0.0, false)


## Buildings, top-down pixel art lit from the top-left like the ground (dimmed to sit in it):
## pitched roofs (light and dark halves along the ridge), flat roofs with a vent, round tanks; in the
## alien city, slate-violet towers with a long cast shadow and domes with a beacon.
## Ruins: a scorched heap of rubble with a few roof chunks.
func _draw_buildings() -> void:
	const DIM := 0.75
	for b in buildings:
		var at := _screen(b.w).floor()
		var sz: Vector2 = b.size
		var r := Rect2(at - (sz / 2.0).floor(), sz)
		var roof: Color = b.roof
		if b.ruin:
			scar_layer.draw_rect(r.grow(2), Color(0.06, 0.05, 0.04, 0.75))
			for i in 7:
				var q := r.position + Vector2((i * 37) % int(sz.x), (i * 23) % int(sz.y))
				scar_layer.draw_rect(Rect2(q, Vector2(2, 1 + i % 2)), (roof * DIM).darkened(0.2 + 0.1 * (i % 3)))
			continue
		scar_layer.draw_rect(Rect2(r.position + Vector2(2, 2), sz), Color(0, 0, 0, 0.35))  # shadow
		match b.style:
			0:  # house: ridge along the long side
				scar_layer.draw_rect(r, (roof * 0.55) * DIM)
				var inner := r.grow(-1)
				if sz.x >= sz.y:
					var half := floorf(inner.size.y / 2.0)
					scar_layer.draw_rect(Rect2(inner.position, Vector2(inner.size.x, half)), roof.lightened(0.15) * DIM)
					scar_layer.draw_rect(Rect2(inner.position + Vector2(0, half), Vector2(inner.size.x, inner.size.y - half)), roof * 0.8 * DIM)
					scar_layer.draw_rect(Rect2(inner.position + Vector2(0, half), Vector2(inner.size.x, 1)), roof.lightened(0.35) * DIM)
				else:
					var half := floorf(inner.size.x / 2.0)
					scar_layer.draw_rect(Rect2(inner.position, Vector2(half, inner.size.y)), roof.lightened(0.15) * DIM)
					scar_layer.draw_rect(Rect2(inner.position + Vector2(half, 0), Vector2(inner.size.x - half, inner.size.y)), roof * 0.8 * DIM)
					scar_layer.draw_rect(Rect2(inner.position + Vector2(half, 0), Vector2(1, inner.size.y)), roof.lightened(0.35) * DIM)
			1:  # flat roof with a raised rim and a vent box
				var g := Color(0.55, 0.56, 0.55)
				scar_layer.draw_rect(r, g * 0.6 * DIM)
				scar_layer.draw_rect(r.grow(-1), g * 0.85 * DIM)
				scar_layer.draw_rect(Rect2(r.position, Vector2(sz.x, 1)), g * 1.15 * DIM)
				scar_layer.draw_rect(Rect2(r.position, Vector2(1, sz.y)), g * 1.1 * DIM)
				scar_layer.draw_rect(Rect2(r.position + Vector2(2, 2), Vector2(3, 2)), g * 0.5 * DIM)
			2:  # round tank
				var c := r.get_center()
				var rad := sz.x / 2.0
				scar_layer.draw_circle(c, rad, Color(0.45, 0.46, 0.44) * DIM)
				scar_layer.draw_circle(c, rad - 1.0, Color(0.68, 0.68, 0.64) * DIM)
				scar_layer.draw_circle(c - Vector2(1, 1), rad * 0.4, Color(0.85, 0.85, 0.8) * DIM)
			3:  # alien tower: tall, so its shadow is long; a lit rim and a lighter top tier
				scar_layer.draw_rect(Rect2(r.position + Vector2(3, 4), sz), Color(0, 0, 0, 0.35))
				scar_layer.draw_rect(r, roof * 0.6 * DIM)
				scar_layer.draw_rect(r.grow(-1), roof * DIM)
				scar_layer.draw_rect(Rect2(r.position, Vector2(sz.x, 1)), roof.lightened(0.3) * DIM)
				scar_layer.draw_rect(Rect2(r.position, Vector2(1, sz.y)), roof.lightened(0.2) * DIM)
				scar_layer.draw_rect(Rect2(r.position + Vector2(2, 2), (sz / 2.0).floor()), roof.lightened(0.15) * DIM)
			4:  # alien dome with a blinking beacon
				var c := r.get_center()
				var rad := sz.x / 2.0
				scar_layer.draw_circle(c, rad, roof * 0.6 * DIM)
				scar_layer.draw_circle(c, rad - 1.0, roof * DIM)
				scar_layer.draw_circle(c - Vector2(1, 1), rad * 0.45, roof.lightened(0.25) * DIM)
				if fmod(time + b.w.x * 0.01, 1.2) < 0.6:
					scar_layer.draw_rect(Rect2(c.floor(), Vector2.ONE), Color(0.95, 0.45, 0.6))


## What the Sunder's slugs tore up: a dark furrow with thrown-out earth, embers in it that cool.
func _draw_trenches() -> void:
	for g in trenches:
		var hot: float = clampf(1.0 - g.t / TRENCH_HOT, 0.0, 1.0)
		for layer in 3:
			for p in g.pts:
				if p[1]:
					continue
				var at := _screen(p[0]).floor()
				var w: float = g.half * p[2]
				var side: Vector2 = g.side
				match layer:
					0: scar_layer.draw_line(at - side * (w + 5.0), at + side * (w + 5.0), Color(0.2, 0.15, 0.1, 0.6), 14.0)
					1: scar_layer.draw_line(at - side * w * 0.75, at + side * w * 0.75, Color(0.07, 0.05, 0.05, 0.95), 14.0)
					2:
						for i in 4:
							var q := at + side * w * 0.6 * sin(p[0].y * 1.7 + i * 2.1) + Vector2(0, i * 3 - 5)
							var c := Color(0.5, 0.12, 0.03).lerp(Color(1.0, 0.6, 0.15), hot * absf(sin(g.t * 3.0 + p[0].y + i)))
							scar_layer.draw_rect(Rect2(q.floor(), Vector2(3, 2)), Color(c, 0.25 + 0.75 * hot))


## Crash sites, drawn on the ground layer so they scroll away with it.
func _draw_scars() -> void:
	_draw_trenches()
	_draw_buildings()
	var sy := floorf(scroll)
	for c in scars:
		var p := Vector2(c.x, c.gy + sy).floor()
		var r: float = c.r
		if c.kind == "water":  # oil slick with a sheen and floating bits
			var a: float = 1.0 - c.t / SLICK_TIME
			scar_layer.draw_colored_polygon(_place(c.pit, p, r * 1.4 + c.t * 0.8), Color(0.04, 0.06, 0.09, 0.35 * a))
			scar_layer.draw_colored_polygon(_place(c.pit, p + Vector2(r * 0.3, -r * 0.2), r * 0.7 + c.t * 0.5),
				Color(0.35, 0.25, 0.45, 0.16 * a))
			for q in c.specks:
				scar_layer.draw_rect(Rect2((p + q * 0.7).floor(), Vector2.ONE), Color(0.15, 0.15, 0.17, a))
			continue
		var ejecta := Color(0.85, 0.75, 0.52, 0.35) if c.kind == "sand" else Color(0.2, 0.16, 0.1, 0.45)
		scar_layer.draw_colored_polygon(_place(c.rim, p, r), ejecta)  # thrown-out earth, ragged rays
		var wall := _place(c.pit, p, r)
		scar_layer.draw_colored_polygon(wall, Color(0.07, 0.06, 0.05, 0.7))
		scar_layer.draw_colored_polygon(_place(c.pit, p + Vector2(r, r) * 0.08, r * 0.55), Color(0.02, 0.02, 0.02, 0.8))
		wall.append(wall[0])
		scar_layer.draw_polyline(_place(wall, Vector2(-1, -1), 1.0), Color(ejecta.lightened(0.25), 0.5), 1.0)  # sunlit lip
		for q in c.specks:
			scar_layer.draw_rect(Rect2((p + q).floor(), Vector2.ONE), Color(0.05, 0.05, 0.05, 0.8))
		if c.tex:  # the burnt wreck itself
			scar_layer.draw_set_transform(p, c.rot, Vector2.ONE * c.scale)
			scar_layer.draw_texture(c.tex, -c.tex.get_size() / 2.0, Color(0.3, 0.27, 0.25))
			scar_layer.draw_set_transform(Vector2.ZERO)


func _draw() -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		for w in e.wakes:
			Fx.wake(self, w, ENEMY_SHOT.color, time)
	for g in rings:
		var k: float = g.t / g.life
		var col: Color = g.color
		col.a *= 1.0 - k
		var rr: float = g.r + g.grow * g.t * (1.0 - 0.5 * k)
		if g.has("broken"):  # foam ring torn into arcs
			for i in 5:
				var a0: float = g.broken + i * TAU / 5
				draw_arc(g.pos.floor(), rr, a0, a0 + TAU / 5 * 0.6, 8, col, 2.0 if k < 0.5 else 1.0)
		else:
			draw_arc(g.pos.floor(), rr, 0, TAU, 40, col, 2.0 if k < 0.5 else 1.0)
	for q in particles:
		if not q.glow:
			_draw_particle(self, q)
	for f in shrapnel:
		draw_rect(Rect2(f.pos.floor() - Vector2.ONE * floorf(f.size / 2.0), Vector2.ONE * f.size), f.color)
	for c in pickups:
		UI.crate(self, c.pos, c.weapon + c.power if c.weapon + c.power else c.kind, _crate_color(c), fmod(time, 0.5) < 0.25)
	for s in scrap:
		draw_rect(Rect2(s.pos.floor() - Vector2(2, 2), Vector2(5, 5)), UI.INK)
		draw_rect(Rect2(s.pos.floor() - Vector2(1, 1), Vector2(3, 3)), UI.YELLOW if fmod(s.left, 0.6) > 0.12 else UI.WHITE)
	for m in mines:
		Fx.mine(self, m.pos.floor())
	for d in drones:
		Fx.drone(self, d.pos, d.dir, clampf(d.cool * WEAPONS.Drones.rate, 0.0, 1.0), time)
	for b in bullets:
		if b.w.has("blast"):  # rocket body
			var d: Vector2 = b.vel.normalized()
			draw_line(b.pos - d * 4.0, b.pos, Color("8a8f98"), 2.0)
			draw_line(b.pos - d * 1.0, b.pos + d, Color("e84a3c"), 2.0)
	for b in enemy_bullets:  # last, so nothing hides them
		Fx.enemy_shot(self, b.pos.floor() + Vector2(0.5, 0.5), ENEMY_SHOT.color)


## Oldschool cockpit HUD (pixui.gd): blade frames without titles, icon gauges, an LCD kill
## counter with boss-wave progress; one weapon per slot (icon well, name, tier badge), and the
## secondary's own throttle readout (rocket rack, heat); pickup messages top centre.
const UI := preload("res://pixui.gd")
const KIND := {"Gun": "KINETIC", "Rocket": "EXPLOSIVE", "Laser": "BEAM", "Flamer": "INCENDIARY",
	"Flak": "SHRAPNEL", "Railgun": "PIERCING", "Arc": "ELECTRIC", "Gravity": "FIELD",
	"Broadside": "BALLISTIC", "Tailgun": "TURRET", "Mines": "PROXIMITY", "Nova": "SHOCKWAVE", "Drones": "WINGMEN"}


## Weapon block inside a frame's screen s: icon well on the left, tier badge on the right, name
## between them at y (relative). Returns the free strip under the name (for ammo readouts).
func _hud_weapon(s: Rect2, w: Dictionary, tier: int, y: float) -> Rect2:
	var well := Rect2(s.position + Vector2(4, 4), Vector2(34, 34))
	UI.slot(hud, well, true, w.color)
	UI.icon13(hud, well.position + Vector2(4, 4), w.name, 2)
	var badge := Rect2(s.end.x - 32, s.position.y + 4, 28, 34)
	UI.insignia(hud, badge, tier, time)
	var x := well.end.x + 6
	UI.big(hud, Vector2(x, s.position.y + y), w.name.to_upper(), UI.WHITE, 1, UI.MIST)
	return Rect2(x, s.position.y + y + 13, badge.position.x - 6 - x, s.end.y - 4 - (s.position.y + y + 13))


## A weapon's throttle as [0..1, word] for a bar; [] if it has none.
func _readout(w: Dictionary, slot: Dictionary) -> Array:
	if w.has("charge"):
		var k: float = slot.get("charge", 0.0)
		return [k, "READY" if k >= 1.0 else "CHARGE"]
	if w.has("drones"):
		return [(drones.size() + drone_t / w.rebuild) / w.drones, "%d/%d%s" % [drones.size(), w.drones, " OUT" if drones_out else ""]]
	if w.has("ammo_max"):
		return [float(ammo[w.name]) / w.ammo_max, "%d" % int(ammo[w.name])]
	return []


## False for a weapon that needs air (the Flamer) where there is none (rules.fire off: space).
func _burns(weapon: String) -> bool:
	return rules.fire or not WEAPONS[weapon].has("flame")


## The secondary can't fire and waiting a moment won't do: overheated, or out of rounds or drones.
func _spent(w: Dictionary) -> bool:
	return (w.has("heat_time") and overheated) or (w.has("ammo_max") and ammo[w.name] < 1) \
		or (w.has("drones") and drones.is_empty())


## What limits a weapon, in the strip under its name: rounds (a rack of them), heat, or whatever
## _readout says (a bar); a weapon without a limit shows its KIND.
func _hud_throttle(strip: Rect2, w: Dictionary, slot: Dictionary, blink: bool) -> void:
	if w.has("ammo_max") and w.ammo_max <= 20:
		var top: int = w.ammo_max
		var left: int = ammo[w.name]
		var n := "%02d" % maxi(left, 0)
		UI.text(hud, Vector2(strip.end.x - UI.text_width(n), strip.position.y + 6), n, UI.RED if left <= 0 and blink else UI.WHITE)
		for i in top:
			var rp := strip.position + Vector2(i * 6 % 60, 1 + i / 10 * 9)
			if i < left:
				hud.draw_rect(Rect2(rp + Vector2(1, 0), Vector2(1, 1)), UI.RED)
				hud.draw_rect(Rect2(rp + Vector2(0, 1), Vector2(3, 5)), UI.WHITE)
				hud.draw_rect(Rect2(rp + Vector2(2, 1), Vector2(1, 5)), UI.MIST)
				hud.draw_rect(Rect2(rp + Vector2(0, 6), Vector2(3, 1)), UI.STEEL)
			else:
				hud.draw_rect(Rect2(rp + Vector2(0, 1), Vector2(3, 6)), Color(UI.SLATE, 0.6))
	elif w.has("heat_time"):
		var col := UI.ORANGE if heat < 0.7 else UI.RED
		UI.icon(hud, strip.position + Vector2(0, 2), "heat", col if heat > 0.05 else UI.STEEL)
		if not overheated or blink:
			UI.gauge(hud, strip.position + Vector2(10, 1), 12, heat, col, 4, 6)
		UI.text(hud, strip.position + Vector2(78, 2), "OVERHEAT" if overheated else "%d%%" % roundi(heat * 100),
			UI.RED if overheated else UI.STEEL)
	else:
		var r := _readout(w, slot)
		if r.is_empty():
			UI.text(hud, strip.position + Vector2(0, 2), KIND[w.name], UI.STEEL)
			return
		var low: bool = w.has("ammo_max") and r[0] < 0.2
		UI.gauge(hud, strip.position + Vector2(0, 1), 10, r[0], UI.RED if low else w.color, 4, 6)
		UI.text(hud, strip.position + Vector2(58, 2), r[1], UI.MIST)


func _draw_hud() -> void:
	var alive := _alive()
	var blink := fmod(time, 0.4) < 0.2
	var sh: float = player.shield / player.SHIELD_MAX if alive else 0.0
	var hull: float = player.integrity() if alive else 0.0  # cockpit / core, whichever is closest to failing

	# top left: status
	var hc := UI.GREEN if hull > 0.5 else (UI.YELLOW if hull > 0.25 else UI.RED)
	var s := UI.frame(hud, Rect2(6, 6, 178, 70), UI.CYAN, hc if hull > 0.25 or blink else UI.SLATE)
	for row in 2:
		var y := s.position.y + 7 + row * 20
		var k := sh if row == 0 else hull
		var col := UI.CYAN if row == 0 else hc
		UI.icon(hud, Vector2(s.position.x + 4, y), "shield" if row == 0 else "hull", col)
		if row == 0 or hull > 0.25 or blink:
			UI.gauge(hud, Vector2(s.position.x + 15, y - 1), 16, k, col, 5, 6)
		var v := "%d" % roundi(k * 100)
		UI.text(hud, Vector2(s.end.x - 4 - UI.text_width(v), y), v, col)
	hud.draw_rect(Rect2(s.position.x + 4, s.position.y + 20, s.size.x - 8, 1), Color.BLACK)  # row divider
	hud.draw_rect(Rect2(s.position.x + 4, s.position.y + 21, s.size.x - 8, 1), Color(UI.STEEL, 0.35))
	for i in lives:  # and under both the lives, each heart touching the next
		UI.icon13(hud, s.position + Vector2(3 + i * 12, 39), "life")
	UI.text(hud, Vector2(s.end.x - 4 - UI.text_width(str(lives)), s.position.y + 41), str(lives),
		UI.WHITE if lives > 1 else (UI.YELLOW if lives == 1 else UI.RED))

	# below it: what runs out, power-ups and the cooldown of the dash
	var rows := []
	if alive and player.dash_cool > 0.0:
		rows.append(["DASH", 1.0 - player.dash_cool / player.DASH_WAIT, UI.MIST])
	for n in powers:
		rows.append([n, powers[n] / POWERS[n].time, POWERS[n].color])
	for i in rows.size():
		var y := 85 + i * 13
		UI.gauge(hud, Vector2(10, y - 1), 8, rows[i][1], rows[i][2], 4, 6)
		UI.text(hud, Vector2(56, y), rows[i][0], rows[i][2])

	# top right: kills, and progress toward the next boss under it
	s = UI.frame(hud, Rect2(VIEW.x - 6 - 138, 6, 138, 58), UI.YELLOW)
	UI.icon(hud, s.position + Vector2(6, 7), "skull", UI.MIST, 2)
	UI.lcd(hud, Vector2(s.end.x - 7 - UI.big_width("00000", 2), s.position.y + 5), "%05d" % kills, UI.YELLOW, 2, UI.ORANGE)
	var by := s.position.y + 29
	if boss_fight:
		UI.text(hud, Vector2(s.position.x + 6, by), "BOSS", UI.RED if blink else UI.ORANGE)
	else:
		UI.text(hud, Vector2(s.position.x + 6, by), "BOSS", UI.STEEL)  # fills up toward the boss
	UI.gauge(hud, Vector2(s.position.x + 33, by - 1), WAVES_PER_STAGE, 1.0 if boss_fight or cleared else float(waves_done) / WAVES_PER_STAGE,
		UI.RED if boss_fight else UI.ORANGE, 7, 4)

	# top centre: the boss's hull and shield while it fights
	if boss_fight and is_instance_valid(boss):
		s = UI.frame(hud, Rect2(VIEW.x / 2 - 173, 6, 346, 58), UI.RED, UI.RED if blink else UI.ORANGE)
		for row in 2:
			var y := s.position.y + 7 + row * 20
			var k: float = boss.health() if row == 0 else boss.shield / boss.shield_max
			var col: Color = UI.ORANGE if row == 0 else boss.shield_color
			UI.icon(hud, Vector2(s.position.x + 4, y), "hull" if row == 0 else "shield", col)
			UI.gauge(hud, Vector2(s.position.x + 15, y - 1), 40, k, col, 6, 6)
			var v := "%d" % roundi(k * 100)
			UI.text(hud, Vector2(s.end.x - 4 - UI.text_width(v), y), v, col)
		hud.draw_rect(Rect2(s.position.x + 4, s.position.y + 20, s.size.x - 8, 1), Color.BLACK)

	# bottom left: primary
	var w := _slot_weapon(slots[PRIMARY])
	s = UI.frame(hud, Rect2(6, VIEW.y - 6 - 58, 182, 58), w.color, UI.RED if not _burns(w.name) and blink else Color(0, 0, 0, 0))
	var strip := _hud_weapon(s, w, slots[PRIMARY].tier, 10)
	_hud_throttle(strip, w, slots[PRIMARY], blink)

	# bottom right: secondary
	w = _slot_weapon(slots[SECONDARY])
	s = UI.frame(hud, Rect2(VIEW.x - 6 - 232, VIEW.y - 6 - 58, 232, 58), w.color,
		UI.RED if _spent(w) and blink else Color(0, 0, 0, 0))
	strip = _hud_weapon(s, w, slots[SECONDARY].tier, 6)
	_hud_throttle(strip, w, slots[SECONDARY], blink)

	# top centre, under the boss bar: what the last crate gave (the bottom is where the player flies)
	var ty := 70.0 if boss_fight else 6.0
	if toast.has("weapon"):
		w = WEAPONS[toast.weapon]
		s = UI.frame(hud, Rect2(VIEW.x / 2 - 116, ty, 232, 58), w.color)
		strip = _hud_weapon(s, w, toast.tier, 10)
		UI.text(hud, strip.position + Vector2(0, 2), toast.text, UI.MIST)
	elif not toast.is_empty():
		UI.text_centered(hud, VIEW.x / 2, ty + 6, toast.text, UI.YELLOW)

	if not alive:
		s = UI.frame(hud, Rect2(VIEW.x / 2 - 163, VIEW.y / 2 - 47, 326, 94), UI.RED, UI.RED if blink else UI.SLATE)
		UI.stripes(hud, Rect2(s.position.x + 4, s.position.y + 4, s.size.x - 8, 4), UI.YELLOW, Color.BLACK)
		UI.big_centered(hud, s.get_center().x, s.position.y + 14, "SHIP DESTROYED" if lives > 0 else "GAME OVER", UI.ORANGE, 2, UI.RED, true)
		var left := "%d %s LEFT" % [lives, "LIFE" if lives == 1 else "LIVES"] if lives > 0 else "NO LIVES LEFT"
		UI.text_centered(hud, s.get_center().x, s.position.y + 38, left, UI.YELLOW)
		var cap := "LMB"
		var does := "  RESTART STAGE" if lives > 0 else "  NEW GAME"
		var lw := UI.text_width(does) + UI.text_width(cap) + 8
		var lx := floorf(s.get_center().x - lw / 2.0)
		UI.keycap(hud, Vector2(lx, s.position.y + 51), cap, blink and _down_t > DEFEAT_WAIT)
		UI.text(hud, Vector2(lx + UI.text_width(cap) + 8, s.position.y + 54), does, UI.MIST)
		UI.stripes(hud, Rect2(s.position.x + 4, s.end.y - 8, s.size.x - 8, 4), UI.YELLOW, Color.BLACK)
