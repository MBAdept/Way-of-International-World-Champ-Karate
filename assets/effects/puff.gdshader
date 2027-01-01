shader_type canvas_item;
// Clouds of dust (puffs.png). The alpha of a cloud drawn with this shader is not
// how opaque it is but how much is left of it: the thin parts go first. How dense
// the dust of the place is (sand or a wooden floor) comes from `strength`.
uniform float strength = 0.6;
const float SOFT = 0.55;
varying flat vec4 part;

void vertex() {
	part = COLOR;
}

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	float left = part.a;
	float cut = 0.04 + 0.80 * (1.0 - left);
	float a = smoothstep(cut, cut + SOFT, t.a) * sqrt(left);
	// the shadows keep the colour of the dust instead of turning grey
	vec3 c = pow(part.rgb, vec3(1.0 + 1.1 * (1.0 - t.r))) * mix(1.0, t.r, 0.6);
	COLOR = vec4(c, a * strength);
}
