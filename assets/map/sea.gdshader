shader_type canvas_item;
// The world map (world.jpg) under a camera: it goes on for ever to the east and
// west, and gets darker away from the place the journey leads to.
uniform sampler2D world : source_color, repeat_enable, filter_linear_mipmap;
uniform vec2 window = vec2(1920.0, 1080.0);
uniform vec2 map_size = vec2(1920.0, 1081.875);
uniform vec2 anchor = vec2(960.0, 540.0);    // this point of the window ...
uniform vec2 centre = vec2(960.0, 540.0);    // ... shows this point of the map
uniform float zoom = 1.0;
uniform vec2 spot = vec2(960.0, 540.0);      // in the window
uniform float dim = 0.0;

void fragment() {
	vec2 p = UV * window;
	vec3 c = texture(world, (centre + (p - anchor) / zoom) / map_size).rgb;
	float far = smoothstep(120.0, 980.0, distance(p, spot));
	c *= 1.0 - dim * far;
	vec2 e = UV - 0.5;
	c *= 1.0 - 0.55 * dot(e, e);
	COLOR = vec4(c, 1.0);
}
