shader_type canvas_item;
// Story picture: the alien wastes under a red sky with two moons. The big one is an eye when the Zenith speaks.

#include "res://story/common.gdshaderinc"
#include "res://stages/wastes.gdshaderinc"

const float SKYLINE = 126.0;
const vec2 MOON = vec2(338.0, 58.0);
const float R = 37.0;
const vec2 SMALL = vec2(404.0, 26.0);

float mesa(float x, float row) {
	float n = fbm(vec2(x / 46.0, row));
	float v = smoothstep(0.44, 0.5, n) * 0.55 + smoothstep(0.53, 0.58, n) * 0.45;
	return v * (0.85 + 0.15 * noise(vec2(x / 7.0, row)));
}

void fragment() {
	vec2 p = spot(UV);
	float d = p.y - SKYLINE;
	vec3 haze = vec3(0.86, 0.26, 0.2);
	vec3 c = vec3(0.0);
	float seen = front ? 0.0 : 1.0;
	if (!front && d < 0.0) {
		float k = clamp(p.y / SKYLINE, -0.4, 1.0);
		c = mix(vec3(0.13, 0.025, 0.09), vec3(0.5, 0.09, 0.13), smoothstep(-0.2, 0.7, k));
		c = mix(c, haze, smoothstep(0.55, 1.0, k));
		c += stars(p, 0.7) * smoothstep(0.35, 0.0, k);
		vec2 m = p - MOON;
		float mr = length(m);
		if (mr < R) {
			float z = sqrt(1.0 - (mr / R) * (mr / R));
			vec2 s = m / R / (0.5 + 0.5 * z);
			float lit = clamp(dot(vec3(m / R, z), normalize(vec3(-0.75, -0.25, 0.42))) * 1.25, 0.0, 1.0);
			float rock = fbm(s * 2.6 + 9.0) + 0.35 * (noise(s * 9.0) - 0.5);
			float pits = 0.0;
			vec4 v = voronoi(s * 3.1 + 4.0);
			if (hash(v.zw + 3.0) > 0.45) pits = smoothstep(0.36, 0.2, v.x) - 1.4 * smoothstep(0.2, 0.1, v.x);
			vec3 stone = mix(vec3(0.62, 0.3, 0.3), vec3(1.0, 0.76, 0.62), clamp(rock + 0.18 * pits, 0.0, 1.0));
			c = mix(c * 0.8 + vec3(0.05, 0.0, 0.03), stone, lit);
			float a = atan(m.y, m.x);  // the eye
			float lid = abs(m.y) / R - 0.92 * voice * sqrt(max(0.0, 1.0 - m.x * m.x / (R * R)));
			vec3 eye = mix(vec3(0.75, 0.1, 0.5), vec3(1.0, 0.72, 0.88), noise(vec2(a * 14.0, mr / 7.0 - time * 0.6)));
			eye = mix(eye, vec3(1.0, 0.92, 0.7), smoothstep(15.0, 8.0, mr));
			eye *= smoothstep(0.7, 1.1, length(m / vec2(4.0 + 1.5 * sin(time * 1.7), 21.0)));
			eye = mix(vec3(0.2, 0.01, 0.13), eye, smoothstep(29.0, 25.0, mr));
			if (voice > 0.02 && lid < 0.0) c = eye;
			else if (voice > 0.02 && lid < 0.06) c = vec3(0.16, 0.02, 0.08);
		}
		c += vec3(1.0, 0.35, 0.4) * exp(-max(0.0, mr - R) / 13.0) * (0.22 + 0.5 * voice) * step(R, mr);
		vec2 m2 = p - SMALL;
		if (length(m2) < 9.0) c = mix(c * 0.85, vec3(0.86, 0.72, 0.86), clamp(dot(vec3(m2 / 9.0, sqrt(1.0 - dot(m2, m2) / 81.0)), normalize(vec3(-0.75, -0.25, 0.3))) * 1.3, 0.0, 1.0));
		float band = fbm(vec2(p.x / 130.0 - time * 0.02, p.y / 8.0 + 20.0));  // dust in the air
		c = mix(c, mix(vec3(0.42, 0.09, 0.15), haze, k), smoothstep(0.5, 0.62, band) * smoothstep(0.2, 0.75, k) * 0.7);
		for (float i = 0.0; i < 3.0; i++) {  // table mountains
			float high = mesa(p.x + 300.0 * i, 3.0 + 9.0 * i) * (30.0 - 5.0 * i);
			float deep = high + d + 3.0 * i;
			if (high > 1.0 && deep > 0.0) {
				vec3 rock = mix(vec3(0.62, 0.17, 0.17), vec3(0.3, 0.07, 0.11), i / 2.0);
				rock *= 0.85 + 0.3 * step(0.5, noise(vec2(p.x / 3.0, deep / 26.0 + i))) + 0.18 * step(mod(deep, 7.0), 1.0);
				if (deep < 1.0) rock = vec3(0.95, 0.45, 0.32);
				c = mix(rock, haze, 0.4 * (1.0 - i / 2.0) + 0.35 * smoothstep(-16.0, 0.0, d));
			}
		}
	}
	if (d >= 0.0) {
		float far = 1.0 / (d + 5.0);
		vec2 w = vec2((p.x - 240.0) * far * 74.0 + 2500.0, 11000.0 * far - 9.0 * time);
		if (!front) {
			c = wastes(floor(w), time);
			c = mix(c * vec3(1.0, 0.8, 0.85), haze, exp(-d / 26.0));
		}
	}
	// a ridge of sand in the foreground, the blade stands behind it
	float dune = 183.0 - 15.0 * smoothstep(210.0, 60.0, p.x) + 9.0 * sin(p.x / 71.0) + 3.0 * noise(vec2(p.x / 15.0, 3.0));
	if (front && p.y > dune) {
		seen = 1.0;
		float deep = p.y - dune;
		float rip = fract((p.y + 0.16 * p.x + 13.0 * fbm(p / 60.0)) / (4.0 + deep * 0.09));
		c = rip < 0.25 ? vec3(0.62, 0.26, 0.25) : (rip > 0.75 ? vec3(0.3, 0.09, 0.13) : vec3(0.44, 0.15, 0.18));
		c *= 1.0 - 0.45 * smoothstep(0.0, 60.0, deep);
		if (deep < 1.0) c = vec3(0.98, 0.5, 0.36);
		else if (deep < 3.0) c = vec3(0.72, 0.31, 0.27);
	}
	vec2 g = vec2(p.x - time * 60.0, p.y);  // blown sand
	float gust = noise(vec2(g.x / 46.0, g.y / 2.0)) * smoothstep(80.0, 175.0, p.y);
	if (gust > 0.83 && hash(floor(g / vec2(2.0, 1.0))) > 0.45) {
		if (front && seen == 0.0) c = vec3(0.92, 0.45, 0.36);
		else c = mix(c, vec3(0.95, 0.5, 0.4), 0.55);
		seen = max(seen, 0.55);
	}
	COLOR = vec4(crush(c, p), seen);
}
