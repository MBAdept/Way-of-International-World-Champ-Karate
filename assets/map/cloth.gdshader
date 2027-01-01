shader_type canvas_item;
// A flag in the wind, held on the left. The picture has a margin of one fifth of
// its height above and below, where the waves go.
uniform sampler2D flag : source_color, filter_linear_mipmap, repeat_disable;
uniform float ratio = 1.5;
const float MARGIN = 0.1428;

void fragment() {
	float held = smoothstep(0.0, 0.35, UV.x);
	float a = UV.x * 8.0 - TIME * 5.2;
	float y = (UV.y - MARGIN) / (1.0 - 2.0 * MARGIN);
	y += held * (0.055 * sin(a) + 0.03 * sin(a * 1.7 + 1.3)) - 0.05 * UV.x * UV.x;
	float x = UV.x * (1.0 + 0.02 * held * sin(a + 1.0)) ;
	vec3 c = texture(flag, clamp(vec2(x, y), vec2(0.003), vec2(0.997))).rgb;
	c *= 1.0 + held * (0.20 * cos(a) + 0.08 * cos(a * 1.7 + 1.3)) - 0.03;
	float e = fwidth(y);
	float alpha = smoothstep(-e, e, y) * smoothstep(-e, e, 1.0 - y) * smoothstep(0.0, fwidth(UV.x) * 1.5, 1.0 - x);
	float rim = 1.0 - smoothstep(0.0, e * 2.2, min(y, 1.0 - y)) * smoothstep(0.0, fwidth(UV.x) * 2.2, 1.0 - x);
	COLOR = vec4(mix(c, c * 0.45, rim * 0.7), alpha * COLOR.a);
}
