shader_type canvas_item;
// Covers the screen dot by dot, in an ordered pattern as coarse as the story's pixels: how its scenes fade.

uniform vec2 size = vec2(960.0, 540.0);
uniform float dot_ = 2.0;  // px a dot is wide
uniform float cover = 0.0;  // 0..1
uniform vec4 tint : source_color = vec4(0.0, 0.0, 0.0, 1.0);

void fragment() {
	ivec2 p = ivec2(UV * size / dot_);
	int m = 0;  // 8x8 Bayer matrix
	for (int i = 0; i < 3; i++) {
		int x = (p.x >> i) & 1;
		int y = (p.y >> i) & 1;
		m = m * 4 + ((x ^ y) << 1 | y);
	}
	COLOR = vec4(tint.rgb, step((float(m) + 0.5) / 64.0, cover));
}
