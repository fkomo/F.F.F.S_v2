shader_type canvas_item;
// Clouds stage: much higher up. The Earth ground at a third of its size, far below under light blue haze,
// mostly seen between clouds; two cloud layers over it, each scrolling faster (clouds.gdshaderinc): smaller
// greyer hazier ones below, big bright ones above. Clouds are billowed (rounded lobes), five dithered tones
// from cool blue shade to warm sunlit white, lit on the top-left, with a bright rim on the lit edge; they cast
// shadows down-right on whatever is under them; their thin edges are veils the ground shows through. Faint
// high cirrus streaks run along the flight direction, and sparse thin wisps rush past fastest of all.

uniform vec2 size = vec2(736.0, 496.0);
uniform float scroll = 0.0;
uniform float dim = 0.62;

#include "res://stages/noise.gdshaderinc"
#include "res://stages/earth.gdshaderinc"
#include "res://stages/clouds.gdshaderinc"

const vec2 SHADE = vec2(7.0, 10.0);  // shadow offset of the upper clouds (on the lower ones and the ground)

// Lit cloud colour: density d over the threshold at, lit where the density falls toward the top-left.
vec3 cloud(float d, float lit, float at, vec3 dark, vec3 light, vec2 w) {
	float v = clamp((d - at) * 4.0 + lit * 11.0 + 0.3, 0.0, 1.0);
	vec3 c = mix(dark, light, tone(v, 5.0, w) / 4.0);
	if (d < at + 0.03 && lit > 0.004) c = mix(c, vec3(1.0, 0.99, 0.95), 0.6);  // sunlit rim
	return c;
}

void fragment() {
	vec2 px = floor(UV * size);
	vec2 wf = glide(UV * size, scroll * FAR_K, abs(dFdy(UV.y * size.y)));
	vec2 wl = px - vec2(0.0, floor(scroll * LOW_K));
	vec2 wh = px - vec2(0.0, floor(scroll * HIGH_K));
	vec2 ww = px - vec2(0.0, floor(scroll * WISP_K));
	vec3 c = earth(floor(wf * 3.0), TIME);
	c = mix(c, vec3(0.5, 0.62, 0.78), 0.5);  // haze
	float dl = cloud_low(wl);
	float dh = cloud_high(wh);
	if (cover(cloud_low(wl - SHADE * 0.6), LOW) > 0.0) c *= 0.72;  // lower clouds' shadows on the ground
	if (cover(cloud_high(wh - SHADE * 2.0), HIGH) > 0.0) c *= 0.8;  // the upper ones' shadows reach it too
	float cl = cover(dl, LOW);
	if (cl > 0.0) {
		vec3 lc = cloud(dl, dl - cloud_low(wl - vec2(2.0, 2.0)), LOW, vec3(0.33, 0.39, 0.54), vec3(0.76, 0.78, 0.82), wl);
		lc = mix(lc, vec3(0.6, 0.7, 0.82), 0.25);  // hazy
		if (cover(cloud_high(wh - SHADE), HIGH) > 0.0) lc *= 0.74;  // shade of the upper clouds
		c = cl < 1.0 ? mix(c, lc, 0.45) : lc;
	}
	float ch = cover(dh, HIGH);
	if (ch > 0.0) {
		vec3 hc = cloud(dh, dh - cloud_high(wh - vec2(2.0, 2.0)), HIGH, vec3(0.45, 0.5, 0.68), vec3(1.0, 0.98, 0.93), wh);
		c = ch < 1.0 ? mix(c, hc, 0.5) : hc;
	}
	float cirrus = noise(vec2(wh.x / 3.0, wh.y / 70.0) + 30.0) * fbm(wh / 200.0 + 70.0);
	if (cirrus > 0.56) c = mix(c, vec3(0.92, 0.95, 1.0), 0.12);
	float wisp = fbm(vec2(ww.x / 30.0, ww.y / 110.0) + 1200.0);  // stretched along the flight direction
	if (wisp > 0.7) c = mix(c, vec3(0.95, 0.97, 1.0), wisp > 0.74 ? 0.22 : 0.11);
	COLOR = vec4(c * dim / 0.62 * 0.86, 1.0);
}
