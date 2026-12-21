shader_type canvas_item;
// Ship and debris shadows in the clouds stage (destructible.make_shadow): a shadow only shows where a cloud
// is under it, fainter on a see-through veil. main.gd feeds scroll, seed and origin (the ground rect's position).

uniform float scroll = 0.0;
uniform vec2 origin = vec2(0.0);

#include "res://stages/noise.gdshaderinc"
#include "res://stages/clouds.gdshaderinc"

varying vec2 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	vec2 px = floor(world - origin);
	float lo = cover(cloud_low(px - vec2(0.0, floor(scroll * LOW_K))), LOW);
	float hi = cover(cloud_high(px - vec2(0.0, floor(scroll * HIGH_K))), HIGH);
	COLOR = vec4(c.rgb, c.a * max(lo, hi));
}
