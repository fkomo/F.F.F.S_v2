// The alien wastes as a function, shared by wastes.gdshader and descent.gdshader (dim, far below the haze).
// Needs noise.gdshaderinc first. Cracked crust plates (crimson, maroon, rust) split by dark cracks, some
// seeping violet light; rose sand seas with long curving wind ridges drifting over the crust; black glass
// flows with glints; terraced ring formations with a dark glowing core; pale bone ridges casting shadows;
// a few lonely outposts with dim red lights. stages/wastes.gd mirrors which is sand (dust) and which crust.

const float SAND = 0.56;  // a sand sea where sand_k() is above this
const float PLATE = 17.0;  // px, crust plate size

float sand_k(vec2 w) {
	return fbm(w / 260.0 + 300.0) + 0.04 * (noise(w / 5.0 + 3.0) - 0.5);
}

bool bone(vec2 w) {
	return abs(fbm(w / 240.0 + 800.0) - 0.5) < 0.004 && noise(w / 400.0 + 33.0) > 0.45;
}

vec3 wastes(vec2 w, float t) {
	vec3 c;
	float s = sand_k(w);
	if (s > SAND) {  // rose sand with wind ridges, lit on the side facing the light
		float ph = fract((w.y + 0.18 * w.x + 26.0 * fbm(w / 130.0 + 5.0)) / 9.0);
		c = ph < 0.2 ? vec3(0.68, 0.45, 0.42) : (ph > 0.75 ? vec3(0.43, 0.26, 0.26) : vec3(0.56, 0.36, 0.34));
		if (s < SAND + 0.02 && hash(w + 8.0) > 0.5) c = vec3(0.5, 0.28, 0.26);  // ragged drift edge
	} else if (fbm(w / 190.0 + 600.0) < 0.28) {  // black glass flows
		c = vec3(0.09, 0.05, 0.12);
		if (hash(floor(w / 2.0) + floor(t * 0.7)) > 0.985) c = vec3(0.45, 0.4, 0.62);
	} else {  // crust plates
		vec4 v = voronoi(w / PLATE);
		float h = hash(v.zw);
		c = h < 0.4 ? vec3(0.45, 0.12, 0.11) : (h < 0.72 ? vec3(0.34, 0.09, 0.1) : vec3(0.54, 0.22, 0.13));
		c *= 0.9 + 0.2 * noise(w / 4.0);
		float edge = v.y * PLATE;
		bool seep = fbm(w / 120.0 + 70.0) > 0.6;
		if (edge < 1.3) c = seep ? vec3(0.62, 0.28, 0.92) : vec3(0.1, 0.03, 0.04);
		else if (seep && edge < 2.6) c = mix(c, vec3(0.55, 0.2, 0.7), 0.35);
		else if (edge < 2.3) c *= 1.12;  // raised rim of the plate
	}
	// ring formations: terraces down to a dark glowing core
	vec2 cell = floor(w / 280.0);
	if (hash(cell + 50.0) > 0.55) {
		vec2 at = cell * 280.0 + 60.0 + hash2(cell + 51.0) * 160.0;
		float r = 26.0 + 20.0 * hash(cell + 52.0);
		float d = length(w - at);
		if (d < r) {
			float band = floor(d / 5.0);
			c = mod(band, 2.0) < 1.0 ? vec3(0.42, 0.28, 0.27) : vec3(0.35, 0.22, 0.22);
			if (mod(d, 5.0) < 1.0 && dot(normalize(w - at + 0.01), vec2(-0.7, -0.7)) > 0.2) c *= 1.25;
			if (d < 7.0) c = vec3(0.2, 0.05, 0.22);
			if (d < 3.5) c = mix(vec3(0.45, 0.16, 0.55), vec3(0.7, 0.35, 0.85), 0.5 + 0.5 * sin(t * 2.0));
		}
	}
	if (bone(w)) c = vec3(0.72, 0.67, 0.58);
	else if (bone(w - vec2(2.0, 3.0))) c *= 0.6;  // its shadow
	// outposts: a dark block with a dim red light
	vec2 oc = floor(w / 420.0);
	if (hash(oc + 60.0) > 0.7 && s <= SAND) {
		vec2 at = oc * 420.0 + 40.0 + floor(hash2(oc + 61.0) * 340.0);
		vec2 d = w - at;
		if (abs(d.x) < 4.0 && abs(d.y) < 3.0) c = vec3(0.14, 0.1, 0.12);
		if (d.x > 3.0 && d.x < 6.0 && d.y > 2.0 && d.y < 5.0) c *= 0.55;
		if (d.x == 0.0 && d.y == 0.0 && sin(t * 2.5 + hash(oc) * 9.0) > 0.0) c = vec3(0.9, 0.2, 0.15);
	}
	return c;
}
