shader_type canvas_item;
// Alien city stage: highly urbanised but organic. Curved blocks of uneven size (Voronoi on warped coordinates)
// between dark streets; inside each block, rectangular buildings on a straight grid turned its own way, flat
// roofs of two muted slate-violet tones at different heights with cast shadows, taller in the dense core.
// A few beacons and glowing wells; patches of dark teal alien growth with rare glowing specks; one winding
// canal of cyan light, the only strong colour. stages/city.gd mirrors the streets and the canal; the
// destructible buildings beside the streets are drawn by main.gd on the crash-site layer.

uniform vec2 size = vec2(736.0, 496.0);
uniform float scroll = 0.0;
uniform float dim = 0.62;

#include "res://stages/noise.gdshaderinc"
#include "res://stages/city.gdshaderinc"

// Height 0..1 of the roof over block-local grid cell g of block id, 0 = alley.
float roof(vec2 id, vec2 g, float core) {
	return 0.25 + 0.75 * hash(g + id * 7.0) * (0.5 + 0.5 * core);
}

void fragment() {
	vec2 w = floor(UV * size) - vec2(0.0, floor(scroll));
	vec4 v = blocks(w);
	vec3 c;
	float core = smoothstep(0.4, 0.65, fbm(w / 520.0 + 3.0));
	if (v.y * BLOCK < STREET) {
		c = vec3(0.06, 0.07, 0.09);
		if (v.y * BLOCK > STREET - 1.0) c = vec3(0.1, 0.1, 0.13);
	} else if (growth(w, v.zw)) {
		float k = tone(fbm(w / 14.0 + 4.0), 3.0, w);
		c = mix(vec3(0.04, 0.12, 0.12), vec3(0.08, 0.19, 0.18), k / 2.0);
		if (hash(w + 5.0) > 0.996) c = vec3(0.3, 0.85, 0.7);
	} else {
		// the block's own grid, turned its own way
		float a = hash(v.zw + 3.0) * 3.14159;
		mat2 rot = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
		float cell = 6.0 + floor(hash(v.zw + 4.0) * 4.0);
		vec2 q = rot * w;
		vec2 g = floor(q / cell);
		vec2 f = q - g * cell;
		float h = roof(v.zw, g, core);
		bool alley = f.x < 1.0 || f.y < 1.0;
		vec3 lo = vec3(0.24, 0.21, 0.3);
		vec3 hi = vec3(0.33, 0.29, 0.4);
		c = h > 0.6 ? hi : lo;
		c *= 0.85 + 0.25 * h;
		if (alley) c = vec3(0.1, 0.09, 0.13);
		// cast shadow: a taller roof up-left of this pixel (in screen space)
		vec2 s = rot * (w - vec2(2.0, 3.0));
		vec2 gs = floor(s / cell);
		if (gs != g && roof(v.zw, gs, core) > h + 0.15) c *= 0.62;
		else if (!alley && (f.x < 2.0 || f.y < 2.0)) c *= 1.1;  // lit roof edge
		if (!alley && hash(g + v.zw * 3.0) > 0.992 && f.x > 2.0 && f.x < 3.0 && f.y > 2.0 && f.y < 3.0) {
			c = sin(TIME * 3.0 + hash(g) * 20.0) > 0.0 ? vec3(0.95, 0.45, 0.6) : vec3(0.4, 0.2, 0.3);  // beacon
		}
		// glowing well in some blocks
		vec2 centre = (v.zw + hash2(v.zw)) * BLOCK;
		if (hash(v.zw + 8.0) > 0.86) {
			float d = length(warp(w) - centre);
			if (d < 5.0) c = d < 2.5 ? vec3(0.45, 0.9, 0.85) : vec3(0.12, 0.35, 0.36);
		}
	}
	float cd = canal(w);
	if (cd < CANAL) c = cd < CANAL - 1.0 ? vec3(0.3, 0.8, 0.85) : vec3(0.15, 0.45, 0.5);
	else if (cd < CANAL + 2.0) c = vec3(0.05, 0.12, 0.14);
	COLOR = vec4(c * (0.95 + 0.06 * hash(w)) * dim / 0.62 * 0.82, 1.0);
}
