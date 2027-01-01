shader_type canvas_item;
render_mode blend_add, unshaded;
// Northern lights: three curtains of light, folded, with rays that wander along
// them. Green at the foot, violet above. Only where the picture "sky" is white.

uniform sampler2D sky : filter_linear, repeat_disable;
uniform vec4 area;             // x, y, width, height on the canvas
uniform float strength = 1.0;
uniform float time = 0.0;

float hash(float n) {
	return fract(sin(n * 12.9898) * 43758.5453);
}

float noise(float x) {
	float i = floor(x);
	float f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(hash(i), hash(i + 1.0), f);
}

// p in thousands of canvas points; left, right = height of the foot at x = 0 and far to the
// right: it climbs quickly over the harbour and then runs along above the mountain
vec3 curtain(vec2 p, float seed, float left, float right, float tall, float drift) {
	float x = p.x + 0.035 * sin(p.y * 9.0 + time * 0.21 + seed);
	float foot = right + (left - right) * exp(-1.7 * x) + 0.052 * sin(x * 3.3 + time * 0.10 * drift + seed) + 0.026 * sin(x * 7.9 - time * 0.16 + seed * 2.0) + 0.010 * sin(x * 21.0 + time * 0.33);
	float there = smoothstep(0.22, 0.80, noise(x * 2.3 - time * 0.055 * drift + seed * 5.0));
	float h = tall * (0.50 + 0.75 * noise(x * 8.0 + time * 0.16 * drift + seed * 3.0));
	float v = (foot - p.y) / h;
	float rays = 0.40 + 0.38 * noise(x * 34.0 + time * 0.42 * drift + seed) + 0.34 * noise(x * 88.0 - time * 0.55 + seed * 7.0);
	float glow = smoothstep(-0.07, 0.10, v) * exp(-2.3 * max(v, 0.0));
	vec3 tint = mix(vec3(0.16, 1.0, 0.50), vec3(0.20, 0.75, 0.80), smoothstep(0.15, 0.65, v));
	tint = mix(tint, vec3(0.62, 0.30, 0.95), smoothstep(0.55, 1.35, v));
	tint += vec3(0.60, 0.10, 0.30) * smoothstep(0.10, -0.02, v) * 0.35;
	return tint * glow * rays * there;
}

void fragment() {
	vec2 p = (area.xy + UV * area.zw) / 1000.0;
	vec3 c = curtain(p, 1.7, 0.420, 0.085, 0.230, 1.0) * 0.95;
	c += curtain(p, 4.1, 0.270, 0.035, 0.200, -0.8) * 0.70;
	c += curtain(p, 8.6, 0.540, 0.130, 0.300, 0.6) * 0.45;
	float pulse = 0.86 + 0.14 * sin(time * 0.37);
	COLOR = vec4(c * strength * pulse * texture(sky, UV).r, 1.0);
}
