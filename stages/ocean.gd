extends "res://terrain.gd"
## The ocean stage's ground (stages/ocean.gdshader): water everywhere, so every crash is a splash and
## leaves an oil slick, and nothing is built on it.


func kind_w(_w: Vector2) -> String:
	return "water"


func site(_w: Vector2) -> int:
	return 0
