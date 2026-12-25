shader_type canvas_item;
// Story picture: the sun goes down behind a sea of clouds, and the first stars come out above it.

#include "res://story/common.gdshaderinc"

const vec2 SUN = vec2(168.0, 112.0);
const float SKYLINE = 118.0;
const float ROWS = 8.0;
const float FRONT = 5.0;  // the rows from here on are in front

void fragment() {
	vec2 p = spot(UV);
	vec2 q = p - SUN - vec2(0.0, 8.0 * told);
	vec3 c = vec3(0.0);
	float seen = front ? 0.0 : 1.0;
	if (!front) {
		float r = length(q * vec2(0.8, 1.0));
		float k = clamp(p.y / SKYLINE, -0.4, 1.0);
		c = mix(vec3(0.05, 0.045, 0.16), vec3(0.3, 0.12, 0.34), smoothstep(-0.2, 0.45, k));
		c = mix(c, vec3(0.86, 0.3, 0.3), smoothstep(0.35, 0.82, k));
		c = mix(c, vec3(1.0, 0.68, 0.32), smoothstep(0.75, 1.02, k));
		c += vec3(1.0, 0.5, 0.18) * exp(-r / 52.0) * 0.55;
		c += stars(p, 1.0) * smoothstep(0.55, 0.0, k);
		float cl = fbm(vec2(p.x / 120.0 + time * 0.008, p.y / 9.0 + 70.0));  // streaks of high cloud, red from below
		c = mix(c, mix(vec3(0.45, 0.16, 0.36), vec3(1.0, 0.5, 0.32), smoothstep(0.2, 0.9, k)), smoothstep(0.54, 0.62, cl) * smoothstep(0.05, 0.4, k) * 0.75);
		if (length(q) < 23.0) c = mix(vec3(1.0, 0.72, 0.3), vec3(1.0, 0.97, 0.78), smoothstep(16.0, -14.0, q.y));
	}
	// rows of cloud, near ones bigger and darker, their backs lit by the sun
	for (float i = front ? FRONT : 0.0; i < (front ? ROWS : FRONT); i++) {
		float n = i / (ROWS - 1.0);
		float wide = 15.0 + 52.0 * n * n + 12.0 * n;
		float x = p.x + time * (0.6 + 3.4 * n) + 200.0 * i;
		float flat_ = 0.62 + 0.1 * n;
		float foot = SKYLINE + 3.0 + 92.0 * n * n + 20.0 * n;
		vec4 h = heaps(x, wide, 11.0 + i);
		vec4 small = heaps(x + 7.0, wide * 0.36, 41.0 + i);
		small.xz = small.xz * 0.9 + max(h.x, 0.0) * 0.45 + wide * 0.08;
		if (small.x > h.x) h = small;
		float high = (foot - p.y) / flat_;  // over the foot, in the circles' own measure
		if (high > h.x) continue;
		seen = 1.0;
		float deep = (h.x - high) * flat_;
		vec2 lean = vec2(h.y, h.z - high) / h.w;  // from the circle's middle: the ball's slope
		lean.y = min(lean.y, 0.25);
		vec2 to_sun = normalize(vec2(SUN.x - p.x, -30.0 - 60.0 * n));
		float lit = clamp(dot(lean, to_sun), 0.0, 1.0);
		float near = exp(-abs(p.x - SUN.x) / 170.0);
		vec3 shade = mix(vec3(0.72, 0.33, 0.4), vec3(0.16, 0.09, 0.25), smoothstep(0.0, 0.85, n));
		vec3 low = mix(shade, shade * 0.62, smoothstep(0.0, 26.0 + 40.0 * n, deep));
		low += 0.07 * (fbm(vec2(x / (7.0 + 12.0 * n), p.y / (4.0 + 6.0 * n))) - 0.5);
		vec3 rim = mix(vec3(1.0, 0.76, 0.45), vec3(0.95, 0.42, 0.36), n) * (0.55 + 0.6 * near);
		c = mix(low, rim, pow(lit, 3.0) * (0.95 - 0.3 * n));
		if (deep < 1.0) c = mix(c, vec3(1.0, 0.85, 0.6), (0.3 + 0.5 * near) * (0.35 + 0.65 * lit));
	}
	COLOR = vec4(crush(c, p), seen);
}
