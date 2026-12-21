shader_type canvas_item;
// Endless top-down Earth ground, generated per pixel from noise (stages/earth.gdshaderinc); scrolls by moving
// `scroll`. The Earth stage; the clouds and edge-of-space stages show the same ground far below.

uniform vec2 size = vec2(736.0, 496.0);  // rect size in px
uniform float scroll = 0.0;  // px the ground has moved down
uniform float dim = 0.62;  // keep the ground darker than the action

#include "res://stages/noise.gdshaderinc"
#include "res://stages/earth.gdshaderinc"

void fragment() {
	vec2 w = floor(UV * size) - vec2(0.0, floor(scroll));  // world pixel
	COLOR = vec4(earth(w, TIME) * dim, 1.0);
}
