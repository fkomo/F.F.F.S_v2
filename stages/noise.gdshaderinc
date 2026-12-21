// Shared by every stage shader: the noise of terrain.gd (same hash, so the CPU copies in terrain.gd and
// stages/*.gd agree with the GPU), a 2D hash for Voronoi cells, and 4x4 ordered dither.
uniform float seed = 0.0;

float hash(vec2 p) {  // "hash without sine" (Dave Hoskins): no lattice artifacts
	vec3 p3 = fract(vec3(p.xyx + seed * 1000.0) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

vec2 hash2(vec2 p) {
	return vec2(hash(p), hash(p + 19.19));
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

// World pixel under game pixel position p (UV * size) of a layer that has moved d px down. It moves in steps of one
// screen pixel, not one game pixel (the game renders at 2x or more), so a slow far layer glides instead of jumping
// a whole game pixel a few times a second. fine: game px per screen px, abs(dFdy(p.y)) in fragment().
vec2 glide(vec2 p, float d, float fine) {
	float k = max(1.0, round(1.0 / fine));
	return floor(p - vec2(0.0, floor(d * k) / k));
}

// 0..1 threshold of a 4x4 Bayer matrix: v + bayer(w) - 0.5 then floor() gives banded ordered dither.
float bayer(vec2 w) {
	int x = int(mod(w.x, 4.0));
	int y = int(mod(w.y, 4.0));
	int m[16] = int[](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	return (float(m[y * 4 + x]) + 0.5) / 16.0;
}

// v (0..1) cut into n tones with ordered dither between them: 0 .. n-1.
float tone(float v, float n, vec2 w) {
	return clamp(floor(v * n + bayer(w) - 0.5), 0.0, n - 1.0);
}

// Voronoi of p (cells of size 1): x = distance to the nearest centre, y = to the edge (F2 - F1, about),
// zw = the nearest cell's id.
vec4 voronoi(vec2 p) {
	vec2 i = floor(p);
	float d1 = 9.0;
	float d2 = 9.0;
	vec2 id = vec2(0.0);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 c = i + vec2(float(x), float(y));
			float d = length(c + hash2(c) - p);
			if (d < d1) {
				d2 = d1;
				d1 = d;
				id = c;
			} else if (d < d2) {
				d2 = d;
			}
		}
	}
	return vec4(d1, d2 - d1, id);
}
