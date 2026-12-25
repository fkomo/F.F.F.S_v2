shader_type canvas_item;
// Story picture: the ring in front, and the way to the other world turning inside it. When the Zenith speaks, it looks back.

#include "res://story/common.gdshaderinc"

const vec2 MID = vec2(240.0, 96.0);
const float IN = 80.0;
const float OUT = 106.0;

void fragment() {
	vec2 p = spot(UV);
	vec2 q = p - MID;
	float r = length(q);
	float a = atan(q.y, q.x);
	vec3 c;
	if (r < IN) {  // the way through
		float k = r / IN;
		float turn = a + 2.6 * log(k + 0.05) + time * 0.55;
		float arm = noise(vec2(cos(turn), sin(turn)) * 2.2 + vec2(0.0, k * 3.0 - time * 0.9)) * 0.62
			+ 0.38 * noise(vec2(cos(turn * 3.0), sin(turn * 3.0)) * 2.0 + vec2(k * 9.0 - time * 1.7, 4.0));
		float hot = pow(1.0 - k, 1.35) * 1.15 + (arm - 0.5) * 0.85 * smoothstep(0.0, 0.3, k);
		c = mix(vec3(0.07, 0.02, 0.13), vec3(0.42, 0.07, 0.5), smoothstep(0.02, 0.32, hot));
		c = mix(c, vec3(0.95, 0.3, 0.72), smoothstep(0.28, 0.62, hot));
		c = mix(c, vec3(1.0, 0.82, 0.92), smoothstep(0.6, 0.95, hot));
		c *= 1.0 - 0.45 * smoothstep(0.9, 1.0, k);
		if (voice > 0.0) {  // an eye
			vec2 e = q / vec2(0.36 + 0.1 * sin(time * 1.3), 1.0);
			float slit = length(vec2(e.x, q.y)) / 44.0;
			float iris = smoothstep(1.35, 0.9, r / 46.0);
			vec3 eye = mix(vec3(1.0, 0.45, 0.8), vec3(1.0, 0.9, 0.62), noise(vec2(a * 22.0, r / 13.0)));
			eye = mix(vec3(0.35, 0.03, 0.3), eye, iris);
			eye *= smoothstep(0.85, 1.15, slit * 1.6);
			c = mix(c, eye, voice * iris);
		}
	} else if (r < OUT) {  // the ring: 24 plates, lit from inside
		float seg = a / TAU * 24.0;
		float f = fract(seg);
		float k = (r - IN) / (OUT - IN);
		vec2 n = normalize(q);
		float key = clamp(dot(n, normalize(vec2(-0.55, -0.85))), 0.0, 1.0);
		float v = 0.16 + 0.2 * key;
		if (k > 0.2 && k < 0.8) v += 0.07;
		if (k < 0.14) v = 0.55;
		if (k > 0.93) v = 0.3 + 0.35 * key;
		if (abs(k - 0.2) < 0.035 || abs(k - 0.8) < 0.035) v *= 0.35;
		if (f < 0.05 || f > 0.95) v *= 0.3;
		else if (f < 0.1) v += 0.12 * key + 0.05;
		c = vec3(0.8, 0.82, 1.0) * v;
		c += vec3(0.95, 0.3, 0.72) * smoothstep(0.55, 0.0, k) * 0.38;
		vec2 at = vec2((f - 0.5) * r * TAU / 24.0, (k - 0.5) * (OUT - IN));
		float id = floor(seg);
		if (mod(id, 2.0) == 0.0 && abs(at.x) < 5.0 && abs(at.y) < 2.5) {
			c = vec3(1.0, 0.52, 0.8) * (0.35 + 0.65 * step(0.4, fract(time * 0.5 + id / 24.0)));  // lamps running round
			if (abs(at.x) < 3.5 && abs(at.y) < 1.2) c = min(c * 1.5 + 0.12, vec3(1.0));
		} else if (mod(id, 2.0) != 0.0 && abs(abs(at.x) - 5.0) < 1.5 && abs(at.y) < 5.0) c *= 0.4;  // vents
		if (r > OUT - 1.2 || r < IN + 1.0) c *= 0.75;
	} else {
		float neb = fbm(p / 80.0 + 30.0 + 0.7 * vec2(fbm(p / 60.0 + 3.0), fbm(p / 60.0 + 9.0)));
		c = mix(vec3(0.014, 0.01, 0.035), vec3(0.17, 0.05, 0.22), smoothstep(0.4, 0.72, neb));
		c += stars(p, 1.5);
		c += vec3(0.75, 0.2, 0.62) * exp(-(r - OUT) / 24.0) * 0.4;
		float claw = abs(fract(a / TAU * 6.0 + 0.25) - 0.5) * r * TAU / 6.0;  // six masts hold it
		if (r < OUT + 26.0 && claw < 7.0 - (r - OUT) * 0.2) {
			c = vec3(0.3, 0.31, 0.42) * (claw < 1.0 ? 1.3 : 0.75);
			if (r > OUT + 21.0) c = vec3(1.0, 0.3, 0.35) * (0.5 + 0.5 * sin(time * 4.0));
		}
	}
	float ray = noise(vec2(a * 8.0 + time * 0.06, 2.0)) * noise(vec2(a * 21.0 - time * 0.1, 5.0));  // light falling out of it
	c += vec3(1.0, 0.45, 0.8) * smoothstep(0.32, 0.7, ray) * exp(-r / 130.0) * smoothstep(20.0, 70.0, r) * 0.55;
	COLOR = vec4(crush(c, p), 1.0);
}
