class_name Hearts
extends Node2D
## Little hearts that come up like soap bubbles: they grow with a plop, sway upwards
## and burst.

## one has appeared ("pop") or burst ("burst")
signal heard(what: String, at: Vector2)

const GROW := 0.26
const BURST := 0.20
const RISE := 78.0
const ROSE := Color(1.0, 0.33, 0.48)
const CORNERS := 40

static var _shape := PackedVector2Array()

var rng := RandomNumberGenerator.new()
## {at, size, t, life, sway, lean}
var _all: Array[Dictionary] = []
var _side := 1.0


func _init() -> void:
	z_index = 15      # in front of the fighters, behind what is said
	shape()


## Outline of a heart, about 2 wide and high, around its middle.
static func shape() -> PackedVector2Array:
	if _shape.is_empty():
		for i in CORNERS:
			var a := TAU * i / CORNERS
			_shape.append(Vector2(16.0 * pow(sin(a), 3.0), -(13.0 * cos(a) - 5.0 * cos(2.0 * a) - 2.0 * cos(3.0 * a) - cos(4.0 * a)) - 2.5) / 17.0)
	return _shape


func blow(at: Vector2) -> void:
	_side = -_side      # now left, now right, so that they do not hide each other
	_all.append({"at": at + Vector2(_side * rng.randf_range(8.0, 74.0), rng.randf_range(-12.0, 12.0)), "size": rng.randf_range(17.0, 31.0), "t": 0.0,
			"life": rng.randf_range(1.3, 2.3), "sway": rng.randf_range(0.0, TAU), "lean": rng.randf_range(-0.22, 0.22)})
	heard.emit("pop", at)


func count() -> int:
	return _all.size()


func advance(dt: float) -> void:
	if _all.is_empty():
		return
	for h in _all:
		var was: float = h["t"]
		h["t"] += dt
		if h["t"] < h["life"]:
			h["at"] += Vector2(cos(h["t"] * 3.1 + h["sway"]) * 26.0, -RISE * (0.55 + 20.0 / h["size"] * 0.6)) * dt
		elif was < h["life"]:
			heard.emit("burst", h["at"])
	_all = _all.filter(func(h: Dictionary) -> bool: return h["t"] < h["life"] + BURST)
	queue_redraw()


func _draw() -> void:
	for h in _all:
		if h["t"] < h["life"]:
			_bubble(h)
		else:
			_burst(h, (h["t"] - h["life"]) / BURST)
	draw_set_transform(Vector2.ZERO)


func _bubble(h: Dictionary) -> void:
	var u := clampf(h["t"] / GROW, 0.0, 1.0)
	var big: float = h["size"] * (u + 0.28 * sin(u * PI))
	# the skin of a bubble is never quite still
	var wobble := 0.05 * sin(h["t"] * 9.0 + h["sway"])
	draw_set_transform(h["at"], h["lean"] + 0.10 * sin(h["t"] * 2.3 + h["sway"]), Vector2(1.0 + wobble, 1.0 - wobble) * maxf(big, 0.5))
	var thick := 1.0 / maxf(big, 0.5)      # one pixel
	var skin := PackedColorArray()
	var rim := PackedColorArray()
	for p in _shape:
		var light := clampf(0.5 - 0.40 * p.x - 0.45 * p.y, 0.0, 1.0)      # from the upper left
		skin.append(Color(ROSE.lerp(Color(1.0, 0.80, 0.88), light), 0.62 - 0.22 * light))
		var hue := fposmod(0.93 + 0.13 * sin(p.angle() + h["t"] * 2.0 + h["sway"]), 1.0)      # soap shimmers
		rim.append(Color.from_hsv(hue, 0.62 - 0.35 * light, 1.0, 0.96))
	var line := _shape.duplicate()
	line.append(_shape[0])
	rim.append(rim[0])
	draw_polyline(line, Color(0.42, 0.03, 0.16, 0.85), 7.0 * thick, true)
	draw_polygon(_shape, skin)
	draw_polyline_colors(line, rim, 3.2 * thick, true)
	# reflections: a bow at the upper left, a dot at the lower right
	draw_arc(Vector2(-0.46, -0.36), 0.27, PI * 0.95, PI * 1.55, 9, Color(1, 1, 1, 0.92), 4.0 * thick, true)
	draw_circle(Vector2(0.36, 0.18), 1.8 * thick, Color(1, 1, 1, 0.65), true, -1.0, true)


## A ring of droplets, and it is gone.
func _burst(h: Dictionary, u: float) -> void:
	draw_set_transform(h["at"])
	for i in 9:
		var way := Vector2.from_angle(TAU * i / 9.0 + h["sway"])
		var from: float = h["size"] * (0.95 + 0.55 * u)
		draw_line(way * from, way * (from + h["size"] * 0.42 * (1.0 - u)), Color(1.0, 0.62, 0.74, 1.0 - u * u), 3.5, true)
