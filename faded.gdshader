shader_type canvas_item;
// The Wraith (wraith.gd): the hull shows only by `show`, but every pixel that isn't as it was painted (charred, dented,
// burning) shows in full.

uniform sampler2D whole : filter_nearest; // the undamaged ship
uniform float show = 1.0;

void fragment() {
	vec4 now = texture(TEXTURE, UV);
	float hurt = step(0.02, distance(now.rgb, texture(whole, UV).rgb));
	COLOR.a *= max(show, hurt);
}
