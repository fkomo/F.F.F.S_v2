extends RefCounted
## Oldschool pixel UI kit shared by the HUD (main.gd), the pause menu (menu.gd) and the story scenes (story.gd): a built-in
## 5x7 bitmap font (capitals only; with small letters for speech()), bold 9-px BIG font, 7x7 icons, icons of the weapons and
## power-ups (pic()), 13x13 ones for crates and lives, cut-corner/slanted shapes, blade frames, tier stars, gauges, LCD counters, key caps, hazard stripes and weapon slots, all on whole viewport pixels.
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


# What speech() has besides the capitals and digits of GLYPHS: rows from the top of a capital down, the last two for tails.
# Every letter is as wide as it is drawn. "~" stands for a long dash
const SMALL := {
	"a": ["", "", ".###.", "....#", ".####", "#...#", ".####"], "b": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "####."],
	"c": ["", "", ".###", "#...", "#...", "#...", ".###"], "d": ["....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"],
	"e": ["", "", ".###.", "#...#", "#####", "#....", ".###."], "f": ["..##", ".#..", "####", ".#..", ".#..", ".#..", ".#.."],
	"g": ["", "", ".####", "#...#", "#...#", "#...#", ".####", "....#", ".###."], "h": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"],
	"i": ["#", "", "#", "#", "#", "#", "#"], "j": ["..#", "", "..#", "..#", "..#", "..#", "..#", "#.#", ".#."],
	"k": ["#...", "#...", "#..#", "#.#.", "##..", "#.#.", "#..#"], "l": ["#.", "#.", "#.", "#.", "#.", "#.", ".#"],
	"m": ["", "", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"], "n": ["", "", "####.", "#...#", "#...#", "#...#", "#...#"],
	"o": ["", "", ".###.", "#...#", "#...#", "#...#", ".###."], "p": ["", "", "####.", "#...#", "#...#", "#...#", "####.", "#....", "#...."],
	"q": ["", "", ".####", "#...#", "#...#", "#...#", ".####", "....#", "....#"], "r": ["", "", "#.##", "##..", "#...", "#...", "#..."],
	"s": ["", "", ".###", "#...", ".##.", "...#", "###."], "t": [".#..", ".#..", "####", ".#..", ".#..", ".#..", "..##"],
	"u": ["", "", "#...#", "#...#", "#...#", "#...#", ".####"], "v": ["", "", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
	"w": ["", "", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."], "x": ["", "", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
	"y": ["", "", "#...#", "#...#", "#...#", "#...#", ".####", "....#", ".###."], "z": ["", "", "#####", "...#.", "..#..", ".#...", "#####"],
	" ": ["..."], ".": ["", "", "", "", "", "", "#"], ",": ["", "", "", "", "", "", ".#", "#."], ":": ["", "", "", "#", "", "", "#"],
	"!": ["#", "#", "#", "#", "#", "", "#"], "?": [".###.", "#...#", "....#", "..##.", "..#..", "", "..#.."],
	"'": ["#", "#"], "\"": ["#.#", "#.#"], "-": ["", "", "", "", "###"], "~": ["", "", "", "", "#######"],
}
const SPEECH_H := 12  # px from line to line
static var _cut := {}  # letter -> [its width, its runs as Rect2], of speech()


# 7x7 icons, same bit layout as the glyphs
const ICONS := {
	"shield": "1111111100000110000011000001010001000101000001000",
	"hull": "0011100001110011111111111111111111001110000111000",
	"skull": "0111110111111110010011001001111111101111100101010",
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


## Text in capitals and small letters, each as wide as it is, with its top-left at pos; the first n letters of it.
static func speech(ci: CanvasItem, pos: Vector2, t: String, col: Color, n := 9999) -> void:
	for pass_ in 2:
		var x := pos.floor() + (Vector2.ONE if pass_ == 0 else Vector2.ZERO)
		for ch in t.left(n):
			var l := _letter(ch)
			for r: Rect2 in l[1]:
				ci.draw_rect(Rect2(x + r.position, r.size), Color.BLACK if pass_ == 0 else col)
			x.x += l[0] + 1


static func speech_width(t: String) -> int:
	var w := 0
	for ch in t:
		w += _letter(ch)[0] + 1
	return maxi(0, w - 1)


## Cuts speech into as few lines as fit `wide` px, about as long as each other.
static func speech_lines(t: String, wide: int) -> PackedStringArray:
	return _lines(t.replace("--", "~"), wide, speech_width)


## The same for text().
static func text_lines(t: String, wide: int) -> PackedStringArray:
	return _lines(t, wide, text_width)


static func _lines(t: String, wide: int, width: Callable) -> PackedStringArray:
	var best := _wrapped(t, wide, width)
	var n := best.size()
	while n > 1 and wide > 60:
		wide -= 8
		var tighter := _wrapped(t, wide, width)
		if tighter.size() > n:
			break
		best = tighter
	return best


static func _wrapped(t: String, wide: int, width: Callable) -> PackedStringArray:
	var out := PackedStringArray([""])
	for word in t.split(" "):
		var longer := out[-1] + (" " if out[-1] else "") + word
		if out[-1] and width.call(longer) > wide:
			out.append(word)
		else:
			out[-1] = longer
	return out


static func _letter(ch: String) -> Array:
	if not _cut.has(ch):
		var rows: Array = SMALL.get(ch, [])
		if rows.is_empty() and GLYPHS.has(ch):
			for y in GH:
				rows.append(GLYPHS[ch].substr(y * GW, GW).replace("1", "#").replace("0", "."))
			var left := GW
			var right := 0
			for r in rows:
				if "#" in r:
					left = mini(left, r.find("#"))
					right = maxi(right, r.rfind("#"))
			rows = rows.map(func(r): return r.substr(left, right - left + 1))
		var runs := []
		var w := 0
		for y in rows.size():
			var row: String = rows[y] + "."
			w = maxi(w, row.length() - 1)
			var from := -1
			for i in row.length():
				if row[i] == "#" and from < 0:
					from = i
				elif row[i] != "#" and from >= 0:
					runs.append(Rect2(from, y, i - from, 1))
					from = -1
		_cut[ch] = [w, runs]
	return _cut[ch]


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


# Icons of the weapons and power-ups, rendered by tools/gen_icons.py. It reads this list: each sheet has one cell for each name,
# in this order. Cell size -> sheet: PIC_CARD for the cards after a boss, PIC_HUD for the HUD and the cheat-wheel.
const PICS := ["Gun", "Rocket", "Laser", "Flamer", "Railgun", "Arc", "Flak", "Gravity", "Broadside", "Tailgun", "Mines", "Nova", "Drones",
	"gamble", "POINTER", "INVULNERABLE", "SLOW TIME", "MAGNET", "REFLECTOR"]
const PIC_CARD := 64
const PIC_HUD := 30
const PIC_SHEETS := {PIC_CARD: preload("res://icons/large.png"), PIC_HUD: preload("res://icons/small.png")}


## The icon of a weapon or power-up centred on p, px big: PIC_HUD or PIC_CARD.
static func pic(ci: CanvasItem, p: Vector2, name: String, px := PIC_HUD) -> void:
	var cell := Vector2(px, px)
	ci.draw_texture_rect_region(PIC_SHEETS[px], Rect2((p - cell / 2.0).floor(), cell), Rect2(Vector2(PICS.find(name) * px, 0), cell))


# 13x13 colour icons for what is on a crate (by weapon or power-up, too), one PAL13 letter per pixel, "." = clear, X / x =
# the colour passed to icon13 and a darker shade of it.
const PAL13 := {"k": INK, "t": STEEL, "m": MIST, "w": WHITE, "y": YELLOW, "o": ORANGE, "r": RED,
	"c": CYAN, "b": BLUE, "u": Color("b8742a"),
	"e": Color("4a5a3a"), "h": Color("6b7d52"), "d": Color("33402a"),
	"n": NAVY, "s": SLATE, "g": GREEN, "p": Color("5d275d"), "P": Color("b55cff"), "v": Color("e0b0ff")}
const ICONS13 := {
	"Gun": ["..m..m..m....", "..t..m..t....", ".smmmmmmms...", "..t..m..t....", "..t..m..t....",
		".smmmmmmms...", ".kttttttts...", "ktmmmmmmtkuyo", "kttssssttkkkk", "ktmmmmmmtkuyo",
		"kttyooyttkkkk", "kttttttttkuyo", ".kkkkkkkkk..."],
	"Rocket": ["......w......", ".....kwk.....", ".....kmk.....", "..w..yyy..w..", ".kmk.wwm.kmk.",
		".yyy.wwm.yyy.", ".wwm.rrr.wwm.", ".wwm.wwm.wwm.", ".rrrkwwmkrrr.", ".wwmtwwmtwwm.",
		"twwmtwwmtwwmt", "tkokttottkokt", "..y...o...y.."],
	"Laser": [".....cwc.....", ".....cwc.....", ".....cwc.....", "..m..cwc..m..", ".mt..cwc..tm.",
		".mt.bcwcb.tm.", "..mtccwcctm..", "...tsbcbst...", "..mmstttsmm..", "..ssstttsss..",
		".mmmstttsmmm.", "kttttcwcttttk", ".kkkkkkkkkkk."],
	"Flamer": ["......o......", ".....oyo.....", "....oyyo.....", "....oywyo....", "....oywwo....",
		".....oyo.....", ".tt.kmmmk.tt.", "krrkstttskrrk", "korksmmmskork", "ktmkstttsktmk",
		"korksyoyskork", "krrkstttskrrk", ".kk.kkkkk.kk."],
	"Railgun": ["...mm.v.mm...", "...tm.w.tm...", ".vPtmPwPtmPv.", ".sstmPwPtmss.", "...tmPwPtm...",
		".vPtmPwPtmPv.", ".sstmPwPtmss.", "...tmPwPtm...", ".vPtmPwPtmPv.", "..kkkkkkkkk..",
		".ktttPvPtttk.", ".ksttPvPttsk.", "..kkkkkkkkk.."],
	"Arc": [".mm..c..c.mm.", "mwmcwcwcwcmwm", "tmtc.cwc.ctmt", ".tt...c...tt.", ".tm...w...mt.",
		".tm...c...mt.", "..tm.....mt..", "...tkuuukt...", "...tkoookt...", "....kuuuk....",
		"...tkoookt...", ".ktttcwctttk.", "..kkkkkkkkk.."],
	"Flak": [".tttt...tttt.", ".skks...skks.", ".tttt...tttt.", ".skks...skks.", "..tm.....tm..",
		"..tm.....tm..", "..ss.....ss..", "..tm.....tm..", ".ktmkkkkktmk.", "ktttmmmmmtttk",
		"ktttmyoymtttk", "kstttmmmtttsk", ".kkkkkkkkkkk."],
	"Gravity": [".....kvk.....", "....ktvtk....", "...mmmmmmm...", "..mpPPvPPpm..", ".tmPvwwwvPmt.",
		".tpPwkkkwPpt.", ".tpvwkkkwvpt.", ".tpPwkkkwPpt.", ".tmPvwwwvPmt.", "kktpPPvPPptkk",
		"kvtttttttttvk", ".kk.......kk.", "............."],
	"Broadside": ["......m......", ".....ktk.....", "....kttsk....", "ommmktyskmmmo", "ytttktmskttty",
		"....ktmsk....", "....ktysk....", "....ktmsk....", "ommmktmskmmmo", "ytttktyskttty",
		"....ktmsk....", ".....ktk.....", "......k......"],
	"Tailgun": ["....ttrtt....", ".tttttrttttt.", "tyttmmmmmttyt", ".tttmbnbmttt.", "...tmbmnmt...",
		"...tmmmmmt...", "...tmnmnmt...", "....tmmmt....", ".....m.t.....", "....kmktk....",
		".....m.t.....", ".....m.t.....", ".....o.o....."],
	"Mines": ["......r......", "..r..ktk..r..", "..rkkmmmkkr..", "...kmtttsk...", "..kmtkkktsk..",
		".ktmkrrrktsk.", "rtmtkrwrktstr", ".ktmkrrrktsk.", "..kttkkktsk..", "...ktttssk...",
		"..rkkssskkr..", "..r..ktk..r..", "......r......"],
	"Nova": ["...tmkckmt...", "..ttmkckmtt..", ".tttmkckmttt.", "tmttkkckkttmt", "kkkkbcccbkkkk",
		"kkkkcwwwckkkk", "cccccwwwccccc", "kkkkcwwwckkkk", "kkkkbcccbkkkk", "tmttkkckkttmt",
		".tttskckssss.", "..ttskckstt..", "...tskckst..."],
	"Drones": ["....m...m....", "....t...t....", ".m..tkkkt..m.", "tmt.ktttk.tmt", "tmtttmmmtttmt",
		"tmtktbwbtktmt", "tmt.tbcbt.tmt", "tmtttbbbtttmt", "tmt.kttsk.tmt", "tct.kttsk.tct",
		".c..kotok..c.", ".....kbk.....", "......c......"],
	"repair": [".............", "....kkkkk....", "....kgggk....", "....kgggk....", ".kkkkgggkkkk.",
		".kgggggggggk.", ".kgggwwwgggk.", ".kgggggggggk.", ".kkkkgggkkkk.", "....kgggk....",
		"....kgggk....", "....kkkkk....", "............."],
	"life": ["..kkk...kkk..", ".krrrk.krrrk.", "krowrrkrrrrrk", "krwrrrrrrrrrk", "krorrrrrrrrpk",
		"krrrrrrrrrrpk", ".krrrrrrrrpk.", "..krrrrrrpk..", "...krrrrpk...", "....krrpk....",
		".....kpk.....", "......k......", "............."],
	"POINTER": ["......r......", "......r......", "...rrrrrrr...", "..r...r...r..", ".r....r....r.",
		".r...www...r.", "rrrrrwwwrrrrr", ".r...www...r.", ".r....r....r.", "..r...r...r..",
		"...rrrrrrr...", "......r......", "......r......"],
	"INVULNERABLE": ["......m......", "..mmmmmmmmm..", ".mmyyyyuuumm.", ".mywyyyuuuum.", ".myyyyyuuuum.",
		".myyyyyuuuum.", ".myyyyyuuuum.", "..myyyyuuum..", "..myyyyuuum..", "...myyyuum...",
		"....myyum....", ".....mym.....", "......m......"],
	"SLOW TIME": ["....kkkkk....", "..kkbbbbbkk..", ".kbbwwwwwbbk.", ".kbwwwkwwwbk.", "kbwwwwkwwwwbk",
		"kbwwwwkwwwwbk", "kbwwwwkkkwwbk", "kbwwwwwwwwwbk", "kbwwwwwwwwwbk", ".kbwwwwwwwbk.",
		".kbbwwwwwbbk.", "..kkbbbbbkk..", "....kkkkk...."],
	"MAGNET": [".kkkk...kkkk.", ".kwwk...kwwk.", ".kmmk...kmmk.", ".kkkk...kkkk.", ".kPPk...kPPk.",
		".kPPk...kPPk.", ".kPPk...kPPk.", ".kPPk...kPPk.", ".kPPPk.kPPPk.", ".kpPPPkPPPpk.",
		"..kpPPPPPpk..", "...kkpppkk...", ".....kkk....."],
	"REFLECTOR": ["o...........o", ".o.........o.", "..o...k...o..", ".oo..kvk..oo.", ".....kvk.....",
		"...kkvPvkk...", ".kkvvPPPvvkk.", "kvvPPPPPPPvvk", "kvPPkkkkkPPvk", "kvPk.....kPvk",
		"kvk.......kvk", "kk.........kk", "............."],
	"tier": ["......k......", ".....kXk.....", "....kXwXk....", "...kXXwXXk...", "..kXXkkkXXk..",
		".kXxk...kxXk.", ".kkk.kXk.kkk.", "....kXwXk....", "...kXXwXXk...", "..kXXkkkXXk..",
		".kXxk...kxXk.", ".kkk.....kkk.", "............."],
	"ammo": ["..k...k...k..", ".kok.kok.kok.", ".kyk.kyk.kyk.", ".kyk.kyk.kyk.", "kkkkkkkkkkkkk",
		"kheeeeeeeeehk", "kehyeeeeeyhek", "keeekkkkkeeek", "keeekyyykeeek", "keeekkkkkeeek",
		"keeeeeeeeeeek", "kdddddddddddk", "kkkkkkkkkkkkk"],
}


static func icon13(ci: CanvasItem, pos: Vector2, name: String, s := 1, col := WHITE) -> void:
	pos = pos.floor()
	for y in 13:
		for x in 13:
			var ch: String = ICONS13[name][y][x]
			if ch != ".":
				var c: Color = col if ch == "X" else (col.darkened(0.5) if ch == "x" else PAL13[ch])
				ci.draw_rect(Rect2(pos + Vector2(x, y) * s, Vector2(s, s)), c)


# What a crate is made of, if not steel: [body, edges]
const CASES := {"ammo": [Color("4a5a3a"), Color("2e3824")], "life": [Color("c98f2e"), Color("6b4316")]}


## Armored case centred on p, 21x23: riveted steel, bands in col, an ICONS13 icon in a dark window.
## The ammo box is olive with stencil stripes, the one with a life golden. lit: blink frame around it.
static func crate(ci: CanvasItem, p: Vector2, name: String, col: Color, lit: bool) -> void:
	p = p.floor() - Vector2(10, 11)
	var made: Array = CASES.get(name, [Color("4d5866"), Color("2a2f3a")])
	ci.draw_rect(Rect2(p + Vector2(4, 8), Vector2(21, 23)), Color(0, 0, 0, 0.3))  # shadow
	ci.draw_rect(Rect2(p + Vector2(0, 1), Vector2(21, 21)), INK)
	ci.draw_rect(Rect2(p + Vector2(1, 0), Vector2(19, 23)), INK)
	ci.draw_rect(Rect2(p + Vector2(1, 1), Vector2(19, 21)), made[0])
	ci.draw_rect(Rect2(p + Vector2(1, 20), Vector2(19, 2)), made[1])
	ci.draw_rect(Rect2(p + Vector2(1, 1), Vector2(19, 3)), col)
	ci.draw_rect(Rect2(p + Vector2(1, 18), Vector2(19, 2)), col)
	ci.draw_rect(Rect2(p + Vector2(1, 4), Vector2(19, 1)), made[1])
	ci.draw_rect(Rect2(p + Vector2(3, 5), Vector2(15, 13)), Color("10121e"))
	if name == "ammo":
		for x in range(1, 19, 4):
			ci.draw_rect(Rect2(p + Vector2(x, 1), Vector2(2, 3)), YELLOW)
	for r in [Vector2(2, 2), Vector2(18, 2), Vector2(2, 19), Vector2(18, 19)]:  # rivets
		ci.draw_rect(Rect2(p + r, Vector2.ONE), INK)
	icon13(ci, p + Vector2(4, 5), name, 1, col)
	if lit:
		ci.draw_rect(Rect2(p - Vector2(0.5, 0.5), Vector2(22, 24)), col, false, 1.0)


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


const RIM := 8


# weapon tier metals, [light, base, dark]: bronze, silver, gold
const TIER_METAL := [[Color("e8a870"), Color("c07a45"), Color("6a3a1e")], [WHITE, MIST, STEEL],
	[Color("fff1b8"), YELLOW, Color("b8742a")]]
const STAR := ["0001000", "0011100", "1111111", "0111110", "0011100", "0110110", "0100010"]


## Blade frame: big chamfers on two opposite corners, a double outline in the accent colour, a raised
## tab on the top edge, slashes in the lower-right chamfer, an optional status lamp. Returns the
## content rect (RIM px in).
static func frame(ci: CanvasItem, r: Rect2, accent := STEEL, led := Color(0, 0, 0, 0)) -> Rect2:
	r = Rect2(r.position.floor(), r.size.floor())
	var p := r.position
	var e := r.end
	var c := [12, 3, 12, 3]
	var cc := func(d: int) -> Array: return [maxi(c[0] - d, 0), maxi(c[1] - d, 0), maxi(c[2] - d, 0), maxi(c[3] - d, 0)]
	shape(ci, r, Color.BLACK, c)
	shape(ci, r.grow(-1), accent, cc.call(1))
	shape(ci, r.grow(-2), accent.darkened(0.35), cc.call(2))
	shape(ci, r.grow(-3), Color.BLACK, cc.call(3))
	shape(ci, r.grow(-4), Color("1a1e30"), cc.call(4))
	shape(ci, r.grow(-5), Color(accent, 0.45), cc.call(5))
	shape(ci, r.grow(-6), Color("10121e"), cc.call(6))
	_screen(ci, r.grow(-6), 6)
	var tab := Rect2(p.x + 16, p.y - 2, 34, 4)  # raised tab on the top edge
	shape(ci, tab.grow(1), Color.BLACK, [2, 2, 0, 0])
	shape(ci, tab, accent, [1, 1, 0, 0])
	ci.draw_rect(Rect2(tab.position.x + 2, tab.position.y, tab.size.x - 4, 1), accent.lightened(0.5))
	for i in 3:  # slashes along the lower-right chamfer
		var q := Vector2(e.x - 22 - i * 5, e.y - 2)
		for j in 3:
			ci.draw_rect(Rect2(q + Vector2(j, -j), Vector2.ONE), accent.lightened(0.3))
	_lamp(ci, Vector2(e.x - 16, p.y + 1), led)
	return r.grow(-RIM)


## Rank insignia for a weapon tier 1-3 in badge r, richer each tier (t: time, animates): a big
## bronze star; silver with two small stars beside it; gold in a laurel wreath with a glow.
static func insignia(ci: CanvasItem, r: Rect2, tier: int, t: float) -> void:
	r = Rect2(r.position.floor(), r.size.floor())
	tier = clampi(tier, 1, 3)
	var m: Array = TIER_METAL[tier - 1]
	if tier >= 3:
		_halo(ci, r, m[1], t, 6)
	shape(ci, r, Color.BLACK, [6, 1, 6, 1])
	shape(ci, r.grow(-1), m[2], [5, 0, 5, 0])
	shape(ci, r.grow(-2), m[2].darkened(0.7), [4, 0, 4, 0])
	var c := r.get_center().floor()
	var spots := []
	if tier >= 3:  # laurel
		var px := {}
		for side in [-1, 1]:
			for i in 6:
				var a := deg_to_rad(100 + i * 15)
				var q := (c + Vector2(side * cos(a) * 11, sin(a) * 11)).floor()
				px[q] = GREEN
				px[q + Vector2(-side, -1)] = Color("38b764")
		_sprite(ci, px)
	var big := c + Vector2(-7, -8 if tier >= 3 else -7)
	_star(ci, big, m, 2)
	spots.append(big + Vector2(7, 0))
	if tier == 2:
		for q in [c + Vector2(-12, 4), c + Vector2(5, 4)]:
			_star(ci, q, m, 1)
			spots.append(q + Vector2(3, 0))
	if tier >= 2:
		_twinkle(ci, spots, m[0], t)


## Scanlines and glare over a screen area with cut corners c.
static func _screen(ci: CanvasItem, s: Rect2, c := 3) -> void:
	for y in range(0, int(s.size.y), 2):
		var l := maxi(0, maxi(c - y, c - (int(s.size.y) - 1 - y)))
		ci.draw_rect(Rect2(s.position.x + l, s.position.y + y, s.size.x - 2 * l, 1), Color(NAVY, 0.28))
	for i in mini(int(s.size.y) - 2, 14):
		ci.draw_rect(Rect2(s.position.x + 4 + 14 - i, s.position.y + 1 + i, 1, 1), Color(1, 1, 1, 0.06))


static func _lamp(ci: CanvasItem, l: Vector2, led: Color) -> void:
	if led.a <= 0:
		return
	ci.draw_rect(Rect2(l + Vector2(-1, -1), Vector2(7, 5)), Color(led, 0.18))
	shape(ci, Rect2(l, Vector2(5, 3)), Color.BLACK, [1, 1, 1, 1])
	ci.draw_rect(Rect2(l + Vector2(1, 1), Vector2(3, 1)), led)
	ci.draw_rect(Rect2(l + Vector2(1, 1), Vector2.ONE), led.lightened(0.6))


static func _halo(ci: CanvasItem, r: Rect2, col: Color, t: float, cut := 4) -> void:
	var pulse := 0.12 + 0.1 * sin(t * 3.0)
	shape(ci, r.grow(2), Color(col, pulse), [cut + 2, cut + 2, cut + 2, cut + 2])
	shape(ci, r.grow(1), Color(col, pulse), [cut + 1, cut + 1, cut + 1, cut + 1])


## Twinkle hopping between spots.
static func _twinkle(ci: CanvasItem, spots: Array, col: Color, t: float) -> void:
	var p: Vector2 = spots[int(t * 1.3) % spots.size()]
	var a := pow(maxf(0.0, sin(fmod(t * 1.3, 1.0) * PI)), 3.0)
	ci.draw_rect(Rect2(p + Vector2(-2, 0), Vector2(5, 1)), Color(col, a * 0.8))
	ci.draw_rect(Rect2(p + Vector2(0, -2), Vector2(1, 5)), Color(col, a * 0.8))
	ci.draw_rect(Rect2(p, Vector2.ONE), Color(WHITE, a))


## Draws pixels {Vector2: Color} with a 1-px black outline.
static func _sprite(ci: CanvasItem, px: Dictionary) -> void:
	for q in px:
		ci.draw_rect(Rect2(q - Vector2.ONE, Vector2(3, 3)), Color.BLACK)
	for q in px:
		ci.draw_rect(Rect2(q, Vector2.ONE), px[q])


static func _star(ci: CanvasItem, q: Vector2, m: Array, k: int) -> void:
	for y in STAR.size():
		for x in 7:
			if STAR[y][x] == "1":
				ci.draw_rect(Rect2(q + Vector2(x, y) * k - Vector2.ONE, Vector2(k + 2, k + 2)), Color.BLACK)
	for y in STAR.size():
		for x in 7:
			if STAR[y][x] == "1":
				var col: Color = m[0] if x < 3 or (x == 3 and y < 3) else (m[1] if y < 5 else m[2])
				ci.draw_rect(Rect2(q + Vector2(x, y) * k, Vector2(k, k)), col)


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
	var w := text_width(label) + 8
	var face := YELLOW if lit else MIST
	shape(ci, Rect2(pos, Vector2(w, 13)), Color.BLACK, [1, 1, 1, 1])
	ci.draw_rect(Rect2(pos + Vector2(1, 1), Vector2(w - 2, 10)), face)
	ci.draw_rect(Rect2(pos + Vector2(2, 1), Vector2(w - 4, 1)), face.lightened(0.5))
	ci.draw_rect(Rect2(pos + Vector2(1, 11), Vector2(w - 2, 1)), face.darkened(0.5))
	text(ci, pos + Vector2(4, 3), label, INK, 1, false)  # 1 px of face on every side of the label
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


## Dark bay for a picture, with a faint glow in col behind it.
static func well(ci: CanvasItem, r: Rect2, col: Color) -> void:
	plate(ci, r, Color("0b0d16"), col, col.darkened(0.7), 3)
	for i in 5:
		ci.draw_circle(r.get_center(), (r.size.x / 2.0 - 1.0) * (1.0 - 0.15 * i), Color(col, 0.05))


## Recessed bay with cut corners (menu button, a card's button); lit = selected.
static func slot(ci: CanvasItem, r: Rect2, lit: bool, col: Color, shear := 0.0) -> void:
	if lit:
		plate(ci, r, col.darkened(0.62), col, col.darkened(0.8), 3, shear)
	else:
		plate(ci, r, Color("191b29"), Color("0b0c14"), Color(STEEL, 0.7), 3, shear)
