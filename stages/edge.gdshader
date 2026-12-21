shader_type canvas_item;
// Edge of space stage: high above the clouds, where the air runs out. The Earth far below as tiny land and
// cloud specks under deep blue haze, dithered darker in large slow patches toward indigo; thin silver wave
// bands of the high air (noctilucent clouds) across the flight direction; faint stars where it is darkest.

uniform vec2 size = vec2(736.0, 496.0);
uniform float scroll = 0.0;
uniform float dim = 0.62;

#include "res://stages/noise.gdshaderinc"
#include "res://stages/earth.gdshaderinc"

bool band(vec2 w) {
	float n = noise(vec2(w.x / 45.0, w.y / 7.0) + 60.0);
	return n > 0.86 && fbm(w / 180.0 + 9.0) > 0.58;
}

void fragment() {
	vec2 px = floor(UV * size);
	vec2 wf = glide(UV * size, scroll * 0.12, abs(dFdy(UV.y * size.y)));
	vec2 wb = px - vec2(0.0, floor(scroll * 0.8));
	vec3 g = earth(floor(wf * 7.0), TIME);
	float cl = fbm(wf / 20.0 + 300.0);  // tiny clouds far below
	if (cl > 0.58) g = vec3(0.85, 0.88, 0.92);
	float dark = smoothstep(0.38, 0.66, fbm(wf / 260.0 + 21.0));
	vec3 hazes[4] = vec3[](vec3(0.12, 0.2, 0.42), vec3(0.1, 0.16, 0.36), vec3(0.08, 0.11, 0.29), vec3(0.06, 0.07, 0.22));
	vec3 hz = hazes[int(tone(dark, 4.0, px))];
	vec3 c = mix(g, hz, 0.87);
	if (dark > 0.6 && hash(wf + 77.0) > 0.996) c = vec3(0.6, 0.65, 0.8);  // stars through the thinnest air
	if (band(wb - vec2(3.0, 4.0))) c *= 0.8;
	if (band(wb)) c = band(wb + vec2(0.0, 1.0)) ? vec3(0.62, 0.7, 0.86) : vec3(0.46, 0.54, 0.72);
	COLOR = vec4(c * dim / 0.62, 1.0);
}
