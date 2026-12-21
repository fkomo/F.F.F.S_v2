shader_type canvas_item;
// Space stage: black into very dark purple nebula with magenta hot spots, banded with ordered dither instead
// of smooth gradients, and faint dust lanes. Stars in three layers (dim specks, bright pixels, a few crosses),
// tinted blue / white / warm, each scrolling at its own speed; a far asteroid belt of specks. No planet.

uniform vec2 size = vec2(736.0, 496.0);
uniform float scroll = 0.0;
uniform float dim = 0.62;

#include "res://stages/noise.gdshaderinc"

vec3 tint(float h) {
	return h < 0.33 ? vec3(0.7, 0.8, 1.0) : (h < 0.8 ? vec3(1.0) : vec3(1.0, 0.85, 0.65));
}

void fragment() {
	vec2 px = floor(UV * size);
	vec2 wn = px - vec2(0.0, floor(scroll * 0.15));
	vec2 n = wn / 240.0;
	n += 0.6 * vec2(fbm(n * 1.3 + 3.0), fbm(n * 1.3 + 8.0));  // warped
	float v = smoothstep(0.42, 0.78, fbm(n + 40.0));
	if (abs(fbm(wn / 130.0 + 7.0) - 0.5) < 0.014) v *= 0.75;  // dust lanes
	vec3 neb[5] = vec3[](vec3(0.015, 0.01, 0.025), vec3(0.045, 0.02, 0.07), vec3(0.08, 0.035, 0.12),
		vec3(0.13, 0.05, 0.18), vec3(0.24, 0.07, 0.26));
	float t = tone(v * 0.85 + 0.15 * smoothstep(0.7, 0.9, fbm(wn / 70.0 + 12.0)) * v, 5.0, px);
	vec3 c = neb[int(t)];
	// far belt: specks in a slow band
	vec2 wb = px - vec2(0.0, floor(scroll * 0.4));
	if (fbm(vec2(wb.x / 500.0, wb.y / 160.0) + 20.0) > 0.56 && hash(wb + 41.0) > 0.985) c = vec3(0.22, 0.19, 0.18);
	// stars: dim specks, bright pixels, crosses; nearer layers scroll faster
	vec2 w1 = px - vec2(0.0, floor(scroll * 0.3));
	if (hash(w1 + 11.0) > 0.995) c = max(c, tint(hash(w1 + 2.0)) * 0.35);
	vec2 w2 = px - vec2(0.0, floor(scroll * 0.6));
	if (hash(w2 + 23.0) > 0.9985) c = max(c, tint(hash(w2 + 5.0)) * 0.85);
	vec2 w3 = px - vec2(0.0, floor(scroll * 1.0));
	vec2 cell = floor(w3 / 40.0);
	if (hash(cell + 31.0) > 0.86) {
		vec2 at = cell * 40.0 + floor(hash2(cell + 7.0) * 34.0) + 3.0;
		vec2 d = abs(w3 - at);
		float twinkle = 0.75 + 0.25 * sin(TIME * 3.0 + hash(cell) * 30.0);
		vec3 sc = tint(hash(cell + 9.0)) * twinkle;
		if (d.x + d.y < 0.5) c = sc;
		else if ((d.x < 0.5 && d.y < 2.5) || (d.y < 0.5 && d.x < 2.5)) c = max(c, sc * 0.45);
	}
	COLOR = vec4(c * dim / 0.62, 1.0);
}
