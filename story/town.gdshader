shader_type canvas_item;
// Story picture: morning over a ruined town. As the talk goes on a black wing slides in from above and takes the sun.

#include "res://story/common.gdshaderinc"

const vec2 SUN = vec2(318.0, 60.0);
const float ROWS = 4.0;  // of houses; the last one is in front

float ridge(float x, float row, float wide, float high) {
	return high * (fbm(vec2(x / wide, row)) - 0.5);
}

// Row i of houses at p: how it is lit (x: 0..1), what it is (y: 0 nothing, 1 wall, 2 roof, 3 window, 4 rubble), px below its edge (z).
vec3 houses(vec2 p, float i, float foot, float wide, float high) {
	vec3 got = vec3(0.0);
	float cell = floor(p.x / wide);
	for (float n = cell - 1.0; n <= cell + 1.0; n++) {
		vec2 h = hash2(vec2(n, 20.0 + i));
		vec2 g = hash2(vec2(n, 50.0 + i));
		if (h.x < 0.16) continue;
		float w = wide * (0.7 + 0.45 * h.y);
		float left = (n + 0.15 * g.x) * wide;
		float x = (p.x - left) / w;
		if (x < 0.0 || x > 1.0) continue;
		float tall = high * (0.55 + 0.6 * g.x);
		float up = foot - p.y;  // over the ground
		bool gable = g.y > 0.45;
		float roof = tall * 0.62 * (gable ? 1.0 - abs(x - 0.5) * 2.0 : min(1.0, min(x, 1.0 - x) * 3.2));
		float top = tall + roof;
		if (h.y > 0.52) {  // hit: a ragged piece is missing
			float bite = 0.35 + 0.5 * hash(vec2(n, 3.0 + i));
			float side = g.y > 0.7 ? x : 1.0 - x;
			top = min(top, tall * (0.42 + 1.4 * max(0.0, side - bite)) + wide * 0.13 * noise(vec2(p.x / 2.5, n)));
		}
		if (up > top) continue;
		float kind = up > tall ? 2.0 : 1.0;
		vec2 at = vec2(x * w, up);
		float step_ = max(4.0, wide * 0.2);
		if (kind == 1.0 && mod(at.x, step_) > step_ * 0.35 && mod(at.x, step_) < step_ * 0.7 && mod(at.y, step_ * 1.25) > step_ * 0.35 && mod(at.y, step_ * 1.25) < step_ * 0.95
				&& x > 0.08 && x < 0.92 && up < tall - 1.5) kind = 3.0;
		float lit = kind == 2.0 ? ((x < 0.5) == (SUN.x < p.x) ? 0.95 : 0.35) : 0.25 + 0.5 * step(x * sign(SUN.x - p.x) + (SUN.x > p.x ? 0.0 : 1.0), 0.0) + 0.45 * smoothstep(0.75, 1.0, SUN.x > p.x ? x : 1.0 - x);
		got = vec3(lit, kind, top - up);
	}
	float heap = foot - 1.5 - high * 0.22 * noise(vec2(p.x / 5.0, 90.0 + i)) * noise(vec2(p.x / 21.0, 30.0 + i));
	if (p.y > heap) got = vec3(0.35 + 0.4 * hash(floor(p / 2.0) + i), 4.0, p.y - heap);
	return got;
}

// The flying wing seen from below. up: px it is still above its place.
float wing(vec2 p, float up) {  // px behind its front edge, negative where it isn't
	vec2 q = vec2(abs(p.x - 268.0), p.y + up);
	float front_ = 80.0 - q.x * 0.2;
	return front_ - q.y;
}

void fragment() {
	vec2 p = spot(UV);
	float dark = smoothstep(0.42, 0.74, told);
	float up = 112.0 * (1.0 - smoothstep(0.3, 0.76, told));
	vec2 q = p - SUN;
	float r = length(q);
	vec3 c = vec3(0.0);
	float seen = front ? 0.0 : 1.0;
	vec3 gloom = mix(vec3(1.0), vec3(0.3, 0.36, 0.55), dark);
	if (!front) {
		float k = clamp(p.y / 128.0, 0.0, 1.0);
		c = mix(vec3(0.2, 0.42, 0.66), vec3(0.98, 0.78, 0.52), k * k * 0.9 + 0.1 * k);
		c += vec3(1.0, 0.62, 0.25) * exp(-r / 46.0) * 0.6;
		vec2 cp = vec2(p.x / 62.0 + time * 0.01, p.y / 15.0);  // morning clouds, lit from the sun
		float cl = fbm(cp + 60.0);
		float lit = clamp((cl - fbm(cp + 60.0 - vec2(normalize(q).x * 0.12, normalize(q).y * 0.4))) * 4.0 + 0.5, 0.0, 1.0);
		c = mix(c, mix(vec3(0.62, 0.5, 0.58), vec3(1.0, 0.92, 0.78), lit), smoothstep(0.52, 0.64, cl) * smoothstep(135.0, 40.0, p.y) * 0.9);
		if (r < 13.0) c = vec3(2.6, 2.5, 2.1);
		else c += vec3(1.0, 0.85, 0.5) * exp(-(r - 13.0) / 7.0) * 0.8;
		c *= gloom;
		float back = wing(p, up);
		if (back > 0.0) {
			vec2 g = vec2(p.x - 268.0, back);
			c = vec3(0.045, 0.04, 0.065) + 0.02 * step(0.5, hash(floor(g / vec2(17.0, 9.0)) + 5.0));
			if (mod(g.x, 17.0) < 1.0 || mod(g.y, 9.0) < 1.0) c *= 0.55;
			if (back < 1.6) c = mix(vec3(1.0, 0.26, 0.14), vec3(0.45, 0.07, 0.07), step(0.6, hash(vec2(floor(g.x / 5.0), 2.0))));  // its glowing seam
			else if (back < 3.2) c = vec3(0.22, 0.075, 0.085);
			vec2 at = mod(g, vec2(34.0, 17.0));
			if (abs(at.x - 17.0) < 4.0 && abs(at.y - 11.0) < 2.0) c = sin(time * 3.0 + hash(floor(g / vec2(34.0, 17.0))) * 9.0) > 0.0 ? vec3(1.0, 0.36, 0.16) : vec3(0.32, 0.05, 0.05);  // bays
		}
		vec3 haze = vec3(0.95, 0.76, 0.56) * gloom;
		for (float i = 0.0; i < 3.0; i++) {  // hills
			float top = 100.0 + 9.0 * i + ridge(p.x + 40.0 * i, i * 7.0 + 3.0, 92.0 - 13.0 * i, 40.0 - 3.0 * i);
			float deep = p.y - top;
			if (deep < 0.0) continue;
			vec3 green = mix(vec3(0.45, 0.46, 0.26), vec3(0.24, 0.32, 0.17), i / 2.0) * (0.8 + 0.4 * noise(vec2(p.x / 9.0 + p.y / 3.0, p.y / 5.0 + i * 9.0)));
			if (deep < 1.0) green += vec3(0.4, 0.3, 0.12) * (1.0 - dark);  // the light on its back
			c = mix(green * gloom, haze, 0.72 - 0.2 * i + 0.14 * smoothstep(26.0, 0.0, deep));
		}
	}
	for (float i = front ? ROWS - 1.0 : 0.0; i < (front ? ROWS : ROWS - 1.0); i++) {
		float n = i / (ROWS - 1.0);
		float foot = 134.0 + 12.0 * i + 24.0 * n * n + 3.0 * sin(p.x / 40.0 + i * 2.0);
		vec3 h = houses(p + vec2(31.0 * i, 0.0), i, foot, 13.0 + 7.0 * i + 13.0 * n * n, 9.0 + 5.5 * i + 11.0 * n * n);
		if (h.y == 0.0) continue;
		seen = 1.0;
		vec3 wall = h.y == 2.0 ? vec3(0.6, 0.25, 0.17) : (h.y == 4.0 ? vec3(0.4, 0.34, 0.3) : vec3(0.76, 0.66, 0.54));
		vec3 col = wall * (0.3 + 0.85 * h.x);
		if (h.y == 2.0 && mod(p.y, 2.0) < 1.0) col *= 0.88;  // tiles
		if (h.y == 3.0) col = vec3(0.13, 0.1, 0.12);
		if (h.z < 1.0 && h.y < 4.0) col += vec3(0.42, 0.3, 0.14) * (1.0 - dark);
		col *= mix(1.0, 0.4, n) * gloom;  // the near ones stand against the light
		col += vec3(0.05, 0.035, 0.06) * n;
		c = mix(col, vec3(0.95, 0.74, 0.54) * gloom, 0.42 * (1.0 - n) * (1.0 - n));
	}
	if (!front) {
		float a = atan(q.y, q.x);
		float rays = smoothstep(0.45, 0.8, noise(vec2(a * 9.0, time * 0.05))) * step(0.0, q.y) * exp(-r / 100.0);
		c += vec3(0.9, 0.62, 0.3) * rays * 0.4 * (1.0 - dark);
		float sm = fbm(vec2((p.x + p.y * 0.7) / 16.0, p.y / 30.0 + time * 0.12)) * smoothstep(0.55, 0.75, noise(vec2((p.x + p.y * 0.45) / 44.0, 8.0))) * smoothstep(20.0, 60.0, p.y) * smoothstep(158.0, 140.0, p.y);
		c = mix(c, mix(vec3(0.55, 0.45, 0.45), vec3(0.2, 0.2, 0.3), dark), smoothstep(0.25, 0.55, sm) * 0.6 * smoothstep(12.0, 40.0, r));
	}
	COLOR = vec4(crush(c, p), seen);
}
