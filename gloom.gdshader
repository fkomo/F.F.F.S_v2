shader_type canvas_item;
// The dark the Black Sun makes (black_sun.gd, main._update_gloom): black over everything below the fx layer, but for the shafts of light out of
// the holes in its shell, a glow round it, the player's own lamp and up to 16 more. In four dithered steps, on the game's pixels.

uniform vec2 view = vec2(960.0, 540.0);
uniform float dark = 0.0;
uniform vec2 sun = vec2(480.0, 160.0);
uniform float turned = 0.0;
uniform float holes[12];  // 0..1: how far each sector is open; the first from 0 to 30 degrees
uniform vec3 lamps[16];  // x, y, radius; 0: none

float bayer(vec2 p) {
	ivec2 q = ivec2(mod(p, 4.0));
	int m[16] = int[](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	return (float(m[q.y * 4 + q.x]) + 0.5) / 16.0;
}

void fragment() {
	vec2 p = floor(UV * view) + 0.5;
	vec2 to = p - sun;
	float d = length(to);
	float a = mod(atan(to.y, to.x) - turned, TAU);
	float ray = 0.0;
	for (int k = 0; k < 12; k++) {
		float off = abs(mod(a - (float(k) + 0.5) * TAU / 12.0 + PI, TAU) - PI);
		float wide = 0.06 + 0.24 * holes[k];
		if (holes[k] > 0.02) {
			ray = max(ray, (1.0 - smoothstep(wide * 0.75, wide * 1.1, off)) * (0.55 + 0.45 * holes[k]));
		}
	}
	ray *= 1.0 - 0.55 * smoothstep(150.0, 700.0, d);
	float light = max(ray, 0.62 * (1.0 - smoothstep(110.0, 215.0, d)));
	for (int i = 0; i < 16; i++) {
		if (lamps[i].z > 0.0) {
			light = max(light, 1.0 - smoothstep(lamps[i].z * 0.35, lamps[i].z, distance(p, lamps[i].xy)));
		}
	}
	light = floor(clamp(light, 0.0, 1.0) * 5.0 + bayer(p)) / 5.0;
	float warm = min(ray, 1.0) * 0.13 * dark;
	float black = dark * (1.0 - min(light, 1.0));
	COLOR = vec4(mix(vec3(0.01, 0.01, 0.03), vec3(1.0, 0.62, 0.22), warm / max(warm + black, 0.001)), min(1.0, warm + black));
}
