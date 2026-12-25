extends RefCounted
## The run starts over after the last stage, harder every time: what a loop changes (docs/game-design.md section 4).
## `now` holds the values of the loop being played (main._enter sets it), so that the ships (enemy.gd) can read them
## without a reference to main. Loop 1 changes nothing; the player's ship is never touched by any of this.
##
## - loop: its number, from 1
## - hull: hits a pixel of plain hull takes, x its own, on average (enemy._damage); plates stay as they are
## - shield: what a shield holds, x (enemy.shield_hit)
## - rate: how fast guns reload, x (enemy._reload); shot: how fast their shots fly, x (main._on_enemy_shoot)
## - refits: share of the armed ships that have one gun swapped for another weapon; kinds: which ones there are by
##   now (enemy.REFITS)
## - escorts: fighters that join every formation (main._line_up)
## - runs: how often a formation sends a ship at the player, x (main._hunt); dives: main.KAMIKAZE, + this
## - paint: the colour their hulls are washed with, and how strongly (enemy._init)

const PAINTS := [Color("dcae48"), Color("4aa292"), Color("8169b7"), Color("b4505a")]  # from loop 2 on, then again
const PAINT := 0.32

static var now := rules(1)


static func rules(loop: int) -> Dictionary:
	var n := loop - 1
	return {"loop": loop,
		"hull": minf(1.0 + 0.4 * n, 3.0),
		"shield": minf(1.0 + 0.5 * n, 4.0),
		"rate": minf(1.0 + 0.15 * n, 2.0),
		"shot": minf(1.0 + 0.1 * n, 1.6),
		"refits": [0.0, 0.5, 0.75, 1.0][mini(n, 3)],
		"kinds": ["FAN", "REPEATER"] if n < 2 else ["FAN", "REPEATER", "MORTAR", "SEEKER"],
		"escorts": mini(n, 2),
		"runs": minf(1.0 + 0.25 * n, 2.5),
		"dives": minf(0.1 * n, 0.4),
		"paint": Color(PAINTS[(n - 1) % PAINTS.size()], PAINT) if n > 0 else Color(0, 0, 0, 0)}
