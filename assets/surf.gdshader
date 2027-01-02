shader_type canvas_item;
render_mode blend_mix, unshaded;
// Surf: lines of foam that come in from the open sea, break, and run out on the
// sand. The picture "map" comes from the model of the place: red = here is free
// water or wet sand, green = distance from the shore, sqrt((metres + 8) / 128).

uniform sampler2D map : filter_linear, repeat_disable;
uniform vec4 area;             // x, y, width, height on the canvas
uniform vec4 foam : source_color = vec4(1.0);
uniform float time = 0.0;
uniform float start = 88.0;    // metres from the shore where a wave begins; small = calm bay
uniform float lace = 0.62;     // how much foam a wave leaves behind it
uniform float grain = 21.0;    // flakes of this foam per metre; small = long soft streaks

const int WAVES = 5;
const float TRAVEL = 34.0;     // seconds from far out to the sand

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	vec2 m = texture(map, UV).rg;
	float free = smoothstep(0.75, 1.0, m.r);
	float g = m.g / max(m.r, 0.01);
	float off = g * g * 128.0 - 8.0;
	float x = (area.x + UV.x * area.z) / 100.0;
	float a = 0.0;
	for (int i = 0; i < WAVES; i++) {
		float turn = time / TRAVEL + float(i) / float(WAVES);
		float n = floor(turn);
		float u = turn - n;
		float seed = float(i) * 7.3 + n * 3.1;
		// slower and slower towards the beach; the line is never quite straight
		float crest = mix(start, -5.5, 1.0 - pow(1.0 - u, 1.35)) + 7.0 * (noise(vec2(x * 0.55, seed)) - 0.5) * (1.0 - 0.6 * u);
		float d = off - crest;                                     // > 0: behind the wave
		float size = smoothstep(0.30, 0.62, noise(vec2(x * 0.38 + seed * 2.0, seed)) * 0.55 + 0.62 * u);
		float front = exp(-pow(d / (d < 0.0 ? 0.9 : 2.4), 2.0));
		float behind = step(0.0, d) * exp(-d / (5.0 + 7.0 * u)) * smoothstep(0.42, 0.72, noise(vec2(x * grain, off * 0.75 + time * 0.35)));
		float fade = smoothstep(0.0, 0.22, u) * (1.0 - smoothstep(0.90, 1.0, u));
		a = max(a, (front * (0.72 + 0.28 * noise(vec2(x * 30.0, time * 1.4 + seed))) + lace * behind) * size * fade);
	}
	COLOR = vec4(foam.rgb, clamp(a, 0.0, 1.0) * foam.a * free);
}
