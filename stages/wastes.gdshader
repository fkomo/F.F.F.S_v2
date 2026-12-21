shader_type canvas_item;
// Alien wastes stage: the outskirts of the alien world, reddish and uninhabitable (stages/wastes.gdshaderinc).
// No elevation map and no water.

uniform vec2 size = vec2(736.0, 496.0);
uniform float scroll = 0.0;
uniform float dim = 0.62;

#include "res://stages/noise.gdshaderinc"
#include "res://stages/wastes.gdshaderinc"

void fragment() {
	vec2 w = floor(UV * size) - vec2(0.0, floor(scroll));
	COLOR = vec4(wastes(w, TIME) * (0.95 + 0.06 * hash(w)) * dim / 0.62 * 0.82, 1.0);
}
