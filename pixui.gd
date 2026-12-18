extends RefCounted
## Oldschool pixel UI kit shared by the HUD (main.gd) and the pause menu (menu.gd): a built-in
## 5x7 bitmap font, 7x7 icons, riveted frames with title plates, gauges, LCD counters, key caps,
## hazard stripes and weapon slots, all on whole viewport pixels.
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


## Riveted metal frame around a recessed scanline screen; optional title plate on the top edge
## and a status LED. Returns the inner screen rect to lay content into.
static func frame(ci: CanvasItem, r: Rect2, title := "", accent := YELLOW, led := Color(0, 0, 0, 0)) -> Rect2:
	r = Rect2(r.position.floor(), r.size.floor())
	var p := r.position
	var e := r.end
	ci.draw_rect(r, Color.BLACK)
	ci.draw_rect(r.grow(-1), SLATE)  # metal band, 4 px
	ci.draw_rect(Rect2(p + Vector2(1, 1), Vector2(r.size.x - 2, 1)), MIST)
	ci.draw_rect(Rect2(p + Vector2(1, 1), Vector2(1, r.size.y - 2)), STEEL)
	ci.draw_rect(Rect2(p.x + 1, e.y - 2, r.size.x - 2, 1), Color("1f2433"))
	ci.draw_rect(Rect2(e.x - 2, p.y + 1, 1, r.size.y - 2), Color("1f2433"))
	for c in [p + Vector2(2, 2), Vector2(e.x - 4, p.y + 2), Vector2(p.x + 2, e.y - 4), e - Vector2(4, 4)]:
		ci.draw_rect(Rect2(c, Vector2(2, 2)), STEEL)  # rivets
		ci.draw_rect(Rect2(c, Vector2.ONE), WHITE)
		ci.draw_rect(Rect2(c + Vector2(1, 1), Vector2.ONE), Color.BLACK)
	for i in 3:  # vent slots, bottom edge
		ci.draw_rect(Rect2(e.x - 22 + i * 4, e.y - 4, 2, 2), Color.BLACK)
	var s := r.grow(-5)
	ci.draw_rect(s.grow(1), Color.BLACK)
	ci.draw_rect(s, Color("10121e"))
	for y in range(int(s.position.y), int(s.end.y), 2):  # scanlines
		ci.draw_rect(Rect2(s.position.x, y, s.size.x, 1), Color(NAVY, 0.28))
	ci.draw_rect(Rect2(s.position, Vector2(s.size.x, 1)), Color(0, 0, 0, 0.6))  # inner top shadow
	if title != "":
		var w := text_width(title) + 10
		var t := Rect2(p.x + 9, p.y - 4, w, 11)
		ci.draw_rect(t, Color.BLACK)
		ci.draw_rect(t.grow(-1), accent)
		ci.draw_rect(Rect2(t.position + Vector2(1, 1), Vector2(w - 2, 1)), accent.lightened(0.5))
		ci.draw_rect(Rect2(t.position.x + 1, t.end.y - 2, w - 2, 1), accent.darkened(0.4))
		text(ci, t.position + Vector2(5, 2), title, INK, 1, false)
	if led.a > 0:
		var l := Rect2(e.x - 12, p.y + 1, 4, 3)
		ci.draw_rect(l.grow(1), Color.BLACK)
		ci.draw_rect(l, led)
		ci.draw_rect(Rect2(l.position, Vector2.ONE), Color.WHITE)
	return s


## Recessed meter: n shaded blocks, the first k*n lit, unlit ones as a faint ghost, tick ruler below.
static func gauge(ci: CanvasItem, pos: Vector2, n: int, k: float, col: Color, bw := 5, bh := 6) -> void:
	pos = pos.floor()
	var w := n * (bw + 1) + 1
	ci.draw_rect(Rect2(pos, Vector2(w, bh + 2)), Color.BLACK)
	var lit := ceili(clampf(k, 0.0, 1.0) * n - 0.001)
	for i in n:
		var b := Rect2(pos + Vector2(1 + i * (bw + 1), 1), Vector2(bw, bh))
		if i < lit:
			ci.draw_rect(b, col)
			ci.draw_rect(Rect2(b.position, Vector2(bw, 1)), col.lightened(0.55))
			ci.draw_rect(Rect2(b.position + Vector2(0, 1), Vector2(1, bh - 1)), col.lightened(0.25))
			ci.draw_rect(Rect2(b.position.x, b.end.y - 2, bw, 2), col.darkened(0.35))
		else:
			ci.draw_rect(b, col.darkened(0.78))
	for i in n + 1:  # ruler
		ci.draw_rect(Rect2(pos.x + i * (bw + 1), pos.y + bh + 3, 1, 2 if i % 4 == 0 else 1), STEEL)


## Seven-segment-style counter: unlit "8"s behind the digits.
static func lcd(ci: CanvasItem, pos: Vector2, digits: String, col: Color, s := 2, col2 := Color(0, 0, 0, 0)) -> void:
	text(ci, pos, "8".repeat(digits.length()), Color(col, 0.1), s, false)
	text(ci, pos, digits, col, s, true, col2)


## Little 3D keyboard key with a label.
static func keycap(ci: CanvasItem, pos: Vector2, label: String, lit := false) -> int:
	pos = pos.floor()
	var w := text_width(label) + 6
	var face := YELLOW if lit else MIST
	ci.draw_rect(Rect2(pos, Vector2(w, 11)), Color.BLACK)
	ci.draw_rect(Rect2(pos + Vector2(1, 1), Vector2(w - 2, 8)), face)
	ci.draw_rect(Rect2(pos + Vector2(1, 1), Vector2(w - 2, 1)), face.lightened(0.5))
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


## Diagonal hazard stripes filling r.
static func stripes(ci: CanvasItem, r: Rect2, a: Color, b: Color, w := 3) -> void:
	r = Rect2(r.position.floor(), r.size.floor())
	ci.draw_rect(r, b)
	for y in int(r.size.y):
		for x in int(r.size.x):
			if int((x + y) / w) % 2 == 0:
				ci.draw_rect(Rect2(r.position + Vector2(x, y), Vector2.ONE), a)


## Recessed slot (weapon bay); lit = selected.
static func slot(ci: CanvasItem, r: Rect2, lit: bool, col: Color) -> void:
	r = Rect2(r.position.floor(), r.size.floor())
	ci.draw_rect(r, Color.BLACK)
	ci.draw_rect(r.grow(-1), Color(col, 0.22) if lit else Color("191b29"))
	ci.draw_rect(Rect2(r.position + Vector2(1, r.size.y - 2), Vector2(r.size.x - 2, 1)), Color(STEEL, 0.6))
	if lit:
		ci.draw_rect(Rect2(r.position + Vector2(1, 1), Vector2(r.size.x - 2, 1)), col)
