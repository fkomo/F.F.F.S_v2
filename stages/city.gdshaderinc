// Streets, growth and canal of the alien city, shared by city.gdshader; stages/city.gd mirrors them on the CPU.
// Needs noise.gdshaderinc first.

const float BLOCK = 48.0;  // px, mean block size
const float STREET = 2.5;  // px, half-width of a street
const float CANAL = 3.0;  // px, half-width of the canal

vec2 warp(vec2 w) {
	return w + 26.0 * vec2(fbm(w / 160.0 + 1.0), fbm(w / 160.0 + 9.0)) - 13.0;
}

// Voronoi of the warped city: x = to the centre, y = to the street edge (both in block units), zw = block id.
vec4 blocks(vec2 w) {
	return voronoi(warp(w) / BLOCK);
}

bool growth(vec2 w, vec2 id) {
	return hash(id + 2.0) > 0.88 || fbm(w / 110.0 + 40.0) > 0.68;
}

// Px from w to the canal's centre line (a noise contour, as the Earth's roads).
float canal(vec2 w) {
	vec2 s = vec2(900.0, 1700.0);
	float a = fbm(w / s + 77.0) - 0.5;
	float g = abs(fbm((w + vec2(1.0, 0.0)) / s + 77.0) - 0.5 - a) + abs(fbm((w + vec2(0.0, 1.0)) / s + 77.0) - 0.5 - a);
	return abs(a) / max(g, 1e-5);
}
