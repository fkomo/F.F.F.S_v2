// Shared by the pictures of the story (story/pictures.gd). They are planned for 480x270 pixels, which are always in sight:
// spot() counts from their corner, and a wider or higher field shows more on every side. The talk covers what is below 200.
uniform vec2 size = vec2(480.0, 270.0);
uniform float time = 0.0;  // s since the picture came up
uniform float told = 0.0;  // 0..1: how much of the talk is over, gliding from line to line
uniform float voice = 0.0;  // 0..1: the Zenith speaks
uniform bool front = false;  // draws only what is in front of the ships and wrecks in it, the rest clear

#include "res://stages/noise.gdshaderinc"

vec2 spot(vec2 uv) {
	return floor(uv * size) - floor((size - vec2(480.0, 270.0)) / 2.0);
}

// Few levels a channel, finer in the dark, with an ordered dither between them: the look of an old 4096-colour picture.
vec3 crush(vec3 c, vec2 p) {
	vec3 g = floor(sqrt(clamp(c, 0.0, 1.0)) * 19.0 + bayer(p)) / 19.0;
	return g * g;
}

// Stars, a few of them bright and twinkling.
vec3 stars(vec2 p, float many) {
	float h = hash(p + 11.0);
	if (h < 1.0 - 0.011 * many) return vec3(0.0);
	float b = hash(p + 5.0);
	vec3 tint = b < 0.4 ? vec3(0.7, 0.82, 1.0) : (b < 0.85 ? vec3(1.0) : vec3(1.0, 0.82, 0.62));
	return tint * (b * b * b * 0.75 + 0.12) * (0.75 + 0.25 * sin(time * (1.0 + 3.0 * b) + h * 9000.0));
}

// The upper edge of a row of heaped-up clouds over x: the union of circles about `wide` px across, one to a cell. Heights are
// over the row's foot. Returns the edge's height, and of the circle it is on: how far x is from its middle, the middle's height, its radius.
vec4 heaps(float x, float wide, float row) {
	vec4 best = vec4(-1000.0, 0.0, 0.0, 1.0);
	float cell = floor(x / wide);
	for (float i = cell - 1.0; i <= cell + 1.0; i++) {
		vec2 h = hash2(vec2(i, row));
		float r = wide * (0.55 + 0.45 * h.x);
		float dx = x - (i + 0.2 + 0.6 * h.y) * wide;
		if (abs(dx) < r) {
			float mid = -r * (0.35 + 0.4 * h.y);
			float y = sqrt(r * r - dx * dx) + mid;
			if (y > best.x) best = vec4(y, dx, mid, r);
		}
	}
	return best;
}
