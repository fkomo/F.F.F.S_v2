shader_type canvas_item;
// X-ray power-up: the hull goes dark and what is in `marks` shows through. The ship's alpha stays, so holes
// stay holes. Shield and field are drawn by the same node with other textures: those are left alone.

uniform sampler2D marks : filter_nearest;

void fragment() {
	if (textureSize(TEXTURE, 0) == textureSize(marks, 0)) {
		vec4 m = texture(marks, UV);
		COLOR.rgb = mix(COLOR.rgb * 0.35, m.rgb, m.a);
	}
}
