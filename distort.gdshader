shader_type canvas_item;
// Bends ships and ground, under the glowing effects: gravity wells swirl them into a black throat, railgun
// shots make the air along their path ripple and split its colours, a nova pushes a lens outward. Covers the view from (0, 0); all
// positions are world px.
uniform sampler2D screen : hint_screen_texture, filter_nearest;
uniform vec2 view = vec2(960.0, 540.0);
uniform float time;
uniform vec4 wells[4];  // x, y, radius (0 = unused), strength
uniform vec4 rails[6];  // from x, y, to x, y
uniform float rail_k[6];  // strength, 0 = unused
uniform vec4 waves[4];  // x, y, radius (0 = unused), strength
varying vec2 p;

void vertex() {
	p = VERTEX;
}

void fragment() {
	vec2 off = vec2(0.0);
	float dark = 0.0;
	for (int i = 0; i < 4; i++) {
		vec2 d = p - wells[i].xy;
		float r = length(d);
		float reach = wells[i].z * 2.2;
		if (reach > 0.0 && r < reach) {
			float k = 1.0 - r / reach;
			k *= k * wells[i].w;
			float a = k * 1.4;
			vec2 q = vec2(d.x * cos(a) - d.y * sin(a), d.x * sin(a) + d.y * cos(a)) * (1.0 + 0.45 * k);
			off += q - d;
			dark = max(dark, 1.0 - smoothstep(0.23, 0.28, r / wells[i].z));
		}
	}
	float split = 0.0;
	for (int i = 0; i < 6; i++) {
		if (rail_k[i] <= 0.0) {
			continue;
		}
		vec2 along = rails[i].zw - rails[i].xy;
		float len = max(length(along), 1.0);
		vec2 dir = along / len;
		vec2 side = vec2(-dir.y, dir.x);
		float t = dot(p - rails[i].xy, dir);
		float s = dot(p - rails[i].xy, side);
		float width = 14.0 + 16.0 * (1.0 - rail_k[i]);  // the ripple spreads as it fades
		if (t > 0.0 && t < len && abs(s) < width) {
			float k = (1.0 - abs(s) / width) * rail_k[i];
			off += side * (sin(t * 0.16 - time * 45.0) * 7.0 + sign(s) * 5.0) * k;
			split = max(split, 3.0 * k);
		}
	}
	for (int i = 0; i < 4; i++) {
		vec2 d = p - waves[i].xy;
		float r = length(d);
		float k = 1.0 - abs(r - waves[i].z + 8.0) / 24.0;  // a band mostly behind the crest
		if (waves[i].z > 0.0 && k > 0.0) {
			k *= k * waves[i].w;
			off -= d / max(r, 1.0) * 22.0 * k;
			split = max(split, 4.0 * k);
		}
	}
	vec2 uv = SCREEN_UV + off / view;
	vec2 sx = vec2(split, 0.0) / view;
	vec3 c = vec3(texture(screen, uv + sx).r, texture(screen, uv).g, texture(screen, uv - sx).b);
	COLOR = vec4(c * (1.0 - dark), 1.0);
}
