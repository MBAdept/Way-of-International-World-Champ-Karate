shader_type canvas_item;
// Dyes a colourless hair or beard layer of assets/heads (tools/blender/heads.py):
// red = shading, green = hair (1) or ink line (0), alpha = coverage.
uniform vec3 hair : source_color = vec3(0.10, 0.08, 0.08);
const vec3 INK = vec3(0.045, 0.05, 0.10);

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float light = clamp(c.r / 0.62, 0.0, 1.6);
	float gloss = clamp((c.r - 0.62) / 0.30, 0.0, 1.0);
	vec3 dyed = min(hair * (0.25 + 0.85 * light) + 0.16 * gloss, vec3(1.0));
	COLOR = vec4(mix(INK, dyed, c.g), c.a);
}
