extends Node2D
## Backdrop made of one painted picture, with a few moving details on top.
## Everything about it comes from the "look" in data/stages.json:
##   picture  = path of the picture
##   origin   = canvas point of its upper left corner
##   dim      = tint of the whole backdrop, not of the fighters
##   lamps    = [[x, y, radius], ...] flickering glow
##   water    = [[x, y, scale], ...] jets of a fountain, falling to both sides
##   birds    = number of birds crossing the sky
##   condors  = number of condors circling high up
##   mist     = {"color": [r, g, b], "banks": [[y, width, height, opacity, speed], ...]}
##              thin clouds drifting past in front of the picture
##   petals   = {"colors": [[r, g, b], ...], "count": 40, "size": [3, 6], "wind": 24,
##               "holes": [[x, y, width, height], ...]}
##              blossoms or leaves sailing down, seen only through the holes
##   glitter  = [[x, y, width, height, number], ...] sparkle on water
##   falls    = [[x, y, width, height], ...] threads running down a waterfall
##   stars    = [[x, y, radius], ...] twinkling, on the bright stars of the picture
##   meteors  = [[x, y, x, y], ...] paths of shooting stars, one now and then
##   sparks   = [[x, y, height, number], ...] rising from a camp fire
##   fireflies = [[x, y, width, height, number], ...]
##   leds     = {"colors": [[r, g, b], ...], "speed": 0.12, "waves": 2.0,
##               "points": [[x, y, radius, place], ...]}
##              chain of lamps, the colours run along it; place = 0 to 1 from end to end
##   fireworks = {"colors": [[r, g, b], ...], "area": [x, y, width, height], "from": y,
##                "size": [90, 170], "rockets": 4, "edge": [y, y, ...], "step": 24, "floor": [y, height]}
##              rockets rising from the height "from" and bursting in the area; edge = lowest free
##              point of the sky every step px from x = 0 on, nothing is drawn below it;
##              floor = where they shine on the ground
##   aurora   = {"sky": path, "area": [x, y, width, height], "strength": 1.0}
##              northern lights; sky = grey picture of the area, white where the sky is free
##   surf     = {"map": path, "area": [x, y, width, height], "foam": [r, g, b, a]}
##              waves that roll in and run out on the sand; map = where the water is free
##              and how far from the shore (see assets/surf.gdshader); "start", "lace" and
##              "grain" are optional and make it a calm bay
##   rain     = {"count": 200, "slant": -0.12, "floor": [y, height], "splashes": 50}
##              falling behind and, a little, in front of the fighters; rings on the wet ground
##   snow     = {"count": 460, "wind": 18, "floor": [y, height]}
##              flakes sailing down to the ground, the nearest ones in front of the fighters
##   jets     = [[x, y, x, y, height], ...] drops running along the arcs of a fountain,
##              from the nozzle to where they fall back into the basin
##   fountain = {"color": [r, g, b], "jets": [[x, y, height, width], ...]} water shooting
##              straight up and falling down on all sides, so far from the middle
##   front    = {"picture": ..., "at": [x, y]} what stands in front of that water
##   steam    = [[x, y, height, width], ...] rising from a pot
##   eyes     = [[[x, y], [x, y]], ...] pairs of eyes that light up one after the other,
##              look for a moment, blink and are gone

## how far the backdrop reaches beyond the 1920 x 1080 canvas, for other
## window shapes; there the picture is continued mirrored
const REACH := Rect2(-1600, -600, 5120, 2300)
const GLOW := Color(1.0, 0.72, 0.36)
const DROPS := 14
const SPRAY := 46
const METEOR_EVERY := 9.0      # seconds
const METEOR_TIME := 0.7
const ROCKET_TIME := 0.95      # seconds from the ground to the burst
const BURST_TIME := 2.1
const EYES_EVERY := 6.5        # seconds from one pair of eyes to the next
const EYES_TIME := 2.8
const RAIN_TOP := -60.0

var _look: Dictionary = {}
var _picture: Texture2D
var _over: Texture2D
var _birds: Array[Dictionary] = []
var _t := 0.0
var _glow: GradientTexture2D
var _veils: Array[ColorRect] = []      # aurora and surf: a shader over a part of the picture

## Only the details are drawn again every frame.
@onready var _moving := Node2D.new()
## The nearest rain or snow, in front of the fighters.
@onready var _front := Node2D.new()


func _ready() -> void:
	texture_repeat = CanvasItem.TEXTURE_REPEAT_MIRROR
	add_child(_moving)
	_moving.draw.connect(_draw_details)
	add_child(_front)
	_front.z_index = 5
	_front.draw.connect(func() -> void:
		_draw_rain(_front, true)
		_draw_snow(_front, true))
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.28), Color(1, 1, 1, 0)])
	g.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
	_glow = GradientTexture2D.new()
	_glow.gradient = g
	_glow.fill = GradientTexture2D.FILL_RADIAL
	_glow.fill_from = Vector2(0.5, 0.5)
	_glow.fill_to = Vector2(1.0, 0.5)
	_glow.width = 128
	_glow.height = 128


func apply(look: Dictionary) -> void:
	_look = look
	_picture = load(look["picture"])
	_over = load(look["front"]["picture"]) if look.has("front") else null
	var dim: Array = look.get("dim", [1.0, 1.0, 1.0])
	modulate = Color(dim[0], dim[1], dim[2])
	for v in _veils:
		v.queue_free()
	_veils.clear()
	if look.has("aurora"):
		var a: Dictionary = look["aurora"]
		_hang(preload("res://assets/aurora.gdshader"), a["area"], {"sky": load(a["sky"]), "strength": float(a.get("strength", 1.0))})
	if look.has("surf"):
		var w: Dictionary = look["surf"]
		var values := {"map": load(w["map"]), "foam": Color(w["foam"][0], w["foam"][1], w["foam"][2], w["foam"][3])}
		for k: String in ["start", "lace", "grain"]:
			if w.has(k): values[k] = w[k]
		_hang(preload("res://assets/surf.gdshader"), w["area"], values)
	_birds.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in int(look.get("birds", 0)):
		_birds.append({"x": rng.randf_range(0.0, 2600.0), "y": rng.randf_range(180.0, 400.0),
				"v": rng.randf_range(55.0, 95.0), "s": rng.randf_range(6.0, 11.0), "p": rng.randf() * TAU})
	queue_redraw()


func _process(delta: float) -> void:
	_t += delta
	_moving.queue_redraw()
	if _look.has("rain") or _look.has("snow"):
		_front.queue_redraw()
	for v in _veils:
		(v.material as ShaderMaterial).set_shader_parameter("time", _t)


## A veil over a part of the picture, drawn by a shader, below all other details.
func _hang(shader: Shader, area: Array, values: Dictionary) -> void:
	var m := ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter("area", Vector4(area[0], area[1], area[2], area[3]))
	for key: String in values:
		m.set_shader_parameter(key, values[key])
	var veil := ColorRect.new()
	veil.position = Vector2(area[0], area[1])
	veil.size = Vector2(area[2], area[3])
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	veil.material = m
	add_child(veil)
	move_child(veil, 0)
	_veils.append(veil)


func _draw() -> void:
	if _picture == null:
		return
	var at := Vector2(_look["origin"][0], _look["origin"][1])
	draw_texture_rect_region(_picture, REACH, Rect2(REACH.position - at, REACH.size))


## Water and falling leaves outside, for places with a view into the open.
func _draw_garden() -> void:
	for g: Array in _look.get("glitter", []):
		for i in int(g[4]):
			var p := Vector2(g[0] + g[2] * fposmod(i * 0.6180, 1.0), g[1] + g[3] * fposmod(i * 0.7549 + 0.13, 1.0))
			var a := pow(maxf(0.0, sin(_t * (0.8 + 0.09 * (i % 7)) + i * 2.4)), 8.0)
			var w := 3.0 + 5.0 * a
			_moving.draw_line(p - Vector2(w, 0.0), p + Vector2(w, 0.0), Color(1.0, 0.98, 0.92, 0.55 * a), 1.2)
	for f: Array in _look.get("falls", []):
		for i in 16:
			var x: float = f[0] + f[2] * fposmod(i * 0.6180 + 0.07, 1.0)
			var u := fposmod(_t * (0.75 + 0.05 * (i % 5)) + i * 0.37, 1.0)
			var top: float = f[1] + f[3] * u * u      # faster and faster
			var bottom := minf(top + 6.0 + 16.0 * u, f[1] + f[3])
			_moving.draw_line(Vector2(x, top), Vector2(x, bottom), Color(1.0, 1.0, 1.0, 0.45 * sin(PI * u)), 1.6)
	if not _look.has("petals"):
		return
	var q: Dictionary = _look["petals"]
	var area := Rect2()
	var holes: Array[Rect2] = []
	for h: Array in q["holes"]:
		var r := Rect2(h[0], h[1], h[2], h[3])
		area = r if holes.is_empty() else area.merge(r)
		holes.append(r)
	for i in int(q["count"]):
		var near := fposmod(i * 0.6180, 1.0)      # 0 = far away, small and slow
		var s: float = lerpf(q["size"][0], q["size"][1], near)
		var fall := 26.0 + 30.0 * near
		var y := area.position.y + fposmod(_t * fall + i * 97.0, area.size.y)
		var x := area.position.x + fposmod(_t * float(q["wind"]) * (0.7 + 0.6 * near) + i * 211.0 + 26.0 * sin(_t * (0.7 + 0.05 * (i % 6)) + i), area.size.x)
		var p := Vector2(x, y)
		if not holes.any(func(r: Rect2) -> bool: return r.has_point(p)):
			continue
		var c: Array = q["colors"][i % (q["colors"] as Array).size()]
		var turn := Transform2D(_t * (0.8 + 0.1 * (i % 5)) + i, Vector2(s, s * (0.25 + 0.75 * absf(sin(_t * 1.9 + i * 1.3)))), 0.0, p)
		_moving.draw_colored_polygon(turn * PackedVector2Array([Vector2(-1.0, 0.0), Vector2(-0.2, -0.55), Vector2(0.8, -0.35), Vector2(1.0, 0.1), Vector2(0.1, 0.5)]), Color(c[0], c[1], c[2], 0.92))


## Night outside: stars, a shooting star now and then, sparks over the fire, fireflies.
func _draw_night() -> void:
	for i in (_look.get("stars", []) as Array).size():
		var s: Array = _look["stars"][i]
		var a := 0.5 + 0.5 * sin(_t * (1.3 + 0.17 * (i % 9)) + i * 1.9) * sin(_t * (0.53 + 0.07 * (i % 5)) + i)
		var p := Vector2(s[0], s[1])
		var r: float = s[2] * (3.0 + 3.5 * a)
		_moving.draw_texture_rect(_glow, Rect2(p - Vector2(r, r), Vector2(2.0 * r, 2.0 * r)), false, Color(0.80, 0.90, 1.0, 0.10 + 0.75 * a * a))
		if a > 0.72:      # four fine rays while it flares up
			var ray := r * 2.2 * (a - 0.72) / 0.28
			for d: Vector2 in [Vector2(ray, 0.0), Vector2(0.0, ray)]:
				_moving.draw_line(p - d, p + d, Color(0.86, 0.93, 1.0, 0.5 * (a - 0.72) / 0.28), 1.0)
	var paths: Array = _look.get("meteors", [])
	if not paths.is_empty():
		var u := fposmod(_t + 5.0, METEOR_EVERY) / METEOR_TIME
		if u < 1.0:
			var m: Array = paths[int((_t + 5.0) / METEOR_EVERY) % paths.size()]
			var from := Vector2(m[0], m[1])
			var to := Vector2(m[2], m[3])
			var head := from.lerp(to, u)
			var tail := from.lerp(to, maxf(0.0, u - 0.38))
			var c := Color(0.90, 0.96, 1.0, sin(PI * u))
			_moving.draw_polyline_colors(PackedVector2Array([tail, tail.lerp(head, 0.6), head]), PackedColorArray([Color(c, 0.0), Color(c, 0.35 * c.a), c]), 2.2, true)
			_moving.draw_texture_rect(_glow, Rect2(head - Vector2(7.0, 7.0), Vector2(14.0, 14.0)), false, c)
	for f: Array in _look.get("sparks", []):
		for i in int(f[3]):
			var u := fposmod(_t * (0.24 + 0.03 * (i % 5)) + i * 0.6180, 1.0)
			var way := 5.0 + 26.0 * u
			var p := Vector2(f[0] + way * sin(_t * (1.1 + 0.13 * (i % 4)) + i * 2.4) * 0.8 + 9.0 * sin(i * 5.1), f[1] - f[2] * u)
			_moving.draw_circle(p, 1.7 - 0.9 * u, Color(1.0, 0.72 - 0.34 * u, 0.28 - 0.18 * u, 0.95 * (1.0 - u) * smoothstep(0.0, 0.08, u)))
	for f: Array in _look.get("fireflies", []):
		for i in int(f[4]):
			var p := Vector2(f[0] + f[2] * (0.5 + 0.5 * sin(_t * (0.11 + 0.013 * (i % 7)) + i * 2.1)), f[1] + f[3] * (0.5 + 0.5 * sin(_t * (0.23 + 0.021 * (i % 5)) + i * 3.7)))
			var a := pow(maxf(0.0, sin(_t * (1.0 + 0.11 * (i % 6)) + i * 1.7)), 3.0)
			_moving.draw_texture_rect(_glow, Rect2(p - Vector2(9.0, 9.0), Vector2(18.0, 18.0)), false, Color(0.80, 1.0, 0.36, 0.55 * a))
			_moving.draw_circle(p, 1.5, Color(0.94, 1.0, 0.62, a))


## Streaks of rain; the near ones are longer, faster and fall further down the picture.
func _draw_rain(on: Node2D, close: bool) -> void:
	if not _look.has("rain"):
		return
	var q: Dictionary = _look["rain"]
	var slant: float = q["slant"]
	var many := int(q["count"])
	for i in many:
		var near := fposmod(i * 0.6180, 1.0)
		if (near > 0.86) != close:
			continue
		var ground: float = float(q["floor"][0]) + float(q["floor"][1]) * near
		var way := ground - RAIN_TOP
		var fall := _t * lerpf(900.0, 1900.0, near) + i * 211.0
		var y := RAIN_TOP + fposmod(fall, way)
		var x := lerpf(-420.0, 2460.0, _chance(i, int(fall / way), 11)) + slant * (y - 540.0)
		var long := lerpf(16.0, 64.0, near * near)
		on.draw_line(Vector2(x, y), Vector2(x - slant * long, y - long), Color(0.78, 0.86, 1.0, lerpf(0.24, 0.50, near)), lerpf(1.2, 2.6, near), true)
	if close:
		return
	for i in int(q.get("splashes", 0)):      # rings where the drops hit the wet ground
		var beat := _t * 1.9 + i * 0.6180
		var n := int(beat)
		var u := beat - n
		var deep := pow(_chance(i, n, 12), 0.7)
		var p := Vector2(lerpf(-320.0, 2240.0, _chance(i, n, 13)), float(q["floor"][0]) + float(q["floor"][1]) * deep)
		var r := (2.0 + 15.0 * u) * lerpf(0.35, 1.25, deep)
		var ring := PackedVector2Array()
		for k in 13:
			ring.append(p + Vector2(cos(TAU * k / 12.0) * r, sin(TAU * k / 12.0) * r * 0.32))
		on.draw_polyline(ring, Color(0.86, 0.92, 1.0, 0.42 * (1.0 - u)), 1.2, true)
		if u < 0.35:      # the drop jumps up once more
			on.draw_line(p, p - Vector2(0.0, (26.0 * u - 74.0 * u * u) * lerpf(0.6, 1.9, deep) + 1.0), Color(0.90, 0.95, 1.0, 0.55), 1.4, true)


## Snow: small and slow far away, larger and quicker near by, every flake swings
## on its own. The nearest are out of focus.
func _draw_snow(on: Node2D, close: bool) -> void:
	if not _look.has("snow"):
		return
	var q: Dictionary = _look["snow"]
	for i in int(q["count"]):
		var near := fposmod(i * 0.6180, 1.0)
		if (near > 0.93) != close:
			continue
		var ground: float = float(q["floor"][0]) + float(q["floor"][1]) * near
		var way := ground - RAIN_TOP
		var speed := lerpf(34.0, 150.0, near * near) * (0.85 + 0.05 * (i % 7))
		var fall := _t * speed + i * 211.0
		var done := fposmod(fall, way)
		var swing := sin(_t * (0.55 + 0.08 * (i % 7)) + i * 1.9) * lerpf(7.0, 30.0, near)
		var x := lerpf(-700.0, 2620.0, _chance(i, int(fall / way), 17)) + float(q["wind"]) * lerpf(0.8, 2.4, near) * (done - way * 0.5) / speed + swing
		var p := Vector2(x, RAIN_TOP + done)
		var a := clampf((way - done) / 24.0, 0.0, 1.0)      # lies down and is gone
		if close:
			var r := 9.0 + 5.0 * (i % 3)
			on.draw_texture_rect(_glow, Rect2(p - Vector2(r, r), Vector2(2.0 * r, 2.0 * r)), false, Color(0.96, 0.98, 1.0, 0.80 * a))
		else:
			on.draw_circle(p, lerpf(1.0, 3.3, near * near), Color(0.95, 0.97, 1.0, lerpf(0.60, 0.92, near) * a), true, -1.0, true)


## Drops in the arcs of a fountain.
func _draw_jets() -> void:
	var jets: Array = _look.get("jets", [])
	for k in jets.size():
		var j: Array = jets[k]
		for i in 9:
			var u := fposmod(_t * 0.72 + i / 9.0 + k * 0.37, 1.0)
			var p := Vector2(lerpf(j[0], j[2], u), lerpf(j[1], j[3], u) - 4.0 * float(j[4]) * u * (1.0 - u))
			_moving.draw_circle(p, 0.9 + 0.8 * u, Color(1.0, 1.0, 1.0, 0.70), true, -1.0, true)
		if fposmod(_t * 3.1 + k * 0.61, 1.0) < 0.5:      # a splash where it comes down
			_moving.draw_circle(Vector2(j[2] + 3.0 * sin(_t * 13.0 + k), float(j[3]) - 2.0), 1.3, Color(1.0, 1.0, 1.0, 0.75), true, -1.0, true)


## The water of a big fountain, and whatever stands between it and us.
func _draw_fountain() -> void:
	var f: Dictionary = _look.get("fountain", {})
	var c: Array = f.get("color", [1.0, 1.0, 1.0])
	var jets: Array = f.get("jets", [])
	for k in jets.size():
		var j: Array = jets[k]
		var foot := Vector2(j[0], j[1])
		var h := float(j[2]) * (1.0 + 0.05 * sin(_t * 1.7 + k * 0.9) + 0.03 * sin(_t * 5.3 + k * 2.1))
		for i in 6:                                       # the jet, thinner towards the top
			var a := foot + Vector2(0.0, -h * i / 6.0)
			_moving.draw_line(a, a + Vector2(0.0, -h / 6.0), Color(c[0], c[1], c[2], 0.42 - 0.05 * i), 3.6 - 0.45 * i, true)
		for i in SPRAY:
			var u := fposmod(_t * 0.85 + i * 0.618 + k * 0.37, 1.0)
			var side := (fposmod(i * 0.755 + k * 0.31, 1.0) * 2.0 - 1.0) * float(j[3])
			var top := h * (0.80 + 0.22 * fposmod(i * 0.473, 1.0))
			var p := foot + Vector2(side * (0.15 + 0.85 * u), -top * (1.0 - u * u))
			var q := foot + Vector2(side * (0.15 + 0.85 * u - 0.05), -top * (1.0 - maxf(u - 0.06, 0.0) ** 2))
			_moving.draw_line(q, p, Color(c[0], c[1], c[2], 0.50 * minf(u * 5.0, 1.0)), 1.5, true)
		for i in 3:                                       # rings where it comes down
			var u := fposmod(_t * 1.2 + i / 3.0 + k * 0.21, 1.0)
			var r := float(j[3]) * (0.5 + 0.9 * u)
			_moving.draw_set_transform(foot + Vector2(0.0, 2.0), 0.0, Vector2(1.0, 0.16))
			_moving.draw_arc(Vector2.ZERO, r, 0.0, TAU, 24, Color(c[0], c[1], c[2], 0.35 * (1.0 - u)), 1.6, true)
			_moving.draw_set_transform(Vector2.ZERO)
	if _over != null:
		_moving.draw_texture(_over, Vector2(_look["front"]["at"][0], _look["front"]["at"][1]))


## Steam over a pot, and the trophies that are not quite as dead as they look.
func _draw_odds() -> void:
	for s: Array in _look.get("steam", []):
		for i in 9:
			var u := fposmod(_t * 0.17 + i / 9.0, 1.0)
			var r: float = s[3] * (0.35 + 0.9 * u)
			var p := Vector2(s[0] + s[3] * 0.55 * u * sin(_t * 0.8 + i * 2.1 + u * 3.0) + 10.0 * u * u, s[1] - s[2] * u)
			_moving.draw_texture_rect(_glow, Rect2(p - Vector2(r, r), Vector2(2.0 * r, 2.0 * r)), false, Color(0.94, 0.95, 0.97, 0.26 * sin(PI * pow(u, 0.6))))
	var pairs: Array = _look.get("eyes", [])
	if pairs.is_empty():
		return
	var now := _t + 2.0
	var u := fposmod(now, EYES_EVERY)
	if u > EYES_TIME:
		return
	var a := smoothstep(0.0, 0.5, u) * (1.0 - smoothstep(EYES_TIME - 0.5, EYES_TIME, u))
	var lid := 1.0 - maxf(0.0, 1.0 - absf(u - 1.35) / 0.11)      # the blink
	for e: Array in pairs[int(now / EYES_EVERY) % pairs.size()]:
		var p := Vector2(e[0], e[1])
		_moving.draw_texture_rect(_glow, Rect2(p - Vector2(11.0, 11.0), Vector2(22.0, 22.0)), false, Color(1.0, 0.72, 0.20, 0.55 * a * lid))
		_moving.draw_set_transform(p, 0.0, Vector2(1.0, maxf(0.12, lid)))
		_moving.draw_circle(Vector2.ZERO, 2.7, Color(1.0, 0.86, 0.36, a), true, -1.0, true)
		_moving.draw_set_transform(Vector2.ZERO)


## Chain of lamps whose colours run from one end to the other, with a bright
## spot racing along now and then.
func _draw_leds() -> void:
	if not _look.has("leds"):
		return
	var q: Dictionary = _look["leds"]
	var colors: Array = q["colors"]
	var spot := fposmod(_t * 0.22, 2.0) - 0.2
	for l: Array in q["points"]:
		var u := fposmod(l[3] * float(q["waves"]) - _t * float(q["speed"]), 1.0) * colors.size()
		var a: Array = colors[int(u) % colors.size()]
		var b: Array = colors[(int(u) + 1) % colors.size()]
		var c := Color(a[0], a[1], a[2]).lerp(Color(b[0], b[1], b[2]), smoothstep(0.0, 1.0, fposmod(u, 1.0)))
		var flash := exp(-pow((l[3] - spot) * 16.0, 2.0))
		var r: float = l[2] * (1.0 + 0.7 * flash)
		_moving.draw_texture_rect(_glow, Rect2(l[0] - r, l[1] - r, 2.0 * r, 2.0 * r), false, Color(c.lerp(Color.WHITE, 0.6 * flash), 0.85))
		_moving.draw_circle(Vector2(l[0], l[1]), maxf(1.2, l[2] * 0.16), c.lerp(Color.WHITE, 0.55 + 0.45 * flash))


## Always the same "random" number 0..1 for the n-th rocket of a battery.
func _chance(battery: int, n: int, what: int) -> float:
	return fposmod(sin(battery * 127.1 + n * 311.7 + what * 74.7) * 43758.5453, 1.0)


func _draw_fireworks() -> void:
	if not _look.has("fireworks"):
		return
	var q: Dictionary = _look["fireworks"]
	var edge: Array = q["edge"]
	var colors: Array = q["colors"]
	var free := func(p: Vector2) -> bool:
		var i := int(roundf(p.x / float(q["step"])))
		return i >= 0 and i < edge.size() and p.y < float(edge[i]) - 2.0
	for k in int(q["rockets"]):
		var cycle := 3.3 + 0.47 * k
		var now := _t + 1.31 * k + 1.0
		var n := int(now / cycle)
		var u := fposmod(now, cycle)
		var at := Vector2(q["area"][0] + q["area"][2] * _chance(k, n, 1), q["area"][1] + q["area"][3] * _chance(k, n, 2))
		if u < ROCKET_TIME:
			var start := Vector2(at.x + 90.0 * (_chance(k, n, 3) - 0.5), q["from"])
			var v := u / ROCKET_TIME
			for i in 9:      # glowing tail
				var w := v - 0.022 * i
				var p := start.lerp(at, 1.0 - (1.0 - w) * (1.0 - w))
				if w > 0.0 and free.call(p):
					_moving.draw_circle(p, 2.1 - 0.17 * i, Color(1.0, 0.86, 0.60, (0.85 - 0.09 * i) * (1.0 - 0.5 * v)))
			continue
		var a := u - ROCKET_TIME
		if a > BURST_TIME:
			continue
		var c0: Array = colors[int(_chance(k, n, 4) * colors.size()) % colors.size()]
		var c1: Array = colors[int(_chance(k, n, 5) * colors.size()) % colors.size()]
		var size := lerpf(q["size"][0], q["size"][1], _chance(k, n, 6))
		var kind := int(_chance(k, n, 7) * 3.0)      # 0 = ball, 1 = ball in a ring, 2 = golden willow
		var tint := Color(c0[0], c0[1], c0[2])
		var flash := exp(-a * 3.2)
		var wide := size * 3.4
		_moving.draw_texture_rect(_glow, Rect2(at - Vector2(wide, wide), Vector2(2.0 * wide, 2.0 * wide)), false, Color(tint, 0.46 * flash))
		if q.has("floor"):
			_moving.draw_texture_rect(_glow, Rect2(at.x - 210.0, q["floor"][0], 420.0, q["floor"][1]), false, Color(tint, 0.30 * flash + 0.07 * maxf(0.0, 1.0 - a)))
		var many := 84 if kind != 1 else 98
		for i in many:
			var ring := kind == 1 and i >= 64
			var turn := i * 2.39996 + k
			# points spread over a ball, seen from the front; the ring lies slanted
			var out := Vector2(cos(turn), sin(turn)) * sqrt(1.0 - pow(1.0 - 2.0 * (i + 0.5) / many, 2.0))
			if ring:
				turn = TAU * (i - 64) / 34.0
				out = Vector2(cos(turn) * 1.25, sin(turn) * 0.38).rotated(0.5 - _chance(k, n, 8))
			out *= 0.92 + 0.16 * _chance(i, k, 9)
			var c := Color(1.0, 0.74, 0.36) if kind == 2 else Color(c1[0], c1[1], c1[2]) if ring else tint
			var life := BURST_TIME * (1.0 if kind == 2 else 0.78) * (0.82 + 0.18 * _chance(i, n, 10))
			if a >= life:
				continue
			var place := func(t: float) -> Vector2:
				return at + out * size * (1.0 - exp(-3.0 * t)) + Vector2(0.0, (46.0 if kind == 2 else 26.0) * t * t)
			var p: Vector2 = place.call(a)
			if not free.call(p):
				continue
			var fade := 1.0 - pow(a / life, 2.2)
			if a > 0.55 * life and kind != 2:      # crackles before it goes out
				fade *= 0.55 + 0.45 * sin(_t * 31.0 + i * 2.7)
			_moving.draw_line(place.call(maxf(0.0, a - (0.22 if kind == 2 else 0.10))), p, Color(c, 0.60 * fade), 2.4, true)
			_moving.draw_texture_rect(_glow, Rect2(p - Vector2(11.0, 11.0), Vector2(22.0, 22.0)), false, Color(c, 0.42 * fade))
			_moving.draw_circle(p, 2.3, Color(c.lerp(Color.WHITE, 0.55 * flash + 0.25), fade))


## Clouds drifting past, condors: far away, behind the lamps and birds.
func _draw_far() -> void:
	var mist: Dictionary = _look.get("mist", {})
	for i in (mist.get("banks", []) as Array).size():
		var m: Array = mist["banks"][i]
		var c := Color(mist["color"][0], mist["color"][1], mist["color"][2])
		for k in 3:      # three patches in a row, so that the bank never looks the same
			var w: float = m[1] * (1.0 - 0.17 * k)
			var way: float = 3200.0 + m[1]
			var x: float = fposmod(_t * m[4] * (1.0 + 0.13 * k) + way * (0.31 * k + 0.22 * i), way) - 640.0 - m[1] * 0.5
			var fade: float = smoothstep(0.0, 500.0, minf(x + 640.0 + m[1] * 0.5, way - 640.0 - m[1] * 0.5 - x))
			_moving.draw_texture_rect(_glow, Rect2(x - w * 0.5, m[0] - m[2] * 0.5 + 9.0 * sin(_t * 0.11 + k * 2.1 + i), w, m[2]), false, Color(c, m[3] * fade))
	for i in int(_look.get("condors", 0)):
		var a := _t * (0.085 + 0.02 * i) + i * 2.6
		var p := Vector2(960.0 + 330.0 * i + 560.0 * cos(a), 250.0 + 46.0 * i + 58.0 * sin(a * 1.7))
		var lean := 0.22 * sin(a)      # banks into the turn
		var s := 24.0 - 5.0 * i
		var lift := 0.16 + 0.05 * sin(_t * 0.9 + i)
		var wing := PackedVector2Array([Vector2(-1.0, -lift), Vector2(-0.94, 0.02 - lift), Vector2(-0.5, 0.10), Vector2(-0.12, 0.15), Vector2(0.0, 0.26),
				Vector2(0.12, 0.15), Vector2(0.5, 0.10), Vector2(0.94, 0.02 - lift), Vector2(1.0, -lift), Vector2(0.5, -0.06), Vector2(0.0, -0.09), Vector2(-0.5, -0.06)])
		_moving.draw_colored_polygon(Transform2D(lean, Vector2(s, s), 0.0, p) * wing, Color(0.13, 0.13, 0.18, 0.88))


func _draw_details() -> void:
	_draw_far()
	_draw_garden()
	_draw_night()
	_draw_fireworks()
	_draw_leds()
	_draw_odds()
	_draw_jets()
	_draw_fountain()
	for i in (_look.get("lamps", []) as Array).size():
		var l: Array = _look["lamps"][i]
		var a := 0.30 + 0.035 * sin(_t * 2.3 + i * 1.7) + 0.02 * sin(_t * 9.1 + i * 2.9)
		var r: float = l[2]
		_moving.draw_texture_rect(_glow, Rect2(l[0] - r, l[1] - r, 2.0 * r, 2.0 * r), false, Color(GLOW, a))
	for w: Array in _look.get("water", []):
		for i in DROPS:
			var u := fposmod(_t * 1.1 + float(i) / DROPS, 1.0)
			var p := Vector2(lerpf(1.3, 2.3, u), 2.0 + 0.5 * u - 1.45 * u * u) * float(w[2])
			for side: float in [-1.0, 1.0]:
				_moving.draw_circle(Vector2(w[0] + side * p.x, w[1] - p.y), 1.6, Color(0.88, 0.95, 1.0, 0.75 - 0.35 * u))
	for b in _birds:
		var x := fposmod(b["x"] + b["v"] * _t, 2900.0) - 200.0
		var y: float = b["y"] + 14.0 * sin(_t * 0.5 + b["p"])
		# a few wing beats, then gliding
		var beat := sin(_t * 11.0 + b["p"]) if fposmod(_t + b["p"], 3.0) < 1.6 else 0.35
		var s: float = b["s"]
		_moving.draw_polyline(PackedVector2Array([Vector2(x - s, y - s * 0.55 * beat), Vector2(x - s * 0.4, y - s * 0.28 * absf(beat)),
				Vector2(x, y), Vector2(x + s * 0.4, y - s * 0.28 * absf(beat)), Vector2(x + s, y - s * 0.55 * beat)]),
				Color(0.16, 0.17, 0.24, 0.85), 2.0, true)
	_draw_rain(_moving, false)
	_draw_snow(_moving, false)
