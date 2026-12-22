shader_type canvas_item;
// The lamps of a ship, over its hull (destructible.gd `lights`). TEXTURE marks them: red = a lamp, green = when in
// the pulse it is brightest. Their colour comes from the hull as it is now, so a lamp that is shot away or charred is dark.

uniform sampler2D hull : filter_nearest;
uniform float power = 1.0; // 0: all out (a ship going down, or stunned)
uniform float shift = 0.0;
const float RATE = 0.55; // pulses per s

void fragment() {
	vec4 mark = texture(TEXTURE, UV);
	vec4 now = texture(hull, UV);
	if (mark.r < 0.5 || now.a < 0.5) {
		discard;
	}
	float wave = 0.5 + 0.5 * cos((TIME * RATE - mark.g + shift) * TAU);
	float k = floor(wave * wave * 5.0 + 0.5) / 5.0; // in steps, like the rest of the art
	float flicker = power < 0.99 ? step(0.45, fract(sin(floor(TIME * 18.0) * 12.99 + shift) * 437.5)) : 1.0;
	vec3 lit = now.rgb * mix(0.55, 1.2, k) + vec3(0.12) * k;
	COLOR = vec4(mix(now.rgb * 0.25, lit, power * flicker), 1.0);
}
