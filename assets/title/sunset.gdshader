shader_type canvas_item;
render_mode unshaded;
// The title screen: evening sky, sun, sea, surf and beach, seen by somebody who
// stands on the sand. The sky is a picture for a given height of the sun (two of
// them are mixed while it sinks), the sand a relief lit beforehand; everything
// that moves, the whole sea, is computed here: swell that steepens and breaks
// towards the shore, water that runs up the sand and back again, the sky and the
// path of the sun mirrored in it.

uniform sampler2D sky_a : filter_linear_mipmap, repeat_disable;
uniform sampler2D sky_b : filter_linear_mipmap, repeat_disable;
uniform float sky_mix = 0.0;
uniform sampler2D shore : filter_linear, repeat_disable;       // sunlight, light of the sky, colour
uniform sampler2D waves : filter_linear_mipmap, repeat_enable;
uniform sampler2D foam : filter_linear_mipmap, repeat_enable;
uniform float time = 0.0;
uniform vec2 sun = vec2(1440.0, 500.0);                        // on the canvas
uniform vec3 sun_light = vec3(1.0, 0.55, 0.20);
uniform vec3 sky_light = vec3(0.34, 0.27, 0.33);               // from everywhere else

const float F = 1300.0;            // pixels for one metre at a distance of one metre
const vec2 EYE = vec2(960.0, 580.0);
const float HIGH = 2.35;           // eye above the level of the sea, metres
const float LINE = 12.5;           // where the still sea would end
const float SLOPE = 0.05;
const float BEAT = 7.0;            // seconds from one breaker to the next

uniform vec2 corner = vec2(-900.0, -600.0);                    // of this picture on the canvas

varying vec2 at;

void vertex() {
	at = VERTEX + corner;
}

vec3 sky(vec2 p, float blur) {
	vec2 uv = vec2((p.x + 320.0) / 2560.0, (p.y + 220.0) / 800.0);
	float away = smoothstep(120.0, 700.0, abs(p.x - sun.x));
	uv.x += away * 0.016 * sin(time / 140.0) * sign(uv.y);      // the clouds sail on, but not away from the light
	uv.x = 1.0 - abs(1.0 - mod(uv.x, 2.0));
	uv.y = clamp(abs(uv.y), 0.002, 0.995);
	vec3 c = mix(textureLod(sky_a, uv, blur).rgb, textureLod(sky_b, uv, blur).rgb, sky_mix);
	return pow(c, vec3(2.2));
}

// ------------------------------------------------------------------ waves ----
float turns(float x, float z) {     // number of waves between here and the shore, and how far this one has come
	return 5.0 * log(3.5 + 0.2 * z) + time / BEAT + 0.20 * sin(x * 0.11 + 1.0) + 0.10 * sin(x * 0.29 + 2.7 + time * 0.05);
}

float vigour(float x, float n) {    // no wave is equally high everywhere
	return 0.74 + 0.30 * sin(x * 0.17 + n * 2.4) + 0.20 * sin(x * 0.41 + n * 4.1);
}

// height of the swell above the level of the sea; out: where on the wave (0 trough, lip = crest, 1 trough)
float swell(float x, float z, out float s, out float n, out float lip) {
	float u = turns(x, z);
	n = floor(u);
	s = u - n;
	lip = mix(0.24, 0.50, smoothstep(18.0, 60.0, z));
	float f = s < lip ? smoothstep(0.0, lip, s) : 1.0 - smoothstep(lip, 1.0, s);
	f = pow(f, mix(2.6, 1.3, smoothstep(24.0, 70.0, z)));
	float size = 0.62 * smoothstep(11.0, 29.0, z) * mix(1.0, 0.22, smoothstep(34.0, 100.0, z));
	return size * vigour(x, n) * (f - 0.30);
}

float height(float x, float z) {
	float s, n, lip;
	return swell(x, z, s, n, lip);
}

// how far the water has run up the sand, 0 .. 1, for the time since the wave arrived
float run(float s) {
	return s < 0.36 ? sin(1.5708 * s / 0.36) : pow(cos(1.5708 * (s - 0.36) / 0.64), 1.25);
}

vec2 ripple(vec2 q, float tile, vec2 flow, float lod) {
	return (textureLod(waves, (q + flow * time) / tile, lod).rg - 0.5) * 1.6;
}

vec3 shine(vec3 c) {                // soft shoulder instead of hard clipping
	return mix(c, 0.66 + 0.34 * (1.0 - exp(-(c - 0.66) / 0.34)), step(vec3(0.66), c));
}

// sun on moving water: how many of the small faces look the right way
float glitter(vec3 v, vec2 slope, float rough) {
	vec3 l = normalize(vec3(sun.x - EYE.x, max(EYE.y - sun.y, 4.0) + 16.0, F));
	vec3 h = normalize(l - v);
	vec2 want = vec2(-h.x, -h.z) / max(h.y, 0.02);
	vec2 d = want - slope;
	return exp(-dot(d, d) / (2.0 * rough)) / rough;
}

void fragment() {
	vec2 p = at;
	vec3 c;
	float down = p.y - EYE.y;
	if (down < 0.0) {
		c = sky(p, 0.0);
	} else {
		down = max(down, 0.35);
		vec3 ray = vec3((p.x - EYE.x) / F, -down / F, 1.0);
		vec3 v = normalize(ray);
		float flat_z = HIGH * F / down;                             // where it meets the level sea
		// the nearest wave in the way
		float z = flat_z;
		if (flat_z < 220.0 && flat_z > 9.0) {
			float za = flat_z * (1.0 - 0.52 / HIGH), zb = flat_z * (1.0 + 0.24 / HIGH), dz = (zb - za) / 16.0;
			float last = HIGH - za * down / F - height(za * ray.x, za);
			z = zb;
			for (int i = 1; i <= 16; i++) {
				float q = za + dz * float(i);
				float over = HIGH - q * down / F - height(q * ray.x, q);
				if (over < 0.0) {
					z = q - dz * over / (over - last);
					break;
				}
				last = over;
			}
		}
		// the sand under it: the ray comes down on a slope
		float sand_z = (HIGH - SLOPE * LINE) / (down / F - SLOPE);
		if (down / F <= SLOPE || sand_z < 0.0) {
			sand_z = 1000.0;
		}
		float x = z * ray.x;
		float shore_x = min(sand_z, LINE) * ray.x;

		// where the water ends at the moment
		float u = turns(shore_x, LINE) - 0.24;
		float wave = floor(u), since = u - wave;
		float lobes = textureLod(foam, vec2(shore_x * 0.045 + wave * 0.37, wave * 0.21), 1.0).b - 0.5 + 0.35 * (textureLod(foam, vec2(shore_x * 0.21 + wave * 0.77, 0.4), 1.0).b - 0.5);
		float up = run(since);
		float edge = LINE + 0.25 - (2.3 + 1.1 * vigour(shore_x, wave)) * up * 0.85 - 2.2 * lobes * up;
		float old_edge = LINE + 0.25 - 2.8;

		vec3 dry, wet;
		{                                                           // ------ sand ----
			vec2 uv = vec2((p.x + 320.0) / 2560.0, down / 560.0);
			uv = 1.0 - abs(1.0 - mod(uv, 2.0));                    // mirrored where the picture ends
			vec3 t = textureLod(shore, uv, 0.0).rgb;
			vec3 ground = vec3(0.66, 0.47, 0.31) * (0.30 + 1.30 * t.b);
			vec3 sunlit = sun_light * t.r * t.r * 1.5;
			dry = ground * (sunlit + sky_light * t.g * 1.25);
			float grain = textureLod(foam, vec2(x, sand_z) * 0.6, 0.0).g - 0.5;
			vec2 mirror = vec2(p.x + grain * 10.0, EYE.y - down * (1.0 + 0.25 * grain));
			float bow = 0.06 + 0.94 * pow(1.0 - down / F, 7.0);
			vec3 seen = sky(mirror, 3.0);
			float streak = exp(-pow((p.x - sun.x) / (40.0 + 0.10 * down), 2.0));
			wet = ground * 0.42 * (sunlit * 0.6 + sky_light) + bow * (seen + sun_light * streak * 1.3);
		}
		float moist = smoothstep(8.5, 9.5, sand_z + 1.1 * (textureLod(foam, vec2(shore_x * 0.06, 0.3), 1.0).b - 0.5));
		float back = smoothstep(0.34, 0.55, since) * (1.0 - smoothstep(0.80, 1.0, since));
		float film = moist * mix(0.34, 1.0, back * exp(-max(edge - sand_z, 0.0) * 0.9));
		c = mix(dry, mix(dry * 0.62, wet, film), moist);

		float sheet = smoothstep(-0.02, 0.10, sand_z - edge);       // covered by the running water
		if (sheet > 0.0) {                                          // ------- sea ----
			z = min(z, 9000.0);
			x = z * ray.x;
			float s, n, lip;
			float h = swell(x, z, s, n, lip);
			float e = 0.02 + z * 0.004;
			float shallow = smoothstep(LINE + 9.0, LINE - 1.0, z);
			vec2 slope = vec2(height(x + e, z) - h, height(x, z + e) - h) / e;
			if (z > 220.0) {
				slope = vec2(0.0);
			}
			// small waves: what is too fine for a pixel turns into roughness
			float px = sqrt(z * z / (HIGH * F) * z / F);             // metres
			float lod = log2(px * 1024.0 / 12.0);
			float calm = mix(1.0, 0.30, shallow);
			vec2 fine = 0.46 * ripple(vec2(x, z), 12.0, vec2(0.25, 1.05), lod)
					+ 0.34 * ripple(vec2(x * 0.93 - z * 0.37, z * 0.93 + x * 0.37).yx, 5.3, vec2(0.62, -0.20), lod + 1.18)
					+ 0.50 * ripple(vec2(x, z) + 7.0, 57.0, vec2(0.6, 2.6), lod - 2.25);
			slope += fine * calm * mix(1.0, 0.72, smoothstep(60.0, 900.0, z));
			float rough = 0.0016 + 0.020 * smoothstep(-1.0, 8.0, lod) * calm;
			// far away only the sides that lean towards us are seen
			slope.y += 1.1 * sqrt(rough) * smoothstep(40.0, 500.0, z);
			vec3 normal = normalize(vec3(-slope.x, 1.0, -slope.y));
			float facing = clamp(-dot(v, normal), 0.0, 1.0);
			float mirror = 0.02 + 0.98 * pow(1.0 - facing, 5.0) * 0.86;
			vec3 r = reflect(v, normal);
			r.y = sqrt(r.y * r.y + 0.0016);
			vec3 over = vec3(0.16, 0.15, 0.24) * (sky_light.g * 1.6);          // the sky behind us
			vec3 seen = over;
			if (r.z > 0.02) {
				vec2 q = EYE + vec2(r.x, -r.y) / r.z * F;
				seen = mix(sky(vec2(clamp(q.x, -900.0, 2800.0), max(q.y, -215.0)), 2.6 + 90.0 * rough), over, smoothstep(260.0, -700.0, q.y));
			}
			vec3 deep = mix(vec3(0.020, 0.050, 0.062), vec3(0.090, 0.110, 0.090), shallow) * (sky_light * 2.4 + sun_light * 0.12);
			// low sun through the thin top of a wave
			float crest = clamp(h / 0.42, 0.0, 1.0) * smoothstep(60.0, 24.0, z);
			float against = pow(clamp(dot(v, normalize(vec3(sun.x - EYE.x, 20.0, F))), 0.0, 1.0), 10.0);
			deep += vec3(0.30, 0.30, 0.13) * sun_light * crest * crest * (0.25 + 0.9 * against) * smoothstep(lip + 0.1, lip - 0.15, s);
			c = mix(deep, seen, mirror);
			float near_shore = exp(-max(z - LINE, 0.0) * 1.2);       // the sand shines through
			c = mix(c, mix(wet, c, 0.45), near_shore);
			float spark = glitter(v, slope, rough);
			float grain = textureLod(waves, vec2(x / 3.1 + time * 0.11, z / 9.0 + time * 0.13), max(lod - 1.0, 0.0)).b;
			spark *= mix(1.0, smoothstep(0.44, 0.66, grain) * 2.6, 0.72 * smoothstep(8.0, 60.0, z));
			c += sun_light * spark * mirror * 0.085;
			// ------ foam ----
			float turn = s - lip;                                    // > 0: behind the crest
			float patchy = textureLod(foam, vec2(x * 0.016 + n * 0.37, n * 0.23), 3.5).b + 0.22 * (textureLod(foam, vec2(x * 0.11 + n * 0.71, 0.6), 2.0).b - 0.5);
			float breaks = 24.0 + 22.0 * (patchy - 0.45);
			float broken = smoothstep(breaks + 3.5, breaks - 4.5, z) * smoothstep(11.5, 17.5, z + 4.0 * (patchy - 0.5));
			vec2 drift = vec2(x + 0.3 * sin(time * 0.3), z + (time - n * BEAT) * 0.9);
			vec3 web = textureLod(foam, drift / vec2(4.6, 6.4), max(lod - 1.3, 0.0)).rgb;
			vec3 web2 = textureLod(foam, drift.yx / vec2(2.3, 1.7), max(lod, 0.0)).rgb;
			float lumps = 0.55 * web2.g + 0.45 * textureLod(foam, vec2(x * 0.55 + n * 0.3, s * 3.1 + time * 0.22), 0.0).g;
			float fringe = 0.055 * (web.b - 0.5) + 0.10 * (lumps - 0.5);      // torn, not cut off
			float roller = broken * smoothstep(-0.19, -0.07, turn + fringe * 1.6) * smoothstep(0.10, 0.0, turn + fringe) * smoothstep(0.16, 0.46, lumps + 0.35 * smoothstep(-0.16, 0.0, turn) - 0.75 * (1.0 - broken));
			float lace = broken * step(0.0, turn) * exp(-turn * 4.2) * smoothstep(0.25, 0.75, web.r + 0.30 * web.b + 0.35 * exp(-turn * 16.0) - 0.9 * turn);
			vec3 left = textureLod(foam, vec2(x - 0.2 * sin(time * 0.3), z + 0.22 * time) / vec2(5.0, 6.8), max(lod - 1.3, 0.0)).rgb;
			float old = smoothstep(26.0, 15.0, z) * smoothstep(0.52, 0.95, left.r * (0.55 + 0.9 * left.b)) * 0.55;
			float lip_foam = smoothstep(breaks + 9.0, breaks, z) * smoothstep(0.045, 0.0, abs(turn)) * smoothstep(0.35, 0.8, web.b + 0.3 * web2.g) * 0.8;
			// edge of the water on the sand
			float d = sand_z - edge;
			float there = smoothstep(0.0, 0.16, since) * smoothstep(1.0, 0.80, since);      // one wave hands over to the next without a seam
			float line = smoothstep(0.0, 0.05, d) * smoothstep(0.34 + 0.35 * web.b, 0.05, d) * mix(1.0, 0.35, smoothstep(0.36, 0.95, since)) * there;
			float carpet = smoothstep(3.4, 0.2, d) * smoothstep(0.42, 0.80, left.r + 0.25 * web2.r + 0.3 * (1.0 - since)) * (1.0 - 0.75 * since) * 0.85 * there;
			float white = clamp(max(max(roller, lace), max(max(old, lip_foam), max(line * (0.55 + 0.6 * web2.g), carpet))), 0.0, 1.0);
			float shade = 1.0 - 0.62 * broken * smoothstep(0.02, -0.06, turn) * (1.0 - 0.45 * smoothstep(-0.09, -0.20, turn));      // the front of a breaker lies in its own shadow
			shade *= 0.55 + 0.90 * lumps;
			vec3 froth = vec3(0.88, 0.85, 0.86) * (sky_light * 1.50 * shade + sun_light * (0.10 + 0.42 * against) * shade * shade);
			c = mix(c, froth, white * 0.92);
			// haze over the water
			vec3 far = sky(vec2(p.x, EYE.y - 3.0), 3.0);
			c = mix(c, far, 0.62 * (1.0 - exp(-z / 2600.0)));
			vec3 land = mix(dry * 0.62, wet, film);
			c = mix(land, c, sheet);
		}
	}
	// the sun, a little flattened, and its glare in the air and in the eye
	vec2 o = (p - sun) * vec2(1.0, 1.05);
	float far_off = length(o);
	float disc = smoothstep(34.0, 29.0, far_off) * smoothstep(1.0, -1.0, down);
	float noon = smoothstep(0.24, 0.66, sun_light.g);           // the lower, the more orange
	vec3 core = mix(sun_light, vec3(1.0, 0.90, 0.62), mix(0.30, 0.55, noon)) * (mix(1.28, 1.55, noon) - 0.25 * far_off / 32.0);
	c = mix(c, core, disc);
	float above = mix(0.55, 1.0, smoothstep(60.0, -4.0, down));
	c += sun_light * above * (0.62 * exp(-max(far_off - 24.0, 0.0) / 34.0) * (1.0 - 0.75 * disc) + 0.20 * exp(-far_off / 190.0));
	COLOR = vec4(pow(shine(max(c, vec3(0.0))), vec3(1.0 / 2.2)), 1.0);
}
