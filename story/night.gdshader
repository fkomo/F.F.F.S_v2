shader_type canvas_item;
// Story picture: the sea at night, and hundreds of lights falling into it, slower and slower. A dark coast on the left.

#include "res://story/common.gdshaderinc"

const float SEA = 124.0;  // y of the horizon
const int LIGHTS = 18;
const vec2 LAMP = vec2(69.0, 30.0);  // of the lighthouse (pictures.gd draws it)

float coast(float x) {  // y of the land's upper edge
	return SEA + 7.0 - 46.0 * smoothstep(176.0, 84.0, x) + 10.0 * fbm(vec2(x / 26.0, 4.0)) * smoothstep(196.0, 120.0, x) - 8.0 * smoothstep(40.0, -60.0, x);
}

void fragment() {
	vec2 p = spot(UV);
	float k = clamp(p.y / SEA, 0.0, 1.0);
	float d = p.y - SEA;
	vec3 c;
	if (d < 0.0) {
		c = mix(vec3(0.015, 0.02, 0.08), vec3(0.05, 0.13, 0.26), k * k);
		c += vec3(0.3, 0.09, 0.2) * pow(k, 9.0) * (0.55 + 0.6 * noise(vec2(p.x / 90.0, 3.0)));  // their glow behind the horizon
		c += stars(p, 1.0 - 0.8 * k);
		float cl = fbm(vec2(p.x / 95.0 + time * 0.012, p.y / 13.0 + 40.0));
		c = mix(c, vec3(0.1, 0.1, 0.2) + vec3(0.16, 0.03, 0.08) * k, smoothstep(0.52, 0.66, cl) * smoothstep(0.35, 0.8, k) * 0.8);
	} else {
		float far = 1.0 / (d + 3.0);
		vec2 w = vec2((p.x - 240.0) * far * 9.0, far * 420.0);
		float v = noise(vec2(w.x * 1.4, w.y * 1.6 + time * 0.35)) * 0.6 + noise(vec2(w.x * 4.0 + time * 0.2, w.y * 4.0)) * 0.4;
		c = mix(vec3(0.06, 0.13, 0.24), vec3(0.015, 0.035, 0.09), smoothstep(0.0, 90.0, d));
		c += vec3(0.22, 0.07, 0.16) * exp(-d / 7.0);
		c *= 0.7 + 0.65 * v;
		float len = 4.0 + d * 0.14;  // short strokes of light on the waves
		float cell = floor((p.x + hash(vec2(p.y, 1.0)) * 60.0) / len);
		if (hash(vec2(cell, p.y * 3.0 + floor(time * 1.6 + hash(vec2(cell, p.y)) * 4.0))) > 0.955) c += vec3(0.05, 0.1, 0.14);
	}
	vec3 lit = vec3(0.0);
	for (int i = 0; i < LIGHTS; i++) {
		float n = float(i);
		vec2 h = hash2(vec2(n, 77.0));
		vec2 g = hash2(vec2(n, 33.0));
		float near = pow(h.y, 1.7);  // 0 = at the horizon
		vec2 end = vec2(mix(-190.0, 690.0, fract(h.x + n * 0.618)), SEA + 1.0 + 52.0 * near);
		float s = 0.4 + 1.0 * near;
		float age = fract(time / (9.0 + 7.0 * g.x) + g.y);
		float u = min(1.0, age / 0.86);
		float left = pow(1.0 - u, 2.4);  // of its way: it slows down
		vec2 dir = normalize(vec2(-0.42 - 0.12 * g.x, 1.0));
		vec2 at = end - dir * left * 330.0 * (0.6 + 0.4 * s);
		float glow = u < 1.0 ? 1.0 : max(0.0, 1.0 - (age - 0.86) / 0.1);
		vec2 q = p - at;
		if (p.y <= end.y) {
			float back = dot(q, -dir);
			float off = abs(dot(q, vec2(-dir.y, dir.x)));
			float len = (18.0 + 120.0 * left) * s;
			if (back > 0.0 && back < len) {
				float b = back / len;
				float wide = 1.5 * s * (1.0 - b) + 0.5;
				vec3 hue = mix(vec3(1.0, 0.75, 0.5), mix(vec3(0.95, 0.3, 0.4), vec3(0.35, 0.12, 0.5), smoothstep(0.3, 1.0, b)), smoothstep(0.0, 0.3, b));
				lit += hue * glow * (1.0 - b) * exp(-off * off / (wide * wide)) * 0.95;
			}
			lit += vec3(1.0, 0.55, 0.45) * glow * exp(-length(q) / (3.0 + 4.0 * s)) * 0.7;
			if (length(q) < 0.7 + 1.0 * s) lit += vec3(1.0, 0.95, 0.85) * glow;
		}
		if (d > 0.0 && p.y > end.y - 1.0) {  // on the water
			float dy = p.y - end.y;
			float sway = (noise(vec2(p.y * 0.55 + n * 7.0, time * 1.7)) - 0.5) * (4.0 + dy * 0.22);
			float dx = abs(p.x - end.x + (end.x - at.x) * 0.12 + sway);
			float broken = step(0.36, noise(vec2(p.x / 7.0, p.y * 0.9 + time * 0.8) + n));
			lit += vec3(0.95, 0.4, 0.42) * glow * (1.0 - 0.75 * left) * broken * exp(-dx / (1.6 + 2.0 * s + dy * 0.06)) * exp(-dy / (20.0 + 26.0 * s)) * 0.85;
		}
		if (u >= 1.0) {  // it went in: a ring of spray
			vec2 r = (p - end) / vec2(1.0, 0.32);
			float ring = abs(length(r) - (age - 0.86) * 260.0 * s);
			lit += vec3(0.8, 0.75, 0.8) * glow * smoothstep(2.6, 0.0, ring) * step(0.0, d);
		}
	}
	for (float i = 0.0; i < 3.0; i++) {  // and hundreds more, too far away for more than a dot and a short tail
		float wide = 19.0 + 8.0 * i;
		vec2 g = vec2(p.x + p.y * 0.42, p.y);
		float lane = floor(g.x / wide);
		vec2 h = hash2(vec2(lane, 200.0 + i));
		float fall = fract(time * (0.03 + 0.02 * h.x) + h.y);
		float y = (1.0 - pow(1.0 - fall, 1.8)) * (SEA + 6.0) - 5.0;
		float back = y - p.y;
		float off = abs(g.x - (lane + 0.2 + 0.6 * h.x) * wide);
		if (h.y > 0.25 && d < 0.0 && back > -0.5 && back < 9.0 - 2.0 * i && off < 0.8) lit += mix(vec3(1.0, 0.6, 0.5), vec3(0.5, 0.18, 0.45), back / 8.0) * (0.75 - 0.18 * i) * (1.0 - back / 10.0);
	}
	// the beam of the lighthouse goes round: long to the side, a flash as it points at us
	vec2 b = p - LAMP;
	float turn = time * 0.85 + 0.6;
	for (float i = 0.0; i < 2.0; i++) {
		float side = cos(turn + PI * i);
		float to_us = sin(turn + PI * i);
		float along = b.x * sign(side);
		float reach = 420.0 * abs(side);
		if (along > 0.0 && along < reach) {
			float w = 1.6 + along * (0.045 + 0.03 * to_us);
			float off = b.y - along * 0.07 * to_us / max(0.12, abs(side));
			lit += vec3(1.0, 0.86, 0.55) * exp(-off * off / (w * w)) * pow(1.0 - along / reach, 1.4) * (0.34 + 0.16 * to_us) * abs(side);
		}
		lit += vec3(1.0, 0.85, 0.55) * exp(-length(b) / 15.0) * pow(max(0.0, to_us), 6.0) * 0.9;
	}
	lit += vec3(1.0, 0.75, 0.4) * exp(-length(b) / 9.0) * 0.5;
	float land = coast(p.x);
	float shore = SEA + 9.0 + 15.0 * smoothstep(150.0, -40.0, p.x) + 2.0 * noise(vec2(p.x / 6.0, 9.0));
	if (p.x < 200.0 && p.y >= land && p.y < shore) {
		float depth = p.y - land;
		float lean = p.x + 0.35 * depth + 3.0 * noise(vec2(p.x / 9.0, p.y / 6.0));
		float rock = noise(vec2(lean / 3.2, p.y / 19.0)) * 0.6 + noise(vec2(lean / 8.0, p.y / 34.0 + 4.0)) * 0.4;  // cracks run down it
		float ledge = fract((p.y + 3.0 * noise(vec2(p.x / 17.0, 2.0))) / 11.0);
		c = mix(vec3(0.02, 0.028, 0.065), vec3(0.075, 0.09, 0.17), smoothstep(0.42, 0.72, rock) * smoothstep(-20.0, 160.0, p.x));
		if (ledge < 0.12) c += vec3(0.025, 0.028, 0.045);
		c = mix(c, vec3(0.03, 0.045, 0.06), smoothstep(7.0, 2.0, depth + 3.0 * noise(vec2(p.x / 3.0, 7.0))));  // turf
		if (depth < 1.0) c = vec3(0.24, 0.17, 0.27);  // the lights catch its edge
		vec2 v = p - vec2(150.0, shore - 7.0);  // a few houses at its foot
		if (abs(v.x) < 34.0 && v.y > -5.0 && v.y < 5.0) {
			float id = floor(v.x / 7.0);
			float up = 3.0 + floor(4.0 * hash(vec2(id, 6.0)));
			float x = mod(v.x, 7.0);
			if (x > 0.5 && -v.y < up - abs(x - 3.5) * 0.7) {
				c = vec3(0.03, 0.03, 0.06);
				if (abs(x - 3.5) < 1.1 && abs(v.y - 1.0) < 1.0 && hash(vec2(id, 8.0)) > 0.35) c = vec3(1.0, 0.72, 0.34);
			}
		}
		lit *= 0.08;
	} else if (p.x < 204.0 && p.y >= shore && p.y < shore + 1.0) {
		c += vec3(0.12, 0.14, 0.2) * step(0.4, hash(vec2(floor(p.x / 3.0), floor(time * 2.0))));  // surf
	}
	COLOR = vec4(crush(c + lit, p), 1.0);
}
