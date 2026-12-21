extends RefCounted
## CPU copy of the Earth ground's classification (stages/earth.gdshaderinc, drawn by terrain.gdshader), so the game
## knows what a wreck hits (kind) and where buildings stand (site). The other stages' ground scripts in stages/ extend it.
## Uses Vector2/Vector3 (32-bit floats) like the GPU; tiny precision differences can only flip
## pixels sitting right on a biome edge. Keep in sync with the shader.

const SEA := 0.47

var seed := 0.0


func _hash(p: Vector2) -> float:
	var p3 := Vector3(p.x, p.y, p.x) + Vector3.ONE * (seed * 1000.0)
	p3 = (p3 * 0.1031)
	p3 -= p3.floor()
	p3 += Vector3.ONE * p3.dot(Vector3(p3.y, p3.z, p3.x) + Vector3.ONE * 33.33)
	var v := (p3.x + p3.y) * p3.z
	return v - floorf(v)


func _noise(p: Vector2) -> float:
	var i := p.floor()
	var f := p - i
	var u := f * f * (Vector2(3, 3) - 2.0 * f)
	return lerpf(lerpf(_hash(i), _hash(i + Vector2(1, 0)), u.x), lerpf(_hash(i + Vector2(0, 1)), _hash(i + Vector2(1, 1)), u.x), u.y)


func _fbm(p: Vector2) -> float:
	var v := 0.0
	var a := 0.5
	for i in 5:
		v += a * _noise(p)
		p = p * 2.03 + Vector2(17.1, 9.2)
		a *= 0.5
	return v


func _elevation(w: Vector2) -> float:
	return 0.7 * _fbm(w / 420.0) + 0.3 * _fbm(w / 90.0 + Vector2(31, 31))


## "water", "sand" (beach, steppe, desert) or "land" at ground-rect pixel `px` for a given scroll.
func kind(px: Vector2, scroll: float) -> String:
	return kind_w(px.floor() - Vector2(0, floorf(scroll)))


## Same, at world pixel w (ground-rect pixel minus the scroll).
func kind_w(w: Vector2) -> String:
	var e := _elevation(w)
	if e < SEA:
		return "water"
	if e < SEA + 0.012:
		return "sand"
	if e < 0.66 and absf(_fbm(w / 380.0 + Vector2(100, 100)) - 0.5) < 0.006 + 0.004 * _noise(w / 40.0):
		return "water"
	if e < 0.6 and _fbm(w / 110.0 + Vector2(200, 200)) > 0.7:
		return "water"
	if e > 0.63:
		return "land"  # hills, rock, snow
	var m := _fbm(w / 300.0 + Vector2(50, 50))
	return "sand" if m <= 0.42 else "land"


## Px from world pixel w to the nearest road centre line (the shader's road(); its fwidth is the
## sum of the 1-px differences across and down).
func road_px(w: Vector2) -> float:
	var best := INF
	for f in [[260.0, 300.0], [430.0, 600.0]]:
		var o: Vector2 = Vector2.ONE * f[1]
		var a: float = _fbm(w / f[0] + o) - 0.5
		var fw: float = absf(_fbm((w + Vector2(1, 0)) / f[0] + o) - 0.5 - a) + absf(_fbm((w + Vector2(0, 1)) / f[0] + o) - 0.5 - a)
		best = minf(best, absf(a) / maxf(fw, 1e-5))
	return best


## A spot for a building beside a road: plain land (not hills, woods are fine), in a settled
## area, 4..16 px off the nearest road. Returns 0 for none, else 1 + a style index (0..2).
func site(w: Vector2) -> int:
	if _fbm(w / 240.0 + Vector2(700, 700)) < 0.5:  # villages come in patches
		return 0
	if kind_w(w) != "land" or _elevation(w) > 0.63:
		return 0
	var d := road_px(w)
	if d < 5.0 or d > 16.0:
		return 0
	return 1 + int(_hash(w.floor() + Vector2(9, 9)) * 3.0) % 3
