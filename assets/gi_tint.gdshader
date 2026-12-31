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
// Opponents with a look of their own: a box of the sprite is replaced by the
// same head without hair (scripts/head_look.gd) or by the neck without a head
// (scripts/drawn_head.gd), and the skin gets another tone.
uniform bool own_head = false;
uniform sampler2D head_page : source_color, filter_linear;
uniform vec4 head_box = vec4(0.0);      // left, top, width, height in the sprite
uniform vec2 head_at = vec2(0.0);       // left, top on the page
uniform vec3 skin = vec3(1.0);
varying vec2 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float radius = head_radius;
	if (own_head) {
		vec2 p = at - head_box.xy;
		vec2 rim = min(p, head_box.zw - p);
		// the rim of the box shows the same body, blend over a few pixels
		float inside = smoothstep(1.0, 4.0, min(rim.x, rim.y));
		if (inside > 0.0) {
			vec4 h = texture(head_page, (head_at + p) / vec2(textureSize(head_page, 0)));
			float a = mix(c.a, h.a, inside);
			c = vec4(mix(c.rgb * c.a, h.rgb * h.a, inside) / max(a, 0.001), a);
		}
		radius = 0.0;       // no dark hair left that could be mistaken for cloth
	}
	float top = max(max(c.r, c.g), max(c.b, 0.001));
	float lum = dot(c.rgb, vec3(0.30, 0.59, 0.11));
	float cloth = 1.0 - smoothstep(skin_from, skin_to, (c.r - c.b) / top);
	float dark = mix(0.46, 0.16, smoothstep(radius - 6.0, radius, distance(at, head)));
	cloth *= smoothstep(dark, dark + 0.20, lum);
	vec3 dyed = gi * lum * 1.12 + 0.10 * clamp((lum - 0.75) / 0.25, 0.0, 1.0);
	vec3 body = c.rgb;
	float warm = smoothstep(skin_from, skin_to, (c.r - c.b) / top);
	body = mix(c.rgb, min(c.rgb * skin, vec3(1.0)), warm);
	COLOR = vec4(mix(body, dyed, cloth), c.a);
}
