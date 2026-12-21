extends "res://terrain.gd"
## CPU copy of the alien city's streets and canal (stages/city.gdshaderinc): the canal splashes, the rest
## burns, and site() places the destructible buildings beside the streets. Keep in sync with the shader.

const BLOCK := 48.0
const STREET := 2.5
const CANAL := 3.0


func _hash2(p: Vector2) -> Vector2:
	return Vector2(_hash(p), _hash(p + Vector2(19.19, 19.19)))


func warp(w: Vector2) -> Vector2:
	return w + 26.0 * Vector2(_fbm(w / 160.0 + Vector2.ONE), _fbm(w / 160.0 + Vector2(9, 9))) - Vector2(13, 13)


## [px from w to the nearest street's centre line (the Voronoi F2 - F1 distance), block id]
func street(w: Vector2) -> Array:
	var p := warp(w) / BLOCK
	var i := p.floor()
	var d1 := 9.0
	var d2 := 9.0
	var id := Vector2.ZERO
	for y in range(-1, 2):
		for x in range(-1, 2):
			var c := i + Vector2(x, y)
			var d := (c + _hash2(c) - p).length()
			if d < d1:
				d2 = d1
				d1 = d
				id = c
			elif d < d2:
				d2 = d
	return [(d2 - d1) * BLOCK, id]


func growth(w: Vector2, id: Vector2) -> bool:
	return _hash(id + Vector2(2, 2)) > 0.88 or _fbm(w / 110.0 + Vector2(40, 40)) > 0.68


func canal_px(w: Vector2) -> float:
	var s := Vector2(900.0, 1700.0)
	var o := Vector2(77, 77)
	var a := _fbm(w / s + o) - 0.5
	var g := absf(_fbm((w + Vector2(1, 0)) / s + o) - 0.5 - a) + absf(_fbm((w + Vector2(0, 1)) / s + o) - 0.5 - a)
	return absf(a) / maxf(g, 1e-5)


func kind_w(w: Vector2) -> String:
	return "water" if canal_px(w) < CANAL else "land"


## A tower beside a street: 3..8 px off its centre line, inside a built-up block, clear of the canal.
## 0 for none, else 4 + a style index (3: tower, 4: dome with a beacon).
func site(w: Vector2) -> int:
	var s: Array = street(w)
	if s[0] < STREET + 2.0 or s[0] > STREET + 6.0 or growth(w, s[1]) or canal_px(w) < CANAL + 4.0:
		return 0
	if _hash(w.floor() + Vector2(5, 5)) > 0.55:
		return 0
	return 4 if _hash(w.floor() + Vector2(9, 9)) < 0.7 else 5
