shader_type canvas_item;
// Dyes the white gi (jacket, trousers, belt) of a sprite. Skin is told apart
// by its warm colour, hair and ink lines by their darkness - so the gi needs no
// mask image.
uniform vec3 gi : source_color = vec3(0.10, 0.42, 0.46);
uniform float gi_amount = 1.0;         // 0 = the gi stays white, only the belt is dyed
// Warmth (red over blue) at which cloth ends and skin begins; the drawn figure
// has warmer shadows than the Blender one.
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
// A belt of its own colour. Where it is cannot be told from its white cloth, so
// every frame has a mask (scripts/belt_look.gd).
uniform float belt_amount = 0.0;      // 0 = the belt is dyed like the gi
uniform vec3 belt : source_color = vec3(1.0);
uniform float belt_sheen = 0.05;      // bright folds, they keep a black belt readable
uniform sampler2D belt_page : filter_linear;
uniform vec4 belt_box = vec4(0.0);      // left, top, width, height, like at
uniform vec2 belt_at = vec2(0.0);       // left, top on the page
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
	cloth *= smoothstep(dark, dark + 0.20, lum) * gi_amount;
	vec3 dyed = gi * lum * 1.12 + 0.10 * clamp((lum - 0.75) / 0.25, 0.0, 1.0);
	vec3 body = c.rgb;
	float warm = smoothstep(skin_from, skin_to, (c.r - c.b) / top);
	body = mix(c.rgb, min(c.rgb * skin, vec3(1.0)), warm);
	body = mix(body, dyed, cloth);
	vec2 b = at - belt_box.xy;
	if (belt_amount > 0.0 && min(b.x, b.y) > 0.0 && b.x < belt_box.z && b.y < belt_box.w) {
		float mask = texture(belt_page, (belt_at + b) / vec2(textureSize(belt_page, 0))).r;
		vec3 tied = belt * pow(lum, 0.8) * 1.08 + belt_sheen * smoothstep(0.62, 0.95, lum);
		body = mix(body, tied, mask * belt_amount);
	}
	COLOR = vec4(body, c.a);
}
