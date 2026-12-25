shader_type canvas_item;
// The story's picture on its way to the screen, and what the radio does to it as it breaks up.

uniform vec2 size = vec2(480.0, 270.0);  // of the picture
uniform float glitch = 0.0;  // 0 = clean .. 1 = hardly anything left
uniform float time = 0.0;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void fragment() {
	vec2 p = floor(UV * size);
	float now = floor(time * 14.0);
	float band = floor(p.y / (3.0 + 9.0 * hash(vec2(now, 4.0))));
	float torn = step(1.0 - 0.75 * glitch, hash(vec2(band, now)));
	p.x += floor((hash(vec2(band, now + 7.0)) - 0.5) * 70.0 * glitch * torn);
	p.y += floor(6.0 * glitch * step(0.86, hash(vec2(now, 9.0))));
	float split = floor(1.0 + 5.0 * glitch) * step(0.02, glitch) * max(torn, step(0.5, glitch));
	vec2 px = 1.0 / size;
	vec3 c = vec3(texture(TEXTURE, (p + vec2(split, 0.0) + 0.5) * px).r, texture(TEXTURE, (p + 0.5) * px).g,
		texture(TEXTURE, (p - vec2(split, 0.0) + 0.5) * px).b);
	float snow = hash(p + now * 17.0);
	if (snow < glitch * glitch * 0.6) c = vec3(hash(p.yx + now)) * vec3(0.75, 0.85, 0.95);
	c *= 1.0 - 0.3 * glitch * mod(p.y, 2.0);
	COLOR = vec4(c, 1.0);
}
