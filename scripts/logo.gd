class_name Logo
extends Control
## The name of the game in big red letters. Every stroke of a letter is one
## triangle: broad where the brush would be set down, pointed where it leaves. The
## strokes are cut like a wedge of glass, with an edge along the middle, and hit
## the screen one after the other.

const SHADER := preload("res://assets/title/logo.gdshader")
const TEXT := "WOIWCHAK"
## Strokes of each letter: [middle of the broad end, point, breadth, slant of the
## broad end in degrees]; unit = height of the letters, y down. First entry = width.
const LETTERS := {
	"W": [1.06, [Vector2(0.115, 0.0), Vector2(0.322, 1.0), 0.23, 0.0], [Vector2(0.53, 0.10), Vector2(0.316, 1.0), 0.19, 0.0],
			[Vector2(0.53, 0.10), Vector2(0.744, 1.0), 0.19, 0.0], [Vector2(0.945, 0.0), Vector2(0.738, 1.0), 0.23, 0.0]],
	"O": [0.92, [Vector2(0.20, 0.055), Vector2(0.105, 0.86), 0.225, 20.0], [Vector2(0.125, 0.855), Vector2(0.755, 0.985), 0.215, 20.0],
			[Vector2(0.72, 0.945), Vector2(0.815, 0.14), 0.225, 20.0], [Vector2(0.795, 0.145), Vector2(0.165, 0.015), 0.215, 20.0]],
	"I": [0.25, [Vector2(0.125, 0.0), Vector2(0.125, 1.0), 0.25, 0.0]],
	"C": [0.78, [Vector2(0.735, 0.105), Vector2(0.045, 0.215), 0.205, -14.0], [Vector2(0.135, 0.11), Vector2(0.150, 0.87), 0.235, 0.0],
			[Vector2(0.735, 0.895), Vector2(0.125, 0.795), 0.215, 14.0]],
	"H": [0.80, [Vector2(0.115, 0.0), Vector2(0.135, 1.0), 0.23, 0.0], [Vector2(0.10, 0.50), Vector2(0.715, 0.47), 0.17, 0.0],
			[Vector2(0.685, 1.0), Vector2(0.665, 0.0), 0.23, 0.0]],
	"A": [0.94, [Vector2(0.115, 1.0), Vector2(0.474, 0.0), 0.23, 0.0], [Vector2(0.825, 1.0), Vector2(0.466, 0.0), 0.23, 0.0],
			[Vector2(0.70, 0.70), Vector2(0.235, 0.68), 0.155, 0.0]],
	"K": [0.84, [Vector2(0.115, 0.0), Vector2(0.135, 1.0), 0.23, 0.0], [Vector2(0.685, 0.06), Vector2(0.135, 0.585), 0.21, 0.0],
			[Vector2(0.715, 0.94), Vector2(0.215, 0.445), 0.23, 0.0]],
}
const GAP := 0.105
const TALL := 232.0
## seconds between two strokes (a sixteenth of the music), and for one of them
const BEAT := 60.0 / 148.0 / 4.0
const FLIGHT := 0.20
const GLEAM_EVERY := 8.0
const GLEAM_TIME := 1.1
const LIGHT := Color(0.93, 0.13, 0.08)
const MIDDLE := Color(0.74, 0.055, 0.045)
const DARK := Color(0.47, 0.02, 0.03)
const EDGE := Color(0.09, 0.012, 0.03, 0.92)

var seconds := 0.0

var _wedges: Array[PackedVector2Array] = []      # broad end left, broad end right, point
var _drawn := -1.0


func _init(text := TEXT) -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var x := 0.0
	for letter in text:
		var strokes: Array = LETTERS[letter]
		for stroke: Array in strokes.slice(1):
			_wedges.append(_wedge(stroke, x))
		x += float(strokes[0]) + GAP
	size = Vector2(x - GAP, 1.0) * TALL
	material = ShaderMaterial.new()
	material.shader = SHADER
	material.set_shader_parameter("size", size)


static func _wedge(stroke: Array, x: float) -> PackedVector2Array:
	var from: Vector2 = stroke[0]
	var to: Vector2 = stroke[1]
	var way := (to - from).normalized()
	# the broad end is level or upright, or cut at an angle
	var across := Vector2.RIGHT if absf(way.y) > absf(way.x) else Vector2.DOWN
	if absf(way.x) > 0.5 and absf(way.y) > 0.5:
		across = way.orthogonal()
	across = across.rotated(deg_to_rad(stroke[3]) * (1.0 if absf(way.y) > absf(way.x) else -1.0))
	var half := across * float(stroke[2]) * 0.5
	var o := Vector2(x, 0)
	return PackedVector2Array([(from - half + o) * TALL, (from + half + o) * TALL, (to + o) * TALL])


func count() -> int:
	return _wedges.size()


## so many seconds until the last stroke stands
func landing() -> float:
	return _wedges.size() * BEAT + FLIGHT


func _process(delta: float) -> void:
	advance(delta)


func advance(delta: float) -> void:
	seconds += delta
	var since := fmod(maxf(seconds - landing(), 0.0), GLEAM_EVERY)
	(material as ShaderMaterial).set_shader_parameter("gleam", since / GLEAM_TIME if seconds > landing() else -1.0)
	if _drawn < landing():
		_drawn = seconds
		queue_redraw()


func _draw() -> void:
	var now: Array[PackedVector2Array] = []
	var alpha: PackedFloat32Array = []
	for i in _wedges.size():
		var u := clampf((seconds - i * BEAT) / FLIGHT, 0.0, 1.0)
		if u <= 0.0:
			break
		now.append(_flying(_wedges[i], u))
		alpha.append(minf(u * 1.6, 1.0))
	# first all dark edges, so that no stroke lies in the shadow of its neighbour
	for width in range(12, 48, 5):
		for i in now.size():
			for p: PackedVector2Array in Geometry2D.offset_polygon(now[i], width * 0.5, Geometry2D.JOIN_ROUND):
				draw_colored_polygon(Transform2D(0.0, Vector2(4, 8)) * p, Color(0.03, 0.01, 0.05, 0.05 * alpha[i]))
	for i in now.size():
		_edge(now[i], 9.0, Color(EDGE, EDGE.a * alpha[i]))
	for i in now.size():
		_cut(now[i], alpha[i])


## On its way: from the side of the broad end, too big at first.
func _flying(w: PackedVector2Array, u: float) -> PackedVector2Array:
	if u >= 1.0:
		return w
	var rest := pow(1.0 - u, 2.2)
	var centre := (w[0] + w[1] + w[2]) / 3.0
	var way := (w[2] - (w[0] + w[1]) * 0.5).normalized()
	var out := PackedVector2Array()
	for p in w:
		out.append(centre + (p - centre) * (1.0 + 1.6 * rest) - way * 420.0 * rest)
	return out


func _edge(w: PackedVector2Array, width: float, color: Color) -> void:
	for p: PackedVector2Array in Geometry2D.offset_polygon(w, width * 0.5, Geometry2D.JOIN_MITER):
		draw_colored_polygon(p, color)
		p.append(p[0])
		draw_polyline(p, color, 1.0, true)


## One triangle, cut to an edge: two long faces and the small one at the broad end.
func _cut(w: PackedVector2Array, alpha: float) -> void:
	var middle := (w[0] + w[1]) * 0.5
	var breadth := w[0].distance_to(w[1])
	var way := w[2] - middle
	var ridge := middle + way.normalized() * minf(breadth * 0.50, way.length() * 0.3)
	for face: Array in [[w[0], ridge, w[2]], [ridge, w[1], w[2]], [w[0], w[1], ridge]]:
		var mid: Vector2 = (face[0] + face[1] + face[2]) / 3.0
		# the light comes from above left, the face looks away from the edge
		var looks := mid - Geometry2D.get_closest_point_to_segment(mid, ridge, w[2])
		if face[2] == ridge:
			looks = middle - ridge
		var lit := looks.normalized().dot(Vector2(-0.5, -0.87))
		var c := MIDDLE.lerp(LIGHT, lit) if lit > 0.0 else MIDDLE.lerp(DARK, -lit)
		c.a = alpha
		var p := PackedVector2Array(face)
		draw_colored_polygon(p, c)
		p.append(p[0])
		draw_polyline(p, c, 1.0, true)
	# the edge itself catches the light
	draw_line(ridge, ridge.lerp(w[2], 0.72), Color(1.0, 0.42, 0.28, 0.55 * alpha), 2.0, true)
