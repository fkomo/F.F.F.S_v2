// The two cloud layers of the clouds stage, shared by clouds.gdshader and cloud_shadow.gdshader (ship
// shadows fall on the cloud tops). Needs noise.gdshaderinc first. Each layer scrolls at its own speed:
// world pixel of a layer = screen pixel - (0, floor(scroll * its K)).

const float FAR_K = 0.3;  // the terrain far below
const float LOW_K = 1.0;  // the lower, greyer clouds
const float HIGH_K = 1.7;  // the upper, big bright clouds
const float LOW = 0.56;  // a lower cloud where its density is above this
const float HIGH = 0.6;
const float VEIL = 0.045;  // density band above the threshold that is a thin see-through veil

float cloud_low(vec2 w) {
	return fbm(w / 64.0 + 500.0) + 0.12 * (noise(w / 7.0) - 0.5);
}

float cloud_high(vec2 w) {
	return fbm(w / 105.0 + 900.0) + 0.1 * (noise(w / 9.0 + 4.0) - 0.5);
}

// How much of a shadow a layer of density d catches: 0 = no cloud, 0.5 on a veil, 1 on a solid cloud.
float cover(float d, float at) {
	return d < at ? 0.0 : (d < at + VEIL ? 0.5 : 1.0);
}
