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

## how far the backdrop reaches beyond the 1920 x 1080 canvas, for other
## window shapes; there the picture is continued mirrored
const REACH := Rect2(-1600, -600, 5120, 2300)
const GLOW := Color(1.0, 0.72, 0.36)
const DROPS := 14

var _look: Dictionary = {}
var _picture: Texture2D
var _birds: Array[Dictionary] = []
var _t := 0.0
var _glow: GradientTexture2D

## Only the details are drawn again every frame.
@onready var _moving := Node2D.new()


func _ready() -> void:
	texture_repeat = CanvasItem.TEXTURE_REPEAT_MIRROR
	add_child(_moving)
	_moving.draw.connect(_draw_details)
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
	var dim: Array = look.get("dim", [1.0, 1.0, 1.0])
	modulate = Color(dim[0], dim[1], dim[2])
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


func _draw() -> void:
	if _picture == null:
		return
	var at := Vector2(_look["origin"][0], _look["origin"][1])
	draw_texture_rect_region(_picture, REACH, Rect2(REACH.position - at, REACH.size))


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
