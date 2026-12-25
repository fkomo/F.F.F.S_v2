shader_type canvas_item;
// Story picture: from the edge of space down to the night side of the Earth, where one light on the coast still blinks, and up to a
// far ring with specks pouring out of it.

#include "res://story/common.gdshaderinc"

const vec2 MID = vec2(196.0, 668.0);  // of the Earth
const float R = 512.0;
const vec2 RING = vec2(362.0, 50.0);
const vec2 HOME = vec2(170.0, 186.0);  // the lighthouse

float land_at(vec2 w) {
	return fbm(w / 150.0 + 21.4);
}

void fragment() {
	vec2 p = spot(UV);
	vec2 q = p - MID;
	float r = length(q);
	float high = r - R;
	float a = atan(q.x, -q.y);
	float sun = exp(-abs(a + 0.4) / 0.16);  // it has just gone down behind the left of the rim
	vec3 c;
	if (high > 0.0) {
		float neb = fbm(p / 95.0 + 12.0 + 0.7 * vec2(fbm(p / 80.0 + 3.0), fbm(p / 80.0 + 9.0)));
		c = mix(vec3(0.012, 0.012, 0.035), vec3(0.09, 0.05, 0.16), smoothstep(0.42, 0.75, neb));
		c += stars(p, 1.1);
		c += vec3(0.16, 0.42, 0.95) * exp(-high / 11.0) * (0.55 + 0.6 * sun) + vec3(0.06, 0.14, 0.4) * exp(-high / 34.0) * 0.6;
		c += vec3(1.0, 0.62, 0.3) * exp(-high / 5.0) * sun * 1.1;
		if (high < 1.6) c = mix(vec3(0.62, 0.86, 1.0), vec3(1.0, 0.94, 0.8), sun);
	} else {
		float down = acos(clamp(r / R, 0.0, 1.0));  // along the ground, from the rim toward us
		vec2 w = vec2(a * R * 1.05, down * R);
		vec2 g = floor(w / 1.0);
		float land = land_at(w);
		float night = smoothstep(0.02, 0.2, down);
		c = mix(vec3(0.05, 0.12, 0.27), vec3(0.018, 0.04, 0.11), night);
		if (land > 0.52) {
			c = mix(vec3(0.07, 0.12, 0.18), vec3(0.035, 0.05, 0.085), night) * (0.8 + 0.5 * fbm(w / 14.0));
			float town = fbm(w / 34.0 + 80.0);
			float spark = hash(floor(p) + 7.0);
			if (town > 0.55 && spark > 1.12 - 0.42 * (town - 0.2) && land > 0.535) c += vec3(1.0, 0.72, 0.36) * (0.25 + 0.6 * hash(p + 2.0)) * night;  // towns
		} else if (land > 0.507) {
			c += vec3(0.03, 0.07, 0.1);  // surf along the coast
		}
		vec2 cw = w / vec2(70.0, 44.0) + vec2(time * 0.012, 0.0);
		float cl = fbm(cw + 130.0);
		float cl2 = fbm(cw + 130.0 + vec2(0.06, -0.04));
		c = mix(c, vec3(0.13, 0.19, 0.32) * (0.8 + 2.4 * clamp(cl - cl2 + 0.06, 0.0, 0.3)), smoothstep(0.55, 0.7, cl) * 0.8);
		c += vec3(0.12, 0.34, 0.8) * exp(high / 13.0) * (0.6 + 0.6 * sun);  // the air at the rim
		c += vec3(1.0, 0.5, 0.2) * exp(high / 6.0) * sun * 0.7;
		vec2 h = p - HOME;  // the lighthouse
		float blink = pow(max(0.0, sin(time * 1.9)), 6.0);
		c += vec3(1.0, 0.82, 0.45) * exp(-length(h) / (2.5 + 9.0 * blink)) * (0.45 + 0.9 * blink);
		if (abs(h.x) + abs(h.y) < 2.5) c = vec3(1.0, 0.95, 0.75) * (0.7 + 0.3 * blink);
		else if ((abs(h.y) < 0.6 || abs(h.x) < 0.6) && length(h) < 4.0 + 13.0 * blink) c += vec3(0.95, 0.75, 0.38) * (0.3 + 0.7 * blink);
	}
	// the ring, seen at a slant
	vec2 g = p - RING;
	g = vec2(g.x * 0.94 + g.y * 0.34, g.y * 0.94 - g.x * 0.34) * vec2(1.0, 1.9);
	float e = length(g);
	float near = smoothstep(0.35, 0.9, told);
	if (e < 31.0) {
		float ga = atan(g.y, g.x);
		float swirl = noise(vec2(ga * 2.0 + e * 0.35 - time * 1.3, e * 0.3 - time));
		c = mix(vec3(0.16, 0.04, 0.26), vec3(1.0, 0.6, 0.95), smoothstep(29.0, 2.0, e) * (0.4 + 0.85 * swirl));
	} else if (e < 42.0) {
		float seg = mod(atan(g.y, g.x) / TAU * 24.0, 1.0);
		float key = 0.5 + 0.5 * dot(normalize(g), normalize(vec2(-0.6, -0.8)));
		c = vec3(0.3, 0.31, 0.42) * (0.35 + 0.8 * key) * (seg < 0.14 ? 0.35 : 1.0);
		if (e < 33.0) c = vec3(0.95, 0.5, 0.85);
		else if (e > 40.0) c *= 1.7;
		if (abs(seg - 0.57) < 0.16 && abs(e - 37.0) < 1.6) c = vec3(1.0, 0.62, 0.85);
	} else {
		c += vec3(0.7, 0.24, 0.72) * exp(-(e - 42.0) / 13.0) * (0.35 + 0.25 * near);
	}
	for (float i = 0.0; i < 26.0; i++) {  // what comes out of it
		vec2 h = hash2(vec2(i, 5.0));
		float age = fract(time * (0.05 + 0.05 * h.x) + h.y);
		vec2 way = vec2(-1.0, 0.36 + 0.5 * (h.x - 0.5));
		vec2 at = RING + way * age * 190.0 + vec2(0.0, sin(age * 9.0 + h.y * 20.0) * 5.0 + age * age * 60.0 * (h.y - 0.3));
		if (all(lessThan(abs(p - floor(at)), vec2(age > 0.45 ? 1.0 : 0.6)))) c = mix(vec3(1.0, 0.55, 0.85), vec3(1.0, 0.9, 1.0), h.x) * (0.35 + 0.75 * near);
	}
	COLOR = vec4(crush(c, p), 1.0);
}
