extends RefCounted
## Oldschool pixel UI kit shared by the HUD (main.gd) and the pause menu (menu.gd): a built-in
## 5x7 bitmap font, bold 9-px BIG font, 7x7 icons, cut-corner/slanted shapes, worn riveted frames,
## gauges, LCD counters, key caps, hazard stripes and weapon slots, all on whole viewport pixels.
## Colours: the Sweetie 16 palette.

const INK := Color("1a1c2c")
const NAVY := Color("29366f")
const SLATE := Color("333c57")
const STEEL := Color("566c86")
const MIST := Color("94b0c2")
const WHITE := Color("f4f4f4")
const YELLOW := Color("ffcd75")
const ORANGE := Color("ef7d57")
const RED := Color("b13e53")
const GREEN := Color("a7f070")
const CYAN := Color("73eff7")
const BLUE := Color("41a6f6")

const GW := 5
const GH := 7
# 35 bits per glyph, rows top to bottom
const GLYPHS := {
	"A": "01110100011000111111100011000110001", "B": "11110100011000111110100011000111110",
	"C": "01110100011000010000100001000101110", "D": "11110100011000110001100011000111110",
	"E": "11111100001000011110100001000011111", "F": "11111100001000011110100001000010000",
	"G": "01110100011000010111100011000101111", "H": "10001100011000111111100011000110001",
	"I": "01110001000010000100001000010001110", "J": "00111000100001000010000101001001100",
	"K": "10001100101010011000101001001010001", "L": "10000100001000010000100001000011111",
	"M": "10001110111010110101100011000110001", "N": "10001100011100110101100111000110001",
	"O": "01110100011000110001100011000101110", "P": "11110100011000111110100001000010000",
	"Q": "01110100011000110001101011001001101", "R": "11110100011000111110101001001010001",
	"S": "01111100001000001110000010000111110", "T": "11111001000010000100001000010000100",
	"U": "10001100011000110001100011000101110", "V": "10001100011000110001100010101000100",
	"W": "10001100011000110101101011010101010", "X": "10001100010101000100010101000110001",
	"Y": "10001100010101000100001000010000100", "Z": "11111000010001000100010001000011111",
	"0": "01110100011001110101110011000101110", "1": "00100011000010000100001000010001110",
	"2": "01110100010000100010001000100011111", "3": "11111000100010000010000011000101110",
	"4": "00010001100101010010111110001000010", "5": "11111100001111000001000011000101110",
	"6": "00110010001000011110100011000101110", "7": "11111000010001000100010000100001000",
	"8": "01110100011000101110100011000101110", "9": "01110100011000101111000010001001100",
	":": "00000011000110000000011000110000000", "/": "00001000010001000100010001000010000",
	".": "00000000000000000000000000110001100", "-": "00000000000000011111000000000000000",
	"!": "00100001000010000100001000000000100", ">": "01000001000001000001000100010001000",
	"<": "00010001000100010000010000010000010", "+": "00000001000010011111001000010000000",
	",": "00000000000000000000011000010001000", "(": "00010001000100001000010000010000010",
	")": "01000001000001000010000100010001000", "'": "00100001000100000000000000000000000",
	"%": "11000110010001000100010001001100011",
}


# 7x7 icons, same bit layout as the glyphs
const ICONS := {
	"shield": "1111111100000110000011000001010001000101000001000",
	"hull": "0011100001110011111111111111111111001110000111000",
	"skull": "0111110111111110010011001001111111101111100101010",
	"gun": "0000000000100000111000011100001110000111000111110",
	"spread": "1001001100100101010100101010001110000010000001000",
	"rocket": "0001000001110000111000011100011111011010111000001",
	"laser": "1001001010101000111001111111001110001010101001001",
	"heat": "0001000001100000111000111110111011111000110111110",
}


static func text_width(t: String, s := 1) -> int:
	return maxi(0, t.length() * (GW + 1) - 1) * s


## Text with its top-left at pos (whole pixels), scale s, 1-px drop shadow. col2: if set, the
## lower glyph rows use it (two-tone arcade lettering).
static func text(ci: CanvasItem, pos: Vector2, t: String, col: Color, s := 1, shadow := true,
		col2 := Color(0, 0, 0, 0)) -> void:
	pos = pos.floor()
	if shadow:
		_bits(ci, pos + Vector2(s, s), t, Color(Color.BLACK, col.a), Color(0, 0, 0, 0), s)
	_bits(ci, pos, t, col, col2, s)


static func text_centered(ci: CanvasItem, cx: float, y: float, t: String, col: Color, s := 1,
		col2 := Color(0, 0, 0, 0)) -> void:
	text(ci, Vector2(floorf(cx - text_width(t, s) / 2.0), y), t, col, s, true, col2)


static func _bits(ci: CanvasItem, pos: Vector2, t: String, col: Color, col2: Color, s: int, icon := false) -> void:
	var x := pos.x
	for ch in ([t] if icon else Array(t.to_upper().split(""))):
		var g: String = ICONS.get(ch, "") if icon else GLYPHS.get(ch, "")
		var w := 7 if icon else GW
		for row in (g.length() / w):
			var c := col2 if col2.a > 0 and row >= 4 else col
			var run := -1
			for i in w + 1:  # one past the end closes the last run
				var on := i < w and g[row * w + i] == "1"
				if on and run < 0:
					run = i
				elif not on and run >= 0:
					ci.draw_rect(Rect2(x + run * s, pos.y + row * s, (i - run) * s, s), c)
					run = -1
		x += (w + 1) * s


## 7x7 icon from ICONS, with drop shadow.
static func icon(ci: CanvasItem, pos: Vector2, name: String, col: Color, s := 1) -> void:
	pos = pos.floor()
	_bits(ci, pos + Vector2(s, s), name, Color.BLACK, Color(0, 0, 0, 0), s, true)
	_bits(ci, pos, name, col, Color(0, 0, 0, 0), s, true)


# Bold 9-px font for headings, menu items, weapon names and counters: 2-px stems, rounded
# corners, proportional widths (each glyph as wide as its rows).
const BIG := {
	"A": [".#####.", "##...##", "##...##", "##...##", "#######", "##...##", "##...##", "##...##", "##...##"],
	"B": ["######.", "##...##", "##...##", "##...##", "######.", "##...##", "##...##", "##...##", "######."],
	"C": [".#####.", "##...##", "##.....", "##.....", "##.....", "##.....", "##.....", "##...##", ".#####."],
	"D": ["#####..", "##..##.", "##...##", "##...##", "##...##", "##...##", "##...##", "##..##.", "#####.."],
	"E": ["#######", "##.....", "##.....", "##.....", "######.", "##.....", "##.....", "##.....", "#######"],
	"F": ["#######", "##.....", "##.....", "##.....", "######.", "##.....", "##.....", "##.....", "##....."],
	"G": [".#####.", "##...##", "##.....", "##.....", "##.####", "##...##", "##...##", "##...##", ".######"],
	"H": ["##...##", "##...##", "##...##", "##...##", "#######", "##...##", "##...##", "##...##", "##...##"],
	"I": ["####", ".##.", ".##.", ".##.", ".##.", ".##.", ".##.", ".##.", "####"],
	"J": [".....##", ".....##", ".....##", ".....##", ".....##", ".....##", "##...##", "##...##", ".#####."],
	"K": ["##...##", "##..##.", "##.##..", "####...", "###....", "####...", "##.##..", "##..##.", "##...##"],
	"L": ["##.....", "##.....", "##.....", "##.....", "##.....", "##.....", "##.....", "##.....", "#######"],
	"M": ["##...##", "###.###", "#######", "##.#.##", "##...##", "##...##", "##...##", "##...##", "##...##"],
	"N": ["##...##", "###..##", "####.##", "##.####", "##..###", "##...##", "##...##", "##...##", "##...##"],
	"O": [".#####.", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", ".#####."],
	"P": ["######.", "##...##", "##...##", "##...##", "######.", "##.....", "##.....", "##.....", "##....."],
	"Q": [".#####.", "##...##", "##...##", "##...##", "##...##", "##...##", "##.#.##", "##..##.", ".####.#"],
	"R": ["######.", "##...##", "##...##", "##...##", "######.", "##.##..", "##..##.", "##...##", "##...##"],
	"S": [".#####.", "##...##", "##.....", "##.....", ".#####.", ".....##", ".....##", "##...##", ".#####."],
	"T": ["######", "..##..", "..##..", "..##..", "..##..", "..##..", "..##..", "..##..", "..##.."],
	"U": ["##...##", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", ".#####."],
	"V": ["##...##", "##...##", "##...##", "##...##", "##...##", ".##.##.", ".##.##.", "..###..", "...#..."],
	"W": ["##...##", "##...##", "##...##", "##...##", "##.#.##", "##.#.##", "#######", "###.###", "##...##"],
	"X": ["##...##", "##...##", ".##.##.", "..###..", "...#...", "..###..", ".##.##.", "##...##", "##...##"],
	"Y": ["##...##", "##...##", ".##.##.", "..###..", "..###..", "..###..", "..###..", "..###..", "..###.."],
	"Z": ["#######", ".....##", "....##.", "...##..", "..##...", ".##....", "##.....", "##.....", "#######"],
	"0": [".#####.", "##...##", "##..###", "##.#.##", "###..##", "##...##", "##...##", "##...##", ".#####."],
	"1": ["..##..", ".###..", "####..", "..##..", "..##..", "..##..", "..##..", "..##..", "######"],
	"2": [".#####.", "##...##", ".....##", ".....##", "...###.", ".###...", "##.....", "##.....", "#######"],
	"3": [".#####.", "##...##", ".....##", ".....##", "..####.", ".....##", ".....##", "##...##", ".#####."],
	"4": ["##...##", "##...##", "##...##", "##...##", "#######", ".....##", ".....##", ".....##", ".....##"],
	"5": ["#######", "##.....", "##.....", "######.", ".....##", ".....##", ".....##", "##...##", ".#####."],
	"6": [".#####.", "##...##", "##.....", "##.....", "######.", "##...##", "##...##", "##...##", ".#####."],
	"7": ["#######", ".....##", ".....##", "....##.", "...##..", "..##...", "..##...", "..##...", "..##..."],
	"8": [".#####.", "##...##", "##...##", "##...##", ".#####.", "##...##", "##...##", "##...##", ".#####."],
	"9": [".#####.", "##...##", "##...##", "##...##", ".######", ".....##", ".....##", "##...##", ".#####."],
	"-": [".....", ".....", ".....", ".....", "#####", ".....", ".....", ".....", "....."],
	".": ["..", "..", "..", "..", "..", "..", "..", "##", "##"],
	":": ["..", "..", "##", "##", "..", "..", "##", "##", ".."],
	"!": ["##", "##", "##", "##", "##", "##", "..", "##", "##"],
	">": ["##....", ".##...", "..##..", "...##.", "....##", "...##.", "..##..", ".##...", "##...."],
	"<": ["....##", "...##.", "..##..", ".##...", "##....", ".##...", "..##..", "...##.", "....##"],
	" ": ["...", "...", "...", "...", "...", "...", "...", "...", "..."],
}
const BH := 9


static func big_width(t: String, s := 1) -> int:
	var w := 0
	for ch in t.to_upper():
		w += (BIG[ch][0].length() + 1 if BIG.has(ch) else 4)
	return maxi(0, w - 1) * s


## Bold text: highlight on the top row, col2 (if set) on the lower rows, and a drop shadow or a
## full 1-px black outline (titles).
static func big(ci: CanvasItem, pos: Vector2, t: String, col: Color, s := 1, col2 := Color(0, 0, 0, 0),
		outline := false) -> void:
	pos = pos.floor()
	var offs: Array = [Vector2(s, s)]
	if outline:
		offs = [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1), Vector2(-1, -1), Vector2(1, -1),
			Vector2(-1, 1), Vector2(1, 1), Vector2(s, s + 1)]
	for o in offs:
		_big(ci, pos + o, t, Color(Color.BLACK, col.a), Color.BLACK, Color.BLACK, s)
	_big(ci, pos, t, col, col.lightened(0.45), col2 if col2.a > 0 else col, s)


static func big_centered(ci: CanvasItem, cx: float, y: float, t: String, col: Color, s := 1,
		col2 := Color(0, 0, 0, 0), outline := false) -> void:
	big(ci, Vector2(floorf(cx - big_width(t, s) / 2.0), y), t, col, s, col2, outline)


static func _big(ci: CanvasItem, pos: Vector2, t: String, col: Color, top: Color, low: Color, s: int) -> void:
	var x := pos.x
	for ch in t.to_upper():
		var g: Array = BIG.get(ch, BIG[" "])
		var w: int = g[0].length()
		for row in BH:
			var c := top if row == 0 else (low if row >= 5 else col)
			var line: String = g[row]
			var run := -1
			for i in w + 1:
				var on := i < w and line[i] == "#"
				if on and run < 0:
					run = i
				elif not on and run >= 0:
					ci.draw_rect(Rect2(x + run * s, pos.y + row * s, (i - run) * s, s), c)
					run = -1
		x += (w + 1) * s


# --- shapes: rows of pixels, so chamfers and slants stay on the pixel grid -----------------------

## Fills r with corners cut by c = [top-left, top-right, bottom-right, bottom-left] px, optionally
## sheared (rows shift right toward the top by shear px per row, measured from base_y).
static func shape(ci: CanvasItem, r: Rect2, col: Color, c := [0, 0, 0, 0], shear := 0.0, base_y := NAN) -> void:
	r = Rect2(r.position.floor(), r.size.floor())
	var h := int(r.size.y)
	var by: float = r.end.y - 1 if is_nan(base_y) else base_y
	for y in h:
		var l: int = maxi(0, maxi(c[0] - y, c[3] - (h - 1 - y)))
		var rr: int = maxi(0, maxi(c[1] - y, c[2] - (h - 1 - y)))
		var w := int(r.size.x) - l - rr
		if w > 0:
			ci.draw_rect(Rect2(r.position.x + l + floorf((by - r.position.y - y) * shear), r.position.y + y, w, 1), col)


## Bevelled plate: black outline, light top-left edge, dark bottom-right edge, fill.
static func plate(ci: CanvasItem, r: Rect2, fill: Color, light: Color, dark: Color, cut := 2, shear := 0.0) -> void:
	r = Rect2(r.position.floor(), r.size.floor())
	var by := r.end.y - 1
	var c := [cut, cut, cut, cut]
	var ci1 := [maxi(cut - 1, 0), maxi(cut - 1, 0), maxi(cut - 1, 0), maxi(cut - 1, 0)]
	shape(ci, r, Color.BLACK, c, shear, by)
	shape(ci, Rect2(r.position + Vector2(1, 1), r.size - Vector2(3, 3)), light, ci1, shear, by)
	shape(ci, Rect2(r.position + Vector2(2, 2), r.size - Vector2(3, 3)), dark, ci1, shear, by)
	shape(ci, Rect2(r.position + Vector2(2, 2), r.size - Vector2(4, 4)), fill, ci1, shear, by)


## Round-ish screw head with a slot.
static func screw(ci: CanvasItem, p: Vector2) -> void:
	p = p.floor()
	ci.draw_rect(Rect2(p + Vector2(1, 0), Vector2(1, 3)), STEEL)
	ci.draw_rect(Rect2(p + Vector2(0, 1), Vector2(3, 1)), STEEL)
	ci.draw_rect(Rect2(p + Vector2(1, 0), Vector2.ONE), MIST)
	ci.draw_rect(Rect2(p + Vector2(1, 1), Vector2.ONE), Color("1f2433"))  # slot
	ci.draw_rect(Rect2(p + Vector2(2, 2), Vector2.ONE), Color(0, 0, 0, 0.6))


## Wear on metal: stable (seeded by the rect) scuffs and grime specks inside r, not inside hole.
static func wear(ci: CanvasItem, r: Rect2, hole: Rect2, n := 24) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(r.position.x * 73.0 + r.position.y * 151.0 + r.size.x * 7.0)
	for i in n:
		var q := Vector2(rng.randi_range(int(r.position.x) + 2, int(r.end.x) - 3), rng.randi_range(int(r.position.y) + 1, int(r.end.y) - 2))
		if hole.grow(1).has_point(q):
			continue
		if rng.randf() < 0.35:
			ci.draw_rect(Rect2(q, Vector2(rng.randi_range(2, 4), 1)), Color(MIST, 0.35))  # scratch
		else:
			ci.draw_rect(Rect2(q, Vector2.ONE), Color(0.05, 0.05, 0.08, 0.55))  # grime


## Riveted metal housing with cut corners around a recessed glass screen (scanlines, glare);
## a slanted title tab on the top edge and a status lamp. Returns the screen rect for content.
static func frame(ci: CanvasItem, r: Rect2, title := "", accent := YELLOW, led := Color(0, 0, 0, 0)) -> Rect2:
	r = Rect2(r.position.floor(), r.size.floor())
	var p := r.position
	var e := r.end
	plate(ci, r, SLATE, MIST, Color("1f2433"), 6)
	var s := r.grow(-5)
	wear(ci, r, s, int(r.size.x * r.size.y / 220.0))
	shape(ci, s.grow(1), Color.BLACK, [4, 4, 4, 4])
	shape(ci, s, Color("10121e"), [3, 3, 3, 3])
	for y in range(0, int(s.size.y), 2):  # scanlines, clipped to the cut corners
		var l := maxi(0, maxi(3 - y, 3 - (int(s.size.y) - 1 - y)))
		ci.draw_rect(Rect2(s.position.x + l, s.position.y + y, s.size.x - 2 * l, 1), Color(NAVY, 0.28))
	for i in mini(int(s.size.y) - 2, 14):  # glass glare: two thin diagonal streaks
		ci.draw_rect(Rect2(s.position.x + 4 + 14 - i, s.position.y + 1 + i, 1, 1), Color(1, 1, 1, 0.07))
		if i < 9:
			ci.draw_rect(Rect2(s.position.x + 8 + 14 - i, s.position.y + 1 + i, 1, 1), Color(1, 1, 1, 0.05))
	ci.draw_rect(Rect2(s.position.x + 3, s.position.y, s.size.x - 6, 1), Color(0, 0, 0, 0.6))
	for q in [Vector2(p.x + 1, p.y + r.size.y / 2 - 1), Vector2(e.x - 4, p.y + r.size.y / 2 - 1),
			Vector2(p.x + 9, e.y - 4), Vector2(e.x - 12, e.y - 4)]:
		screw(ci, q)
	for i in 3:  # vent slots
		ci.draw_rect(Rect2(e.x - 30 + i * 4, e.y - 4, 2, 2), Color.BLACK)
	if title != "":
		var w := text_width(title) + 16
		var t := Rect2(p.x + 10, p.y - 4, w, 11)
		plate(ci, t, accent, accent.lightened(0.5), accent.darkened(0.45), 1, 0.5)
		text(ci, t.position + Vector2(9, 2), title, INK, 1, false)
	if led.a > 0:  # lamp in a bezel, with a soft halo
		var l := Vector2(e.x - 16, p.y + 1)
		ci.draw_rect(Rect2(l + Vector2(-1, -1), Vector2(6, 5)), Color(led, 0.18))
		shape(ci, Rect2(l, Vector2(4, 3)), Color.BLACK, [1, 1, 1, 1])
		ci.draw_rect(Rect2(l + Vector2(1, 1), Vector2(2, 1)), led)
		ci.draw_rect(Rect2(l + Vector2(1, 1), Vector2.ONE), led.lightened(0.6))
	return s


## Meter of slanted segments in a rounded black track, faint unlit ghosts, tick ruler below.
static func gauge(ci: CanvasItem, pos: Vector2, n: int, k: float, col: Color, bw := 5, bh := 6) -> void:
	pos = pos.floor()
	var w := n * (bw + 1) + 3
	shape(ci, Rect2(pos, Vector2(w, bh + 2)), Color.BLACK, [2, 2, 2, 2])
	var lit := ceili(clampf(k, 0.0, 1.0) * n - 0.001)
	for i in n:
		var b := Rect2(pos + Vector2(1 + i * (bw + 1), 1), Vector2(bw, bh))
		var on := i < lit
		for row in bh:
			var c := col.darkened(0.78)
			if on:
				c = col.lightened(0.55) if row == 0 else (col.darkened(0.35) if row >= bh - 2 else col)
			ci.draw_rect(Rect2(b.position.x + floorf((bh - 1 - row) / 2.0), b.position.y + row, bw, 1), c)
	for i in n + 1:  # ruler
		ci.draw_rect(Rect2(pos.x + 2 + i * (bw + 1), pos.y + bh + 3, 1, 2 if i % 4 == 0 else 1), STEEL)


## Counter in the bold font with unlit "8"s behind the digits.
static func lcd(ci: CanvasItem, pos: Vector2, digits: String, col: Color, s := 2, col2 := Color(0, 0, 0, 0)) -> void:
	_big(ci, pos.floor(), "8".repeat(digits.length()), Color(col, 0.09), Color(col, 0.09), Color(col, 0.09), s)
	big(ci, pos, digits, col, s, col2)


## Little 3D keyboard key with a label. Returns its width.
static func keycap(ci: CanvasItem, pos: Vector2, label: String, lit := false) -> int:
	pos = pos.floor()
	var w := text_width(label) + 6
	var face := YELLOW if lit else MIST
	shape(ci, Rect2(pos, Vector2(w, 11)), Color.BLACK, [1, 1, 1, 1])
	ci.draw_rect(Rect2(pos + Vector2(1, 1), Vector2(w - 2, 8)), face)
	ci.draw_rect(Rect2(pos + Vector2(2, 1), Vector2(w - 4, 1)), face.lightened(0.5))
	ci.draw_rect(Rect2(pos + Vector2(1, 9), Vector2(w - 2, 1)), face.darkened(0.5))
	text(ci, pos + Vector2(3, 1), label, INK, 1, false)
	return w


## Corner brackets around r (selection marker).
static func brackets(ci: CanvasItem, r: Rect2, col: Color, arm := 4) -> void:
	r = Rect2(r.position.floor(), r.size.floor())
	for c in [[r.position, 1, 1], [Vector2(r.end.x - 1, r.position.y), -1, 1],
			[Vector2(r.position.x, r.end.y - 1), 1, -1], [r.end - Vector2.ONE, -1, -1]]:
		var o: Vector2 = c[0]
		ci.draw_rect(Rect2(o.x if c[1] > 0 else o.x - arm + 1, o.y, arm, 1), col)
		ci.draw_rect(Rect2(o.x, o.y if c[2] > 0 else o.y - arm + 1, 1, arm), col)


## Diagonal hazard stripes filling r (ends cut at an angle).
static func stripes(ci: CanvasItem, r: Rect2, a: Color, b: Color, w := 3) -> void:
	r = Rect2(r.position.floor(), r.size.floor())
	var h := int(r.size.y)
	for y in h:
		for x in range(h - 1 - y, int(r.size.x) - y):
			ci.draw_rect(Rect2(r.position + Vector2(x, y), Vector2.ONE), a if int((x + y) / w) % 2 == 0 else b)


## Recessed bay with cut corners (weapon slot, menu button); lit = selected.
static func slot(ci: CanvasItem, r: Rect2, lit: bool, col: Color, shear := 0.0) -> void:
	if lit:
		plate(ci, r, col.darkened(0.62), col, col.darkened(0.8), 3, shear)
	else:
		plate(ci, r, Color("191b29"), Color("0b0c14"), Color(STEEL, 0.7), 3, shear)
