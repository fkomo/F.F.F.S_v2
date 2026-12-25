shader_type canvas_item;
// Story picture: the Solstice's star sinks into a boiling sea before dawn, and on the right the coast burns.

#include "res://story/common.gdshaderinc"

const float SEA = 112.0;
const vec2 STAR = vec2(150.0, 122.0);
const float R = 63.0;
const float DEEP = 17.0;  // px the front of its waterline is below its middle

float smoke_at(vec2 q) {
	return fbm(vec2(q.x / 74.0 - time * 0.025, q.y / 30.0 + time * 0.012 + 5.0));
}

float steam_at(vec2 q) {  // billows, rising
	vec2 g = vec2(q.x / 24.0 + 0.5 * noise(vec2(q.y / 17.0 + time * 0.3, 2.0)), q.y / 21.0 + time * 0.42);
	return fbm(g + 3.0) * 0.75 + 0.25 * noise(g * 3.1 + vec2(0.0, time * 0.4));
}

float land_at(float x) {
	return SEA + 2.0 - 20.0 * smoothstep(262.0, 420.0, x) - 9.0 * fbm(vec2(x / 30.0, 2.0)) * smoothstep(250.0, 330.0, x);
}

void fragment() {
	vec2 p = spot(UV);
	vec2 star = STAR + vec2(0.0, 7.0 * told);
	vec2 q = p - star;
	float r = length(q);
	float d = p.y - SEA;
	float light = exp(-max(0.0, r - R) / 78.0);
	float beatn = 0.94 + 0.06 * sin(time * 2.3) * sin(time * 0.9);
	vec3 c;
	float across = clamp(abs(q.x) / R, 0.0, 1.0);
	float foot = star.y + DEEP * sqrt(1.0 - across * across) + 1.2 * sin(p.x * 0.23 + time * 2.0) + 1.5 * noise(vec2(p.x / 4.0, time * 3.0));
	if (r < R && p.y < foot) {  // the star itself: a churning fire, its rim darker
		float z = sqrt(1.0 - (r / R) * (r / R));
		vec2 s = q / (R * (0.55 + 0.45 * z));
		float boil = fbm(s * 3.2 + vec2(time * 0.07, -time * 0.05)) + 0.5 * (noise(s * 9.0 + vec2(-time * 0.3, time * 0.2)) - 0.5);
		float veins = 1.0 - smoothstep(0.0, 0.07, abs(fbm(s * 2.6 + 31.0 + time * 0.03) - 0.5));
		float hot = 0.42 + 0.62 * z + 0.7 * (boil - 0.5) - 0.42 * veins * (0.4 + 0.6 * told);
		c = mix(vec3(0.78, 0.2, 0.05), vec3(1.0, 0.62, 0.14), smoothstep(0.2, 0.6, hot));
		c = mix(c, vec3(1.0, 0.95, 0.68), smoothstep(0.6, 1.0, hot));
		c *= beatn;
	} else if (d < 0.0) {
		float k = clamp(p.y / SEA, -0.5, 1.0);
		c = mix(vec3(0.035, 0.03, 0.075), vec3(0.2, 0.06, 0.08), smoothstep(-0.2, 1.0, k));
		float sm = smoke_at(p);
		float lit = clamp((sm - smoke_at(p - normalize(q) * 7.0)) * 5.0 + 0.45, 0.0, 1.0);  // the side toward the star is bright
		float thick = smoothstep(0.42, 0.62, sm);
		c += vec3(1.0, 0.4, 0.1) * light * 0.75 * (1.0 - 0.55 * thick);
		c = mix(c, mix(vec3(0.05, 0.03, 0.05), vec3(1.0, 0.45, 0.16), lit * light), thick * 0.75);
		float a = atan(q.y, q.x);  // rays
		float ray = noise(vec2(a * 6.0, time * 0.12)) * noise(vec2(a * 15.0 + 7.0, -time * 0.2));
		c += vec3(1.0, 0.72, 0.3) * ray * exp(-max(0.0, r - R) / 26.0) * 0.9;
		c += vec3(1.0, 0.8, 0.45) * exp(-max(0.0, r - R) / 4.0) * 0.8;
	} else {
		float far = 1.0 / (d + 3.0);
		vec2 w = vec2((p.x - 240.0) * far * 9.0, far * 420.0);
		float v = noise(vec2(w.x * 1.4, w.y * 1.6 + time * 0.6)) * 0.6 + noise(vec2(w.x * 4.0, w.y * 4.0 + time)) * 0.4;
		c = mix(vec3(0.24, 0.08, 0.07), vec3(0.06, 0.03, 0.07), smoothstep(0.0, 80.0, d)) * (0.6 + 0.8 * v);
		float dx = abs(p.x - star.x + (noise(vec2(p.y * 0.5, time * 1.4)) - 0.5) * 12.0);
		float path = exp(-max(0.0, dx - 34.0 + d * 0.12) / (16.0 + d * 0.3)) * step(0.33, noise(vec2(p.x / 8.0, p.y * 0.85 + time * 1.1)));
		c += mix(vec3(1.0, 0.62, 0.22), vec3(0.85, 0.24, 0.08), smoothstep(6.0, 90.0, d)) * path * exp(-max(0.0, p.y - star.y - DEEP) / 70.0) * smoothstep(-6.0, 12.0, p.y - star.y) * 0.9;
		float cell = floor((p.x + hash(vec2(p.y, 1.0)) * 60.0) / (4.0 + d * 0.12));
		if (hash(vec2(cell, p.y * 3.0 + floor(time * 2.5 + hash(vec2(cell, p.y)) * 4.0))) > 0.95) c += vec3(0.32, 0.12, 0.06) * (0.4 + light);
		float ring = length(vec2(q.x / (R + 30.0), q.y / (DEEP + 13.0)));  // it boils around it
		float bubble = noise(vec2(p.x / 2.3, p.y * 0.8 - time * 5.0)) * 0.6 + 0.4 * noise(vec2(p.x / 5.0 + time, p.y / 2.0));
		c += vec3(1.0, 0.7, 0.4) * smoothstep(0.55, 0.75, bubble + 0.28 * (1.0 - ring)) * smoothstep(1.15, 0.75, ring) * 0.6;
	}
	// the coast: a hill with a burning town on it
	float land = land_at(p.x);
	float shore = SEA + 7.0 + 9.0 * smoothstep(300.0, 520.0, p.x);
	float fire = 0.0;
	if (p.x > 255.0) {
		float cell = floor(p.x / 9.0);
		float tall = hash(vec2(cell, 61.0));
		float roof = land - (tall > 0.35 && p.x > 300.0 ? 3.0 + 15.0 * tall * tall : 0.0);
		if (tall > 0.75) roof += 3.0 * step(5.0, mod(p.x, 9.0));  // broken
		float fuel = smoothstep(0.45, 0.62, noise(vec2(p.x / 17.0, 71.0))) * smoothstep(292.0, 312.0, p.x);  // where it burns
		float up = land - 4.0 - p.y;
		float lick = noise(vec2(p.x / 3.4, p.y / 7.0 + time * 3.6)) * 0.62 + 0.38 * noise(vec2(p.x / 1.7, p.y / 3.5 + time * 6.0));
		if (up > -4.0) fire = smoothstep(0.0, 0.22, lick * (0.55 + 0.6 * fuel) - 0.36 - max(0.0, up) / 58.0) * fuel;
		vec2 g = vec2(p.x - 0.7 * (land - p.y), p.y);  // smoke leaning to the right
		float pl = smoothstep(0.36, 0.62, noise(vec2(g.x / 21.0 + 4.0, 7.0)) * 0.6 + 0.55 * fbm(vec2(g.x / 15.0, p.y / 17.0 + time * 0.4)) - 0.1) * smoothstep(-120.0, 60.0, p.y) * smoothstep(262.0, 345.0, g.x);
		if (p.y < roof) c = mix(c, mix(vec3(0.07, 0.045, 0.065), vec3(0.62, 0.2, 0.07), exp(-(roof - p.y) / 21.0)), pl * 0.85);
		if (p.y >= roof && p.y < shore) {
			c = mix(vec3(0.05, 0.03, 0.05), vec3(0.09, 0.045, 0.055), step(0.5, fbm(p / vec2(9.0, 4.0))));
			if (p.y < roof + 1.0) c = vec3(0.45, 0.17, 0.1) * (0.35 + light);
			if (p.y > roof + 2.0 && p.y < land && mod(p.x, 3.0) < 1.0 && mod(p.y, 3.0) < 1.0 && hash(p + 3.0) > 0.45) c = vec3(1.0, 0.5, 0.15);
		}
		c += vec3(0.5, 0.16, 0.05) * exp(-abs(p.y - land) / 12.0) * smoothstep(290.0, 350.0, p.x) * 0.55;
		c = mix(c, mix(vec3(1.0, 0.36, 0.06), vec3(1.0, 0.9, 0.5), fire), fire);
		float sway = (noise(vec2(p.y * 0.5, time * 1.3)) - 0.5) * 9.0;
		if (p.y >= shore) c += vec3(0.85, 0.3, 0.09) * exp(-(p.y - shore) / 24.0) * step(0.42, noise(vec2(p.x / 7.0, p.y * 0.9 + time * 0.9))) * smoothstep(0.36, 0.7, noise(vec2((p.x + sway) / 17.0, 71.0))) * smoothstep(280.0, 320.0, p.x) * 0.75;
	}
	// steam off the boiling water, lit from behind by the star: two banks beside it, thin in front of it
	float up_ = star.y + DEEP * 0.7 - p.y;
	float bank = exp(-pow((abs(q.x) - R * 1.02) / 27.0, 2.0)) + 0.55 * exp(-pow(q.x / 60.0, 2.0)) * smoothstep(34.0, 0.0, up_);
	float body = bank * smoothstep(-13.0, 5.0, up_) * smoothstep(74.0 + 20.0 * noise(vec2(p.x / 19.0, time * 0.2)), 0.0, up_);
	float st = smoothstep(0.42, 0.72, steam_at(p) + 0.34 * body - 0.12) * smoothstep(0.04, 0.4, body);
	float e = clamp((steam_at(p + vec2(sign(q.x) * 3.0, 4.0)) - steam_at(p)) * 3.4 + 0.55, 0.0, 1.0);
	c = mix(c, mix(vec3(0.62, 0.25, 0.17), vec3(1.0, 0.84, 0.62), e), st * 0.8);
	COLOR = vec4(crush(c, p), 1.0);
}
