shader_type canvas_item;
// A country: its outline as distances (XX_map.png, XX_card.png: one half = on the
// border, more = inside), filled with its flag or with one colour.
uniform sampler2D flag : source_color, filter_linear_mipmap, repeat_disable;
uniform float flag_amount = 1.0;
uniform vec4 flag_part = vec4(0.0, 0.0, 1.0, 1.0);   // what is seen of it: left, top, width, height
uniform vec4 body = vec4(0.0, 0.0, 1.0, 1.0);        // the country in the picture, the same way
uniform vec4 tint : source_color = vec4(0.95, 0.76, 0.32, 0.5);
uniform vec4 line : source_color = vec4(1.0, 0.97, 0.88, 1.0);
uniform float line_width = 1.5;                      // pixels
uniform float glow = 0.0;
uniform float shadow = 0.0;
uniform vec2 shadow_at = vec2(-0.016, -0.020);
uniform float waves = 1.0;
// the flag spreads from the place, 1 = everywhere
uniform vec2 from = vec2(0.5);
uniform float spread = 1.0;
uniform float ratio = 1.0;                           // width / height of the picture

void fragment() {
	float raw = texture(TEXTURE, UV).r - 0.498;
	float px = max(fwidth(UV.x), 1e-5);
	// how much the distance changes from one pixel of the screen to the next
	vec2 grad = vec2(dFdx(raw), dFdy(raw));
	float step_ = clamp(length(grad), 0.002, 0.25);
	float d = raw / step_;
	float inside = smoothstep(-0.7, 0.7, d);
	vec2 q = (UV - body.xy) / body.zw;
	float w = sin(q.x * 9.0 - TIME * 2.6 + q.y * 1.6);
	vec2 f = flag_part.xy + clamp(q, 0.0, 1.0) * flag_part.zw;
	f.y += 0.012 * waves * w;
	vec3 cloth = texture(flag, clamp(f, vec2(0.004), vec2(0.996))).rgb;
	cloth *= 1.0 + 0.11 * waves * cos(q.x * 9.0 - TIME * 2.6 + q.y * 1.6 - 0.6);
	float reach = length((UV - from) * vec2(ratio, 1.0)) / (1.5 * max(ratio, 1.0));
	float shown = smoothstep(reach - 0.05, reach + 0.05, spread * 1.1 - 0.05);
	vec4 fill = vec4(cloth, shown * flag_amount);
	fill.rgb = mix(tint.rgb, fill.rgb, step(0.5, flag_amount));
	fill.a = mix(tint.a, fill.a, step(0.5, flag_amount));
	float edge = (1.0 - smoothstep(line_width - 0.7, line_width + 0.7, abs(d))) * line.a * mix(1.0, shown, step(0.5, flag_amount));
	vec4 c = vec4(fill.rgb, fill.a * inside);
	c.rgb = mix(c.rgb, line.rgb, edge / max(edge + c.a * (1.0 - edge), 1e-4));
	c.a = edge + c.a * (1.0 - edge);
	// behind it: light around the coast on the map, a shadow on the paper
	float halo = glow * shown * pow(clamp(1.0 + raw * 2.1, 0.0, 1.0), 2.2) * (1.0 - inside);
	c.rgb = mix(c.rgb, vec3(1.0, 0.93, 0.66), halo * (1.0 - c.a) / max(c.a + halo * (1.0 - c.a), 1e-4));
	c.a += halo * (1.0 - c.a);
	float s = shadow * smoothstep(-0.16, 0.10, texture(TEXTURE, UV + shadow_at).r - 0.5) * (1.0 - c.a);
	c.rgb = mix(c.rgb, vec3(0.10, 0.06, 0.04), s / max(c.a + s, 1e-4));
	c.a += s;
	COLOR = vec4(c.rgb, c.a * COLOR.a);
}
