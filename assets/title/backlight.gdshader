shader_type canvas_item;
render_mode unshaded;
// A fighter in front of the low sun (material of the CanvasGroup he is drawn
// in): he himself lies in the shade, the side towards the sun is edged with light.

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform vec3 shade = vec3(0.72, 0.60, 0.62);
uniform vec3 edge = vec3(1.0, 0.62, 0.25);
uniform vec2 towards = vec2(1.0, -0.4);          // the sun, seen from him
uniform float breadth = 7.0;                     // of the edge, pixels on the screen

void fragment() {
	vec4 c = textureLod(screen, SCREEN_UV, 0.0);
	if (c.a > 0.0001) {
		c.rgb /= c.a;
	}
	float body = smoothstep(0.55, 0.95, c.a);
	vec2 d = normalize(towards) * breadth * SCREEN_PIXEL_SIZE;
	float open = 0.0;
	for (int i = 1; i <= 4; i++) {
		open += 1.0 - smoothstep(0.4, 0.95, textureLod(screen, SCREEN_UV + d * float(i) / 4.0, 0.0).a);
	}
	float around = 1.0 - smoothstep(0.4, 0.95, textureLod(screen, SCREEN_UV + vec2(0.0, d.y * 1.6), 0.0).a);
	vec3 lit = c.rgb * shade;
	lit += edge * body * (1.25 * pow(open / 4.0, 1.5) + 0.20 * around) * (0.40 + 0.60 * max(c.r, max(c.g, c.b)));
	COLOR = vec4(lit, c.a) * COLOR;
}
