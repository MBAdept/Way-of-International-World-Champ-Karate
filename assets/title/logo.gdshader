shader_type canvas_item;
// Lacquered red of the title: a little darker towards the bottom, a warm shine
// from the side of the sun, and now and then a gleam that runs across.

uniform float gleam = -1.0;        // where the gleam is, 0 left .. 1 right, outside = none
uniform vec2 size = vec2(1500.0, 260.0);

varying vec2 at;

void vertex() {
	at = VERTEX / size;
}

void fragment() {
	vec4 c = COLOR;
	float red = smoothstep(0.25, 0.60, c.r) * c.a;              // not the dark edge around it
	c.rgb *= mix(1.10, 0.80, clamp(at.y, 0.0, 1.0));
	c.rgb += vec3(0.16, 0.07, 0.01) * red * smoothstep(0.1, 1.1, at.x);
	float d = at.x + 0.10 * at.y - gleam * 1.3 + 0.1;
	c.rgb += vec3(1.0, 0.80, 0.55) * red * (0.75 * exp(-d * d * 2400.0) + 0.25 * exp(-d * d * 260.0));
	COLOR = c;
}
