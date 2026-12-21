extends "res://terrain.gd"
## CPU copy of what the alien wastes are made of (stages/wastes.gdshaderinc): the rose sand seas raise
## dust, the crust and the glass flows burn. No water. Keep in sync with the shader.

const SAND := 0.56


func kind_w(w: Vector2) -> String:
	var s := _fbm(w / 260.0 + Vector2(300, 300)) + 0.04 * (_noise(w / 5.0 + Vector2(3, 3)) - 0.5)
	return "sand" if s > SAND else "land"


func site(_w: Vector2) -> int:
	return 0
