shader_type canvas_item;
// Endless top-down terrain, generated per pixel from noise; scrolls by moving `scroll`.
// elevation -> ocean / beach / land / hills / mountains; moisture -> desert / plains / woods;
// a ridged noise line cuts rivers, a separate noise makes inland lakes. Light from top-left.

uniform vec2 size = vec2(736.0, 496.0);  // rect size in px
uniform float scroll = 0.0;  // px the ground has moved down
uniform float seed = 0.0;
uniform float dim = 0.62;  // keep the ground darker than the action

float hash(vec2 p) {  // "hash without sine" (Dave Hoskins): no lattice artifacts
	vec3 p3 = fract(vec3(p.xyx + seed * 1000.0) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 5; i++) {
		v += a * noise(p);
		p = p * 2.03 + vec2(17.1, 9.2);
		a *= 0.5;
	}
	return v;
}

float elevation(vec2 w) {
	return 0.7 * fbm(w / 420.0) + 0.3 * fbm(w / 90.0 + 31.0);
}

const float SEA = 0.47;

void fragment() {
	vec2 w = floor(UV * size) - vec2(0.0, floor(scroll));  // world pixel
	float e = elevation(w);
	float m = fbm(w / 300.0 + 50.0);
	float river = abs(fbm(w / 380.0 + 100.0) - 0.5);
	float lake = fbm(w / 110.0 + 200.0);
	float grain = hash(w);
	vec3 c;

	bool water = e < SEA;
	if (water) {
		float depth = clamp((SEA - e) / 0.12, 0.0, 1.0);
		c = mix(vec3(0.25, 0.52, 0.66), vec3(0.08, 0.2, 0.36), depth);
		if (depth < 0.12) c = vec3(0.36, 0.64, 0.72);  // surf / shallows
	} else if (e < SEA + 0.012) {
		c = vec3(0.79, 0.72, 0.5);  // beach
	} else if (e < 0.66 && river < 0.006 + 0.004 * noise(w / 40.0)) {
		water = true;
		c = vec3(0.2, 0.45, 0.6);  // river
	} else if (e < 0.6 && lake > 0.7) {
		water = true;
		c = lake > 0.72 ? vec3(0.14, 0.34, 0.5) : vec3(0.3, 0.56, 0.64);
	} else if (e > 0.76) {
		c = vec3(0.9, 0.93, 0.95);  // snow
	} else if (e > 0.69) {
		c = vec3(0.47, 0.45, 0.42);  // rock
	} else if (e > 0.63) {
		c = vec3(0.45, 0.5, 0.3);  // hills
	} else if (m > 0.54) {
		// woods: clumped canopy, light crowns and dark gaps
		float t = hash(floor(w / 3.0));
		c = t > 0.35 ? vec3(0.16, 0.36, 0.17) : vec3(0.1, 0.24, 0.12);
		if (t > 0.8 && fract(w.x / 3.0) < 0.4 && fract(w.y / 3.0) < 0.4) c = vec3(0.25, 0.47, 0.22);
	} else if (m > 0.42) {
		c = vec3(0.4, 0.6, 0.27);  // plains
		if (hash(floor(w / 2.0) + 7.0) > 0.97) c = vec3(0.16, 0.36, 0.17);  // lone trees
	} else if (m > 0.36) {
		c = vec3(0.62, 0.6, 0.36);  // dry steppe
	} else {
		c = vec3(0.8, 0.68, 0.45);  // desert
	}

	if (water) {
		if (hash(floor(w / vec2(5.0, 2.0)) + floor(TIME * 1.5)) > 0.985) c += 0.18;  // glints
	} else {
		// relief: compare with the neighbour toward the light
		float slope = e - elevation(w - vec2(2.0, 2.0));
		c *= clamp(1.0 + slope * 60.0, 0.75, 1.25);
	}
	c *= 0.94 + 0.08 * grain;
	// drifting cloud shadows
	float cl = fbm((w + vec2(TIME * 6.0, 0.0)) / 160.0 + 400.0);
	c *= cl > 0.6 ? 0.82 : 1.0;
	c = mix(vec3(dot(c, vec3(0.3, 0.59, 0.11))), c, 0.8);  // a little desaturated
	COLOR = vec4(c * dim, 1.0);
}
