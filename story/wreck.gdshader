shader_type canvas_item;
// Story picture: rose dunes at nightfall, the alien city on the horizon, and a wreck in the sand (pictures.gd draws it).

#include "res://story/common.gdshaderinc"

const float SKYLINE = 120.0;

float dune(float x, float i) {  // y of the crest of row i
	if (i == 3.0) return 166.0 + 7.0 * sin(x / 61.0 + 1.75) + 5.0 * (fbm(vec2(x / 50.0, 15.0)) - 0.5);  // the near one, over the wreck's nose
	return SKYLINE + 4.0 + 17.0 * i + 13.0 * i * i * 0.3 + (7.0 + 5.0 * i) * sin(x / (47.0 + 26.0 * i) + i * 2.4) + 6.0 * (fbm(vec2(x / 60.0, i * 5.0)) - 0.5);
}

void fragment() {
	vec2 p = spot(UV);
	vec3 c = vec3(0.0);
	float seen = front ? 0.0 : 1.0;
	vec3 haze = vec3(0.62, 0.2, 0.4);
	if (!front) {
		float k = clamp(p.y / SKYLINE, -0.4, 1.0);
		c = mix(vec3(0.045, 0.02, 0.11), vec3(0.24, 0.06, 0.27), smoothstep(-0.1, 0.65, k));
		c = mix(c, haze, smoothstep(0.5, 1.0, k));
		c += stars(p, 1.2) * smoothstep(0.7, 0.1, k);
		// the mothership over the city, and the light it stands on
		vec2 z = p - vec2(150.0, 42.0);
		float beam = smoothstep(9.0 + z.y * 0.05, 0.0, abs(z.x)) * step(0.0, z.y);
		c += vec3(1.0, 0.45, 0.85) * beam * (0.3 + 0.12 * sin(time * 2.0) + 0.1 * noise(vec2(p.x / 3.0, p.y / 9.0 + time * 3.0)));
		c += vec3(0.8, 0.25, 0.65) * exp(-length(z * vec2(0.5, 1.2)) / 26.0) * 0.5;
		vec2 e = z / vec2(62.0, 11.0);
		if (dot(e, e) < 1.0 || (abs(z.x) < 25.0 && z.y < 0.0 && z.y > -14.0 + abs(z.x) * 0.3)) {
			c = vec3(0.075, 0.035, 0.12) + vec3(0.09, 0.05, 0.1) * step(z.y, -3.0);
			if (abs(z.y - 2.0) < 1.0 && mod(floor(z.x + time * 3.0), 6.0) < 2.0) c = vec3(1.0, 0.8, 0.5);
			if (dot(e, e) > 0.86 && z.y > 0.0) c = vec3(0.7, 0.24, 0.55);
			if (z.y < -4.0 && hash(floor(z) + 2.0) > 0.86) c = vec3(1.0, 0.62, 0.72);
		}
		for (float i = 0.0; i < 3.0; i++) {  // the city: rows of towers
			float wide = 7.0 + 3.0 * i;
			float cell = floor(p.x / wide);
			float h = hash(vec2(cell, 90.0 + i));
			float mid = exp(-pow((p.x - 150.0) / (120.0 - 14.0 * i), 2.0));
			float high = (10.0 + 58.0 * h * h) * mid * (1.0 - 0.2 * i) - 2.0;
			float x = mod(p.x, wide);
			if (h > 0.7) high *= 1.0 - 0.5 * abs(x - wide * 0.5) / wide;  // spires
			float up = SKYLINE + 5.0 - p.y;
			if (high > 3.0 && up < high && x > 0.5) {
				c = mix(vec3(0.42, 0.13, 0.34), vec3(0.1, 0.035, 0.14), i / 2.0);
				if (x < 1.5) c += 0.07;
				if (mod(x, 2.0) < 1.0 && mod(p.y, 3.0) < 1.0 && hash(p + i * 7.0 + 0.1 * floor(time * 0.4 + hash(p))) > 0.66 - 0.12 * i) c = mix(vec3(1.0, 0.72, 0.42), vec3(1.0, 0.5, 0.8), hash(vec2(cell, 4.0)));
			}
		}
		c = mix(c, haze, 0.55 * smoothstep(SKYLINE - 22.0, SKYLINE + 4.0, p.y));
	}
	for (float i = front ? 3.0 : 0.0; i < (front ? 4.0 : 3.0); i++) {
		float deep = p.y - dune(p.x, i);
		if (deep < 0.0) continue;
		seen = 1.0;
		float n = i / 3.0;
		float slope = dune(p.x + 2.0, i) - dune(p.x - 2.0, i);
		float lit = clamp(0.5 - slope * 0.22, 0.0, 1.0);  // the last light comes from the left
		vec3 sand = mix(vec3(0.27, 0.1, 0.25), vec3(0.78, 0.36, 0.42), lit * smoothstep(34.0 + 10.0 * i, 0.0, deep));
		float rip = fract((p.y * 1.3 + 0.3 * p.x * sign(slope) + 12.0 * fbm(p / (30.0 + 14.0 * i))) / (3.0 + 1.3 * i));
		sand *= rip < 0.28 ? 1.16 : (rip > 0.76 ? 0.84 : 1.0);
		if (deep < 1.0) sand = mix(vec3(0.62, 0.26, 0.42), vec3(1.0, 0.62, 0.56), lit);
		c = mix(sand * (1.0 - 0.32 * n), haze, 0.5 * (1.0 - n) * (1.0 - n));
	}
	vec2 g = vec2(p.x - time * 34.0, p.y + 2.0 * sin(p.x / 40.0));  // sand smoking off the crests
	if (noise(vec2(g.x / 40.0, g.y / 2.0)) * smoothstep(110.0, 165.0, p.y) > 0.8 && hash(floor(g / vec2(2.0, 1.0))) > 0.5) {
		c = seen > 0.0 ? mix(c, vec3(1.0, 0.6, 0.6), 0.4) : vec3(0.9, 0.5, 0.52);
		seen = max(seen, 0.45);
	}
	COLOR = vec4(crush(c, p), seen);
}
