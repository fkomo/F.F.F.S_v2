shader_type canvas_item;
// Clouds stage: much higher up. The Earth ground at a third of its size, far below under light blue haze,
// mostly seen between clouds; two cloud layers over it, each scrolling faster (clouds.gdshaderinc): smaller
// greyer hazier ones below, big bright ones above. Clouds are four dithered tones lit on the top-left, cast
// shadows down-right on whatever is under them; their thin edges are veils the ground shows through. Faint
// high cirrus streaks run along the flight direction.

uniform vec2 size = vec2(736.0, 496.0);
uniform float scroll = 0.0;
uniform float dim = 0.62;

#include "res://stages/noise.gdshaderinc"
#include "res://stages/earth.gdshaderinc"
#include "res://stages/clouds.gdshaderinc"

const vec2 SHADE = vec2(7.0, 10.0);  // shadow offset of the upper clouds (on the lower ones and the ground)

// Lit cloud colour: density d over the threshold at, lit where the density falls toward the top-left.
vec3 cloud(float d, float lit, float at, vec3 dark, vec3 light, vec2 w) {
	float v = clamp((d - at) * 5.0 + lit * 9.0 + 0.35, 0.0, 1.0);
	return mix(dark, light, tone(v, 4.0, w) / 3.0);
}

void fragment() {
	vec2 px = floor(UV * size);
	vec2 wf = px - vec2(0.0, floor(scroll * FAR_K));
	vec2 wl = px - vec2(0.0, floor(scroll * LOW_K));
	vec2 wh = px - vec2(0.0, floor(scroll * HIGH_K));
	vec3 c = earth(floor(wf * 3.0), TIME);
	c = mix(c, vec3(0.5, 0.62, 0.78), 0.5);  // haze
	float dl = cloud_low(wl);
	float dh = cloud_high(wh);
	if (cover(cloud_low(wl - SHADE * 0.6), LOW) > 0.0) c *= 0.72;  // lower clouds' shadows on the ground
	if (cover(cloud_high(wh - SHADE * 2.0), HIGH) > 0.0) c *= 0.8;  // the upper ones' shadows reach it too
	float cl = cover(dl, LOW);
	if (cl > 0.0) {
		vec3 lc = cloud(dl, dl - cloud_low(wl - vec2(2.0, 2.0)), LOW, vec3(0.36, 0.42, 0.52), vec3(0.72, 0.76, 0.83), wl);
		lc = mix(lc, vec3(0.6, 0.7, 0.82), 0.25);  // hazy
		if (cover(cloud_high(wh - SHADE), HIGH) > 0.0) lc *= 0.74;  // shade of the upper clouds
		c = cl < 1.0 ? mix(c, lc, 0.45) : lc;
	}
	float ch = cover(dh, HIGH);
	if (ch > 0.0) {
		vec3 hc = cloud(dh, dh - cloud_high(wh - vec2(2.0, 2.0)), HIGH, vec3(0.5, 0.56, 0.68), vec3(0.97, 0.98, 1.0), wh);
		c = ch < 1.0 ? mix(c, hc, 0.5) : hc;
	}
	float cirrus = noise(vec2(wh.x / 3.0, wh.y / 70.0) + 30.0) * fbm(wh / 200.0 + 70.0);
	if (cirrus > 0.56) c = mix(c, vec3(0.92, 0.95, 1.0), 0.12);
	COLOR = vec4(c * dim / 0.62 * 0.86, 1.0);
}
