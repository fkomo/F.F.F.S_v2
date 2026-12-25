shader_type canvas_item;
// Story picture: the Zenith's heart breaks. It is a clock, and it runs backwards; the light in it grows until it takes everything.

#include "res://story/common.gdshaderinc"

const vec2 MID = vec2(240.0, 92.0);

void fragment() {
	vec2 p = spot(UV);
	vec2 q = p - MID;
	float shiver = 1.5 * told + 2.0 * voice;
	q += floor((vec2(hash(vec2(floor(time * 18.0), 1.0)), hash(vec2(floor(time * 18.0), 2.0))) - 0.5) * shiver * 1.4 + 0.5);
	float r = length(q);
	float a = atan(q.y, q.x);
	float tick = floor(time * 1.6);
	float jump = tick + smoothstep(0.0, 0.22, fract(time * 1.6));  // it moves in ticks
	vec3 c = mix(vec3(0.05, 0.012, 0.05), vec3(0.24, 0.05, 0.1), exp(-r / 120.0));
	// towers of the city far around, falling toward it
	float ring = a / TAU * 44.0;
	float h = hash(vec2(floor(ring), 7.0));
	float reach = 168.0 + 75.0 * h * h - 12.0 * sin(time * 0.4 + h * 9.0);
	if (r > reach && fract(ring) > 0.12) {
		c = vec3(0.09, 0.025, 0.07) + vec3(0.3, 0.09, 0.08) * step(r, reach + 1.6);
		if (mod(floor(r), 5.0) < 2.0 && hash(vec2(floor(ring * 5.0), floor(r / 5.0))) > 0.72) c = vec3(0.95, 0.5, 0.24) * 0.8;
	}
	// streaks of light drawn in: the day running back into it
	float lane = floor(a / TAU * 160.0);
	float s = hash(vec2(lane, 3.0));
	float at = fract(-s * 7.0 - time * (0.16 + 0.22 * s));
	float far = mix(40.0, 330.0, at * at);
	if (s > 0.35 && r > far && r < far + 10.0 + 46.0 * at) c += mix(vec3(1.0, 0.75, 0.42), vec3(1.0, 0.4, 0.75), hash(vec2(lane, 9.0))) * (0.25 + 0.5 * told) * (1.0 - (r - far) / (10.0 + 46.0 * at));
	// three rings with marks, turning back
	for (float i = 0.0; i < 3.0; i++) {
		float in_ = 72.0 + 21.0 * i;
		float w = 13.0 - 2.0 * i;
		if (r < in_ || r > in_ + w) continue;
		float n = 12.0 + 12.0 * i;
		float spin = -jump * TAU / 60.0 * (1.0 + i) * (mod(i, 2.0) == 0.0 ? 1.0 : -0.5);
		float seg = (a - spin) / TAU * n;
		float f = fract(seg);
		float id = mod(floor(seg), n);
		float k = (r - in_) / w;
		if (hash(vec2(id, 40.0 + i)) < 0.16 + 0.42 * told) continue;  // pieces of it are gone
		float key = 0.5 + 0.5 * dot(normalize(q), normalize(vec2(-0.5, -0.85)));
		float v = 0.2 + 0.3 * key;
		if (k < 0.16) v = 0.72;
		if (k > 0.86) v *= 0.55;
		if (f < 0.06 || f > 0.94) v *= 0.3;
		vec3 metal = mix(vec3(0.62, 0.1, 0.14), vec3(0.62, 0.62, 0.74), step(0.5, mod(i + id, 2.0)));
		c = metal * v * 1.5 + vec3(1.0, 0.6, 0.3) * smoothstep(0.7, 0.0, k) * (0.3 + 0.35 * told);
		if (abs(f - 0.5) < 0.12 * (12.0 / n) + 0.04 && k > 0.3 && k < 0.76) c = vec3(1.0, 0.86, 0.5);
	}
	// two hands
	for (float i = 0.0; i < 2.0; i++) {
		float dir = -jump * TAU / (i == 0.0 ? 60.0 : 600.0) - 0.9 - i * 2.2;
		vec2 u = vec2(cos(dir), sin(dir));
		float along = dot(q, u);
		float off = abs(dot(q, vec2(-u.y, u.x)));
		if (along > 50.0 && along < (i == 0.0 ? 126.0 : 98.0) && off < (i == 0.0 ? 1.3 : 2.4)) c = vec3(0.1, 0.03, 0.05);
	}
	// the heart itself, cracked
	float R = 58.0;
	float shine = 0.35 + 0.65 * told + 0.12 * sin(time * 5.0) + 0.3 * voice;
	if (r < R) {
		float z = sqrt(1.0 - (r / R) * (r / R));
		vec2 s2 = q / R / (0.45 + 0.55 * z);
		vec4 v = voronoi(s2 * 3.3 + 17.0);
		float key = clamp(dot(vec3(q / R, z), normalize(vec3(-0.45, -0.7, 0.55))), 0.0, 1.0);
		float tilt = hash(v.zw + 5.0);
		vec3 shell = mix(vec3(0.3, 0.05, 0.1), vec3(1.0, 0.72, 0.36), clamp(key * 0.9 + 0.35 * (tilt - 0.5), 0.0, 1.0));
		float gap = v.y * 0.3 * R;  // px to the nearest crack, about
		float open = 1.0 + 5.0 * told;
		c = shell * (0.55 + 0.5 * key);
		if (gap < open + 2.0) c = mix(c, vec3(1.0, 0.55, 0.25), 0.7);
		if (gap < open) c = mix(vec3(1.0, 0.82, 0.5), vec3(1.0, 1.0, 0.92), clamp(1.0 - gap / open + 0.3, 0.0, 1.0));
		if (r > R - 1.5) c *= 0.6;
		c += vec3(1.0, 0.8, 0.5) * exp(-r / 26.0) * shine * 0.7;
	} else {
		c += vec3(1.0, 0.6, 0.28) * exp(-(r - R) / (9.0 + 30.0 * told)) * shine;
		float ray = noise(vec2(a * 5.0 - time * 0.2, 2.0)) * noise(vec2(a * 17.0 + time * 0.3, 5.0));
		c += vec3(1.0, 0.86, 0.62) * smoothstep(0.42 - 0.22 * told, 0.8, ray) * exp(-(r - R) / (60.0 + 120.0 * told)) * (0.5 + told);
	}
	c = mix(c, vec3(1.0, 0.97, 0.88), clamp(exp(-r / (12.0 + 110.0 * told * told)) * told * told * 1.6, 0.0, 1.0));
	COLOR = vec4(crush(c, p), 1.0);
}
