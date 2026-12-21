shader_type canvas_item;
// Ocean stage: open sea only, seen from low altitude, with a sea state that changes while playing.
// One roughness value (0 calm .. 1 full swell) follows the scroll as a slow noise along the world's y,
// so rough and calm stretches scroll in from the top. It drives everything together: swell strength and
// wavelength (shorter when rough), how much of the sea has swell (patches when middling), whitecaps on the
// crests. The swell is one train of straight crests, all running the same way (DIR, moving at RUN px/s over the
// water): every noise is drawn long along the crests, so crests break into straight stretches and never curl.
// Calm water shows flat tone patches and short ripple dashes. Four dithered tones, glints, cloud shadows.

uniform vec2 size = vec2(736.0, 496.0);
uniform float scroll = 0.0;
uniform float dim = 0.62;
uniform float force_r = -1.0;  // >= 0: this roughness everywhere (for pictures)

#include "res://stages/noise.gdshaderinc"

const float STRETCH = 1800.0;  // world px over which the roughness changes (about a minute at the ocean's scroll)
const vec2 DIR = vec2(0.21, 0.98);  // where the swell runs: down the screen, a little to the right
const float RUN = 9.0;  // px/s the crests travel over the water

// 0 = calm, 1 = full swell, at world row y.
float roughness(float y) {
	return smoothstep(0.36, 0.64, fbm(vec2(y / STRETCH, 7.3)));
}

void fragment() {
	vec2 w = floor(UV * size) - vec2(0.0, floor(scroll));
	float r = force_r >= 0.0 ? force_r : roughness(w.y);
	vec3 tones[4] = vec3[](vec3(0.06, 0.15, 0.25), vec3(0.08, 0.19, 0.3), vec3(0.11, 0.24, 0.36), vec3(0.15, 0.3, 0.43));
	float u = dot(w, DIR);  // along the swell's run
	float a = dot(w, vec2(-DIR.y, DIR.x));  // along the crests
	// calm: broad flat patches, long along the crests
	float v = 0.28 + 0.35 * (fbm(vec2(a / 220.0, u / 110.0) + 20.0) - 0.5);
	// swell: straight crests; where it reaches depends on r, and each crest breaks into stretches
	float wave = mix(46.0, 26.0, r);
	float phase = (u - TIME * RUN) / wave;
	float s = sin(phase * TAU);
	float lo = 0.62 - 0.75 * r;
	float patch = smoothstep(lo, lo + 0.18, fbm(vec2(a / 480.0, u / 260.0) + 90.0));
	float stretch = smoothstep(0.32, 0.5, fbm(vec2(a / 150.0, floor(phase) * 0.9) + 60.0));  // one value per crest
	float amp = r * patch * stretch;
	v += 0.32 * amp * s;
	vec3 c = tones[int(tone(v, 4.0, w))];
	// whitecaps: broken foam on the crests, only where the swell is strong
	if (s > 0.86 && amp > 0.4 && noise(vec2(a / 9.0, u / 3.0) + 70.0) > 0.97 - 0.22 * amp) {
		float foam = hash(floor(w / vec2(2.0, 1.0)) + floor(phase) * 13.0);
		if (foam > 0.45) c = mix(vec3(0.6, 0.7, 0.76), vec3(0.42, 0.53, 0.6), step(0.5, hash(w + 3.0)));
	}
	// ripple dashes: short light strokes on calm water
	vec2 cell = floor(vec2((w.x + 2.0 * floor(w.y / 3.0)) / 6.0, w.y / 3.0));
	if (mod(w.y, 3.0) < 1.0 && fract((w.x + 2.0 * floor(w.y / 3.0)) / 6.0) < 0.5 && hash(cell + 5.0) > 0.95 + 0.05 * amp) {
		c = tones[3] + 0.05;
	}
	if (hash(floor(w / vec2(5.0, 2.0)) + floor(TIME * 1.5)) > 0.992) c += 0.16;  // glints
	c *= 0.95 + 0.06 * hash(w);
	float cl = fbm((w + vec2(TIME * 6.0, 0.0)) / 170.0 + 400.0);  // cloud shadows
	c *= cl > 0.6 ? 0.86 : 1.0;
	COLOR = vec4(c * dim / 0.62, 1.0);
}
