extends RefCounted
## CPU copy of the ground classification in terrain.gdshader, so the game knows what a wreck hits.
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
	var w := px.floor() - Vector2(0, floorf(scroll))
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
