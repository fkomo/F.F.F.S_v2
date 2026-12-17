extends RefCounted
## Oldschool pixel UI kit shared by the HUD (main.gd) and the pause menu (menu.gd): a built-in
## 5x7 bitmap font, bevelled panels and block bars, all on whole viewport pixels.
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


static func text_width(t: String, s := 1) -> int:
	return maxi(0, t.length() * (GW + 1) - 1) * s


## Draws text with its top-left at pos (whole pixels), scale s, with a 1-px drop shadow.
static func text(ci: CanvasItem, pos: Vector2, t: String, col: Color, s := 1, shadow := true) -> void:
	pos = pos.floor()
	if shadow:
		_glyphs(ci, pos + Vector2(s, s), t, Color(INK, col.a), s)
	_glyphs(ci, pos, t, col, s)


static func text_centered(ci: CanvasItem, cx: float, y: float, t: String, col: Color, s := 1) -> void:
	text(ci, Vector2(floorf(cx - text_width(t, s) / 2.0), y), t, col, s)


static func _glyphs(ci: CanvasItem, pos: Vector2, t: String, col: Color, s: int) -> void:
	var x := pos.x
	for ch in t.to_upper():
		var g: String = GLYPHS.get(ch, "")
		for row in GH if g != "" else 0:
			var run := -1
			for c in GW + 1:  # one past the end closes the last run
				var on := c < GW and g[row * GW + c] == "1"
				if on and run < 0:
					run = c
				elif not on and run >= 0:
					ci.draw_rect(Rect2(x + run * s, pos.y + row * s, (c - run) * s, s), col)
					run = -1
		x += (GW + 1) * s


## Bevelled box: black outline, light top-left edge, dark bottom-right edge, solid fill.
static func panel(ci: CanvasItem, r: Rect2, fill := INK, light := STEEL, dark := Color.BLACK) -> void:
	r = Rect2(r.position.floor(), r.size.floor())
	ci.draw_rect(r, Color.BLACK)
	ci.draw_rect(r.grow(-1), dark)
	ci.draw_rect(Rect2(r.position + Vector2.ONE, r.size - Vector2(3, 3)), light)
	ci.draw_rect(r.grow(-2), fill)


## Row of `n` blocks, the first k*n lit (with a highlight row), the rest dark.
static func blocks(ci: CanvasItem, pos: Vector2, n: int, k: float, col: Color, bw := 5, bh := 6) -> void:
	var lit := ceili(clampf(k, 0.0, 1.0) * n - 0.001)
	for i in n:
		var r := Rect2(pos.floor() + Vector2(i * (bw + 1), 0), Vector2(bw, bh))
		ci.draw_rect(r, col if i < lit else SLATE)
		if i < lit:
			ci.draw_rect(Rect2(r.position, Vector2(bw, 1)), col.lightened(0.45))
			ci.draw_rect(Rect2(r.position + Vector2(0, bh - 1), Vector2(bw, 1)), col.darkened(0.35))
