shader_type canvas_item;
// Alien descent stage: high in the alien planet's air, on the way down. Thick crimson haze, dithered, with
// the wastes dim below it (clearer in some patches), and violet-rust dust streaks along the flight direction
// that cast shadows on the haze below.

uniform vec2 size = vec2(736.0, 496.0);
uniform float scroll = 0.0;
uniform float dim = 0.62;

#include "res://stages/noise.gdshaderinc"
#include "res://stages/wastes.gdshaderinc"

bool streak(vec2 w) {
	float n = noise(vec2(w.x / 7.0, w.y / 55.0) + 90.0);
	return n > 0.87 - 0.05 * noise(w / vec2(3.0, 9.0));
}

void fragment() {
	vec2 px = floor(UV * size);
	vec2 wf = glide(UV * size, scroll * 0.35, abs(dFdy(UV.y * size.y)));
	vec2 ws = px - vec2(0.0, floor(scroll * 1.5));
	vec3 c = wastes(floor(wf * 1.6), TIME);
	float clear = smoothstep(0.42, 0.62, fbm(wf / 230.0 + 15.0));
	float haze = mix(0.9, 0.62, clear);
	vec3 hz = mix(vec3(0.4, 0.07, 0.15), vec3(0.5, 0.12, 0.18), tone(fbm(wf / 90.0), 3.0, wf) / 2.0);
	c = mix(c, hz, haze);
	if (streak(ws - vec2(5.0, 9.0))) c *= 0.78;  // the streaks' shadows
	if (streak(ws)) c = hash(ws) > 0.3 ? vec3(0.52, 0.3, 0.44) : vec3(0.6, 0.38, 0.5);
	COLOR = vec4(c * dim / 0.62, 1.0);
}
