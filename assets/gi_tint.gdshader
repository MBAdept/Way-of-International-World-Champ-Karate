shader_type canvas_item;
// Dyes the white gi (jacket, trousers, belt) of a sprite. Skin is told apart
// by its warm colour, hair and ink lines by their darkness - so no mask image
// is needed.  skin_from / skin_to: warmth (red over blue) at which cloth ends
// and skin begins; the drawn figure has warmer shadows than the Blender one.
uniform vec3 gi : source_color = vec3(0.10, 0.42, 0.46);
uniform float skin_from = 0.09;
uniform float skin_to = 0.17;
// Head in the pixels of the sprite: glossy hair is as bright as cloth in the
// shade, so around the head only really bright pixels (a sleeve) are dyed.
uniform vec2 head = vec2(0.0, -316.0);
uniform float head_radius = 30.0;
varying vec2 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float top = max(max(c.r, c.g), max(c.b, 0.001));
	float lum = dot(c.rgb, vec3(0.30, 0.59, 0.11));
	float cloth = 1.0 - smoothstep(skin_from, skin_to, (c.r - c.b) / top);
	float dark = mix(0.46, 0.16, smoothstep(head_radius - 6.0, head_radius, distance(at, head)));
	cloth *= smoothstep(dark, dark + 0.20, lum);
	vec3 dyed = gi * lum * 1.12 + 0.10 * clamp((lum - 0.75) / 0.25, 0.0, 1.0);
	COLOR = vec4(mix(c.rgb, dyed, cloth), c.a);
}
