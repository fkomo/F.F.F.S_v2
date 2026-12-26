extends Node2D
## The choice after a boss: cards side by side on a dark band across the screen (pixui.gd). The one the pointer is on lights up,
## and a click takes it; the others go. The ship waits below the band meanwhile (steer), so that it hides nothing.
## main.gd says what is on offer (_offer: a full repair, a tier or a random weapon; _offer_swap: that weapon, or the one it
## would replace) as crates (_crate) and opens the one taken (_open). Drawn over the whole field; the HUD stays on top.

const UI := preload("res://pixui.gd")
const CARD := Vector2(178, 186)
const GAP := 14
const BAND := 272  # px high: the heading, the time left, the cards
const BOOM := 1.2  # s the boss's end is left to be seen
const SLIDE := 0.3  # s a card takes to drop into its place ...
const NEXT := 0.08  # ... and how much later the one beside it starts
const DEAF := 0.6  # s before a click counts: it may still be one meant to fire
const FLASH := 0.4  # s the card just taken flashes before the band closes
const HURRY := 6.0  # s left from which the clock is red
const WAIT_Y := 52.0  # px below the band the ship waits at
const POINTER := ["k..........", "kk.........", "kwk........", "kwwk.......", "kwwwk......", "kwwwwk.....", "kwwwwwk....", "kwwwwwwk...",
	"kwwwwwwwk..", "kwwwwwkkkk.", "kwwkwwk....", "kwk.kwwk...", "kk..kwwk...", "k....kk...."]
# what a weapon does, at each tier
const ABOUT := {
	"Gun": ["PRECISE, BUT BOUNCES OFF PLATES", "TWO STREAMS, ONE FROM EACH WING", "A FAN OF FIVE"],
	"Rocket": ["BLOWS OUT BIG CHUNKS", "TWO ROCKETS FOR THE PRICE OF ONE", "FOUR SMALL ONES THAT SEEK OUT ENEMIES"],
	"Laser": ["BURNS THROUGH ANYTHING, PLATES TOO", "A WIDE, DEEP CUT, BUT IT OVERHEATS SOONER", "SPLITS INTO THREE INSIDE THE TARGET"],
	"Flamer": ["SETS THE HULL ON FIRE", "A WIDER, LONGER FLAME", "THROWS BLOBS OF BURNING NAPALM"],
	"Flak": ["BURSTS BESIDE A SHIP: GOOD FOR GROUPS", "A BIGGER BURST", "SPLITS INTO THREE SHELLS FIRST"],
	"Railgun": ["HOLD TO CHARGE: ONE SHOT THROUGH A LINE OF SHIPS", "ITS WAKE TEARS HULLS TOO", "THREE SHOTS AT FULL CHARGE"],
	"Arc": ["AIMS ITSELF, DRAINS SHIELDS, SILENCES GUNS", "JUMPS TO TWO MORE SHIPS", "JUMPS FIVE TIMES"],
	"Gravity": ["PULLS SHIPS INTO EACH OTHER", "STRONGER AND LONGER", "THROWS ENEMY SHOTS BACK"],
	"Broadside": ["HEAVY SHELLS OUT OF BOTH WINGS", "THREE SHELLS PER SIDE", "FIVE PER SIDE, FANNED OUT"],
	"Tailgun": ["SHOOTS WHAT SLIPPED PAST YOU", "AIMS ITSELF", "TWO BARRELS, TWO TARGETS"],
	"Mines": ["BLOW UP WHAT FOLLOWS YOU", "FOUR IN A ROW FOR ONE ROUND", "FLY TO A HULL, LATCH ON, GO OFF TOGETHER"],
	"Nova": ["A WAVE IN ALL DIRECTIONS", "WIDER, AND THROWS SHIPS AROUND", "TURNS ENEMY SHOTS BACK TOO"],
	"Drones": ["A WINGMAN THAT FIRES ON ITS OWN", "TWO, AND THEY BLOCK SHOTS", "THREE, AND YOU CAN SEND THEM OUT"],
}
const VERBS := {"repair": "REPAIR", "tier": "UPGRADE", "gamble": "REVEAL", "weapon": "TAKE", "keep": "KEEP"}

var main: Node
var cards := []  # the crates to choose from; empty: nothing to choose
var sel := -1  # the card pointed at
var pointer := Vector2.INF
var _title := ""
var _hint := ""
var _age := 0.0  # s since these cards began to drop, below 0 before that
var _band := 0.0  # 0..1: how far the band has opened
var _taken := {}  # the crate just taken, while its card flashes
var _taken_at := Rect2()
var _taken_t := 0.0
var _gap: ImageTexture  # what the ship has lost, white
var _gap_n := -1  # px of it when that was made


func _ready() -> void:
	z_index = 1  # added after the effects: over them, too
	visible = false


## Puts crates up to choose from. The boss's death comes first (BOOM), but another choice right after one follows at once.
func open(crates: Array, title: String, hint: String) -> void:
	_age = 0.0 if visible else -BOOM
	cards = crates
	sel = -1
	_title = title
	_hint = hint
	_gap_n = -1


func close() -> void:
	cards = []
	sel = -1


## Nothing left on the screen at all: for a new stage.
func clear() -> void:
	close()
	_taken = {}
	_band = 0.0
	_show()


## Where the ship goes with the cursor at p: there, but while there is a choice it follows only sideways, below the band.
func steer(p: Vector2) -> Vector2:
	pointer = p
	return p if cards.is_empty() or _age < 0.0 else Vector2(p.x, _top() + BAND + WAIT_Y)


func update(delta: float) -> void:
	var there := not cards.is_empty()
	_age += delta
	_taken_t -= delta
	if _taken_t <= 0.0:
		_taken = {}
	_band = move_toward(_band, 1.0 if there and _age >= 0.0 or not _taken.is_empty() else 0.0, delta * 5.0)
	_show()
	var at := _card_at(pointer) if there and main._alive() else -1
	if at != sel:
		sel = at
		if sel >= 0:
			Sfx.play("menu_move")


func _show() -> void:
	visible = _band > 0.0
	queue_redraw()


## A click: takes the card pointed at. False if there is none, or nothing to gain from it.
func click() -> bool:
	if sel < 0 or _age < DEAF or not usable(cards[sel]):
		return false
	var c: Dictionary = cards[sel]
	_taken = c
	_taken_at = _place(sel)
	_taken_t = FLASH if c.kind != "gamble" else 0.0  # that one makes room for two others
	close()
	main._open(c)
	Sfx.play("pickup")
	return true


## False if there is nothing to repair or to raise.
func usable(c: Dictionary) -> bool:
	match c.kind:
		"repair": return main.player.missing() > 0
		"tier": return main.slots[c.slot].tier < 3
	return true


## Where card i lies once it is down.
func _place(i: int) -> Rect2:
	var x := floorf(main.VIEW.x / 2.0 + (i - cards.size() / 2.0) * (CARD.x + GAP) + GAP / 2.0)
	return Rect2(Vector2(x, _top() + 75), CARD)


func _top() -> float:
	return floorf(main.VIEW.y / 2.0) - 160


func _card_at(p: Vector2) -> int:
	if _age < SLIDE:
		return -1
	for i in cards.size():
		if _place(i).has_point(p):
			return i
	return -1


func _draw() -> void:
	var wide: float = main.VIEW.x
	var half := floorf(BAND / 2.0 * _band)
	var mid := _top() + BAND / 2.0
	draw_rect(Rect2(-8, mid - half, wide + 16, half * 2), Color("10121e", 0.78))
	for y in range(0, int(half * 2), 2):
		draw_rect(Rect2(-8, mid - half + y, wide + 16, 1), Color(UI.NAVY, 0.25))
	for s in [-1, 1]:  # its edges
		var y: float = mid + s * half - (1 if s > 0 else 0)
		draw_rect(Rect2(-8, y - s, wide + 16, 1), Color(UI.CYAN, 0.35))
		draw_rect(Rect2(-8, y, wide + 16, 1), UI.CYAN)
		draw_rect(Rect2(-8, y + s, wide + 16, 1), Color.BLACK)
	if not _taken.is_empty() and main._alive():
		if fmod(_taken_t, 0.1) < 0.06:
			UI.brackets(self, _taken_at.grow(5), UI.WHITE, 12)
			_card(_taken, _taken_at, true)
		return
	if cards.is_empty() or _band < 1.0 or not main._alive():
		return
	_heading(wide / 2.0)
	for i in cards.size():
		var k := clampf((_age - i * NEXT) / SLIDE, 0.0, 1.0)
		var r := _place(i)
		var lit := i == sel and usable(cards[i])
		r.position.y -= floorf(pow(1.0 - k, 3.0) * (r.end.y + 10)) + (4 if lit else 0)
		_card(cards[i], r, lit)
	for y in POINTER.size():
		for x in POINTER[y].length():
			if POINTER[y][x] != ".":
				draw_rect(Rect2(pointer.floor() + Vector2(x, y), Vector2.ONE), UI.WHITE if POINTER[y][x] == "w" else Color.BLACK)


func _heading(cx: float) -> void:
	var y := _top() + 9
	UI.big_centered(self, cx, y, _title, UI.YELLOW, 2, UI.ORANGE, true)
	var left: float = maxf(main.LEAVE_WAIT - main._cleared_t, 0.0)
	var late := left < HURRY
	var col := UI.RED if late and fmod(main.time, 0.4) < 0.2 else (UI.ORANGE if late else UI.MIST)
	UI.text_centered(self, cx, y + 26, _hint, UI.WHITE)
	var n := "%d" % ceili(left)
	UI.gauge(self, Vector2(cx - 63, y + 40), 20, left / main.LEAVE_WAIT, col, 5, 6)
	UI.text(self, Vector2(cx + 66, y + 41), n, col)


## One card: a picture, a name, what it does for you, and the button that says what a click does.
func _card(c: Dictionary, r: Rect2, lit: bool) -> void:
	var on := usable(c)
	var col: Color = main._crate_color(c) if on else UI.STEEL
	var blink := fmod(main.time, 0.6) < 0.35
	if lit:
		for g in [3, 2]:
			UI.shape(self, r.grow(g), Color(col, 0.3), [12 + g, 3 + g, 12 + g, 3 + g])
		UI.brackets(self, r.grow(6 + int(main.time * 8.0) % 3), UI.YELLOW, 10)
	var s := UI.frame(self, r, col, (UI.GREEN if blink else UI.SLATE) if lit else Color(0, 0, 0, 0))
	var cx := s.get_center().x
	var well := Rect2(cx - 35, s.position.y + 4, 70, 70)
	if c.kind in ["weapon", "keep"]:
		well.position.x -= 18
		UI.insignia(self, Rect2(well.end.x + 8, well.position.y + 18, 28, 34), c.tier, main.time)
	UI.slot(self, well, on, col)
	var icon := well.position + Vector2(9, 9)
	var title := ""
	var sub := ""
	var about := ""
	match c.kind:
		"repair":
			title = "FULL REPAIR"
			sub = "" if on else "NOTHING IS MISSING"
			about = "HOLES, WINGS AND GUNS: ALL OF YOUR SHIP" if on else "YOUR SHIP IS WHOLE"
			_ship(well.get_center())
		"tier":
			var slot: Dictionary = main.slots[c.slot]
			title = "TIER UP"
			sub = "%s: TIER %d" % [slot.weapon, slot.tier] + (" > %d" % (slot.tier + 1) if on else "")
			about = ABOUT[slot.weapon][slot.tier] if on else "NOTHING LEFT TO RAISE"
			UI.icon13(self, icon, slot.weapon, 4)
			var badge := Rect2(well.position.x - 36, well.position.y + 18, 28, 34)
			UI.insignia(self, badge, slot.tier, main.time)
			if on:
				badge.position.x = well.end.x + 8
				UI.insignia(self, badge, slot.tier + 1, main.time)
		"gamble":
			title = "RANDOM WEAPON"
			sub = "ONE YOU DON'T CARRY"
			about = "SEE WHAT IT IS, THEN TAKE IT OR KEEP YOURS"
			var others: Array = ABOUT.keys().filter(func(n): return main.slots.all(func(o): return o.weapon != n))
			UI.icon13(self, icon, others[int(main.time * 9.0) % others.size()] if lit else "gamble", 4)
		"weapon", "keep":
			var own: String = "SECONDARY" if main.WEAPONS[c.weapon].slot == main.SECONDARY else "PRIMARY"
			title = c.weapon
			sub = ("YOUR %s" if c.kind == "keep" else "NEW %s") % own
			about = ABOUT[c.weapon][c.tier - 1]
			UI.icon13(self, icon, c.weapon, 4)
	var y := well.end.y + 6
	UI.big_centered(self, cx, y + (0 if sub else 6), title, UI.WHITE if on else UI.STEEL, 1, UI.MIST if on else UI.SLATE)
	UI.text_centered(self, cx, y + 14, sub, col if on else UI.STEEL)
	draw_rect(Rect2(s.position.x + 8, y + 25, s.size.x - 16, 1), Color.BLACK)
	draw_rect(Rect2(s.position.x + 8, y + 26, s.size.x - 16, 1), Color(UI.STEEL, 0.35))
	var lines := UI.text_lines(about, int(s.size.x) - 12)
	for i in lines.size():
		UI.text_centered(self, cx, y + 32 + i * 10, lines[i], UI.MIST if on else UI.STEEL)
	if not on:
		return
	var b := Rect2(cx - 56, s.end.y - 22, 112, 19)
	UI.slot(self, b, lit, col)
	var verb: String = VERBS[c.kind]
	if lit:
		var w := UI.big_width(verb) + 31  # with the key in front of it
		UI.keycap(self, Vector2(floorf(cx - w / 2.0), b.position.y + 3), "LMB", blink)
		UI.big(self, Vector2(floorf(cx - w / 2.0) + 31, b.position.y + 5), verb, UI.WHITE, 1, UI.MIST)
	else:
		UI.big_centered(self, cx, b.position.y + 5, verb, UI.STEEL, 1, UI.SLATE)


## The ship as it is, and in blinking green what it has lost.
func _ship(p: Vector2) -> void:
	var ship: Node2D = main.player
	if ship.missing() != _gap_n:
		_gap_n = ship.missing()
		var im := Image.create(ship.W, ship.H, false, Image.FORMAT_RGBA8)
		for i in ship.part0.size():
			if ship.part0[i] != 0 and ship.part[i] == 0:
				im.set_pixel(i % ship.W, i / ship.W, Color.WHITE)
		_gap = ImageTexture.create_from_image(im)
	p = (p - Vector2(ship.W, ship.H) / 2.0).floor()
	draw_texture(ship.texture, p)
	draw_texture(_gap, p, Color(UI.GREEN, 0.75 if fmod(main.time, 0.8) < 0.5 else 0.4))
