// The two cloud layers of the clouds stage, shared by clouds.gdshader and cloud_shadow.gdshader (ship
// shadows fall on the cloud tops). Needs noise.gdshaderinc first. Each layer scrolls at its own speed:
// world pixel of a layer = screen pixel - (0, floor(scroll * its K)).

const float FAR_K = 0.3;  // the terrain far below
const float LOW_K = 1.0;  // the lower, greyer clouds
const float HIGH_K = 1.7;  // the upper, big bright clouds
const float WISP_K = 2.8;  // thin fast wisps just under the action
const float LOW = 0.56;  // a lower cloud where its density is above this
const float HIGH = 0.6;
const float VEIL = 0.045;  // density band above the threshold that is a thin see-through veil

// Rounded lobes of cell size s on density f, only near and above the threshold at (so no stray puffs in
// the clear sky): they turn a noisy edge into the scalloped outline of a cumulus and give each lobe its own lit side.
float billow(vec2 w, float s, float f, float at, float amp) {
	return f + amp * (0.4 - voronoi(w / s).x) * smoothstep(at - 0.05, at + 0.03, f);
}

float cloud_low(vec2 w) {
	return billow(w, 14.0, fbm(w / 64.0 + 500.0), LOW, 0.12) + 0.04 * (noise(w / 7.0) - 0.5);
}

float cloud_high(vec2 w) {
	return billow(w, 22.0, fbm(w / 105.0 + 900.0), HIGH, 0.14) + 0.03 * (noise(w / 9.0 + 4.0) - 0.5);
}

// How much of a shadow a layer of density d catches: 0 = no cloud, 0.5 on a veil, 1 on a solid cloud.
float cover(float d, float at) {
	return d < at ? 0.0 : (d < at + VEIL ? 0.5 : 1.0);
}
